#!/usr/bin/env python3
"""Opt-in assembled desktop shell entry, guarded keyboard and ESC return."""
from pathlib import Path
import argparse,tempfile,hashlib
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from atlas_graphics_font import import_font
from atlas_desktop_demo import scene,render
from test_atlas_native_graphics_rom import ShellModel
from test_atlas_graphics_execute import A,B,SPAN
ROOT=Path(__file__).resolve().parents[1]
FONT=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf'
class DesktopShellModel(ShellModel):
    def __init__(self,labels,**kwargs):
        super().__init__(labels,**kwargs);self.mode_requests=[]
    def write(self,a,v):
        if a==0x6084 and v==0:
            self.mode_requests.append(0);self.mode=False;return
        if a==0x6084 and v==1:self.mode_requests.append(1)
        return super().write(a,v)
def main():
    cli=argparse.ArgumentParser();cli.add_argument("--font",type=Path,default=FONT);cli.add_argument("--scene-compact",action="store_true");cli.add_argument("--shell-compact",action="store_true");a=cli.parse_args()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base=p/'base';d=p/'desktop'
        build_boot(base,graphics_api=True)
        assert hashlib.sha256((base/'atlas_boot.hack').read_bytes()).hexdigest()=='362513815e727aef55e78f520d485472961f8f1a7f2f53a3d2eb0afcf5654830'
        build_boot(d,desktop_font=a.font,scene_compact=a.scene_compact,shell_compact=a.shell_compact)
        rom=[int(w,16) for w in (d/'atlas_boot.hex').read_text().splitlines()]
        labels=first_pass((d/'atlas_boot.asm').read_text().splitlines())
        assert len(rom)<32768
        expected=render(scene(import_font(a.font,size=14),escape=True))
        words=[expected[i]<<8|expected[i+1] for i in range(0,len(expected),2)]
        def advance(m,start,terminal,limit=4_000_000):
            m.pc=labels[start]
            for steps in range(limit):
                m.step(rom[m.pc])
                if m.pc==labels[terminal]:return
            raise AssertionError((start,terminal,m.pc))
        def desktop(m):
            m.ram[155]=1;m.ram[157]=7;m.ram[158]=0
            m.ram[160:167]=[ord(c) for c in 'desktop']
            advance(m,'SHELL_DISPATCH','SHELL_START_OUTPUT')
            return m.ram[188]
        m=DesktopShellModel(labels)
        assert desktop(m)==47 and m.ram[14051]==1 and m.front==0 and m.mode and m.events==1
        assert [m.writes[A+i] for i in range(SPAN)]==words
        # In desktop mode other keys cannot silently enter shell commands.
        m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[156]=0;m.ram[24]=1;m.ram[25]=ord('R');m.ram[157]=0
        advance(m,'SHELL_STEP','KEY_POLL',5000)
        assert m.ram[157]==0 and m.ram[156]==1 and m.ram[14051]==1 and m.mode_requests==[1]
        # Esc requests existing MODE TEXT; guard persists until acknowledged.
        m.ram[24]=2;m.ram[25]=140;advance(m,'SHELL_STEP','KEY_POLL',5000)
        assert m.ram[155]==10 and m.ram[14051]==1 and m.mode_requests==[1,0]
        advance(m,'SHELL_MODE_WAIT','SHELL_START_OUTPUT',5000)
        assert m.ram[188]==40 and m.ram[14051]==0 and not m.mode
        snapshot=m.writes.copy()
        assert desktop(m)==47 and m.front==1 and m.mode and m.ram[14051]==1
        assert [m.writes[B+i] for i in range(SPAN)]==words and all(m.writes[k]==v for k,v in snapshot.items())
        for kwargs in ({'quarantine':True},{'native':False},{'mask':12},{'vector_ok':False},{'service':True}):
            bad=DesktopShellModel(labels,**kwargs)
            assert desktop(bad)==48 and not bad.writes and not bad.events,kwargs
            if kwargs.get('quarantine'):assert bad.ram[14051]==1
            else:assert bad.ram[14051]==0
        fault=DesktopShellModel(labels,error_at=2)
        assert desktop(fault)==48 and not fault.events and fault.ram[14051]==0 and fault.ram[13744]==0
        print(f'PASS assembled desktop shell {len(rom)} words: exact A/B frames, input guard, Esc confirmed, foreign IRQ/ownership/fill failure rejection, baseline unchanged')
if __name__=='__main__':main()
