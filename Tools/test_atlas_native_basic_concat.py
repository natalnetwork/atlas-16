"""Typed string literal/scalar concatenation, exact immutable arena."""
import argparse,random
from hack_ref import Hack
from test_atlas_native_basic_str import StrCPU,descriptor
from test_atlas_native_basic_for import assembled
from test_atlas_native_basic_text import num,text_at
from test_atlas_native_basic_string_compare import quoted
import test_atlas_native_basic_string_compare as prior

class ConcatCPU(StrCPU):
    def read(self,a):
        if 5896<=a<=5899:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5896<=a<=5899:return Hack.write(self,a,v)
        return super().write(a,v)

def rawdesc(ptr,s):
    raw=s.replace('"','""')
    return ptr,len(raw)+1,s

def fixtures():
    rows=[]
    def ok(s,o=(),ret=0):rows.append((s,1,ret&65535,list(o),0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    s='A$="Hello"\nB$="World"\nC$=A$+" "+B$\nPRINT C$\nPRINT "Hi "+B$\nPRINT LEN(C$)\nEXIT ASC(C$)'
    ok(s,[rawdesc(5932,'Hello World'),rawdesc(5943,'Hi World'),num(11)],72)
    s='A$="a""b"\nB$=A$+"!"\nC$=B$\nPRINT B$\nB$=B$+A$\nPRINT C$\nPRINT B$\nPRINT LEN(B$)'
    ok(s,[rawdesc(5932,'a"b!'),rawdesc(5932,'a"b!'),rawdesc(5937,'a"b!a"b'),num(7)])
    s='a$="a"\nb$="b"\nprint "x" + a$ + "" + b$ + "y"\nprint ""+""\nC$=STR$(42)\nD$="Number "+C$\nPRINT D$\nPRINT VAL(C$)'
    ok(s,[rawdesc(5932,'xaby'),rawdesc(5936,''),rawdesc(5938,'Number 42'),num(42)])
    s='A$=""\nPRINT A$+""\nB$=A$+""\nPRINT B$\nEXIT LEN(B$)'
    ok(s,[rawdesc(5932,''),rawdesc(5932,'')])
    s='PRINT '+ '+'.join(['"x"']*16);ok(s,[rawdesc(5932,'x'*16)])
    bad('PRINT '+ '+'.join(['""']*17),6,1)
    for expr in ('"x"+1','"x"+','"x"++"y"','A$+','A$+B','A$ + "x" extra','A$+"unterminated','"x"+MID$(A$,1,1)'):
        bad('A$="a"\nPRINT "Withheld"\nC$='+expr,2,3)
    bad('A$="a"\nPRINT A$+B$',4,2)
    bad('PRINT "x"+B$',4,1)
    s='A$="x"\nPRINT A$+"x"\nA$="a"\nPRINT "single"\nPRINT A$'
    ok(s,[rawdesc(5932,'xx'),text_at(s,'single'),text_at(s,'a')])
    # Exact raw capacity with quote pairs and empty result at full limit.
    s='A$="'+('x'*100)+'"\nB$="'+('y'*100)+'"\nC$=A$+B$+"abcdefghijkl"\nD$=""+""\nPRINT D$\nEXIT LEN(C$)'
    ok(s,[rawdesc(6144,'')],212)
    bad('A$="'+('x'*100)+'"\nB$="'+('y'*100)+'"\nC$=A$+B$+"abcdefghijklm"',6,3)
    s='A$="'+('x'*100)+'"\nB$="'+('y'*100)+'"\nC$=A$+B$+"abcdefghijkl"\nD$=RIGHT$(C$,12)\nIF C$=C$ THEN\nPRINT D$\nENDIF\nEXIT LEN(C$)'
    ok(s,[rawdesc(6132,'abcdefghijkl')],212)
    s='A$=""""\nB$=""""\nC$=A$+B$\nPRINT C$\nPRINT LEN(C$)\nD$=MID$(C$,2,1)\nPRINT D$'
    ok(s,[rawdesc(5932,'""'),num(2),rawdesc(5934,'"')])
    rng=random.Random(1622)
    for _ in range(84):
        a,b,c=[''.join(rng.choice(' abcdXYZ012"!?') for _ in range(rng.randrange(0,12))) for _ in range(3)]
        s=f'A$={quoted(a)}\nB$={quoted(b)}\nC$=A$+{quoted(c)}+B$\nPRINT C$\nEXIT LEN(C$)'
        ok(s,[rawdesc(5932,a+c+b)],len(a+c+b))
    return rows

def atomic(rom,l):
    m=ConcatCPU()
    s='A$="'+('x'*100)+'"\nB$="'+('y'*100)+'"\nC$=A$+B$+"abcdefghijkl"\nD$=C$\nC$=D$+"x"'
    m.ram[256:256+len(s)]=map(ord,s);m.ram[4480:4486]=[l['RETURN'],len(s),0,99,99,99];m.ram[4600]=2048
    for _ in range(1500000):
        m.step(rom[m.pc])
        if m.pc==l['RETURN']:break
    else:raise AssertionError('timeout')
    assert m.ram[4482:4486]==[6,0,0,5]
    assert m.ram[5878]==6144 and m.ram[5730]==5932 and m.ram[5731]==5932
    assert m.ram[5932:6144]==list(map(ord,'x'*100+'y'*100+'abcdefghijkl'))

def typed(rom,l):
    m=ConcatCPU()
    s='INPUT A$\nB$=A$+"!"\nPRINT B$\nINPUT A$\nPRINT B$\nPRINT A$+"?"\nEXIT LEN(B$)'
    m.ram[256:256+len(s)]=map(ord,s);m.ram[4480:4486]=[l['RETURN'],len(s),0,99,99,99];m.ram[4600]=60
    def call(pc):
        m.pc=pc
        for _ in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l['RETURN']:return m.ram[4482:4486]
        raise AssertionError('timeout')
    assert call(0)==[12,0,0,0]
    for v,want in [('a"b',[12,0,0,0]),('new',[1,4,3,0])]:
        m.ram[5857]=len(v);m.ram[5900:5900+len(v)]=map(ord,v)
        assert call(l["BASIC_CONTROL_RESUME_STRING"])==want
    assert m.ram[4512:4515]==[5936,5936,5944]
    assert m.ram[4800:4803]==[6,6,5]
    assert m.ram[5932:5948]==list(map(ord,'a""ba""b!newnew?'))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',action='store_true');opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True,string_input=True,basic_val=True,basic_str=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,basic_concat=True)
    prior.CompareCPU=ConcatCPU
    rows=fixtures()
    print(f'PASS string concatenation {len(rows)} programs, {prior.run(rom,l,rows)} actual Hack instructions')
    atomic(rom,l)
    typed(rom,l)
