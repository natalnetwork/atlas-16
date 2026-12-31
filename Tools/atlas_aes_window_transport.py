"""AES2c: isolated transactional dual-bank Window descriptor transport.

Uses verified native AES2b core with private status and fixed return.
Authority is protected bank220/221; local object table is scratch.
"""
import hashlib
from atlas_aes_window_drag import source as core,rd,st,cv,mov,lab,j,replace
WP=16384;A=220;B=221;W=28672

def select(addr,protected,fail='AWT_FAIL'):
    # addr is private local holding intended unprotected bank number.
    s=rd(addr)
    if protected:s+='@16384\nD=D+A\n'
    s+=st(158)+st('BANK_CTRL')+rd('BANK_CTRL')+'@158\nD=D-M\n'+j(fail,'D;JNE')
    return s
def restore(ret):
    return f'@{ret}\nD=A\n'+st(159)+j('AWT_RESTORE')
def set_bank(activeaddr):
    return rd(activeaddr)+'@220\nD=D+A\n'+st(151)
def advance(a):return f'@{a}\nM=M+1\n'
def setup_copy(local,win,count):
    return cv(152,win)+cv(153,local)+cv(154,count)
def source():
    s=core()
    assert hashlib.sha256(s.encode()).hexdigest()=="cf0cda7121ad512b2bb9408c0ade374f4e098774032879bebdb5cd16ec791893","AES2b native input drift"
    # Actual public status remains busy until transport commit. Core only
    # publishes into private result status, and returns to a fixed adapter.
    assert s.count('@41\n')==3
    s=s.replace('@41\n','@160\n')
    assert s.count(j('RETURN'))==2
    s=s.replace(j('RETURN'),j('AWT_CORE_RETURN'))
    p='// AES2c isolated protected dual snapshot transport, not production allocation.\n'
    p+=lab('AES_WINDOW_BANK_INIT')+'@41\nM=0\n'+rd(148)+j('AWT_DENY','D;JNE')+f'@AWT_INIT_SAVED\nD=A\n'+st(159)+j('AWT_SAVE')
    p+=lab('AWT_INIT_SAVED')+cv(151,220)+select(151,False)+cv(152,W)+cv(154,67)
    p+=lab('AWT_ZERO')+'@152\nA=M\nM=0\n'+advance(152)+'@154\nMD=M-1\n'+j('AWT_ZERO','D;JGT')
    p+=select(151,True)+cv(152,W)+cv(154,67)+lab('AWT_ZERO_VERIFY')+'@152\nA=M\nD=M\n'+j('AWT_FAIL','D;JNE')+advance(152)+'@154\nMD=M-1\n'+j('AWT_ZERO_VERIFY','D;JGT')
    p+=restore('AWT_INIT_READY')+lab('AWT_INIT_READY')+cv(152,64)+cv(154,16)+lab('AWT_INIT_CAPTURE')+'@152\nA=M\nM=0\n'+advance(152)+'@154\nMD=M-1\n'+j('AWT_INIT_CAPTURE','D;JGT')+cv(149,0)+cv(148,1)+cv(160,1)+j('AWT_EMPTY_RESULT')
    p+=lab('AES_WINDOW_BANK_CALL')+'@41\nM=0\n'+rd(148)+'@1\nD=D-A\n'+j('AWT_DENY','D;JNE')+rd(149)+j('AWT_DENY','D;JLT')+'@1\nD=D-A\n'+j('AWT_DENY','D;JGT')
    p+=f'@AWT_LOAD_BEGIN\nD=A\n'+st(159)+j('AWT_SAVE')+lab('AWT_LOAD_BEGIN')+set_bank(149)+select(151,True)+setup_copy(512,W,64)+cv(155,0)
    p+=lab('AWT_LOAD_LOOP')+'@152\nA=M\nD=M\n@153\nA=M\nM=D\n@155\nM=D+M\n'+advance(152)+advance(153)+'@154\nMD=M-1\n'+j('AWT_LOAD_LOOP','D;JGT')
    for local in (60,61):p+='@152\nA=M\nD=M\n'+st(local)+'@155\nM=D+M\n'+advance(152)
    p+='@152\nA=M\nD=M\n@155\nD=D-M\n'+j('AWT_FAIL','D;JNE')+restore('AWT_EXECUTE')+lab('AWT_EXECUTE')+j('AES_WINDOW_CALL')
    p+=lab('AWT_CORE_RETURN')+rd(160)+'@1\nD=D-A\n'+j('AWT_RESULT','D;JNE')
    for op in (1,2,6,7):p+=rd(32)+f'@{op}\nD=D-A\n'+j('AWT_COMMIT','D;JEQ')
    for op in (4,5,8,11):p+=rd(32)+f'@{op}\nD=D-A\n'+j('AWT_MAY_COMMIT','D;JEQ')
    p+=j('AWT_RESULT')+lab('AWT_MAY_COMMIT')+rd(49)+'@40\nD=D-M\n'+j('AWT_RESULT','D;JEQ')+j('AWT_COMMIT')
    # Write a complete inactive image, never write authoritative bank.
    p+=lab('AWT_COMMIT')+rd(149)+'@1\nD=A-D\n'+st(157)+set_bank(157)+select(151,False)+setup_copy(512,W,64)+cv(155,0)
    p+=lab('AWT_WRITE_LOOP')+'@153\nA=M\nD=M\n@152\nA=M\nM=D\n@155\nM=D+M\n'+advance(152)+advance(153)+'@154\nMD=M-1\n'+j('AWT_WRITE_LOOP','D;JGT')
    for local in (60,61):p+=rd(local)+'@152\nA=M\nM=D\n@155\nM=D+M\n'+advance(152)
    p+=rd(155)+'@152\nA=M\nM=D\n'+select(151,True)+setup_copy(512,W,64)
    p+=lab('AWT_VERIFY_LOOP')+'@153\nA=M\nD=M\n@152\nA=M\nD=D-M\n'+j('AWT_FAIL','D;JNE')+advance(152)+advance(153)+'@154\nMD=M-1\n'+j('AWT_VERIFY_LOOP','D;JGT')
    for local in (60,61,155):p+=rd(local)+'@152\nA=M\nD=D-M\n'+j('AWT_FAIL','D;JNE')+advance(152)
    p+=restore('AWT_PUBLISH')+lab('AWT_PUBLISH')+mov(157,149)+j('AWT_RESULT')
    # Reject prior selectors that alias either private bank; no request yet.
    p+=lab('AWT_SAVE')+rd('BANK_CTRL')+j('AWT_DENY','D;JLT')+st(150)+'@16383\nD=D&A\n@220\nD=D-A\n'+j('AWT_DENY','D;JEQ')+'D=D-1\n'+j('AWT_DENY','D;JEQ')+'@159\nA=M\n0;JMP\n'
    p+=lab('AWT_RESTORE')+rd(150)+st('BANK_CTRL')+rd('BANK_CTRL')+'@150\nD=D-M\n'+j('AWT_TRAP','D;JNE')+'@159\nA=M\n0;JMP\n'
    p+=lab('AWT_FAIL')+cv(148,2)+restore('AWT_DENY')
    p+=lab('AWT_DENY')+cv(160,8)+j('AWT_EMPTY_RESULT')
    p+=lab('AWT_EMPTY_RESULT')+cv(152,42)+cv(154,18)+lab('AWT_CLEAR_OUTPUT')+'@152\nA=M\nM=0\n'+advance(152)+'@154\nMD=M-1\n'+j('AWT_CLEAR_OUTPUT','D;JGT')
    p+=lab('AWT_RESULT')+mov(160,41)+j('RETURN')
    p+=lab('AWT_TRAP')+cv(148,2)+cv(41,9)+lab('AWT_HALT')+j('AWT_HALT')
    return s+p
