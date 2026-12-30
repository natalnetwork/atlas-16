"""DOS1e: real ATX3 lifecycle owner and stamped private DOS gate.

No public SYS entry or real media lease. Only the linked scheduler
issues an owner; direct fixture gate requests cannot choose their
owner. Pending FILE teardown fail-stops without dropping the HAL.
"""
from atlas_writer_reuse import components as prior_components
from atlas_dos_metadata import clear,label,jump,move,branch_equal,replace_once,check_ne
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L
from atlas_dos_snapshot_reader import SLOTS,clear_results,OUT as QOUT,status
from atlas_dos_file_integration import F,clear_ticket,clear_file,file_status,file_ready,INPUT_META
from atlas_dos_snapshot_integration import GATE_BUSY
from build_atlas_os_overlay_candidate import partition
from hackasm import strip_line

ACTIVE,HIGH,RET,SAVE_D,BUSY,LAUNCH_ARM=range(3610,3616)
SCRATCH=range(ACTIVE,LAUNCH_ARM+1)
TRAP='DOS_OWNER_TRAP'
# All are fixed common labels in the actual native ATX3/shell lifecycle.
HOOKS=(('SHELL_APP_BEGIN','BEGIN'),('SHELL_APP_RESTORE','RESTORE'),
       ('SHELL_APP_ERROR','ERROR'),('SHELL_APP_QUARANTINE','QUARANTINE'),
       ('FS_HEADER_BEGIN','MOUNT'),('FAIL','FAIL'))

def hook(kind):
    return f'@{SAVE_D}\nM=D\n@DOS_OWNER_AFTER_{kind}\nD=A\n@{RET}\nM=D\n'+jump('DOS_OWNER_REVOKE')+label('DOS_OWNER_AFTER_'+kind)

def owner_common():
    # The caller saved D and a fixed common continuation. Never tear
    # down a running file stage or silently cancel a HAL request.
    s=label('DOS_OWNER_REVOKE')+check_ne(BUSY,0,TRAP)+f'@{BUSY}\nM=1\n'+clear(ACTIVE,LAUNCH_ARM)
    s+=f'@{F.STATE}\nD=M-1\n@{TRAP}\nD;JEQ\n'+check_ne(GATE_BUSY,0,TRAP)+check_ne(F.BANK_BUSY,0,TRAP)
    # Retain exact mount snapshot and both token high-water marks.
    # Clear all validity, result, raw ticket/extent and private owner words.
    s+=clear(*SLOTS)+clear_results()+clear_ticket()+clear_file()+clear(L['OWNER'],F.OWNER)
    for _,kind in HOOKS:
        s+=f'@{RET}\nD=M\n@DOS_OWNER_AFTER_{kind}\nD=D-A\n@DOS_OWNER_RESUME_{kind}\nD;JEQ\n'
    s+=jump(TRAP)
    for _,kind in HOOKS:
        s+=label('DOS_OWNER_RESUME_'+kind)+clear(BUSY,RET)+f'@{SAVE_D}\nD=M\nM=0\n'+jump('DOS_OWNER_AFTER_'+kind)
    # The trap does not drop F.STATE, active HAL words or selector.
    # Private output status/completed ticket is revoked and no guest resumes.
    s+=label(TRAP)+clear(ACTIVE,LAUNCH_ARM,TICKET_VALID,QOUT,F.OUT)+label('DOS_OWNER_STOP')+jump('DOS_OWNER_STOP')
    return s

TICKET_VALID=3577

def issue():
    # Actual checked START_MODE reached after validated executable and
    # rendering mode. Exhaustion denies future DOS ownership, not legacy
    # applications; no wrap. Active is published last.
    return check_ne(LAUNCH_ARM,1,TRAP)+clear(LAUNCH_ARM)+check_ne(ACTIVE,0,TRAP)+check_ne(BUSY,0,TRAP)+check_ne(2785,1,TRAP)+f'''@2802
D=M
@1
D=D-A
@DOS_OWNER_MODE_OK
D;JEQ
@1
D=D-A
@{TRAP}
D;JNE
(DOS_OWNER_MODE_OK)
@{HIGH}
D=M+1
@DOS_OWNER_ISSUE_DONE
D;JEQ
@{HIGH}
M=D
@{ACTIVE}
M=D
(DOS_OWNER_ISSUE_DONE)
'''

def owner_check(denied,ok):
    # This first slice admits only live key-wait application phase. No
    # START-handler SYS or raw fixture-request owner authorization.
    return f'''@{ACTIVE}
D=M
@{denied}
D;JEQ
@{HIGH}
D=D-M
@{TRAP}
D;JNE
'''+check_ne(LAUNCH_ARM,0,TRAP)+check_ne(155,14,denied)+check_ne(2785,1,denied)+f'''@2805
D=M
@1
D=D-A
@{ok}
D;JEQ
@1
D=D-A
@{denied}
D;JNE
({ok})
'''

