"""Native immutable string descriptors and LEN: real Hack instruction tests."""
import argparse,random
from test_atlas_native_basic_arrays import ArrayCPU,fixtures as array_cases
from test_atlas_native_basic_text import fixtures as text_cases,num,text_at
from test_atlas_native_basic_for import assembled
from hack_ref import Hack

def fixtures():
    rows=[]
    def ok(s,out=(),ret=0):rows.append((s,1,ret&65535,out,0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    s='A$="Hello"\nPRINT A$\nB$=A$\nA$="World"\nPRINT B$\nPRINT A$\nPRINT LEN(B$)\nEXIT LEN(A$)'
    ok(s,[text_at(s,"Hello"),text_at(s,"Hello"),text_at(s,"World"),num(5)],5)
    s='let a$ = "aBc ""Hi"" !"\nPRINT a$\nPRINT LEN(a$)\nA$=""\nPRINT A$\nEXIT LEN(A$)'
    ok(s,[text_at(s,'aBc ""Hi"" !'),num(10),text_at(s,"",s.index('A$=""'))],0)
    s='A$=""""""\nPRINT A$\nPRINT LEN(A$)';ok(s,[text_at(s,'""""'),num(2)])
    s='A$=""\nB$=A$\nPRINT B$\nPRINT LEN(B$)';ok(s,[text_at(s,""),num(0)])
    s='A$="one"\nPRINT A$\nA$="two"\nPRINT A$\nPRINT LEN(A$)*2+1';ok(s,[text_at(s,"one"),text_at(s,"two"),num(7)])
    s='L=8\nA=2\nDIM A(3)\nA(2)=42\nA$="hi"\nPRINT L+LEN(A$)+A(LEN(A$))+A\nEXIT -LEN(A$)';ok(s,[num(54)],-2)
    s='A$="abcd"\nFOR I=1 TO LEN ( a$ )\nPRINT I\nNEXT I\nIF LEN(A$)=4 THEN\nPRINT A$\nENDIF';ok(s,[num(1),num(2),num(3),num(4),text_at(s,"abcd")])
    s='A$="'+'x'*120+'"\nPRINT A$\nEXIT LEN(A$)';ok(s,[text_at(s,'x'*120)],120)
    s='A$="A"\nB$=A$\nPRINT B$\nA$=B$\nPRINT A$';ok(s,[text_at(s,"A"),text_at(s,"A")])
    s='A$="Hi"\nFOR I=1 TO 64\nPRINT A$\nNEXT I';ok(s,[text_at(s,"Hi")]*64)
    bad('A$="Hi"\nFOR I=1 TO 65\nPRINT A$\nNEXT I',6,3)
    bad('PRINT A$',4,1);bad('PRINT LEN(A$)',4,1);bad('A$=B$',4,1)
    bad('A$="x"\nPRINT A$+1',2,2);bad('A$=1',2,1);bad('A$="no close',2,1)
    bad('A$="good"\nA$="bad"+1',2,2);bad('A$="good"\nA$=B$',4,2)
    bad('A$="x"\nPRINT LEN(A)',2,2);bad('A$="x"\nPRINT LEN(A$+1)',2,2)
    bad('A$="x"\nPRINT LEN(A$))',2,2);bad('A$="x"\nPRINT LEN()',2,2)
    bad('A$="x"\nPRINT LEN(A$ ',2,2);bad('A$="x"\nPRINT LEN(A$)+Z',4,2)
    bad('DIM A(1)\nA$(0)="x"',2,2)
    bad('A$="x\ty"',2,1);bad('A$="x"\nPRINT A$ B$',2,2)
    s='\n'.join(f'{c}$="{c}"' for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")+'\nPRINT A$\nPRINT Z$';ok(s,[text_at(s,"A"),text_at(s,"Z")])
    rng=random.Random(1629)
    for _ in range(32):
        raw=''.join(rng.choice(' abcdXYZ019"!?') for _ in range(rng.randrange(24))).replace('"','""')
        s=f'A$="{raw}"\nB$=A$\nA$="replacement"\nPRINT B$\nPRINT LEN(B$)'
        ok(s,[text_at(s,raw),num(len(raw.replace('""','"')))])
    return rows

class StringCPU(ArrayCPU):
    def read(self,a):
        if 5728<=a<5820:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5728<=a<5820:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,rows):
    m=StringCPU();steps=0
    for i,(s,st,ret,outs,err) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=2048;m.pc=0
        m.ram[4864:5820]=[0xdead]*956
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s,m.pc))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[st,ret,len(outs),err],(i,s,got,[st,ret,len(outs),err])
        assert m.ram[4512:4512+len(outs)]==[o[0] for o in outs],(i,s,outs,m.ram[4512:4512+len(outs)])
        assert m.ram[4800:4800+len(outs)]==[o[1] for o in outs],(i,s,outs)
        assert m.ram[256:256+len(words)]==words and m.ram[4600]==2048
        if s in ('A$="good"\nA$="bad"+1','A$="good"\nA$=B$'):
            assert m.ram[5728]==259+1 and m.ram[5754]==5,"failed assignment touched descriptor"
    return steps

def main():
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");opt=a.parse_args()
    rom,l=assembled(text=True,arrays=True) if opt.baseline else assembled(text=True,arrays=True,strings=True)
    rows=fixtures()+array_cases()+text_cases()
    steps=run(rom,l,rows)
    print(f"PASS native strings {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
if __name__=="__main__":main()
