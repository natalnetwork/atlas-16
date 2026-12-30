"""DOS1f4b2b isolated native owner-bound publication after exact app proof.

Only this explicit profile admits marker6; the trusted host supplies it
at the actual initial state14 boundary. No public SYS/file API.
"""
from atlas_dos_metadata import check_ne,clear,label,branch_equal,replace_once,jump,move
from atlas_dos_snapshot_reader import ready_check,header_check
from atlas_dos_file_integration import file_ready,F,TVALID
from atlas_dos_snapshot_integration import event_test,STATE,COUNT,SAVE_D,GATE_BUSY,EVENT,SAVE_PAGE,relocate
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L,lease_check
from atlas_dos_owner import ACTIVE,HIGH
from hackasm import strip_line
AUTH_OWNER,REQUEST_OWNER,AUTH_MODE=3527,3528,3529
REQUEST_MARKER=6
EVENT_ID=11

# This gate is cold; all metadata/owner checks happen before the bank
# scan and again before publication. The immutable-media host proof is
# distinct; native code only sees its designated bounded request words.
def preconditions(tag):
    s=header_check()+relocate(lease_check()).replace(check_ne(3254,1,'META_CORRUPT'),check_ne(3254,REQUEST_MARKER,'META_CORRUPT'))
    for addr,val in ((STATE,4),(L['MOUNTED'],0),(L['COUNT'],0),(155,14),(44,12),(189,1),(43,0),(27,0),(33,0),(31,2),(92,1),('STORAGE_STATUS',1),(F.STATE,0),(F.HANDLE,0),(F.OWN,0),(F.BANK_BUSY,0),(TVALID,0),(AUTH_OWNER,0),(AUTH_MODE,0),(3615,0),(3614,0),(2785,1),(9926,0),(GATE_BUSY,1),(EVENT,EVENT_ID),(3277,0)):
        s+=check_ne(addr,val,'META_CORRUPT')
    s+='@3250\nD=M\n@3251\nD=D|M\n@3252\nD=D|M\n@3253\nD=D|M\n@META_CORRUPT\nD;JEQ\n'
    s+=f'@{REQUEST_OWNER}\nD=M\n@META_CORRUPT\nD;JEQ\n'+branch_equal(REQUEST_OWNER,ACTIVE,'META_CORRUPT')+branch_equal(REQUEST_OWNER,HIGH,'META_CORRUPT')+branch_equal(2802,2805,'META_CORRUPT')
    s+=f'@2805\nD=M-1\n@APP_NATIVE_TEXT_{tag}\nD;JEQ\nD=D-1\n@META_CORRUPT\nD;JNE\n'+check_ne(9664,3,'META_CORRUPT')+jump('APP_NATIVE_MODE_'+tag)+label('APP_NATIVE_TEXT_'+tag)+check_ne(9664,1,'META_CORRUPT')+label('APP_NATIVE_MODE_'+tag)
    s+='@131\nD=M\n@META_CORRUPT\nD;JLT\n@28\nD=D-A\n@META_CORRUPT\nD;JLT\n@131\nD=M\n@4096\nD=D-A\n@META_CORRUPT\nD;JGT\n'
    s+=branch_equal(COUNT,245,'META_CORRUPT')+branch_equal(COUNT,47,'META_CORRUPT')+'@3522\nD=M\n@META_CORRUPT\nD;JLE\n@256\nD=D-A\n@META_CORRUPT\nD;JGT\n'
    return s

def bind(trap):
    return f'@{AUTH_OWNER}\nD=M\n@{trap}\nD;JEQ\n'+branch_equal(AUTH_OWNER,ACTIVE,trap)+branch_equal(AUTH_MODE,2805,trap)

