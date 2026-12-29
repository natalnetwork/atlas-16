"""STR$(numeric expression) uses immutable native string arena."""
import argparse,random
from test_atlas_native_basic_val import ValCPU
from test_atlas_native_basic_for import assembled
from test_atlas_native_basic_text import num
import test_atlas_native_basic_string_compare as prior

# STR$ only uses already guarded numeric scratch and INPUT staging.
StrCPU=ValCPU

def descriptor(ptr,x):
    return ptr,len(x)+1,x

def fixtures():
    rows=[]
    def ok(s,o=(),ret=0):rows.append((s,1,ret&65535,list(o),0))
    def bad(s,status,line):rows.append((s,status,0,[],line))
    s='A$=STR$(-32768)\nB$=A$\nPRINT A$\nA$=STR$(32767)\nPRINT B$\nPRINT A$\nPRINT LEN(A$)\nEXIT VAL(B$)'
    ok(s,[descriptor(5932,'-32768'),descriptor(5932,'-32768'),descriptor(5938,'32767'),num(5)],-32768)
    s='DIM X(2)\nX(1)=7\nA$="42"\nPRINT str$ ( (VAL(A$)+X(1))*2 )\nB$=STR$(0)\nPRINT B$\nPRINT ASC(B$)\nEXIT VAL(B$)'
    ok(s,[descriptor(5932,'98'),descriptor(5934,'0'),num(48)],0)
    s='A$=STR$(65535)\nPRINT A$\nB$=RIGHT$(A$,1)\nPRINT B$\nIF A$="-1" THEN\nPRINT 42\nENDIF'
    ok(s,[descriptor(5932,'-1'),descriptor(5933,'1'),num(42)])
    s='A$=STR$(123)\nPRINT A$\nA$=STR$(-42)\nPRINT A$\nEXIT VAL(A$)'
    ok(s,[descriptor(5932,'123'),descriptor(5935,'-42')],-42)
    for n in [0,1,-1,9,10,99,100,999,1000,9999,10000,32767,-32768,-10000,-10]:
        ok(f'PRINT STR$({n})',[descriptor(5932,str(n))])
    rng=random.Random(1621)
    for _ in range(100):
        n=rng.randrange(-32768,32768)
        ok(f'A$=STR$({n})\nPRINT A$\nEXIT VAL(A$)',[descriptor(5932,str(n))],n)
    for expr in ['STR$()','STR$(1,2)','STR$(1','STR$(1))','STR$(1)X','STR$(1)+2']:
        bad('PRINT "Withheld"\nA$='+expr,2,2)
    bad('PRINT "Withheld"\nA$=STR$(1/0)',8,2)
    bad('PRINT STR$(Z)',4,1)
    bad('A=1\nPRINT STR$(A$)',2,2)
    bad('PRINT STR$(A$)',4,1)
    # Exact capacity and failure in a loop; no out of range write.
    ok('FOR I=1 TO 35\nA$=STR$(-32768)\nNEXT I\nB$=STR$(42)\nPRINT B$\nEXIT VAL(A$)',[descriptor(6142,'42')],-32768)
    bad('FOR I=1 TO 35\nA$=STR$(-32768)\nNEXT I\nPRINT "Withheld"\nA$=STR$(123)',6,5)
    return rows

def atomic(rom,l):
    m=StrCPU()
    s='FOR I=1 TO 35\nA$=STR$(-32768)\nNEXT I\nB$=STR$(42)\nPRINT B$\nA$=STR$(1)'
    m.ram[256:256+len(s)]=map(ord,s);m.ram[4480:4486]=[l['RETURN'],len(s),0,99,99,99];m.ram[4600]=2048
    for _ in range(1500000):
        m.step(rom[m.pc])
        if m.pc==l['RETURN']:break
    else:raise AssertionError('timeout')
    assert m.ram[4482:4486]==[6,0,0,6]
    assert m.ram[5878]==6144 and m.ram[5728]==6136 and m.ram[5729]==6142
    assert m.ram[5932:6144]==list(map(ord,'-32768'*35+'42'))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',action='store_true');opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True,string_input=True,basic_val=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,basic_str=True)
    prior.CompareCPU=StrCPU
    rows=fixtures()
    print(f'PASS STR$ {len(rows)} programs, {prior.run(rom,l,rows)} actual Hack instructions')
    atomic(rom,l)
