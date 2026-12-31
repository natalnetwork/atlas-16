"""Cold test-only capture from the already published write-protected bank.
Never link this variant into a release without proof of lifetime/authority.
"""

def source(s):
    def once(old,new):
        nonlocal s
        if s.count(old)!=1:raise ValueError('cold snapshot anchor drift: '+old)
        s=s.replace(old,new,1)
    # The busy path must not alter a previous snapshot or selector state.
    once('@DOC_BUSY\nD;JNE\n','@DOC_BUSY\nD;JNE\n@3753\nM=0\n@3754\nM=0\n@3755\nM=0\n')
    # Read the selected committed bank only after the existing explicit
    # owner/mode/version/bank checks. The CPU bridge fails stopped on any
    # backend error, before the final visible snapshot marker.
    once('(DOC_BANK_OK)\n','''(DOC_BANK_OK)
@BANK_CTRL
D=M
@3753
M=D
@2806
D=M
@208
D=D+A
@16384
D=D+A
@3754
M=D
@3755
M=1
@3754
D=M
@BANK_CTRL
M=D
D=M
@3754
D=D-M
@DOC_BAD
D;JNE
''')
    # The state bank is [64 locals, heap] and no work-area copy is needed.
    for old,new,count in ((256,28672,4),(257,28673,1),(320,28736,1)):
        a=f'@{old}\n';b=f'@{new}\n'
        if s.count(a)!=count:raise ValueError(f'cold source address drift {old}: {s.count(a)}')
        s=s.replace(a,b)
    # The already validated state selector must still match before final
    # source-length read and before restoring the original selector.
    once('@2806\nD=M\n@3744\nD=D-M\n@DOC_BAD\nD;JNE\n','''@2806
D=M
@3744
D=D-M
@DOC_BAD
D;JNE
@BANK_CTRL
D=M
@3754
D=D-M
@DOC_BAD
D;JNE
''')
    restore='''@3753
D=M
@BANK_CTRL
M=D
D=M
@3753
D=D-M
'''
    clear='@3753\nM=0\n@3754\nM=0\n@3755\nM=0\n'
    once('@3738\nM=1\n@DONE\n0;JMP\n',restore+'@DOC_BAD\nD;JNE\n'+clear+'@3738\nM=1\n@DONE\n0;JMP\n')
    once('(DOC_FAIL_DONE)\n@3752\nM=0\n@DONE\n0;JMP\n','''(DOC_FAIL_DONE)
@3755
D=M
@DOC_COLD_CLEARED
D;JEQ
'''+restore+'''@DOC_COLD_STOP
D;JNE
(DOC_COLD_CLEARED)
'''+clear+'''@3752
M=0
@DONE
0;JMP
(DOC_COLD_STOP)
@DOC_COLD_STOP
0;JMP
''')
    return s
