"""Opt-in native Writer identity and WOPEN using existing verified seed path."""
def _once(source,old,new):
    if source.count(old)!=1:raise ValueError("unexpected Writer assembly anchor: "+old[:60])
    return source.replace(old,new,1)

def identity_patch(source):
    # Existing EDIT filename path still exact. WRITER is a distinct plain
    # app identity 2, using the same SYS41 seed service. Neither is code auth.
    source=_once(source,"@93\nD=M\n@8\nD=D-A\n@EDITOR_ID_DONE\nD;JNE\n","@93\nD=M\n@8\nD=D-A\n@WRITER_ID_TRY\nD;JNE\n")
    code=["@9905","M=1","@EDITOR_ID_DONE","0;JMP","(WRITER_ID_TRY)",
          "@93","D=M","@10","D=D-A","@EDITOR_ID_DONE","D;JNE"]
    for a,w in zip(range(94,99),(0x5257,0x5449,0x5245,0x412e,0x5854)):
        code += [f"@{a}","D=M",f"@{w}","D=D-A","@EDITOR_ID_DONE","D;JNE"]
    code += ["@9905","M=1","M=M+1","(EDITOR_ID_DONE)"]
    return _once(source,"@9905\nM=1\n(EDITOR_ID_DONE)\n","\n".join(code)+"\n")

def lex_patch(source):
    return _once(source,"@9905\nD=M\n@EDITOR_LEX_RETURN\nD;JEQ\n","@9905\nD=M-1\n@EDITOR_LEX_RETURN\nD;JNE\n")

def plan_patch(source):
    return _once(source,"@9905\nD=M\n@EDITOR_PLAN_RETURN\nD;JEQ\n","@9905\nD=M-1\n@EDITOR_PLAN_RETURN\nD;JNE\n")

def open_patch(source):
    source=_once(source,"(SHELL_OPEN_USAGE)\n","(SHELL_WOPEN_USAGE)\n(SHELL_OPEN_USAGE)\n")
    source=_once(source,"(SHELL_OPEN)\n@6\nD=A\n@9664\nM=D\n@5\nD=A\n@9665\nM=D\n",
                 """(SHELL_OPEN)
@5
D=A
@WRITER_OPEN_COMMON
0;JMP
(SHELL_WOPEN)
@6
D=A
(WRITER_OPEN_COMMON)
@9665
M=D
@6
D=A
@9664
M=D
""")
    # 9665 is the already validated character offset after the verb:
    # NEW=4, OPEN=5, WOPEN=6. It is not modified during verified lookup.
    source=_once(source,"@9665\nD=M\n@5\nD=D-A\n@EDITOR_NEW_MANIFEST_LOOKUP\nD;JNE\n",
                 """@9665
D=M
@5
D=D-A
@WRITER_OPEN_ACTUAL
D;JEQ
D=D-1
@EDITOR_NEW_MANIFEST_LOOKUP
D;JNE
(WRITER_OPEN_ACTUAL)
""")
    return source

def filename_patch(source):
    source=_once(source,"@6845\nD=M\n@9915\nM=D\n","""@9665
D=M
@6
D=D-A
@WRITER_PROFILE
D;JEQ
@6845
D=M
@WRITER_PROFILE_DONE
0;JMP
(WRITER_PROFILE)
D=0
(WRITER_PROFILE_DONE)
@9915
M=D
""")
    # Share the normal EDIT.ATX name initialization, then overwrite only
    # different packed words for WOPEN. Argument offset is not a new flag.
    label="(EDITOR_NEW_APP_LOOKUP)\n"
    i=source.index(label)
    prefix=source[:i];rest=source[i:]
    append=["@9665","D=M","@6","D=D-A","@EDITOR_NEW_LOOKUP","D;JNE"]
    for a,w in ((93,10),(94,0x5257),(96,0x5245),(97,0x412e),(98,0x5854)):
        append += [f"@{w}","D=A",f"@{a}","M=D"]
    append+=["@EDITOR_NEW_LOOKUP","0;JMP"]
    rest=_once(rest,"@EDITOR_NEW_LOOKUP\n0;JMP\n","\n".join(append)+"\n")
    return prefix+rest

def view_patch(source):
    # Writer gets a 14-pixel fixed grid (bundled AFN1 at 14 px);
    # every other app retains the original 16-pixel grid. Only
    # TEXTVIEW uses AG_POSITION. Scratch 3095 is renderer-private.
    source=_once(source,"(AG_VIEW_PAPER)\n@3090\nM=0\n","""(AG_VIEW_PAPER)
@16
D=A
@3095
M=D
@9905
D=M
@2
D=D-A
@WRITER_STRIDE_READY
D;JNE
@14
D=A
@3095
M=D
(WRITER_STRIDE_READY)
@3090
M=0
""")
    source=_once(source,"(AG_COLS)\n@16\nD=D-A\n","(AG_COLS)\n@3095\nD=D-M\n")
    # D is col*16 just before adding viewport x; subtract col*2
    # only in Writer. Keep same D result for other apps.
    anchor="@3070\nD=D+M\n@3074\nD=D+M\n"
    source=_once(source,anchor,"""@3070
D=D+M
@3070
M=D
@3095
D=M
@14
D=D-A
@WRITER_POSITION_READY
D;JNE
@3085
D=M
D=D+M
@3070
M=M-D
(WRITER_POSITION_READY)
@3070
D=M
@3074
D=D+M
""")
    return source
