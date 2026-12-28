#!/usr/bin/env python3
"""Actual assembled guest sound-test command, isolated tone not music."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_native_graphics_rom import ShellModel
class Beep(ShellModel):
    def __init__(self,labels,**kwargs):
        super().__init__(labels,**kwargs);self.sq={0x6300:0,0x6301:0};self.writes_beep=[]
    def read(self,a):
        if a in self.sq:return self.sq[a]
        if a==0x6422:return 1
        return super().read(a)
    def write(self,a,v):
        if a in self.sq:self.sq[a]=v;self.writes_beep.append((a,v));return
        return super().write(a,v)
with tempfile.TemporaryDirectory() as td:
    p=Path(td);build_boot(p,graphics_api=True,sound_test=True)
    rom=[int(x,16) for x in (p/'atlas_boot.hex').read_text().splitlines()]
    labels=first_pass((p/'atlas_boot.asm').read_text().splitlines())
    def advance(m,start,end):
        m.pc=labels[start]
        for _ in range(10000):
            m.step(rom[m.pc])
            if m.pc==labels[end]:return
        raise AssertionError((start,end,m.pc))
    m=Beep(labels);m.ram[155]=1;m.ram[157]=4;m.ram[160:164]=list(map(ord,'beep'));m.ram[21]=65500
    advance(m,'SHELL_DISPATCH','KEY_POLL')
    assert m.ram[155]==11 and m.sq=={0x6300:25000,0x6301:3}
    m.ram[21]=(65500+199)&65535;advance(m,'SHELL_BEEP_WAIT','KEY_POLL')
    assert m.sq[0x6300]==25000
    m.ram[21]=(65500+200)&65535;advance(m,'SHELL_BEEP_WAIT','SHELL_START_OUTPUT')
    assert m.ram[188]==49 and m.sq=={0x6300:0,0x6301:0}
    assert m.writes_beep==[(0x6301,3),(0x6300,25000),(0x6300,0),(0x6301,0)]
    b=Beep(labels);b.sq[0x6300]=100;advance(b,'SHELL_BEEP','SHELL_START_OUTPUT');assert b.ram[188]==50 and not b.writes_beep
    c=Beep(labels,mask=12);advance(c,'SHELL_BEEP','SHELL_START_OUTPUT');assert c.ram[188]==50 and not c.writes_beep
    d=Beep(labels);advance(d,'SHELL_BEEP','KEY_POLL');d.ram[14095]=1;d.ram[14096]=1
    advance(d,'SHELL_BEEP_WAIT','SHELL_START_OUTPUT');assert d.ram[188]==51 and not any(d.sq.values())
    print('PASS actual assembled BEEP shell, 1kHz divider, 200ms timer wrap, busy/foreign IRQ rejection and bounded silent stop')