def after_check(owner,ok):
    return owner_check(TRAP,ok)+branch_equal(ACTIVE,owner,TRAP)

def components(source):
    h,c,p,m=prior_components(source)
    for body in (h,c,p,m):
        for line in body.splitlines():
            tok=strip_line(line)
            if tok.startswith('@') and tok[1:].isdigit() and int(tok[1:]) in SCRATCH:
                raise ValueError('owner scratch collision '+tok)
    # GFX1e's exact dependency pin checks ran above, owner hooks are
    # explicit after that. No renderer/VM body is altered.
    for entry,kind in HOOKS:
        h=replace_once(h,label(entry),label(entry)+hook(kind))
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear(*SCRATCH)+label('DOS1D_COLD_DONE'))
    loader=label('SHELL_APP_LOADED')+'@2785\nD=M\nD=D-1\n@SHELL_APP_ERROR\nD;JNE\n'
    h=replace_once(h,loader,loader+F.setv(LAUNCH_ARM,1))
    h=replace_once(h,label('SHELL_FONT_REQUIRED'),label('SHELL_FONT_REQUIRED')+clear(LAUNCH_ARM))
    if h.count('@SHELL_APP_START_MODE\n')!=1 or h.count('@SHELL_APP_LOADED\nD=A\n@2784\nM=D\n@ATX3_LOAD\n0;JMP\n')!=1:
        raise ValueError('owner issuance lifecycle call site drift')
    h=replace_once(h,label('SHELL_APP_START_MODE'),label('SHELL_APP_START_MODE')+issue())
    # Existing gate fatal also withdraws owner, never allocates.
    c=replace_once(c,label('DOS1D_FATAL'),label('DOS1D_FATAL')+clear(ACTIVE,LAUNCH_ARM)+f'@{F.STATE}\nD=M-1\n@{TRAP}\nD;JEQ\n')
    c+=owner_common()
    # Existing QUERY first revokes ticket and reports BUSY for pending
    # file. The owner is now stamped only on nonpending query, and
    # never derived from arguments. Explicit teardown OP4 is reserved.
    p=replace_once(p,label('DOS1D_QUERY_IDLE'),label('DOS1D_QUERY_IDLE')+
        owner_check('OWNER_QUERY_DENY','OWNER_QUERY_LIVE')+
        move([ACTIVE],[L['OWNER']])+check_ne(L['OP'],4,'OWNER_QUERY_TYPED')+status(F.BAD_REQUEST)+label('OWNER_QUERY_TYPED'))
    p=replace_once(p,label('DOS1D_NO_MOUNT'),label('OWNER_QUERY_DENY')+status(F.BAD_HANDLE)+label('DOS1D_NO_MOUNT'))
    p=replace_once(p,label('DOS1D_AFTER_DOS'),label('DOS1D_AFTER_DOS')+after_check(L['OWNER'],'OWNER_QUERY_RECHECK'))
    p=replace_once(p,label('DOS1D_MATCH_DONE'),label('DOS1D_MATCH_DONE')+after_check(L['OWNER'],'OWNER_MATCH_RECHECK'))
    # FILE OPEN/FETCH/CLOSE are stamped from the same live owner.
    # Pending RESUME remains a private fixture supervisor operation.
    # A changed/invalid owner in a pending transfer traps instead of
    # discarding the outstanding HAL state. No public dispatcher yet.
    p=replace_once(p,label('DOS1D_FILE'),label('DOS1D_FILE')+
        owner_check('OWNER_FILE_DENY','OWNER_FILE_LIVE')+move([ACTIVE],[F.OWNER])+
        check_ne(F.STATE,1,'OWNER_FILE_IDLE')+branch_equal(ACTIVE,F.OWN,TRAP)+label('OWNER_FILE_IDLE'))
    p=replace_once(p,label('FILE_BAD_TICKET'),label('OWNER_FILE_DENY')+
        check_ne(F.STATE,1,'OWNER_FILE_DENY_IDLE')+jump(TRAP)+label('OWNER_FILE_DENY_IDLE')+
        check_ne(F.STATE,0,'OWNER_FILE_DENY_RESULT')+clear(*INPUT_META)+label('OWNER_FILE_DENY_RESULT')+
        clear(*range(F.OUT,F.OUT+5))+clear_ticket()+file_status(F.BAD_HANDLE)+label('FILE_BAD_TICKET'))
    p=replace_once(p,label('FILE_MATCH_DONE'),label('FILE_MATCH_DONE')+after_check(F.OWNER,'OWNER_FILE_MATCH_RECHECK'))
    # Revalidate the live owner at each file-ready checkpoint. The
    # actual staging state is protected; timer ISR never changes it.
    raw=file_ready();n=p.count(raw)
    assert n>=4
    parts=p.split(raw)
    p=parts[0]+''.join(raw+after_check(F.OWN,'OWNER_FILE_READY_'+str(i))+s for i,s in enumerate(parts[1:]))
    return h,c,p,m

def build(source):
    h,c,p,m=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
