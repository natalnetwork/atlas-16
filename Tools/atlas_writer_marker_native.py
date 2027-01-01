"""Generate isolated Hack validation of the proposed packed receipt marker.

No native allocation, external bank access, persistent validity or grant.
"""
# TEST ABI: return 12500, marker words 12501..12516, status 12517.
BASE=12501
def a(i):return BASE+i
def checkeq(i,j,fail="WMV_FAIL"):
    return f'@{a(i)}\nD=M\n@{a(j)}\nD=D-M\n@{fail}\nD;JNE\n'
def checklit(i,val,fail="WMV_FAIL"):
    return f'@{a(i)}\nD=M\n@{val}\nD=D-A\n@{fail}\nD;JNE\n'
def limit(i,hi,fail="WMV_FAIL"):
    return f'@{a(i)}\nD=M\n@{fail}\nD;JLT\n@{hi}\nD=D-A\n@{fail}\nD;JGT\n'
def unsigned_branch(left,right,tag,lt,gt,eq):
    # Compare unsigned 16-bit words: signs differ order follows high bit,
    # same sign means signed difference cannot overflow.
    return f'''@{a(left)}
D=M
@{tag}_NEG
D;JLT
@{a(right)}
D=M
@{lt}
D;JLT
@{tag}_SAME
0;JMP
({tag}_NEG)
@{a(right)}
D=M
@{gt}
D;JGE
({tag}_SAME)
@{a(left)}
D=M
@{a(right)}
D=D-M
@{lt}
D;JLT
@{gt}
D;JGT
@{eq}
0;JMP
'''
def le32(low,high,tag):
    return unsigned_branch(high,5,tag+'_HI',tag+'_OK','WMV_FAIL',tag+'_LOW')+f'({tag}_LOW)\n'+unsigned_branch(low,4,tag+'_LO',tag+'_OK','WMV_FAIL',tag+'_OK')+f'({tag}_OK)\n'
def source():
    s='''// Pure canonical state validation. Zero/no marker denies.
(WR_MARKER_VALIDATE)
@12517
M=1
'''
    s+=checklit(0,0x5752)
    s+=f'@{a(1)}\nD=M\n@WMV_FAIL\nD;JEQ\n@{a(2)}\nD=M\n@{a(3)}\nD=D|M\n@WMV_FAIL\nD;JEQ\n'
    s+=limit(6,3)+limit(11,2)+limit(12,2)+limit(15,1)
    for slot,(lo,hi) in enumerate(((7,8),(9,10))):
        s+=f'''@{a(6)}
D=M
@{1<<slot}
D=D&A
@WMV_SLOT_{slot}_EMPTY
D;JEQ
@{a(lo)}
D=M
@{a(hi)}
D=D|M
@WMV_FAIL
D;JEQ
'''+le32(lo,hi,f'WMV_SLOT_{slot}')+f'''@WMV_SLOT_{slot}_NEXT
0;JMP
(WMV_SLOT_{slot}_EMPTY)
@{a(lo)}
D=M
@{a(hi)}
D=D|M
@WMV_FAIL
D;JNE
(WMV_SLOT_{slot}_NEXT)
'''
    s+=f'''// Two nonzero captured generations may never be equal.
@{a(6)}
D=M
@3
D=D-A
@WMV_FRONT
D;JNE
@{a(7)}
D=M
@{a(9)}
D=D-M
@WMV_FRONT
D;JNE
@{a(8)}
D=M
@{a(10)}
D=D-M
@WMV_FAIL
D;JEQ
(WMV_FRONT)
@{a(11)}
D=M
@2
D=D-A
@WMV_PENDING
D;JNE
@{a(6)}
D=M
@WMV_FAIL
D;JNE
(WMV_PENDING)
@{a(12)}
D=M
@WMV_NO_PENDING
D;JEQ
// Pending generation equals latest nonzero assigned generation.
@{a(4)}
D=M
@{a(5)}
D=D|M
@WMV_FAIL
D;JEQ
'''+checkeq(13,4)+checkeq(14,5)+f'''
@{a(12)}
D=M-1
@WMV_TARGET_B
D;JNE
@{a(11)}
D=M
@WMV_FAIL
D;JEQ
@{a(6)}
D=M
@1
D=D&A
@WMV_FAIL
D;JNE
@WMV_OK
0;JMP
(WMV_TARGET_B)
@{a(11)}
D=M-1
@WMV_FAIL
D;JEQ
@{a(6)}
D=M
@2
D=D&A
@WMV_FAIL
D;JNE
@WMV_OK
0;JMP
(WMV_NO_PENDING)
@{a(13)}
D=M
@{a(14)}
D=D|M
@WMV_FAIL
D;JNE
(WMV_OK)
@12517
M=0
(WMV_FAIL)
@12500
A=M
0;JMP
'''
    return s

