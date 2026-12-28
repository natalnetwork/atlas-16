#!/usr/bin/env python3
"""Independent Hack instruction oracle for MODE parser and bounded status wait."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack

class ModeOracle(Hack):
    def __init__(self,status):
        super().__init__();self.status=status;self.writes=[]
    def read(self,addr):
        if addr==0x6085:return self.status
        return super().read(addr)
    def write(self,addr,value):
        if addr==0x6084:self.writes.append(value&0xffff);return
        super().write(addr,value)

with tempfile.TemporaryDirectory() as td:
    p=Path(td);build_boot(p,display720=True)
    rom=[int(line,16) for line in (p/'atlas_boot.hex').read_text().splitlines()]
    labels=first_pass((p/'atlas_boot.asm').read_text().splitlines())
    def start(text,status):
        m=ModeOracle(status);m.ram[155]=1;m.ram[157]=len(text)
        for i,c in enumerate(text):m.ram[160+i]=ord(c)
        m.pc=labels['SHELL_DISPATCH'];advance(m)
        return m
    def advance(m):
        for _ in range(5000):
            if m.pc==labels['KEY_POLL']:return
            m.step(rom[m.pc])
        raise AssertionError('MODE must yield to scheduler')
    def pending(m,status):
        m.status=status;m.pc=labels['SHELL_MODE_WAIT'];advance(m)
    def result(m,outcome,writes):
        assert m.ram[155]==2 and m.ram[188]==outcome and m.writes==writes,(outcome,m.ram[188],m.writes)
        messages={3:"UNKNOWN COMMAND",40:"MODE TEXT",41:"MODE GRAPHICS",42:"MODE UNSUPPORTED",
                  43:"MODE BUSY",44:"MODE ERROR",45:"MODE TIMEOUT"}
        expected="\n"+messages[outcome]+"\nATLAS> \0"
        assert m.ram[192:192+len(expected)]==list(map(ord,expected)),outcome
    result(start('mode',0),42,[])
    result(start('MODE',0x8000),40,[])
    result(start('MODE',0x8004),41,[])
    result(start('MODE',0x8001),43,[])
    result(start('MODE GRAPHICS',0),42,[])
    result(start('MODE TEXT',0x8005),43,[])
    result(start('MODE 9',0x8000),3,[])
    result(start('MODE GRAPHICS ',0x8000),3,[])
    m=start('mOdE gRaPhIcS',0x8000)
    assert m.ram[155]==10 and m.writes==[1]
    pending(m,0x8001);assert m.ram[155]==10 and m.ram[13624]==32766
    pending(m,0x8004);result(m,41,[1])
    m=start('MODE TEXT',0x8004);assert m.ram[155]==10 and m.writes==[0]
    pending(m,0x8000);result(m,40,[0])
    m=start('MODE GRAPHICS',0x8000);pending(m,0x8002);result(m,44,[1])
    m=start('MODE GRAPHICS',0x8000);pending(m,0x8000);result(m,44,[1])
    m=start('MODE TEXT',0x8004);pending(m,0);result(m,42,[0])
    m=start('MODE TEXT',0x8004);m.ram[13624]=1;pending(m,0x8005);result(m,45,[0])
    m=start('MODE TEXT',0x8000);pending(m,0x8000);result(m,40,[0])
    print('PASS 15 MODE parser/status/timeout/failure scenarios through assembled Hack ROM')
