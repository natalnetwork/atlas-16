#!/usr/bin/env python3
"""Native BASIC signed relational conditions, independent reference."""
import argparse,random,shutil,subprocess,tempfile
from pathlib import Path
from test_atlas_native_basic_expr import SRC,GuardCPU,ROOT,first_pass,second_pass,BASE,VARS,VALID,CTRL,SENTINEL
COND=ROOT/"Software/os/native_basic_condition.asm"
def signed(x):return x if x<32768 else x-65536
def fixtures():
    r=random.Random(1616);out=[("0",1,0),("1",1,65535),("1-1",1,0),("32768",1,65535),
        ("-32768<32767",1,65535),("32767<-32768",1,0),("65535<=0",1,65535),
        ("(3*4)=12",1,65535),("2+1<>3",1,0),("7>=8",1,0),("1 < = 2",2,SENTINEL),
        ("1<2<3",2,SENTINEL),("1==1",2,SENTINEL),("(1<2)",2,SENTINEL),
        ("1<",2,SENTINEL),("<2",2,SENTINEL),("Z=1",4,SENTINEL),("65536=0",3,SENTINEL),
        ("1\x00=1",2,SENTINEL)]
    pairs=[(r.randrange(65536),r.randrange(65536)) for _ in range(250)]
    edges=(0,1,32767,32768,32769,65534,65535)
    pairs += [(a,b) for a in edges for b in edges]
    for a,b in pairs:
        x,y=signed(a),signed(b)
        for op,ok in (("=",a==b),("<>",a!=b),("<",x<y),("<=",x<=y),(">",x>y),(">=",x>=y)):
            out.append((f"{a} {op} {b}",1,65535 if ok else 0))
    return [(("IF "+s) if i%2 else s,3 if i%2 else 0,st,ret) for i,(s,st,ret) in enumerate(out)]
class CPU(GuardCPU):
    def read(self,a):
        if 4580<=a<=4595:return self.ram[a]
        return super().read(a)
    def write(self,a,v):
        if 4581<=a<=4595 or a in (4280,4283):
            self.ram[a]=v&65535;return
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");args=p.parse_args()
    src=["@BASIC_CONDITION","0;JMP","(RETURN)","@RETURN","0;JMP"]+COND.read_text().splitlines()+SRC.read_text().splitlines()
    l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    m=CPU();steps=0
    for s,start,st,ret in fixtures():
        words=list(map(ord,s));m.ram[BASE:BASE+128]=[0xdead]*128;m.ram[BASE:BASE+len(words)]=words
        m.ram[CTRL:CTRL+4]=[len(words),0,0,l["RETURN"]];m.ram[CTRL+4]=start
        m.ram[4580:4583]=[l["RETURN"],0,SENTINEL];m.pc=0
        for n in range(100000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        steps+=n+1;assert m.ram[4581:4583]==[st,ret],(s,m.ram[4581:4583],st,ret)
        assert m.ram[CTRL]==len(words) and m.ram[BASE:BASE+len(words)]==words
    print(f"PASS native BASIC condition {len(fixtures())} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            (t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for s,start,st,ret in fixtures_:f.write(f"{len(s)} {start} {st} {ret}\n"+words(list(map(ord,s))))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_condition","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_condition.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=300)
if __name__=="__main__":main()