# Combined transition TEST ABI. Input old marker12501..12516 unchanged.
# 12520 return; 12521 op 0 begin,1 prepare,2 commit,3 abort,4 query pair,
# 5 invalidate,6 drop confirmed but uncaptured front,7 rebind font/front in same owner lifetime; 12522 owner,12523/24 epoch,12525 font,12526 front,
# 12527 target,12528/29 generation,12530 trusted,12531 drained,
# 12532 verified,12533 uncertain,12534 font-exact. Status12535,
# new packed marker12536..12551, scratch12552..12560.
N=12536
def na(i):return N+i
def eqaddr(a_,b_,fail='WMT_DENY'):return f'@{a_}\nD=M\n@{b_}\nD=D-M\n@{fail}\nD;JNE\n'
def eqlit(a_,v,fail='WMT_DENY'):return f'@{a_}\nD=M\n@{v}\nD=D-A\n@{fail}\nD;JNE\n'
def limaddr(a_,v,fail='WMT_DENY'):return f'@{a_}\nD=M\n@{fail}\nD;JLT\n@{v}\nD=D-A\n@{fail}\nD;JGT\n'
def mv(src,dst):return f'@{src}\nD=M\n@{dst}\nM=D\n'
def const(dst,v):
    return f'@{v}\nD=A\n@{dst}\nM=D\n'
