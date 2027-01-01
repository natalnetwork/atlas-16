"""Experimental native storage helper variant; strictly bounded timer IRQ.

Only the already pinned TIMER_ISR is permitted while synthetic storage
helpers execute. It preserves CPU context and touches no font/receipt
state. This does not grant physical storage or publish validity.
"""

def allow_timer(source,bad,ok):
    anchor=f'@IRQ_CTRL\nD=M\n@{bad}\nD;JNE\n'
    guard=f'''@IRQ_STATUS
D=M
@1
D=D&A
@{bad}
D;JNE
@IRQ_CTRL
D=M
@{ok}
D;JEQ
D=D-1
@{bad}
D;JNE
@IRQ_MASK
D=M
@4
D=D-A
@{bad}
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@{bad}
D;JNE
({ok})
'''
    if source.count(anchor)!=1:
        raise ValueError('storage IRQ guard predecessor drift')
    return source.replace(anchor,guard)
