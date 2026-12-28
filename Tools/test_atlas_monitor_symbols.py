#!/usr/bin/env python3
"""Execute linked native shell with a bounded forward-label fixup table."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
class Machine(Hack):
    def __init__(self):
        super().__init__();self.program_writes=[]
    def write(self,a,v):
        assert a in (155,156,157,158,159,188) or 160<=a<=183 or 192<=a<=232 or 14110<=a<=14169 or 14200<=a<=14327 or 14464<=a<=14751,(a,v)
        if 14200<=a<=14327:self.program_writes.append((a,v))
        super().write(a,v)
def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);build_boot(p,monitor_symbols=True)
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        assert len(rom)<32768
        m=Machine();steps=0
        def run(start,end):
            nonlocal steps
            m.pc=labels[start]
            for i in range(30000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==labels[end]:return
            raise AssertionError(("timeout",start,m.pc))
        m.ram[14143]=0xffff;run("SHELL_INIT","KEY_POLL");assert m.ram[14143]==0
        def cmd(line,status,message,count,symbols,writes=()):
            m.program_writes.clear()
            m.ram[157]=len(line);m.ram[158]=0
            m.ram[160:184]=[ord(x) for x in line]+[0]*(24-len(line))
            m.ram[192:233]=[0xdead]*41
            run("SHELL_DISPATCH","SHELL_START_OUTPUT")
            q=m.ram[192:233];actual="".join(chr(c) for c in q[:q.index(0)])
            assert (m.ram[188],actual,m.ram[14140],m.ram[14143])==(status,"\n"+message+"\nATLAS> ",count,symbols),(line,m.ram[188],actual,m.ram[14140],m.ram[14143])
            assert m.program_writes==list(writes),(line,m.program_writes,writes)
        cmd("MONITOR",55,"ASM/DISASM PUT/LIST LABEL CLR",0,0)
        for name,value in [("SP",0),("LCL",1),("ARG",2),("THIS",3),("THAT",4),("SCREEN",16384),("KBD",24576)]+[(f"R{i}",i) for i in range(16)]:
            cmd("ASM @"+name,52,f"0x{value:04X}",0,0)
            cmd("LABEL "+name,54,"MONITOR SYNTAX",0,0)
        cmd("ASM @LOOP",64,"UNDEFINED LABEL",0,0)
        cmd("PUT @DONE",62,"FORWARD LABEL",1,1,[(14200,0)])
        cmd("LIST 0",65,"UNRESOLVED LABEL",1,1)
        cmd("PUT 0;JMP",56,"0xEA87",2,1,[(14201,0xea87)])
        cmd("PUT @DONE",62,"FORWARD LABEL",3,1,[(14202,0)])
        cmd("LABEL LOOP",63,"LABEL DEFINED",3,2)
        cmd("PUT @LOOP",56,"0x0003",4,2,[(14203,3)])
        cmd("LABEL DONE",63,"LABEL DEFINED",4,2,[(14200,4),(14202,4)])
        cmd("LIST 0",57,"@4",4,2)
        cmd("LIST 2",57,"@4",4,2)
        cmd("ASM @DONE",52,"0x0004",4,2)
        cmd("LABEL DONE",66,"DUPLICATE LABEL",4,2)
        cmd("LABEL 1BAD",54,"MONITOR SYNTAX",4,2)
        cmd("LABEL NINECHARS",54,"MONITOR SYNTAX",4,2)
        cmd("LABEL A-B",54,"MONITOR SYNTAX",4,2)
        # Common predefined names are explicitly reserved, not silently renamable.
        cmd("LABEL R0",54,"MONITOR SYNTAX",4,2)
        cmd("CLR",58,"MONITOR CLEARED",0,0)
        cmd("PUT @DONE",62,"FORWARD LABEL",1,1,[(14200,0)])
        cmd("LIST 0",65,"UNRESOLVED LABEL",1,1)
        cmd("LABEL DONE",63,"LABEL DEFINED",1,1,[(14200,1)])
        cmd("LIST 0",57,"@1",1,1)
        for i in range(1,16):cmd(f"LABEL L{i}",63,"LABEL DEFINED",1,i+1)
        cmd("LABEL EXTRA",67,"SYMBOL TABLE FULL",1,16)
        cmd("PUT @EXTRA",67,"SYMBOL TABLE FULL",1,16)
        cmd("ASM @L15",52,"0x0001",1,16)
        for invalid in (17,32767,0x8000,0xffff):
            m.ram[14143]=invalid
            cmd("LABEL X",61,"MONITOR RANGE",1,invalid)
            cmd("PUT @X",61,"MONITOR RANGE",1,invalid)
        cmd("CLR",58,"MONITOR CLEARED",0,0)
        cmd("PUT @10",56,"0x000A",1,0,[(14200,10)])
        cmd("LIST 0",57,"@10",1,0)
        cmd("CLR",58,"MONITOR CLEARED",0,0)
        # Every position can be patched at once, including the last word.
        for i in range(128):cmd("PUT @LAST",62,"FORWARD LABEL",i+1,1,[(14200+i,0)])
        cmd("PUT @LAST",60,"MONITOR FULL",128,1)
        cmd("LABEL LAST",63,"LABEL DEFINED",128,1,[(14200+i,128) for i in range(128)])
        assert m.ram[14200:14328]==[128]*128
        assert m.ram[14624:14752]==[0]*128
        cmd("LIST 127",57,"@128",128,1)
        cmd("CLR",58,"MONITOR CLEARED",0,0)
        cmd("LABEL A_B",63,"LABEL DEFINED",0,1)
        cmd("ASM @A_B",52,"0x0000",0,1)
        cmd("LABEL ABCDEFGH",63,"LABEL DEFINED",0,2)
        cmd("ASM @ABCDEFGH",52,"0x0000",0,2)
        cmd("ASM @ABCDEFG",64,"UNDEFINED LABEL",0,2)
        cmd("LABEL abc",54,"MONITOR SYNTAX",0,2)
        cmd("CLR",58,"MONITOR CLEARED",0,0)
        cmd("PUT @FIRST",62,"FORWARD LABEL",1,1,[(14200,0)])
        cmd("PUT @SECOND",62,"FORWARD LABEL",2,2,[(14201,0)])
        cmd("PUT @FIRST",62,"FORWARD LABEL",3,2,[(14202,0)])
        cmd("LABEL SECOND",63,"LABEL DEFINED",3,2,[(14201,3)])
        cmd("LIST 0",65,"UNRESOLVED LABEL",3,2)
        cmd("LIST 1",57,"@3",3,2)
        cmd("LABEL FIRST",63,"LABEL DEFINED",3,2,[(14200,3),(14202,3)])
        print(f"PASS actual native forward labels and bounded fixups, {steps} retired instructions, {len(rom)} ROM words")
if __name__=="__main__":main()
