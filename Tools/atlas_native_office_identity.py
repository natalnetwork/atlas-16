"""Isolated native exact read-only proof of one pinned split ATX3 image.

No actual capture grant, link into ROM, or board authorization.
OR and AND equality to a constant together prove each member equals it.
"""
from collections import defaultdict
from hashlib import sha256
import struct,sys
from atlas_atx3_banked import ROOT
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app
PROFILES={
 'sheet':('SHEET.BAS',False,'727d9f6da1305473e019a7c489de985de8e6f0634f204806c4d55641a87283b6'),
 'db':('DB.BAS',False,'8852b2bdf64fcb21de8471b0c6bc0322bf2163ecef7b79ed7decabe6ee3d92eb'),
 'db2':('DB2.BAS',True,'160a86658e44b5ea1a449d5d78ee8baca30d8190fba9fd14f5f080b7e7761b16')
}
def expected_image(profile):
    name,compact,pin=PROFILES[profile]
    b=compile_app((ROOT/'Software/sdk'/name).read_text(),compact_bounds=True,compact_formatter=compact)
    if sha256(b).hexdigest()!=pin:raise ValueError('office image fingerprint changed')
    return b
def code_addr(i):
    if not 0<=i<2048:raise ValueError('split code offset')
    return 14752+i if i<1632 else 2368+i-1632
def source(profile,mutation=None):
    image=expected_image(profile);words=struct.unpack('<'+'H'*(len(image)//2),image)
    pieces=['(OFFICE_ID)\n@2785\nD=M-1\n@OFFICE_ID_DENY\nD;JNE\n']
    counts=[0]*len(words);groups=[];mutated=False
    fail='@OFFICE_ID_DENY\nD;JNE\n'
    def compare(v):
        out=''
        if v>=32768:out='D=!D\n';v^=65535
        if v==1:out+='D=D-1\n'
        elif v:out+=f'@{v}\nD=D-A\n'
        return out+fail
    def direct(v,i):
        counts[i]+=1
        if v==0:return f'@{code_addr(i)}\nD=M\n'+fail
        if v==1:return f'@{code_addr(i)}\nD=M-1\n'+fail
        if v==65535:return f'@{code_addr(i)}\nD=M+1\n'+fail
        return f'@{code_addr(i)}\nD=M\n'+compare(v)
    def reduce(v,ix,op):
        return f'@{code_addr(ix[0])}\nD=M\n'+''.join(f'@{code_addr(i)}\nD=D{op}M\n' for i in ix[1:])+compare(v)
    def size(s):return len(s.splitlines())
    for i,v in enumerate(words[:12]):pieces.append(direct(v,i))
    by=defaultdict(list)
    for i,v in enumerate(words[12:],12):by[v].append(i)
    for v,ix in by.items():
        single_size=(4 if v in (0,1,65535) else 6 if v<32768 else 7)*len(ix)
        if v==0:
            body=reduce(v,ix,'|');mode='or'
        elif v==65535:
            body=reduce(v,ix,'&');mode='and'
        else:
            body=reduce(v,ix,'|')+reduce(v,ix,'&');mode='both'
        if size(body)<single_size:
            groups.append((v,ix,mode))
            for i in ix:counts[i]+=2 if mode=='both' else 1
            if mutation and mode=='both' and not mutated:
                body=reduce(v,ix,'&' if mutation=='drop-or' else '|');mutated=True
            pieces.append(body)
        else:
            groups.append((v,ix,'direct'));pieces.extend(direct(v,i) for i in ix)
    if mutation and not mutated:raise ValueError('mutation target missing')
    pieces.append('D=1\n@OFFICE_ID_DONE\n0;JMP\n(OFFICE_ID_DENY)\nD=0\n@OFFICE_ID_DONE\n0;JMP\n')
    return ''.join(pieces),counts,groups
