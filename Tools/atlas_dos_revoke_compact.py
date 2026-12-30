"""DOS1f0: exact sparse private-word cleanup sharing in common ROM."""
from atlas_dos_owner import (components as prior_components,build as prior_build,
    HOOKS,ACTIVE,LAUNCH_ARM,BUSY,RET,SAVE_D,TRAP)
from atlas_dos_metadata import clear,label,jump,replace_once,check_ne
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L
from atlas_dos_snapshot_reader import SLOTS,clear_results
from atlas_dos_snapshot_integration import STATE,COUNT,GATE_BUSY
from atlas_dos_file_integration import F,clear_ticket,clear_file,revoke_all
from build_atlas_os_overlay_candidate import partition
from atlas_instruction_image import sha

SHARED='DOS_REVOKE_SHARED'
BASE_SHA='fde971e96693abf092189c1426e01f9b2ab58d79c1e3c78c9383fd7a24403cc9'

def components(source):
    h,c,p,m=prior_components(source)
    shared=clear(*SLOTS)+clear_results()+clear_ticket()+clear_file()
    mount=clear(STATE,COUNT,L['MOUNTED'],L['COUNT'])
    assert revoke_all()==mount+shared
    words=shared.splitlines()
    if (len(words)!=106 or any(not x.startswith('@') or not x[1:].isdigit() or
        not 3200<=int(x[1:])<=3577 or op!='M=0' for x,op in zip(words[::2],words[1::2]))
        or len(set(words[::2]))!=53):raise ValueError('cleanup shared zero-write proof drift')
    if any(SHARED in body for body in (h,c,p,m)):raise ValueError('cleanup shared label collision')
    # The unchanged linked timer handler preserves A/D/PC at IRQ return
    # and touches only timer state/MMIO, not protected DOS owner RAM.
    timer='''(TIMER_ISR)
@21
MD=M+1
@TIMER_NO_CARRY
D;JNE
@22
M=M+1
(TIMER_NO_CARRY)
@TMR_STATUS
M=1
@4
D=A
@IRQ_ACK
M=D
@IRQ_RETURN
M=1
'''
    if h.count(timer)!=1:raise ValueError('cleanup timer ISR drift')
    # FAIL can reach its continuation only via the owner hook and the
    # validated common resume dispatch. No other references are permitted.
    allowed=('@DOS_OWNER_AFTER_FAIL\nD=A\n@'+str(RET)+'\nM=D\n',
             '@DOS_OWNER_AFTER_FAIL\nD=D-A\n@DOS_OWNER_RESUME_FAIL\nD;JEQ\n',
             jump('DOS_OWNER_AFTER_FAIL'))
    combined=h+c+p+m
    if combined.count('@DOS_OWNER_AFTER_FAIL\n')!=3 or any(combined.count(x)!=1 for x in allowed):
        raise ValueError('cleanup FAIL continuation provenance drift')
    prefix=label('DOS_OWNER_AFTER_FAIL')+clear(3590)
    h=replace_once(h,prefix+revoke_all(),prefix+mount)
    # Retain exact nonpending fatal precondition and all distinct writes.
    # D=1 selects terminal trap after identical private zero writes.
    f=label('DOS1D_FATAL')+clear(ACTIVE,LAUNCH_ARM)+f'@{F.STATE}\nD=M-1\n@{TRAP}\nD;JEQ\n'
    c=replace_once(c,f+mount+shared+label('DOS1D_TRAP'),
                   f+mount+'D=1\n'+jump(SHARED)+label('DOS1D_TRAP'))
    # Normal owner gate still disarms owner, verifies no pending HAL and
    # checks busy flags BEFORE touching the shared sparse words. D=0
    # selects normal dispatch; shared body cannot modify D.
    old=label('DOS_OWNER_REVOKE')+check_ne(BUSY,0,TRAP)+f'@{BUSY}\nM=1\n'+clear(ACTIVE,LAUNCH_ARM)+f'@{F.STATE}\nD=M-1\n@{TRAP}\nD;JEQ\n'+check_ne(GATE_BUSY,0,TRAP)+check_ne(F.BANK_BUSY,0,TRAP)
    c=replace_once(c,old+shared+clear(L['OWNER'],F.OWNER),
                   old+'D=0\n'+label(SHARED)+shared+'@DOS1D_TRAP\nD;JNE\n'+clear(L['OWNER'],F.OWNER))
    return h,c,p,m

def build(source):
    base,_,_,_,_=prior_build(source)
    if sha(base)!=BASE_SHA:raise ValueError('cleanup predecessor image drift')
    h,c,p,m=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
