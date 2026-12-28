#!/usr/bin/env python3
"""Actual linked guest shell, bounded monitor program with strict write guards."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
class Machine(Hack):
    def __init__(self):
        super().__init__();self.buffer_writes=[];self.allowed=True
    def write(self,a,v):
        assert a in (155,156,157,158,159,188) or 160<=a<=183 or 192<=a<=232 or 14110<=a<=14145 or 14200<=a<=14327,(a,v)
        if 14200<=a<=14327:
            assert self.allowed
            self.buffer_writes.append((a,v))
        super().write(a,v)
def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);build_boot(p,monitor=True)
        labels=first_pass((p/'atlas_boot.asm').read_text().splitlines())
        rom=[int(x,16) for x in (p/'atlas_boot.hex').read_text().splitlines()]
        m=Machine();steps=0
        def run(start,stop):
            nonlocal steps
            m.pc=labels[start]
            for i in range(10000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==labels[stop]:return
            raise AssertionError(("timeout",m.pc))
        m.ram[14140]=0xffff;run('SHELL_INIT','KEY_POLL');assert m.ram[14140]==0
        def cmd(line,outcome,response,count,write=False):
            m.allowed=write;m.buffer_writes.clear()
            m.ram[157]=len(line);m.ram[158]=0
            m.ram[160:184]=[ord(c) for c in line]+[0]*(24-len(line))
            m.ram[192:233]=[0xdead]*41
            run('SHELL_DISPATCH','SHELL_START_OUTPUT')
            q=m.ram[192:233];actual="".join(chr(c) for c in q[:q.index(0)])
            assert (m.ram[188],actual,m.ram[14140])==(outcome,"\n"+response+"\nATLAS> ",count),(line,m.ram[188],actual,m.ram[14140])
            assert len(m.buffer_writes)==int(write)
        cmd("MONITOR",55,"ASM/DISASM PUT/LIST LEN CLR",0)
        cmd("LEN",59,"WORDS 0",0)
        cmd("MONLEN",59,"WORDS 0",0)
        cmd("LIST 0",61,"MONITOR RANGE",0)
        cmd("PUT @32768",54,"MONITOR SYNTAX",0)
        cmd("PUT @32767",56,"0x7FFF",1,True);assert m.buffer_writes==[(14200,0x7fff)]
        cmd("put D=M+1;JGT",56,"0xFDD1",2,True)
        cmd("LIST 1",57,"D=M+1;JGT",2)
        cmd("LIST 0",57,"@32767",2)
        cmd("ASM @42",52,"0x002A",2)
        cmd("DISASM 0000",53,"@0",2)
        for i in range(2,128):
            cmd(f"PUT @{i}",56,f"0x{i:04X}",i+1,True);assert m.buffer_writes==[(14200+i,i)]
        cmd("MONLEN",59,"WORDS 128",128)
        cmd("PUT @42",60,"MONITOR FULL",128)
        cmd("LIST 127",57,"@127",128)
        cmd("LIST 128",61,"MONITOR RANGE",128)
        cmd("LIST -1",54,"MONITOR SYNTAX",128)
        cmd("CLR",58,"MONITOR CLEARED",0)
        cmd("LIST 0",61,"MONITOR RANGE",0)
        cmd("PUT @42",56,"0x002A",1,True);assert m.buffer_writes==[(14200,42)]
        for invalid in (129,32767,0x8000,0xffff):
            m.ram[14140]=invalid
            cmd("PUT @42",61,"MONITOR RANGE",invalid)
            cmd("LIST 0",61,"MONITOR RANGE",invalid)
            cmd("MONLEN",61,"MONITOR RANGE",invalid)
        cmd("MONCLR",58,"MONITOR CLEARED",0)
        print(f"PASS actual bounded monitor buffer: 128 words, corruption and overflow guards, {steps} retired instructions, {len(rom)} ROM words")
if __name__=="__main__":main()
