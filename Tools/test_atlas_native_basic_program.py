#!/usr/bin/env python3
"""Native BASIC program runner. Independent fixture outcomes, real Hack CPU."""
import argparse,subprocess,tempfile,shutil
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
SRC=ROOT/"Software/os/native_basic_program.asm"
def fixtures():
    return [
     ("",1,0,[],0),("REM EMPTY\n\n",1,0,[],0),
     ("LET A=7\nLET B=A*6\nPRINT B\nEXIT B",1,42,[42],0),
     ("a=65535\r\nPRINT A\r\nPRINT A+1\r\nEXIT -1\r\n",1,65535,[65535,0],0),
     ("PRINT 5\nEXIT 7\nNOT A STATEMENT",1,7,[5],0),
     ("PRINT 7\nA=Q",4,0,[],2),("A=2\nPRINT A\nPRINT 1+",2,0,[],3),
     ("PRINT 65536",3,0,[],1),("PRINT "+"-"*65+"1",5,0,[],1),
     ("PRINT 1\rPRINT 2",2,0,[],1),("PRINT 1\x00",2,0,[],1),
     ("A=1\n" + " "*128+"\nPRINT A",1,0,[1],0),(" "*129,2,0,[],1),
     ("PRINT 1\n"*64,1,0,[1]*64,0),("PRINT 1\n"*65,6,0,[],65),
     ("\n"*256,1,0,[],0),("\n"*257,6,0,[],257),
     (" "*2049,2,0,[],0),("A=9\nprint A*3\n",1,0,[27],0),
     ("A=1\nPRINT A\nPRINT Z",4,0,[],3),
     ("EXIT 1",1,1,[],0),("PRINT Z",4,0,[],1),
     ("LET A=2\nLET A=A+3\nPRINT A\nPRINT -A",1,0,[5,65531],0)]
class GuardCPU(Hack):
    def read(self,a):
        a &= 32767;assert 4096<=a<4276 or 4280<=a<=4301 or 4320<=a<4448 or 4450<=a<=4475 or 4480<=a<=4500 or 4512<=a<4576 or 6144<=a<8192,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        a &= 32767;assert 4096<=a<4276 or 4280<=a<=4301 or 4320<=a<4448 or 4450<=a<=4475 or 4482<=a<=4500 or 4512<=a<4576,("write",a,self.pc)
        super().write(a,v)
def assembled():
    src=["@BASIC_PROGRAM","0;JMP","(RETURN)","@RETURN","0;JMP"]
    for p in (SRC,ROOT/"Software/os/native_basic_line.asm",ROOT/"Software/os/native_basic_expr.asm"):src+=p.read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");args=p.parse_args()
    rom,l=assembled();m=GuardCPU();steps=0
    for s,status,ret,out,errline in fixtures():
        words=list(map(ord,s));m.ram[6144:8192]=[0xdead]*2048;m.ram[6144:6144+min(2048,len(words))]=words[:2048]
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.pc=0
        for n in range(500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[status,ret,len(out),errline],(s[:100],got,[status,ret,len(out),errline])
        assert m.ram[4512:4512+len(out)]==out
        assert m.ram[6144:6144+min(2048,len(words))]==words[:2048]
    print(f"PASS native BASIC program {len(fixtures())} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for s,st,ret,out,err in fixtures_:f.write(f"{len(s)} {st} {ret} {len(out)} {err}\n"+words(list(map(ord,s[:2048])))+words(out))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_program","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_program.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=300)
if __name__=="__main__":main()
