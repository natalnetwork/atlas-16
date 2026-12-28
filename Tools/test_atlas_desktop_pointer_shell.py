#!/usr/bin/env python3
"""Opt-in actual assembly: pointer polling without keyboard and close via confirmed TEXT."""
from pathlib import Path
import hashlib,tempfile,argparse
from atlas_desktop_cursor_asm import cursor_words
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_desktop_shell import DesktopShellModel,FONT
ROOT=Path(__file__).resolve().parents[1]
class Model(DesktopShellModel):
    sample=(0,0,0,0);reads=0
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.tile={};self.regs=[0]*6;self.live=[0]*6;self.cap=0xc016
    def write(self,a,v):
        if 0x7000<=a<0x8000 and self.bank==192:
            assert a<0x7080 and not self.live[4];self.tile[a-0x7000]=v;return
        if 0x6100<=a<=0x6105:self.regs[a-0x6100]=v;return
        if a==0x6106:
            assert v==0xc016;self.live=self.regs[:];return
        super().write(a,v)
    def read(self,a):
        if a==0x6107:return self.cap
        if 0x7000<=a<0x8000 and self.bank==192:return self.tile.get(a-0x7000,0xffff)
        if a>=0x6440 and a<=0x6443:
            self.reads+=1;return self.sample[a-0x6440]
        return super().read(a)
def main():
    cli=argparse.ArgumentParser();cli.add_argument("--cursor",action="store_true");cli.add_argument("--compact",action="store_true");cli.add_argument("--cursor-compact",action="store_true");cli.add_argument("--scene-compact",action="store_true");cli.add_argument("--shell-compact",action="store_true");cli.add_argument("--font",type=Path,default=FONT);args=cli.parse_args()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);base=p/'base';new=p/'new'
        build_boot(base,desktop_font=args.font)
        build_boot(new,desktop_font=args.font,desktop_pointer=True,desktop_compact=args.compact,cursor_compact=args.cursor_compact,scene_compact=args.scene_compact,shell_compact=args.shell_compact,**({"desktop_cursor":True} if args.cursor else {}))
        assert (base/'atlas_boot.hex').read_bytes()!=(new/'atlas_boot.hex').read_bytes()
        labels=first_pass((new/'atlas_boot.asm').read_text().splitlines())
        rom=[int(w,16) for w in (new/'atlas_boot.hex').read_text().splitlines()]
        assert len(rom)<32768
        m=Model(labels)
        def advance(start,stop,limit=4_000_000):
            m.pc=labels[start]
            for _ in range(limit):
                m.step(rom[m.pc])
                if m.pc==labels[stop]:return
            raise AssertionError((start,stop,m.pc))
        def desktop():
            m.ram[155]=1;m.ram[157]=7;m.ram[158]=0
            m.ram[160:167]=list(map(ord,'desktop'))
            advance('SHELL_DISPATCH','SHELL_START_OUTPUT')
            assert m.ram[188]==47 and m.ram[14051]==1 and m.ram[14084]==1
            assert m.ram[14071:14079]==[0,0,0,0,0,427,240,0]
            if args.cursor:assert m.ram[14088]==1 and m.live[4]==0 and [m.tile[i] for i in range(128)]==cursor_words()
            m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[157]=0;m.ram[156]=m.ram[24]
        def poll(x,y,b,meta=0xc001):
            m.sample=(x,y,b,meta);advance('SHELL_STEP','KEY_POLL',5000)
        desktop()
        for button in (0x8001,0x8000):poll(600,95,button)
        assert m.ram[14083]==0 and m.mode # held on first connect must not click
        if args.cursor:assert m.live[:2]==[600,95] and m.live[4]==1
        for button in (0x8001,0x8000):poll(60,100,button)
        assert m.ram[14082]==8 and m.ram[14083]==1 and m.mode # Disk semantic only.
        poll(600,95,0x8001);poll(60,100,0x8001);poll(600,95,0x8000)
        assert m.ram[14083]==1 and m.mode
        poll(600,95,0x8001);poll(600,95,0x8000)
        assert m.ram[14082]==1 and m.ram[14083]==2 and m.ram[155]==10 and m.ram[14051]==1
        advance('SHELL_MODE_WAIT','SHELL_START_OUTPUT',5000)
        assert m.ram[188]==40 and m.ram[14051]==0 and m.ram[14084]==0 and not m.mode
        assert m.ram[14078]==0
        if args.cursor:assert m.live[4]==0
        m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[156]=m.ram[24]
        n=m.reads;poll(600,95,0x8001);assert m.reads==n
        desktop()
        assert m.ram[14083]==0 and m.ram[14082]==0
        m.ram[24]+=1;m.ram[25]=140
        poll(600,95,0x8001)
        assert m.ram[155]==10 and m.ram[14051]==1
        advance('SHELL_MODE_WAIT','SHELL_START_OUTPUT',5000)
        assert not m.mode and m.ram[14051]==0 and m.ram[14084]==0
        if args.cursor:assert m.live[4]==0
        print(f'PASS actual assembled pointer shell {len(rom)} words; event-only disk, drag cancel, close and ESC via acknowledged TEXT, no text MMIO reads')
if __name__=='__main__':main()