def extend(h,c,p,m,wide):
    from atlas_dos_native_check import page_check,preconditions as prior_preconditions
    for body in (h,c,p,m,wide):
        for line in body.splitlines():
            if strip_line(line) in ('@3527','@3528','@3529'):raise ValueError('owner publication scratch collision')
    # BASIC phase acquisition checks the three new private shared words;
    # the existing complete terminal sweep already covers them.
    h=replace_once(h,label('BP_PHASE_ENTER'),label('BP_PHASE_ENTER')+''.join(f'@{a}\nD=M\n@BP_PHASE_TRAP\nD;JNE\n' for a in (AUTH_OWNER,REQUEST_OWNER,AUTH_MODE)))
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear(AUTH_OWNER,REQUEST_OWNER,AUTH_MODE)+label('DOS1D_COLD_DONE'))
    # A mode-switch attempt invalidates a mode-scoped native lease even
    # if it later returns to its former mode; no new request is inferred.
    h=replace_once(h,label('SHELL_APP_TOGGLE'),label('SHELL_APP_TOGGLE')+f'@{F.STATE}\nD=M-1\n@DOS_OWNER_TRAP\nD;JEQ\n@{F.BANK_BUSY}\nD=M\n@DOS_OWNER_TRAP\nD;JNE\n'+clear(3254))
    render=label('SHELL_APP_RENDER_OK')+'@14\nD=A\n@155\nM=D\n'+jump('KEY_POLL')
    h=replace_once(h,render,render.replace('@KEY_POLL\n','@DOS1D_APP_BOUNDARY\n'))
    # Event11 shares the exact event9 restore/return path, whose fixed
    # continuation is KEY_POLL. Host tracks their separate transactions.
    c=replace_once(c,event_test(10,'DOS1D_RESUME_RECHECK')+jump('DOS1D_FATAL'),event_test(10,'DOS1D_RESUME_RECHECK')+event_test(EVENT_ID,'DOS1D_RESUME_PUBLISH')+jump('DOS1D_FATAL'))
    p=replace_once(p,event_test(10,'DOS1D_RECHECK_CHECK')+jump('DOS1D_FATAL'),event_test(10,'DOS1D_RECHECK_CHECK')+event_test(EVENT_ID,'DOS1D_APP_CHECK')+jump('DOS1D_FATAL'))
    c+=label('DOS1D_APP_BOUNDARY')+f'@3254\nD=M\n@{REQUEST_MARKER}\nD=D-A\n@KEY_POLL\nD;JNE\n@{SAVE_D}\nM=D\n@{GATE_BUSY}\nD=M\n@DOS1D_FATAL\nD;JNE\n@{EVENT_ID}\nD=A\n@{EVENT}\nM=D\n'+jump('DOS1D_ENTER')
    # Full reread of the protected record bank under the existing
    # validated selector/restore, with exact CRC and bounded count.
    body=page_check();assert body.count(prior_preconditions())==2
    body=body.replace(prior_preconditions(),preconditions('FIRST'),1).replace(prior_preconditions(),preconditions('LAST'),1)
    body=body.replace('PUBLISH','APP').replace('@SNAP_CRC\n','@WIDE_CHECK_CRC\n')
    body=replace_once(body,'@4\nD=A\n@3254\nM=D\n@3521\nM=D\n'+jump('DOS1D_RETURN'),move([REQUEST_OWNER,2805,COUNT],[AUTH_OWNER,AUTH_MODE,L['COUNT']])+clear(REQUEST_OWNER)+'@3341\nM=1\n@3254\nM=1\n@2\nD=A\n@3521\nM=D\n'+jump('DOS1D_FROM_WIDE_CHECK'))
    wide+=body
    # Bind every existing readiness check to the owner and committed
    # mode. Existing owner_check / FIFO and pending-HAL guards remain.
    assert p.count(ready_check())==8 and p.count(file_ready())==9
    p=p.replace(ready_check(),ready_check()+bind('META_CORRUPT')).replace(file_ready(),file_ready()+bind('DATA_CORRUPT'))
    # Normal owner teardown retains inert state4 (no grant) but tears
    # down a granted or pending app publication, never an active HAL.
    old='D=0\n'+label('DOS_REVOKE_SHARED')
    revoke=f'@{AUTH_OWNER}\nD=M\n@{REQUEST_OWNER}\nD=D|M\n@APP_GRANT_NO_REVOKE\nD;JEQ\nD=0\n'+label('APP_GRANT_CLEAR_SHARED')+clear(AUTH_OWNER,REQUEST_OWNER,AUTH_MODE,STATE,COUNT,L['MOUNTED'],L['COUNT'],*range(3250,3255))+'@DOS_OWNER_STOP\nD;JNE\n'+label('APP_GRANT_NO_REVOKE')
    c=replace_once(c,old,revoke+old)
    # Failure invalidates authority without destroying an outstanding
    # device request. The inherited trap logic still retains pending HAL.
    c=replace_once(c,label('DOS1D_FATAL'),label('DOS1D_FATAL')+clear(AUTH_OWNER,REQUEST_OWNER,AUTH_MODE,3254))
    # Preserve the inherited trap's exact result/active invalidation,
    # then share the authority-only clear; D=1 selects fail-stop.
    trap_tail=label('DOS_OWNER_STOP')+jump('DOS_OWNER_STOP')
    c=replace_once(c,trap_tail,'D=1\n'+jump('APP_GRANT_CLEAR_SHARED')+trap_tail)
    for tag in ('META_CORRUPT','DATA_CORRUPT'):
        # The existing event1 uses META_CORRUPT to clear stale native
        # state during a newly armed MOUNT. Its marker2 must survive.
        # Withdraw only this profile's live grant/request markers here.
        mark=f'APP_{tag}_MARK';done=f'APP_{tag}_DONE'
        retire=f'@3254\nD=M-1\n@{mark}\nD;JEQ\n@5\nD=D-A\n@{done}\nD;JNE\n'+label(mark)+clear(3254)+label(done)+clear(AUTH_OWNER,REQUEST_OWNER,AUTH_MODE)
        p=replace_once(p,label(tag),label(tag)+retire)
    return h,c,p,m,wide

def build(source):
    from atlas_dos_native_check import build as native
    return native(source,profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True)
