"""Opt-in native counted-loop control binding, preserving baseline code."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def enable_for(source):
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("unexpected BASIC control marker: "+old[:60])
        source=source.replace(old,new,1)
    replace("(BCF_ARGS_DONE)\n","(BCF_ARGS_DONE)\n@4607\nD=M\n@6\nD=D-A\n@BF_HEADER\nD;JEQ\nD=D-1\n@BF_HEADER\nD;JEQ\n")
    replace("@4607\nD=M\n@4\nD=D-A\n@BCF_PUSH\nD;JEQ\n","@4607\nD=M\n@4\nD=D-A\n@BCF_PUSH\nD;JEQ\n@2\nD=D-A\n@BCF_PUSH\nD;JEQ\n")
    replace("// WEND closes WHILE only and branches back to its condition record.\n@4613\nD=M\n@4\nD=D-A\n@BCF_BAD\nD;JNE\n", """// WEND closes WHILE, NEXT closes FOR; both retain symmetric links.
@4607
D=M-1
@4613
D=D-M
@BCF_BAD
D;JNE
@4607
D=M
@7
D=D-A
@BF_LINK_LOOP
D;JNE
@4615
D=M
@3
A=D+A
D=M
@4608
D=D-M
@BCF_BAD
D;JNE
(BF_LINK_LOOP)
""")
    replace("@4607\nD=M\n@3\nD=D-A\n@BCF_EXEC_ADVANCE\nD;JEQ\n","@4607\nD=M\n@3\nD=D-A\n@BCF_EXEC_ADVANCE\nD;JEQ\n@4\nD=D-A\n@BF_NEXT_EXEC\nD;JEQ\n")
    replace("(BCF_EXEC_COPIED)\n@4607\nD=M\n@BCF_ORDINARY\nD;JEQ\n","(BCF_EXEC_COPIED)\n@4607\nD=M\n@BCF_ORDINARY\nD;JEQ\n@6\nD=D-A\n@BF_FOR_EXEC\nD;JEQ\n")
    return source+"\n"+(ROOT/"Software/os/native_basic_for.asm").read_text()
