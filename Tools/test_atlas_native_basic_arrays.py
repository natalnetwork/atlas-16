"""Bounded integer arrays on native Hack BASIC. Source executes as assembled code."""
import argparse,random
from pathlib import Path
from test_atlas_native_basic_text import TextCPU,fixtures as text_cases,num
from test_atlas_native_basic_for import assembled,cases as for_cases,old_fixtures
from hack_ref import Hack

def fixtures():
    rows=[]
    def ok(s,out=(),ret=0):rows.append((s,1,ret&65535,[num(x) for x in out],0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    ok("DIM A(4)\nA(0)=42\nA(3)=-7\nPRINT A(0)+A(3)\nPRINT A(2)\nEXIT A(0)",[35,0],42)
    ok("DIM A(32)\nLET A(31)=65535\nA=2\nPRINT A(31)+A\nPRINT A(0)",[1,0])
    ok("DIM A(1)\nPRINT A(0)\nA(0)=9\nDIM A(2)\nPRINT A(0)\nPRINT A(1)",[0,0,0])
    ok("n=3\n dim a ( n+1 )\nfor i=0 to n\n let a (i) = i*i\nnext i\nPRINT A(3)/3\nEXIT -(A(A(1))+1)",[3],-2)
    ok("DIM A(3)\nDIM B(3)\nB(0)=2\nA(B(0))=17\nPRINT 2+A(B(0))*3\nPRINT A((B(0)+0))\nEXIT A(B(0))",[53,17],17)
    ok("DIM A(4)\nDIM B(A(1)+3)\nPRINT B(2)\nA(1)=2\nB(A(1))=23\nIF B(A(1))=23 THEN\nPRINT 7\nENDIF",[0,7])
    ok("DIM X(2)\nX(0)=2\nX(1)=6\nFOR A=X(0) TO X(1) STEP X(0)\nPRINT A\nNEXT A",[2,4,6])
    ok("DIM A(2)\nA(0)=1\nWHILE A(0)<3\nA(0)=A(0)+1\nWEND\nPRINT A(0)",[3])
    ok("A=7\nDIM A(1)\nA(0)=42\nPRINT A\nPRINT A(0)",[7,42])
    ok("DIM A(32)\nA(31)=42\nDIM A(1)\nDIM A(32)\nPRINT A(31)",[0])
    bad("PRINT A(0)",4,1)
    bad("A(0)=7",4,1)
    bad("DIM A(1)\nPRINT A",4,2)
    bad("DIM A(1)\nPRINT 7\nPRINT A(1)",10,3)
    bad("DIM A(1)\nA(-1)=42",10,2)
    bad("DIM A(1)\nPRINT A(65535)",10,2)
    bad("DIM A(33)",10,1)
    bad("DIM A(0)",10,1)
    bad("DIM A(-1)",10,1)
    bad("DIM A()",2,1)
    bad("DIM A(1) EXTRA",2,1)
    bad("DIM AA(1)",2,1)
    bad("DIM A(1",2,1)
    bad("DIM A(1)\nA(0=1",2,2)
    bad("DIM A(1)\nA(0)=Z",4,2)
    bad("DIM A(1)\nPRINT A(0,1)",2,2)
    bad("DIM A(1)\nPRINT A(0))",2,2)
    bad("DIM A(1)\nPRINT A((0)",2,2)
    bad("DIM A(1)\nPRINT A(1/0)",8,2)
    bad("DIM A(1)\nPRINT A(0) A(1)",2,2)
    bad("DIM A(1)\nA(0) 7",2,2)
    bad("DIM A(1)\nA(0)=1/0",8,2)
    ok("IF 0 THEN\nDIM A(-1)\nENDIF\nPRINT 42",[42])
    ok("\n".join(f"DIM {c}(32)\n{c}(31)={i+1}" for i,c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))+"\nPRINT A(31)+Z(31)",[27])
    rng=random.Random(1616)
    for _ in range(32):
        n=rng.randrange(1,33);a,b=rng.randrange(n),rng.randrange(n)
        v,w=rng.randrange(-32768,32768),rng.randrange(-32768,32768)
        final=v if a!=b else w
        ok(f"DIM Q({n})\nQ({a})={v}\nQ({b})={w}\nPRINT Q({a})+Q({b})\nEXIT Q({a})",[(final+w)&65535],final)
    return rows

class ArrayCPU(TextCPU):
    def read(self,a):
        if 4864<=a<5728:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 4864<=a<5728:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,rows):
    m=ArrayCPU();steps=0
    for i,(s,st,ret,outs,err) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=2048;m.pc=0
        # Poison private array memory between runs: DIM and per-run init must work.
        m.ram[4864:5728]=[0xdead]*864
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s,m.pc))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[st,ret,len(outs),err],(i,s,got,[st,ret,len(outs),err])
        assert m.ram[4512:4512+len(outs)]==[o[0] for o in outs],(i,s,outs,m.ram[4512:4512+len(outs)])
        assert m.ram[4800:4800+len(outs)]==[o[1] for o in outs],(i,s,outs)
        assert m.ram[256:256+len(words)]==words and m.ram[4600]==2048
        if s=="DIM A(1)\nA(0)=Z" or s=="DIM A(1)\nA(0)=1/0":
            assert m.ram[4896]==0,"failed assignment touched array"
    return steps

def main():
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");opt=a.parse_args()
    rom,l=assembled(text=True) if opt.baseline else assembled(text=True,arrays=True)
    rows=fixtures()+text_cases()
    steps=run(rom,l,rows)
    print(f"PASS native arrays {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
if __name__=="__main__":main()
