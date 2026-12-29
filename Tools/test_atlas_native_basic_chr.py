"""Printable ASCII CHR$(expression), native immutable string storage."""
import argparse
from test_atlas_native_basic_concat import ConcatCPU,rawdesc
from test_atlas_native_basic_for import assembled
from test_atlas_native_basic_text import num
import test_atlas_native_basic_string_compare as prior

def fixtures():
    rows=[]
    for n in range(32,127):
        s=f'A$=CHR$({n})\nPRINT A$\nPRINT LEN(A$)\nEXIT ASC(A$)'
        rows.append((s,1,n,[rawdesc(5932,chr(n)),num(1)],0))
    s='A$=CHR$(34)\nB$=CHR$(65)\nC$=A$+B$+A$\nPRINT C$\nPRINT LEN(C$)\nEXIT ASC(C$)'
    rows.append((s,1,34,[rawdesc(5935,'"A"'),num(3)],0))
    s='A=41\nPRINT chr$ ( A+1 )'
    rows.append((s,1,0,[rawdesc(5932,'*')],0))
    for n in [-1,0,9,13,31,127,255,32767]:
        rows.append((f'PRINT "Withheld"\nA$=CHR$({n})',10,0,[],2))
    for expr in ['CHR$()','CHR$(1,2)','CHR$(65) X','CHR$(65','CHR$(65))']:
        rows.append(('A$='+expr,2,0,[],1))
    rows.append(('A$=CHR$(1/0)',8,0,[],1))
    rows.append(('PRINT CHR$(Z)',4,0,[],1))
    return rows

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',action='store_true');opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True,string_input=True,basic_val=True,basic_str=True,basic_concat=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,basic_chr=True)
    prior.CompareCPU=ConcatCPU
    rows=fixtures()
    print(f'PASS CHR$ {len(rows)} programs, {prior.run(rom,l,rows)} actual Hack instructions')
