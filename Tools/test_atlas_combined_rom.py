#!/usr/bin/env python3
"""Exercise the exact combined boot ROM through the assembled Hack oracle.

No generated font or ROM assets are checked in. The model checks actual
guest command dispatch, framebuffer, pointer state, monitor staging and
bounded sound register ownership; real RTL and board acceptance separate.
"""
from argparse import ArgumentParser
from pathlib import Path
import hashlib,tempfile
from build_atlas_os_boot import build_boot
from test_atlas_desktop_pointer_shell import Model,FONT
from test_atlas_graphics_execute import A,SPAN
from atlas_desktop_demo import scene,render
from atlas_graphics_font import import_font
from atlas_desktop_cursor_asm import cursor_words
from hackasm import first_pass

class Combined(Model):
    def __init__(self,labels):
        super().__init__(labels)
        self.sound={0x6300:0,0x6301:0}
        self.audio_writes=[]
    def read(self,a):
        if a in self.sound:return self.sound[a]
        if a==0x6422:return 1
        return super().read(a)
    def write(self,a,v):
        if a in self.sound:
            self.sound[a]=v
            self.audio_writes.append((a,v))
            return
        return super().write(a,v)

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--font",type=Path,default=FONT);p.add_argument("--expected-rom",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        meta=build_boot(path,desktop_font=args.font,desktop_pointer=True,desktop_cursor=True,desktop_compact=True,sound_test=True,monitor_import=True)
        blob=(path/'atlas_boot.hex').read_bytes()
        rom=[int(w,16) for w in blob.splitlines()]
        assert len(rom)==meta['rom_words']<32768
        if args.expected_rom:assert blob==args.expected_rom.read_bytes(),'full RTL fixture and oracle must use same exact ROM'
        labels=first_pass((path/'atlas_boot.asm').read_text().splitlines())
        m=Combined(labels);steps=0
        def advance(start,end,limit=4_000_000):
            nonlocal steps
            m.pc=labels[start]
            for _ in range(limit):
                m.step(rom[m.pc]);steps+=1
                if m.pc==labels[end]:return
            raise AssertionError((start,end,m.pc))
        def cmd(text,terminal='SHELL_START_OUTPUT',status=None):
            m.ram[155]=1;m.ram[157]=len(text);m.ram[158]=0
            m.ram[160:184]=list(map(ord,text))+[0]*(24-len(text))
            advance('SHELL_DISPATCH',terminal)
            if status is not None:assert m.ram[188]==status,(text,m.ram[188],status)
        def poll(x,y,b,meta=0xc001):
            m.sample=(x,y,b,meta);advance('SHELL_STEP','KEY_POLL',5000)
        advance('SHELL_INIT','KEY_POLL',10000)
        cmd('PUTHEX 002A',status=56)
        cmd('PUT @LATER',status=62)
        cmd('LABEL LATER',status=63)
        assert m.ram[14140]==2 and m.ram[14143]==1 and m.ram[14200:14202]==[42,2]
        persistent=m.ram[14110:14752]
        cmd('DESKTOP',status=47)
        assert m.ram[14051]==1 and m.ram[14084]==1 and m.mode
        image=render(scene(import_font(args.font,size=14),escape=True))
        words=[image[i]<<8|image[i+1] for i in range(0,len(image),2)]
        assert [m.writes[A+i] for i in range(SPAN)]==words
        assert m.live[4]==0 and [m.tile[i] for i in range(128)]==cursor_words()
        assert m.ram[14110:14752]==persistent
        m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[157]=0;m.ram[156]=m.ram[24]
        # Hidden CLI input is dropped; initial held button cannot click.
        m.ram[24]+=1;m.ram[25]=ord('X');poll(600,95,0x8001)
        assert m.ram[157]==0 and m.ram[14083]==0
        poll(600,95,0x8000)
        assert m.ram[14083]==0 and m.live[:2]==[600,95] and m.live[4]==1
        poll(600,95,0x8001);poll(600,95,0x8000)
        assert m.ram[14082]==1 and m.ram[155]==10 and m.ram[14051]==1
        advance('SHELL_MODE_WAIT','SHELL_START_OUTPUT',5000)
        assert m.ram[188]==40 and m.ram[14084]==0 and m.live[4]==0 and not m.mode
        assert m.ram[14110:14752]==persistent
        cmd('LIST 0',status=57)
        cmd('PUTHEX 8000',status=54)
        assert m.ram[14140]==2 and m.ram[14200:14202]==[42,2]
        # Exact BEEP command in the same linked ROM; timer-wrap semantics.
        m.ram[21]=65500
        cmd('BEEP','KEY_POLL')
        assert m.ram[155]==11 and m.sound=={0x6300:25000,0x6301:3}
        m.ram[21]=(65500+199)&65535
        advance('SHELL_BEEP_WAIT','KEY_POLL')
        assert m.sound[0x6300]==25000
        m.ram[21]=(65500+200)&65535
        advance('SHELL_BEEP_WAIT','SHELL_START_OUTPUT')
        assert m.ram[188]==49 and not any(m.sound.values())
        assert m.audio_writes==[(0x6301,3),(0x6300,25000),(0x6300,0),(0x6301,0)]
        assert m.ram[14140]==2 and m.ram[14200:14202]==[42,2]
        print(f"PASS combined ROM {len(rom)} words, {steps} retirements, {SPAN} exact framebuffer words, monitor/cursor/TEXT/BEEP; SHA256 {hashlib.sha256(blob).hexdigest()}")
if __name__=='__main__':main()
