"""Strict signed decimal VAL(A$), executed by actual native Hack code."""
import argparse,random
from hack_ref import Hack
from test_atlas_native_basic_string_input import StringInputCPU
from test_atlas_native_basic_for import assembled
from test_atlas_native_basic_text import num
from test_atlas_native_basic_string_compare import quoted
import test_atlas_native_basic_string_compare as prior

class ValCPU(StringInputCPU):
    def read(self,a):
        if 5887<=a<=5895:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5887<=a<=5895:return Hack.write(self,a,v)
        return super().write(a,v)

def fixtures():
    rows=[]
    for s,n in [('42',42),('  +42  ',42),('-32768',-32768),('32767',32767),('-0',0),('000000000000000003',3),('  -0012  ',-12)]:
        rows.append((f'A$={quoted(s)}\nPRINT VAL(A$)\nEXIT VAL(A$)',1,n&65535,[num(n)],0))
    rows.append(('A$="x123y"\nB$=MID$(A$,2,3)\nPRINT val ( b$ )+2*VAL(B$)\nEXIT VAL(B$)',1,123,[num(369)],0))
    for s in ('',' ','+','-','1x','x1','1 2','1.5','"','+-1'):
        rows.append((f'A$={quoted(s)}\nPRINT 99\nEXIT VAL(A$)',2,0,[],3))
    for s in ('32768','-32769','999999999999','-99999'):
        rows.append((f'A$="{s}"\nPRINT 99\nEXIT VAL(A$)',3,0,[],3))
    for arg in ('A','A $','A$(1)','A$,B$','"123"'):
        rows.append((f'A$="42"\nEXIT VAL({arg})',2,0,[],2))
    rows.append(('EXIT VAL(A$)',4,0,[],1))
    rng=random.Random(1620)
    for _ in range(100):
        n=rng.randrange(-32768,32768)
        s=(' ' * rng.randrange(3))+(('-' if n<0 else rng.choice(['','+'])))+('0'*rng.randrange(4))+str(abs(n))+(' '*rng.randrange(3))
        rows.append((f'A$="{s}"\nEXIT VAL(A$)',1,n&65535,[],0))
    return rows

def typed(rom,l):
    m=ValCPU()
    src='INPUT "Number";A$\nB$=A$\nINPUT A$\nPRINT VAL(B$)+VAL(A$)\nEXIT VAL(B$)'
    m.ram[256:256+len(src)]=list(map(ord,src));m.ram[4480:4486]=[l['RETURN'],len(src),0,99,99,99];m.ram[4600]=60
    def call(pc):
        m.pc=pc
        for n in range(1000000):
            m.step(rom[m.pc])
            if m.pc==l['RETURN']:return m.ram[4482:4486]
        raise AssertionError('timeout')
    assert call(0)==[12,0,0,0]
    for s,expected in [('-100',[12,0,0,0]),('142',[1,65436,1,0])]:
        m.ram[5857]=len(s);m.ram[5900:5900+len(s)]=map(ord,s)
        assert call(l['BASIC_CONTROL_RESUME_STRING'])==expected
    assert m.ram[4512]==42 and m.ram[4800]==0
    assert m.ram[5728]==5936 and m.ram[5729]==5932
    assert m.ram[5932:5939]==list(map(ord,'-100142'))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',action='store_true');opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True,string_input=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,basic_val=True)
    prior.CompareCPU=ValCPU
    rows=fixtures()
    print(f'PASS native VAL {len(rows)} programs, {prior.run(rom,l,rows)} actual Hack instructions')
    typed(rom,l)
