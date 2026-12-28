#!/usr/bin/env python3
"""Assemble actual native monitor routine and compare with the classic ISA oracle."""
import importlib.util
from pathlib import Path
import random, subprocess, sys, tempfile
from hack_ref import Hack
from atlas_monitor_asm import monitor_asm
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("assembler",ROOT/"Software/tools/hackasm.py")
asm=importlib.util.module_from_spec(spec);spec.loader.exec_module(asm)
class M(Hack):
    def write(self,a,v):
        assert 14110<=a<=14139,("unexpected write",a)
        super().write(a,v)
def main():
    cases=[]
    for comp,bits in asm.COMP_TABLE.items():
        for dest,dbits in asm.DEST_TABLE.items():
            for jump,jbits in asm.JUMP_TABLE.items():
                token=(dest+"=" if dest else "")+comp+(";" + jump if jump else "")
                cases.append((token,int("111"+bits+dbits+jbits,2)))
    rng=random.Random(816)
    for n in [0,1,9,10,100,9999,10000,32766,32767]+[rng.randrange(32768) for _ in range(400)]:
        cases.append((f"@{n}",n))
    cases += [(s,None) for s in ["","@","@32768","@65536","@99999","@-1","@A","@1A","@000000","@100000","@12345678901234567890123","D=Q","DD=D","=D","D;","D;;JMP","D=D=A","D;JMP=A","D=M;JNO","A=",";JMP","D + A","d=m","D=M;JMPX"]]
    wrapper="@DONE\nD=A\n@14112\nM=D\n@MON_ASSEMBLE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n@DIS_DONE\nD=A\n@14112\nM=D\n@MON_DISASSEMBLE\n0;JMP\n(DIS_DONE)\n@DIS_DONE\n0;JMP\n"
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/"mon.asm";out=src.with_suffix(".hack")
        src.write_text(wrapper+monitor_asm())
        subprocess.run([sys.executable,str(ROOT/"Software/tools/hackasm.py"),str(src),"-o",str(out)],check=True)
        rom=[int(x,2) for x in out.read_text().splitlines()]
        m=M();steps=0
        for token,wanted in cases:
            m.ram[160:184]=[ord(c) for c in token]+[0]*(24-len(token))
            m.ram[157]=len(token);m.ram[14110:14140]=[0xa55a]*30;m.pc=0
            for i in range(5000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==6:break
            else:raise AssertionError(("timeout",token,m.pc))
            assert m.ram[14111]==int(wanted is not None),(token,wanted,m.ram[14111])
            if wanted is not None:assert m.ram[14110]==wanted,(token,hex(wanted),hex(m.ram[14110]))
            else:assert m.ram[14110]==0,token
        dis_cases=[(word,token) for token,word in cases if word is not None]
        valid={word for word,_ in dis_cases}
        dis_cases += [(word,None) for word in range(0x8000,0x10000) if word not in valid]
        for word,expected in dis_cases:
            m.ram[14110:14140]=[0xa55a]*30;m.ram[14110]=word;m.pc=8
            for i in range(5000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==14:break
            else:raise AssertionError(("DIS timeout",word,m.pc))
            assert m.ram[14111]==int(expected is not None),(word,expected,m.ram[14111])
            out=m.ram[14120:14132];decoded="".join(chr(c) for c in out[:out.index(0)])
            assert decoded==(expected or ""),(word,decoded,expected)
        print(f"PASS native monitor ASM/DISASM: {len(cases)+len(dis_cases)} cases, {steps} retired instructions, {len(rom)} ROM words")
if __name__=="__main__":main()