def zero(*addr):return ''.join(f'@{x}\nM=0\n' for x in addr)
def transition_source():
    s='''(WR_MARKER_TRANSITION)
@12535
M=1
@WMT_ENTRY
D=A
@12554
M=D
@WMT_CLEAR
0;JMP
(WMT_ENTRY)
'''
    s+=eqlit(12530,1)+limaddr(12521,7)
    s+='''@12521
D=M
@WMT_BEGIN
D;JEQ
@5
D=D-A
@WMT_ACCEPT
D;JEQ
@WMT_VALIDATED
D=A
@12500
M=D
@WR_MARKER_VALIDATE
0;JMP
(WMT_VALIDATED)
@12517
D=M
@WMT_DENY
D;JNE
'''
    s+=''.join(mv(a(i),na(i)) for i in range(16))
    s+='''@12521
D=M
@3
D=D-A
@WMT_ABORT
D;JEQ
'''
    for old,new in ((1,12522),(2,12523),(3,12524)):s+=eqaddr(a(old),new)
    s+=eqlit(12531,1)
    s+='@12521\nD=M\n@7\nD=D-A\n@WMT_REBIND\nD;JEQ\n'+eqaddr(a(15),12525)
    s+='''@12521
D=M-1
@WMT_PREPARE
D;JEQ
D=D-1
@WMT_COMMIT
D;JEQ
@12521
D=M
@6
D=D-A
@WMT_DROP
D;JEQ
@WMT_PAIR
0;JMP
(WMT_BEGIN)
@12522
D=M
@WMT_DENY
D;JEQ
@12523
D=M
@12524
D=D|M
@WMT_DENY
D;JEQ
'''
    s+=limaddr(12525,1)+limaddr(12526,2)+const(na(0),0x5752)
    for old,new in ((12522,1),(12523,2),(12524,3),(12525,15),(12526,11)):s+=mv(old,na(new))
    s+='''@WMT_ACCEPT
0;JMP
(WMT_PREPARE)
'''+eqlit(a(12),0)+eqaddr(a(11),12526)+limaddr(12527,1)
    s+='''@12527
D=M
@12526
D=D-M
@WMT_DENY
D;JEQ
// Advance generation with full carry, reject wrap.
@12505
D=M+1
@12540
M=D
@WMT_PREPARE_GENERATION
D;JNE
@12506
D=M+1
@WMT_DENY
D;JEQ
@12541
M=D
(WMT_PREPARE_GENERATION)
'''
    s+=mv(na(4),na(13))+mv(na(5),na(14))
    s+=f'@12527\nD=M+1\n@{na(12)}\nM=D\n@12527\nD=M\n@WMT_PREPARE_B\nD;JNE\n'
    s+=zero(na(7),na(8))+f'@{a(6)}\nD=M\n@2\nD=D&A\n@{na(6)}\nM=D\n@WMT_ACCEPT\n0;JMP\n(WMT_PREPARE_B)\n'
    s+=zero(na(9),na(10))+f'@{a(6)}\nD=M\n@1\nD=D&A\n@{na(6)}\nM=D\n@WMT_ACCEPT\n0;JMP\n(WMT_COMMIT)\n'
    s+=eqlit(12532,1)+limaddr(12527,1)+eqaddr(12526,12527)+eqaddr(a(4),12528)+eqaddr(a(5),12529)
    s+=f'@12527\nD=M+1\n@{a(12)}\nD=D-M\n@WMT_DENY\nD;JNE\n'
    s+=mv(12527,na(11))+zero(na(12),na(13),na(14))
    s+=f'@12527\nD=M\n@WMT_COMMIT_B\nD;JNE\n'
    s+=mv(a(4),na(7))+mv(a(5),na(8))+f'@{a(6)}\nD=M\n@1\nD=D|A\n@{na(6)}\nM=D\n@WMT_ACCEPT\n0;JMP\n(WMT_COMMIT_B)\n'
    s+=mv(a(4),na(9))+mv(a(5),na(10))+f'@{a(6)}\nD=M\n@2\nD=D|A\n@{na(6)}\nM=D\n@WMT_ACCEPT\n0;JMP\n(WMT_ABORT)\n'
    s+=eqlit(12533,0)+f'@{a(12)}\nD=M\n@WMT_DENY\nD;JEQ\n'+zero(na(12),na(13),na(14))+'@WMT_ACCEPT\n0;JMP\n(WMT_REBIND)\n'+limaddr(12525,1)+mv(12525,na(15))+'(WMT_DROP)\n'+limaddr(12526,1)+mv(12526,na(11))+zero(na(6),na(7),na(8),na(9),na(10),na(12),na(13),na(14))+'@WMT_ACCEPT\n0;JMP\n(WMT_PAIR)\n'
    s+=eqlit(12534,1)+eqlit(a(12),0)+eqlit(a(6),3)+limaddr(12526,1)+eqaddr(a(11),12526)
    s+='@12526\nD=M\n@WMT_PAIR_B\nD;JNE\n'
    for tag,frontlo,fronthi,backlo,backhi in (('A',7,8,9,10),('B',9,10,7,8)):
        if tag=='B':s+='(WMT_PAIR_B)\n'
        s+=eqaddr(a(4),a(frontlo))+eqaddr(a(5),a(fronthi))
        s+=f'''@{a(backlo)}
D=M+1
@12555
M=D
@WMT_PAIR_{tag}_NO_CARRY
D;JNE
@{a(backhi)}
D=M+1
@12556
M=D
@WMT_PAIR_{tag}_COMPARE
0;JMP
(WMT_PAIR_{tag}_NO_CARRY)
@{a(backhi)}
D=M
@12556
M=D
(WMT_PAIR_{tag}_COMPARE)
'''+eqaddr(12555,a(frontlo))+eqaddr(12556,a(fronthi))+'@WMT_ACCEPT\n0;JMP\n'
    s+='''(WMT_ACCEPT)
@12535
M=0
@WMT_RETURN
0;JMP
(WMT_DENY)
@WMT_RETURN
D=A
@12554
M=D
@WMT_CLEAR
0;JMP
(WMT_CLEAR)
@12536
D=A
@12552
M=D
@16
D=A
@12553
M=D
(WMT_CLEAR_NEXT)
@12552
A=M
M=0
@12552
M=M+1
@12553
MD=M-1
@WMT_CLEAR_NEXT
D;JGT
@12554
A=M
0;JMP
(WMT_RETURN)
'''
    s+=zero(12500,12517,*range(12552,12561))+'@12520\nA=M\n0;JMP\n'
    return s
