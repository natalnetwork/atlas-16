"""Generate a cold, exact, read-only native proof of the pinned SDK Writer.
A grouped OR and AND both equal v iff every group word equals v. This
is not a checksum; it compares all executable bits without a trusted
external reference table. No production ROM placement or authority yet.
"""
from collections import defaultdict
import hashlib,struct
from atlas_edit_app import editor_image
PIN='b9eb5798333e3605aa775866e546ec76a5bc91cdb3ed0bb5448cec801af7ab35'
BASE=14752

def expected_image():
    b=editor_image(writer=True,seeded=True,writer_fonts=True)
    if len(b)!=2960 or hashlib.sha256(b).hexdigest()!=PIN:raise ValueError('pinned SDK Writer changed; review identity and memory layout')
    return b

def source(mutation=None):
    words=struct.unpack('<1480H',expected_image());parts=['(WRITER_ID)\n@2785\nD=M-1\n@WRITER_ID_DENY\nD;JNE\n'];counts=[0]*len(words);groups=[]
    fail='@WRITER_ID_DENY\nD;JNE\n'
    def direct(v,i):
        if v==0:r='D=M\n'
        elif v==1:r='D=M-1\n'
        elif v==65535:r='D=M+1\n'
        elif v<=32767:r=f'D=M\n@{v}\nD=D-A\n'
        else:raise ValueError('unsupported literal in reviewed pin')
        counts[i]+=1;return f'@{BASE+i}\n'+r+fail
    def reduction(v,ix,op):
        out=f'@{BASE+ix[0]}\nD=M\n'
        out+=''.join(f'@{BASE+i}\nD=D{op}M\n' for i in ix[1:])
        if v==1:out+='D=D-1\n'
        elif v:out+=f'@{v}\nD=D-A\n'
        return out+fail
    # Header first: malformed or wrong application size/flags/entries
    # rejects without reading the full code. This is not a name check.
    for i,v in enumerate(words[:12]):parts.append(direct(v,i))
    by=defaultdict(list)
    for i,v in enumerate(words[12:],12):by[v].append(i)
    for v,ix in by.items():
        direct_count=(4 if v in (0,1,65535) else 6)*len(ix)
        grouped=reduction(v,ix,'|')
        if v:grouped+=reduction(v,ix,'&')
        if sum(1 for line in grouped.splitlines() if not line.startswith('('))<direct_count:
            kind='both' if v else 'or';groups.append((v,ix,kind))
            # Negative builds preserve nominal oracle read coverage; the
            # first genuine-image case may detect omitted reads too.
            counts_for_group=2 if v else 1
            for i in ix:counts[i]+=counts_for_group
            if v==20 and mutation:grouped=reduction(v,ix,'&' if mutation=='drop-or' else '|')
            parts.append(grouped)
        else:
            groups.append((v,ix,'direct'));parts.extend(direct(v,i) for i in ix)
    parts.append('D=1\n@WRITER_ID_DONE\n0;JMP\n(WRITER_ID_DENY)\nD=0\n@WRITER_ID_DONE\n0;JMP\n')
    return ''.join(parts),counts,groups
