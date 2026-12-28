"""Opt-in extension of the legacy ATX1 interpreter; default ROM unchanged."""
def enable_api(source,extension):
    # Explicit, unique anchors in the trusted native assembly. Reject source
    # drift instead of silently constructing a partly modified interpreter.
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("ATX2 source anchor drift")
        source=source.replace(old,new,1)
    replace("""@4097
D=M
@12632
D=D-A
@ATX_FORMAT
D;JNE
@4098
D=M
@1
D=D-A
@ATX_FORMAT
D;JNE
""","""// 9234 is a private format flag, set on each invocation.
@4097
D=M
@12632
D=D-A
@ATX_API_HEADER_V1
D;JEQ
@4097
D=M
@12888
D=D-A
@ATX_FORMAT
D;JNE
@4098
D=M
@2
D=D-A
@ATX_FORMAT
D;JNE
@9234
M=1
@ATX_API_HEADER_DONE
0;JMP
(ATX_API_HEADER_V1)
@4098
D=M
@1
D=D-A
@ATX_FORMAT
D;JNE
@9234
M=0
(ATX_API_HEADER_DONE)
""")
    replace("""@17
D=D-A
@ATX_FORMAT
D;JGT
@9228
D=M
@1
""","""@18
D=D-A
@ATX_FORMAT
D;JGT
@ATX_API_VALIDATE
D;JEQ
@9228
D=M
@1
""")
    replace("""(ATX_VALID_TARGET)
""","""(ATX_API_VALIDATE)
@9234
D=M
@ATX_FORMAT
D;JEQ
@9229
D=M
@ATX_FORMAT
D;JLE
@4
D=D-A
@ATX_FORMAT
D;JGT
@ATX_VALID_NEXT
0;JMP
(ATX_VALID_TARGET)
""")
    replace("""@ATX_OP17
D;JEQ
@ATX_FORMAT
0;JMP
(ATX_OP0)
""","""@ATX_OP17
D;JEQ
@9228
D=M
@18
D=D-A
@ATX_API_SYS
D;JEQ
@ATX_FORMAT
0;JMP
(ATX_OP0)
""")
    return source+"\n"+extension


def enable_graphics_stage(source,extension):
    """Test-only graphics SYS batch extension; no released boot option.
    Queue metadata is initialized on every run and discarded on all faults.
    The staged commands are not executed or presented by this interpreter.
    """
    source=enable_api(source,extension)
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("ATX graphics stage anchor drift")
        source=source.replace(old,new,1)
    replace("""(ATX_API_VALIDATE)
@9234
D=M
@ATX_FORMAT
D;JEQ
@9229
D=M
@ATX_FORMAT
D;JLE
@4
""","""(ATX_API_VALIDATE)
@9234
D=M
@ATX_FORMAT
D;JEQ
@9229
D=M
@ATX_FORMAT
D;JLE
@9
""")
    replace("(ATX_RUN)\n","""(ATX_RUN)
// Count/sealed/staging cursor/committed are private graphics metadata.
@13960
M=0
@13961
M=0
@13800
D=A
@13962
M=D
@13963
M=0
""")
    replace("""(ATX_OP0)
@9225
D=M
@1
D=D-A
@ATX_STACK
D;JNE
@9280
""","""(ATX_OP0)
@9225
D=M
@1
D=D-A
@ATX_STACK
D;JNE
@13960
D=M
@ATX_GFX_HALT_NO_BATCH
D;JEQ
@13961
D=M
@ATX_GFX_ERROR
D;JEQ
@13963
M=1
(ATX_GFX_HALT_NO_BATCH)
@9280
""")
    replace("""(ATX_RETURN)
@9216
""","""(ATX_RETURN)
@9217
D=M
@1
D=D-A
@ATX_GFX_RETURN
D;JEQ
@13960
M=0
@13961
M=0
@13963
M=0
@13800
D=A
@13962
M=D
(ATX_GFX_RETURN)
@9216
""")
    return source


def enable_native_graphics_stage(source,extension):
    """Opt-in native shell variant: runtime ownership gates graphics services."""
    source=enable_graphics_stage(source,extension)
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("native graphics capability anchor drift")
        source=source.replace(old,new,1)
    def available(failure):
        return f"""@13747
D=M
@{failure}
D;JNE
@13722
D=M
@{failure}
D;JLT
@2
D=D-A
@{failure}
D;JGT
@24709
D=M
@{failure}
D;JGE
"""
    for name,value,unavailable in (('CAPS',3,1),('WIDTH',854,0),('HEIGHT',480,0)):
        label='ATX_GFX_'+name
        # HEIGHT falls through to PUSH in the stage-only source.
        old=f"({label})\n@{value}\nD=A\n"
        if name!='HEIGHT':old+="@ATX_GFX_PUSH\n0;JMP\n"
        fail=label+'_UNAVAILABLE'
        replace(old,f"({label})\n"+available(fail)+f"""@{value}
D=A
@ATX_GFX_PUSH
0;JMP
({fail})
@{unavailable}
D=A
@ATX_GFX_PUSH
0;JMP
""")
    for name in ('CLEAR','RECT','PRESENT'):
        label=f'(ATX_GFX_{name})\n'
        replace(label,label+available('ATX_GFX_ERROR'))
    return source


def allow_trusted_timer_present(source):
    """Native shell exclusively owns timer ISR; VBlank remains masked."""
    old="@IRQ_CTRL\nD=M\n@GFX_PRESENT_UNSUPPORTED\nD;JNE\n"
    new="""@IRQ_CTRL
D=M
@GFX_PRESENT_IRQ_OK
D;JEQ
@IRQ_MASK
D=M
@4
D=D-A
@GFX_PRESENT_UNSUPPORTED
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@GFX_PRESENT_UNSUPPORTED
D;JNE
(GFX_PRESENT_IRQ_OK)
"""
    if source.count(old)!=1:raise ValueError("trusted timer present anchor drift")
    return source.replace(old,new,1)
