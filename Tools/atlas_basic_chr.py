"""Experimental native printable ASCII CHR$: use STR$ atomic arena commit.

Printable range 32..126 only; control codes are not console injection.
A double quote is encoded as two raw words (one decoded character).
"""
from atlas_basic_arrays import replace
from atlas_basic_slices import _probe

def enable_chr(s):
    s=replace(s,"(BSS_PROBE)\n@4287","""(BSS_PROBE)
@4287
D=M
@67
D=D-A
@BSS_MATCH_5
D;JEQ
@4287""")
    s=replace(s,"(BSS_OPEN)\n@4287",_probe("CHR$",5)+"(BSS_OPEN)\n@4287")
    s=replace(s,"@4\nD=D-A\n@BSTR_ARG\nD;JEQ","@4\nD=D-A\n@BSTR_ARG\nD;JEQ\nD=D-1\n@BSTR_ARG\nD;JEQ")
    s=replace(s,"@4\nD=D-A\n@BSTR_FORMAT\nD;JEQ","@4\nD=D-A\n@BSTR_FORMAT\nD;JEQ\nD=D-1\n@BCHR_FORMAT\nD;JEQ")
    s=replace(s,"// Complete staging: cursor minus base is decoded and raw length.","// Complete staging: cursor minus base is raw length.\n(BCHR_MEASURE)")
    s=replace(s,"""(BSTR_COMMIT)
@5919
D=M
@5878
M=D
@5806""","""(BSTR_COMMIT)
@5919
D=M
@5878
M=D
@5815
D=M
@5
D=D-A
@BCHR_DONE
D;JNE
@5810
M=1
(BCHR_DONE)
@5806""")
    return s+"""
(BCHR_FORMAT)
@5823
D=M
@BCHR_BAD
D;JLT
@32
D=D-A
@BCHR_BAD
D;JLT
@94
D=D-A
@BCHR_BAD
D;JGT
@5823
D=M
@5900
M=D
@5901
D=A
@5911
M=D
@5823
D=M
@34
D=D-A
@BCHR_MEASURE
D;JNE
@34
D=A
@5901
M=D
@5911
M=M+1
@BCHR_MEASURE
0;JMP
(BCHR_BAD)
@10
D=A
@BL_RETURN
0;JMP
"""
