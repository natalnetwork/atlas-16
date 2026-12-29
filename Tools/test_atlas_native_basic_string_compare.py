"""Native string relations in IF/WHILE, actual Hack code and independent oracle."""
import argparse,random,operator
from test_atlas_native_basic_slices import SliceCPU,fixtures as slices
from test_atlas_native_basic_strings import fixtures as strings
from test_atlas_native_basic_arrays import fixtures as arrays
from test_atlas_native_basic_text import fixtures as texts,num,text_at
from test_atlas_native_basic_for import assembled
from hack_ref import Hack

def quoted(s):return '"'+s.replace('"','""')+'"'
def fixtures():
    rows=[]
    def ok(s,out=(),ret=0):rows.append((s,1,ret&65535,list(out),0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    s='A$="Atlas"\nB$=LEFT$(A$,5)\nIF A$=B$ THEN\nPRINT 1\nELSE\nPRINT 0\nENDIF\nIF A$<>"atlas" THEN\nPRINT 2\nENDIF'
    ok(s,[num(1),num(2)])
    s='A$="a""b"\nIF "a""b"=A$ THEN\nPRINT 3\nENDIF\nIF "a>b"<"a?b" THEN\nPRINT 4\nENDIF\nIF "x=y"<>"" THEN\nPRINT 5\nENDIF'
    ok(s,[num(3),num(4),num(5)])
    s='A$="AB"\nB$="ABC"\nWHILE A$<B$\nPRINT A$\nA$=B$\nWEND\nIF A$>=B$ THEN\nPRINT LEN(A$)\nENDIF'
    ok(s,[text_at(s,"AB"),num(3)])
    s='A$=""\nB$="a"\nIF A$<B$ THEN\nPRINT 1\nENDIF\nIF ""<=A$ THEN\nPRINT 2\nENDIF\nIF ""=A$ THEN\nPRINT 3\nENDIF\nIF A$>B$ THEN\nPRINT 0\nENDIF'
    ok(s,[num(1),num(2),num(3)])
    s='A$="a""b""c"\nB$=MID$(A$,2,3)\nIF B$="""b""" THEN\nPRINT 42\nENDIF\nIF ASC(B$)=34 THEN\nPRINT 34\nENDIF'
    ok(s,[num(42),num(34)])
    s='IF "THEN"="THEN" THEN\nPRINT 42\nENDIF\nIF "a<>"<"a?b" THEN\nPRINT 43\nENDIF';ok(s,[num(42),num(43)])
    s='A$="Z"\nA=2\nIF A+1=3 THEN\nPRINT A\nENDIF\nif a$ < "a" then\nprint 1\nendif'
    ok(s,[num(2),num(1)])
    for cond in ('A$=2','1=A$','A$+1=B$','A$','A$=B$=C$','LEFT$(A$,1)=B$','"unclosed= B$','A$="ok" extra','A$='):
        bad('A$="ok"\nB$="ok"\nC$="ok"\nIF '+cond+' THEN\nPRINT 1\nENDIF',2,4)
    bad('IF A$=B$ THEN\nPRINT 1\nENDIF',4,1)
    bad('A$=""\nPRINT 9\nIF A$=B$ THEN\nPRINT 1\nENDIF',4,3)
    bad('A$=""\nIF A$=1/0 THEN\nPRINT 1\nENDIF',2,2)
    bad('IF 1=A$ THEN\nPRINT 1\nENDIF',2,1)
    ops=[("=",operator.eq),("<>",operator.ne),("<",operator.lt),("<=",operator.le),(">",operator.gt),(">=",operator.ge)]
    rng=random.Random(1615)
    alphabet=' aB0"!?=<>'
    for i in range(84):
        a=''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,12)))
        b=a if i%7==0 else a+"x" if i%7==1 else ''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,12)))
        sign,fn=ops[i%len(ops)]
        lhs='A$' if i%2==0 else quoted(a)
        rhs='B$' if i%3==0 else quoted(b)
        s=f'A$={quoted(a)}\nB$={quoted(b)}\nIF {lhs}{sign}{rhs} THEN\nPRINT 1\nELSE\nPRINT 0\nENDIF'
        ok(s,[num(int(fn(a,b)))])
    return rows

class CompareCPU(SliceCPU):
    def read(self,a):
        if 5834<=a<5847:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5834<=a<5847:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,rows):
    m=CompareCPU();steps=0
    for i,(s,st,ret,outs,err) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=2048;m.pc=0
        m.ram[4864:5847]=[0xdead]*983
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s,m.pc))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[st,ret,len(outs),err],(i,s,got,[st,ret,len(outs),err])
        assert m.ram[4512:4512+len(outs)]==[o[0] for o in outs],(i,s,outs,m.ram[4512:4512+len(outs)])
        assert m.ram[4800:4800+len(outs)]==[o[1] for o in outs],(i,s,outs)
        for ptr,tag,meaning in outs:
            if tag:assert ''.join(map(chr,m.ram[ptr:ptr+tag-1])).replace('""','"')==meaning
        assert m.ram[256:256+len(words)]==words and m.ram[4600]==2048
    return steps

def main():
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,string_compare=True)
    rows=fixtures()+slices()+strings()+arrays()+texts()
    steps=run(rom,l,rows)
    print(f"PASS native string comparison {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
if __name__=="__main__":main()
