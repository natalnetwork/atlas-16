#!/usr/bin/env python3
"""Actual native BASIC line statement parser: state and rollback oracle."""
import argparse,random,subprocess,tempfile,shutil
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from test_atlas_native_basic_expr import BASE,VARS,VALID,CTRL,SENTINEL
OUTPUT=4450
SRC=ROOT/"Software/os/native_basic_line.asm"
def fixtures():
    r=random.Random(7416);out=[]
    vals=[0]*26;flags=[0]*26;last=SENTINEL;kind=0
    def add(s,st,k=None,value=None,assign=None):
        nonlocal last,kind
        if st==1:
            kind=k
            if value is not None:last=value
            if assign is not None:vals[assign]=value;flags[assign]=1
        out.append((list(map(ord,s)),st,last,kind,vals[:],flags[:]))
    add("",1,4);add(" \t ",1,4);add("' hello world",1,4);add("rEm",1,4)
    add("REM    comment!",1,4);add("rEm\tMixed",1,4);add("REMARK comment",2)
    add("REM\x01",2);add("'bad\x7f",2);add("LET A = 10",1,1,10,0)
    add("a = a * 2",1,1,20,0);add("PRINT a + 1",1,2,21)
    add("pRiNt\t -32768",1,2,32768);add("EXIT 3*(A+2)",1,3,66)
    add("LET z=0",1,1,0,25);add("PRINT Z",1,2,0)
    add("LET B=A",1,1,20,1);add("let b = b * -2",1,1,65496,1)
    for s,st in [("A",2),("LET",2),("LETA=1",2),("LET A",2),("LET A 5",2),
        ("LET AA=1",2),("A=65536",3),("B=Z+",2),("C=Q",4),("PRINT Q",4),
        ("PRINTX",2),("PRINT",2),("EXIT",2),("EXIT(1)",2),("PRINT 1;2",2),
        ("Q=1\x00",2),("X="+"-"*65+"1",5),("A"*129,2)]:add(s,st)
    for _ in range(160):
        n=r.randrange(26);x=r.randrange(65536);y=r.randrange(65536);op=r.choice("+-*")
        v={"+":x+y,"-":x-y,"*":x*y}[op]&65535
        var=chr(65+n);add(f"{'LET ' if r.randrange(2) else ''}{var} = {x}{op}{y}",1,1,v,n)
        add(f"PRINT {var}",1,2,v)
        add(f"{var}=({var}+",2)
    return out
class CPU(Hack):
    def read(self,a):
        a &= 32767;assert 4096<=a<4276 or 4280<=a<=4301 or 4320<=a<4448 or 4450<=a<=4475,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        a &= 32767;assert 4224<=a<4276 or 4281<=a<=4301 or 4320<=a<4448 or 4451<=a<=4475,("write",a,self.pc)
        super().write(a,v)
def assembled():
    src=["@BASIC_LINE","0;JMP","(RETURN)","@RETURN","0;JMP"]+SRC.read_text().splitlines()+(ROOT/"Software/os/native_basic_expr.asm").read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");args=p.parse_args()
    rom,l=assembled();m=CPU();m.ram[OUTPUT:OUTPUT+4]=[l["RETURN"],0,SENTINEL,0];count=0;steps=0
    for s,st,result,kind,v,valid in fixtures():
        m.ram[BASE:BASE+128]=[0xdead]*128;m.ram[BASE:BASE+min(128,len(s))]=s[:128];m.ram[CTRL]=len(s);m.pc=0
        for n in range(100000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        count+=1;steps+=n+1
        assert m.ram[OUTPUT+1:OUTPUT+4]==[st,result,kind],(s,m.ram[OUTPUT+1:OUTPUT+4],[st,result,kind])
        assert m.ram[VARS:VARS+26]==v and m.ram[VALID:VALID+26]==valid,s
        assert m.ram[BASE:BASE+min(128,len(s))]==s[:128]
    print(f"PASS native BASIC statements {count} lines, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for s,st,ret,kind,v,valid in fixtures_:f.write(f"{len(s)} {st} {ret} {kind}\n"+words(s[:128])+words(v)+words(valid))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_line","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_line.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=300)
if __name__=="__main__":main()
