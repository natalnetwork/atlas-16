"""Native immutable decoded-character slices and ASC, independent descriptor oracle."""
import argparse,random
from test_atlas_native_basic_strings import StringCPU,fixtures as strings
from test_atlas_native_basic_text import num,text_at
from test_atlas_native_basic_for import assembled
from test_atlas_native_basic_arrays import fixtures as arrays
from test_atlas_native_basic_text import fixtures as text
from hack_ref import Hack

def slice_at(source,raw,start,count,after=0):
    """Expected raw descriptor of decoded slice (zero-based oracle indices)."""
    ptr=source.index('"'+raw+'"',after)+1
    # Map decoded character positions to raw source boundaries.
    bounds=[0];i=0
    while i<len(raw):
        if raw[i]=='"':
            assert raw[i:i+2]=='""';i+=2
        else:i+=1
        bounds.append(i)
    p,q=bounds[start],bounds[start+count]
    return (256+ptr+p,q-p+1,raw[p:q].replace('""','"'))

def fixtures():
    rows=[]
    def ok(s,out=(),ret=0):rows.append((s,1,ret&65535,list(out),0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    s='A$="Hello"\nB$=LEFT$(A$,2)\nC$=RIGHT$(A$,3)\nD$=MID$(A$,2,3)\nPRINT B$\nPRINT C$\nPRINT D$\nPRINT ASC(D$)\nEXIT LEN(B$)'
    ok(s,[slice_at(s,"Hello",0,2),slice_at(s,"Hello",2,3),slice_at(s,"Hello",1,3),num(101)],2)
    s='A$="a""b""c"\nPRINT MID$(A$,2,3)\nPRINT LEFT$(A$,2)\nPRINT RIGHT$(A$,2)\nB$=MID$(A$,2,1)\nPRINT ASC(B$)\nPRINT LEN(B$)'
    raw='a""b""c';ok(s,[slice_at(s,raw,1,3),slice_at(s,raw,0,2),slice_at(s,raw,3,2),num(34),num(1)])
    s='A$="ABC"\nPRINT A$\nA$=RIGHT$(A$,2)\nB$=LEFT$(A$,1)\nPRINT A$\nA$="new"\nPRINT B$'
    ok(s,[text_at(s,"ABC"),slice_at(s,"ABC",1,2),slice_at(s,"ABC",1,1)])
    s='a$="aBcD"\nN=2\nDIM X(2)\nX(0)=1\nPRINT mid$ ( a$ , N+1, X(0) )\nPRINT RIGHT$(A$,LEN(A$)-N)\nPRINT ASC(A$)+LEN(A$)\nEXIT ASC(A$)'
    ok(s,[slice_at(s,"aBcD",2,1),slice_at(s,"aBcD",2,2),num(101)],97)
    s='A$="abc"\nB$=MID$(A$,4,0)\nPRINT B$\nPRINT LEFT$(A$,0)\nPRINT RIGHT$(A$,0)\nEXIT LEN(B$)'
    ok(s,[slice_at(s,"abc",3,0),slice_at(s,"abc",0,0),slice_at(s,"abc",3,0)])
    s='A$=""\nPRINT LEFT$(A$,0)\nPRINT RIGHT$(A$,0)\nPRINT MID$(A$,1,0)';ok(s,[slice_at(s,"",0,0)]*3)
    s='A$="Z"\nA=2\nDIM A(2)\nA(1)=3\nPRINT A+ASC(A$)+A(1)\nIF ASC(A$)=90 THEN\nPRINT A$\nENDIF';ok(s,[num(95),text_at(s,"Z")])
    s='A$=" """\nPRINT ASC(A$)\nPRINT ASC(A$)+ASC(A$)';ok(s,[num(32),num(64)])
    s='A$="x"\nPRINT 42\nB$=MID$(A$,0,1)';bad(s,10,3)
    for expr in ('LEFT$(A$,-1)','RIGHT$(A$,2)','MID$(A$,2,1)','MID$(A$,3,0)','MID$(A$,-1,0)','MID$(A$,1,-1)','MID$(A$,1,32767)','LEFT$(A$,65535)'):
        bad('A$="x"\nPRINT 9\nB$='+expr,10,3)
    for expr in ('MID$(A$,1)','MID$(A$,1,1,1)','MID$(A$,1,1','LEFT$(A$,1) X','RIGHT$(A$,)', 'MID$(A$,1,,1)','LEFT$(A,1)','MID$(A$ 1,1)','LEFT$(A$,1+)', 'LEFT$(A$,1))','MID$(A$,(1,1)'):
        bad('A$="x"\nB$='+expr,2,2)
    bad('PRINT MID$(A$,1,0)',4,1);bad('PRINT ASC(A$)',4,1)
    bad('A$=""\nPRINT 1\nPRINT ASC(A$)',10,3)
    bad('A$="x"\nPRINT ASC(A)',2,2);bad('A$="x"\nPRINT ASC(A$+1)',2,2)
    bad('A$="x"\nB$="old"\nB$=MID$(A$,1,1/0)',8,3)
    bad('A$="x"\nB$="old"\nB$=LEFT$(A$,Z)',4,3)
    bad('A$="x"\nB$="old"\nB$=MID$(A$,2,1)',10,3)
    rng=random.Random(1614)
    for _ in range(40):
        decoded=''.join(rng.choice(' abcdXYZ019"!?') for _ in range(rng.randrange(1,24)))
        raw=decoded.replace('"','""')
        start=rng.randrange(len(decoded)+1);count=rng.randrange(len(decoded)-start+1)
        s=f'A$="{raw}"\nB$=MID$(A$,{start+1},{count})\nPRINT B$\nPRINT LEN(B$)\nPRINT ASC(A$)'
        ok(s,[slice_at(s,raw,start,count),num(count),num(ord(decoded[0]))])
    return rows

class SliceCPU(StringCPU):
    def read(self,a):
        if 5820<=a<5834:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5820<=a<5834:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,rows):
    m=SliceCPU();steps=0
    for i,(s,st,ret,outs,err) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=2048;m.pc=0
        m.ram[4864:5834]=[0xdead]*970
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
        if 'B$="old"' in s and st!=1:
            old=text_at(s,"old")
            assert m.ram[5729]==old[0] and m.ram[5755]==old[1] and m.ram[5781]==3
    return steps

def main():
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");opt=a.parse_args()
    rom,l=assembled(text=True,arrays=True,strings=True) if opt.baseline else assembled(text=True,arrays=True,strings=True,slices=True)
    rows=fixtures()+strings()+arrays()+text()
    steps=run(rom,l,rows)
    print(f"PASS native slices and ASC {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
if __name__=="__main__":main()
