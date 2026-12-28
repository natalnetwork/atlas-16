#!/usr/bin/env python3
"""Independent expected expression trees against the actual native Hack routine."""
import argparse,random,shutil,subprocess,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
SRC=ROOT/"Software/os/native_basic_expr.asm"
BASE=4096
VARS=4224
VALID=4250
CTRL=4280
SCRATCH=4284
END=4448
SENTINEL=0xa55a
MASK=65535

def cases(division=False):
    r=random.Random(162026)
    variables=[r.randrange(65536) for _ in range(26)]
    # Only Z is unassigned. Zero is a valid assigned value.
    variables[0]=0
    valid=[1]*25+[0]
    def tree(depth):
        if depth==0 or r.randrange(5)==0:
            if r.randrange(3)==0:
                n=r.randrange(25);return chr(65+n+(32 if r.randrange(2) else 0)),variables[n]
            n=r.randrange(65536);return str(n),n
        if r.randrange(4)==0:
            a,v=tree(depth-1);return "-("+a+")",(-v)&MASK
        a,x=tree(depth-1);b,y=tree(depth-1);op=r.choice("+-*")
        return "("+a+" "+op+" "+b+")",{"+":x+y,"-":x-y,"*":x*y}[op]&MASK
    good=[("0",0),("00000",0),("65535",65535),("32768",32768),("65535+1",0),
          ("-32768",32768),("1+2*3",7),("2*3+4*5",26),("9-3-2",4),
          ("2*-3",65530),("--1",1),("-(2+3)*4",65516),(" - - - 1 ",65535),
          ("A+b",variables[1]),("9 - - 4",13),("1\t+\t2",3),("("*63+"1"+")"*63,1),
          ("0"*128,0),("1"+" "*127,1),("65535*65535",1),("32768*2",0),
          ("1*2*3*4*5*6",720)]
    if division:good += [("1/2",0),("9/2",4),("-9/2",65532),("9/-2",65532),
          ("-9/-2",4),("-32768/-1",32768),("-32768/-32768",1),("32767/-32768",0),
          ("-32768/1",32768),("32767/32767",1),("1+12/3*2",9),("20/3/2",3),
          ("7*8/4+5",19),("20/(3+2)",4),("65535/2",0),("65534/65535",2)]
    def signed(n):return n if n<32768 else n-65536
    for _ in range(250 if division else 0):
        a,b=r.randrange(65536),r.randrange(1,65536)
        x,y=signed(a),signed(b);q=(abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1)
        good.append((f"{a}/{b}",q&MASK))
    for _ in range(300):
        s,v=tree(r.randrange(1,5))
        if len(s)<=128:good.append((s,v))
    bad=[("",2),(" "*3,2),("()",2),("1+",2),("1)",2),("(1",2),("1 2",2),
         ("AB",2),("A1",2),("2(3)",2),("(1)(2)",2),("*1",2),("1**2",2),
         ("+1",2),("1+)",2),("1/2",2),("PRINT",2),("1\n2",2),
         ("65536",3),("99999",3),("100000",3),("655350",3),
         ("Z",4),("z+1",4),("-"*65+"1",5),("("*64+"1",2),
         ("1"*129,2),("1\x00",2),("1\x7f",2),("1\uffff",2),("1\u0080",2)]
    if division:
        bad.remove(("1/2",2));bad.extend([("1/0",8),("0/0",8),("3/(2-2)",8),("1/",2),("/1",2)])
    out=[(list(map(ord,s)),1,val) for s,val in good]+[(list(map(ord,s)),stat,SENTINEL) for s,stat in bad]
    return variables,valid,out

class GuardCPU(Hack):
    def read(self,a):
        a &= 32767
        assert BASE<=a<END,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        a &= 32767
        assert a in (CTRL+1,CTRL+2) or SCRATCH<=a<END,("write",a,self.pc)
        super().write(a,v)

def assembled(division=False):
    source=SRC.read_text()
    if division:
        from atlas_basic_division import enable_division
        source=enable_division(source)
    src=["@BASIC_EXPR","0;JMP","(RETURN)","@RETURN","0;JMP"]+source.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)]
    assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");p.add_argument("--division",action="store_true");args=p.parse_args()
    rom,l=assembled(args.division);v,valid,fixtures=cases(args.division);steps=0
    for i,(source,want,result) in enumerate(fixtures):
        m=GuardCPU();m.ram[BASE:END]=[0xdead]*(END-BASE)
        m.ram[BASE:BASE+min(128,len(source))]=source[:128]
        m.ram[VARS:VARS+26]=v;m.ram[VALID:VALID+26]=valid
        m.ram[CTRL:CTRL+4]=[len(source),0,SENTINEL,l["RETURN"]]
        before=m.ram[BASE:CTRL]
        for n in range(100000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",source))
        steps+=n+1
        assert m.ram[CTRL+1:CTRL+3]==[want,result],(i,source,m.ram[CTRL+1:CTRL+3],want,result)
        assert before==m.ram[BASE:CTRL]
    print(f"PASS native BASIC expression {len(fixtures)} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            (t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(fixtures)}\n"+words(v)+words(valid))
                for source,want,result in fixtures:
                    f.write(f"{len(source)} {want} {result}\n"+words(source[:128]))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_expr","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_expr.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=300)
if __name__=="__main__":main()
