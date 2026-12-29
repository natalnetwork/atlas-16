"""Opt-in native printable ASCII literal output, with atomic record tags."""
def _replace(source,old,new):
    if source.count(old)!=1:raise ValueError("unexpected BASIC text marker: "+old[:60])
    return source.replace(old,new,1)

def enable_text_line(source):
    return _replace(source,"(BL_PRINT_SEP)\n@2\nD=A\n@4455\nM=D\n@BASIC_EXPR_FROM\n0;JMP\n","""(BL_PRINT_SEP)
@BLS_FIRST
D=A
@4458
M=D
@BL_SKIP_UPPER
0;JMP
(BLS_FIRST)
@4287
D=M
@34
D=D-A
@BLS_QUOTE
D;JEQ
@2
D=A
@4455
M=D
@BASIC_EXPR_FROM
0;JMP
// The line buffer is bounded to 128 ASCII words. Preserve raw case,
// validate doubled quotes but publish the original offset and length.
(BLS_QUOTE)
@4284
MD=M+1
@4460
M=D
(BLS_SCAN)
@4284
D=M
@4280
D=D-M
@BL_SYNTAX
D;JGE
@4284
D=M
@4096
A=D+A
D=M
@34
D=D-A
@BLS_HIT
D;JEQ
@2
D=D+A
@BL_SYNTAX
D;JLT
@4284
M=M+1
@BLS_SCAN
0;JMP
(BLS_HIT)
@4284
D=M
@4460
D=D-M
@4461
M=D
@4284
MD=M+1
@4280
D=D-M
@BLS_DONE
D;JEQ
@4284
D=M
@4096
A=D+A
D=M
@34
D=D-A
@BLS_PAIR
D;JEQ
@BLS_TRAILING
D=A
@4458
M=D
@BL_SKIP_UPPER
0;JMP
(BLS_TRAILING)
@4287
D=M
@BL_SYNTAX
D;JGE
@BLS_DONE
0;JMP
(BLS_PAIR)
@4284
M=M+1
@BLS_SCAN
0;JMP
(BLS_DONE)
@4460
D=M
@4452
M=D
@4461
D=M
@4454
M=D
@5
D=A
@4453
M=D
@BL_OK
0;JMP
""")

def enable_text_control(source):
    source=_replace(source,"@4453\nD=M\n@3\nD=D-A\n@BCF_EXIT\nD;JEQ\n","@4453\nD=M\n@3\nD=D-A\n@BCF_EXIT\nD;JEQ\n@2\nD=D-A\n@BCF_TEXT_PRINT\nD;JEQ\n")
    source=_replace(source,"(BCF_PRINT)\n@4621\nD=M\n@64\nD=D-A\n@BCF_LIMIT\nD;JGE\n", """(BCF_TEXT_PRINT)
// Line offset + source-line start + source base, still in immutable source.
@4452
D=M
@4623
D=D+M
@256
D=D+A
@4452
M=D
@4454
D=M+1
@4688
M=D
@BCF_PRINT_COMMON
0;JMP
(BCF_PRINT)
@4688
M=0
(BCF_PRINT_COMMON)
@4621
D=M
@64
D=D-A
@BCF_LIMIT
D;JGE
@4621
D=M
@4800
D=D+A
@4614
M=D
@4688
D=M
@4614
A=M
M=D
""")
    return source

def enable_text_shell(source):
    source=_replace(source,"(SB_STREAM_FORMAT)\n", """(SB_STREAM_FORMAT)
@4673
D=M
@4800
A=D+A
D=M
@SB_NUMERIC_FORMAT
D;JEQ
D=D-1
@4674
M=D
@4673
D=M
@4512
A=D+A
D=M
@4675
M=D
@SB_STREAM_FORMATTED
0;JMP
(SB_NUMERIC_FORMAT)
""")
    source=_replace(source,"@4687\nM=1\n(SB_STREAM_CHAR)\n","@4687\nM=1\n@4674\nD=M\n@SHELL_BASIC_STREAM\nD;JEQ\n(SB_STREAM_CHAR)\n")
    source=_replace(source,"@4675\nA=M\nD=M\n@4675\nM=M+1\n@4674\nM=M-1\n@SHELL_POST_CHAR\n0;JMP\n","""@4675
A=M
D=M
@4675
M=M+1
@4674
M=M-1
// A quote is present only as a validated pair in literal output.
// Numeric formatter never emits a quote; skip the paired raw byte.
@34
D=D-A
@SB_STREAM_NOT_QUOTE
D;JNE
@4675
M=M+1
@4674
M=M-1
(SB_STREAM_NOT_QUOTE)
@34
D=D+A
@SHELL_POST_CHAR
0;JMP
""")
    return source
