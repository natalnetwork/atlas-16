"""BASIC1PHASE: exclusive interpreter workspace, preserve high-water only.

Separate DOS1f0-derived candidate; no reader grant or public SDK change.
BASIC owns its original full 2304..4095 line index without per-line bank
traffic. Before entry prove drained/non-authorizing services, save three
monotonic watermarks outside the index and publish one phase marker.
On the actual terminal return clear reused service words, restore the
watermarks and withdraw marker last. INPUT suspension does not release.
"""
from atlas_dos_revoke_compact import components,build as prior_build
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L,LOW_RELOCATION
from atlas_dos_file_integration import F,TVALID
from atlas_dos_owner import ACTIVE,HIGH,BUSY,LAUNCH_ARM
from atlas_dos_snapshot_integration import STATE,COUNT,GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_metadata import check_ne,clear,label,jump,move,replace_once,branch_equal
from atlas_instruction_image import sha
from build_atlas_os_overlay_candidate import partition
from hackasm import strip_line
BASE='857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047'
PHASE=9926;SAVE=tuple(range(9927,9930));INVERSE=tuple(range(9930,9933));PTR=9933
HIGH_WATERS=(L['HIGH_WATER'],F.HW,HIGH)
assert HIGH_WATERS==(3340,3546,3611)
TRAP='BP_PHASE_TRAP'

def zero(a):return f'@{a}\nD=M\n@{TRAP}\nD;JNE\n'
def drained():
    s=''.join(check_ne(a,v,TRAP) for a,v in ((20,2),(9664,4),(43,0),(44,12),(27,0),(31,2),(33,0),(189,1),('STORAGE_STATUS',1)))
    s+='@24709\nD=M\n@BP_PHASE_TRAP\nD;JGE\n@7\nD=D&A\n@BP_PHASE_TRAP\nD;JNE\n@IRQ_STATUS\nD=M\n@1\nD=D&A\n@BP_PHASE_TRAP\nD;JNE\n'
    return s

def irq(tag):
    return f'@IRQ_CTRL\nD=M\n@BP_IRQ_SAFE_{tag}\nD;JEQ\n'+check_ne('IRQ_MASK',4,TRAP)+f'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@{TRAP}\nD;JNE\n'+label('BP_IRQ_SAFE_'+tag)

def entry(graphics=False,host_recheck=False):
    s=label('BP_PHASE_ENTER')+check_ne(155,6,TRAP)+drained()+irq('ENTER')
    # Proven no outstanding/authorizing private service. Do not blanket
    # clear an unknown busy flag here. The terminal clear is permitted
    # only after we have accepted this exclusive foreground lifetime.
    fields=(PHASE,*SAVE,*INVERSE,PTR,2785,2805,3254,LOW_RELOCATION[447],STATE,COUNT,L['MOUNTED'],L['COUNT'],GATE_BUSY,F.STATE,F.HANDLE,F.OWN,F.BANK_BUSY,TVALID,3590,3598,3601,ACTIVE,BUSY,LAUNCH_ARM)
    if graphics:fields+= (3776,3792,3808,3811)
    if host_recheck:
        fields=tuple(a for a in fields if a not in (STATE,COUNT))+(3250,3251,3252,3253,EVENT,SAVE_D,SAVE_PAGE)
    s+=''.join(zero(a) for a in fields)
    if host_recheck:
        # Revoked marker4 leaves only inert STATE=4 / COUNT. Accept it
        # exclusively with exact, bounded legacy directory counts and all
        # authority words already drained. No unknown state is cleared.
        s+=f'@{STATE}\nD=M\n@BP_PHASE_EMPTY\nD;JEQ\n'+check_ne(STATE,4,TRAP)
        s+=branch_equal(COUNT,47,TRAP)+branch_equal(COUNT,245,TRAP)
        s+=f'@{COUNT}\nD=M\n@{TRAP}\nD;JLT\n@256\nD=D-A\n@{TRAP}\nD;JGT\n'+clear(STATE,COUNT)+jump('BP_PHASE_REVOKED')
        s+=label('BP_PHASE_EMPTY')+zero(COUNT)+label('BP_PHASE_REVOKED')
    for a,b,c in zip(HIGH_WATERS,SAVE,INVERSE):s+=f'@{a}\nD=M\n@{b}\nM=D\nD=!D\n@{c}\nM=D\n'
    return s+f'@{PHASE}\n(BP_PHASE_ACQUIRE_STORE)\nM=1\n'

def release():
    s=label('BP_PHASE_RELEASE')+check_ne(PHASE,1,TRAP)
    s+='@155\nD=M\n@6\nD=D-A\n@BP_PHASE_RETURN_STATE\nD;JEQ\n@13\nD=D-A\n@BP_PHASE_TRAP\nD;JNE\n(BP_PHASE_RETURN_STATE)\n'
    s+=drained()+irq('RELEASE')
    for a,b in zip(SAVE,INVERSE):s+=f'@{a}\nD=M\n@{b}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n'
    # Scratch overwritten by the authorized line index is not evidence
    # of outstanding service. Clear the complete private candidate span
    # plus future capture-only receipt span, but not legacy sector words.
    s+='@3839\nD=A\n@9933\nM=D\n(BP_PHASE_CLEAR_LOOP)\n@9933\nA=M\n(BP_PHASE_CLEAR_STORE)\nM=0\n@9933\nMD=M-1\n@3200\nD=D-A\n@BP_PHASE_CLEAR_LOOP\nD;JGE\n'
    s+=move(SAVE,HIGH_WATERS)+clear(*SAVE,*INVERSE,PTR)+f'@{PHASE}\n(BP_PHASE_RELEASE_STORE)\nM=0\n'
    return s

def protect_components(h,c,p,m,*,graphics=False,host_recheck=False):
    # Used only by explicit isolated candidates whose exact predecessor
    # is verified by their image builder.
    for section in (h,c,p,m):
        for line in section.splitlines():
            t=strip_line(line)
            if t.startswith('@') and t[1:].isdigit() and PHASE<=int(t[1:])<=PTR:raise ValueError('phase scratch collision '+t)
    # Exact actual BASIC branch only, not editor OPEN which shares unpack.
    needle=label('SB_EXECUTE')+'@9664\nD=M\n@8\nD=D-A\n@EDITOR_OPEN_NORMALIZE\nD;JEQ\n'
    h=replace_once(h,needle,needle+entry(graphics,host_recheck))
    needle=label('SB_EXEC_RETURN')+'@4482\nD=M\n@12\nD=D-A\n@SBI_SUSPENDED\nD;JEQ\n'
    h=replace_once(h,needle,needle+release())
    # Suspension keeps saved watermarks and the exclusive marker intact.
    # Check before prompt dispatch or actual resume/cancel. Ordinary
    # shell/GUI key polling does not execute this extra test.
    for k in ('SBI_SUSPENDED','SHELL_BASIC_INPUT_STEP','SBI_VALIDATE'):
        a=label(k);guard=check_ne(PHASE,1,TRAP)
        if k=='SHELL_BASIC_INPUT_STEP':
            guard+=''.join(check_ne(r,v,TRAP) for r,v in ((43,0),(44,12),(27,0),(33,0),(31,2),('STORAGE_STATUS',1)))
        else:guard+=drained()
        h=replace_once(h,a,a+guard)
    # Exact FS_STEP idle path is unchanged. The speculative read of
    # F.STATE cannot cause an action: both branches reach CONSOLE_STEP
    # with 43=0/44=12. Before anything that consumes an actual request or
    # old wait, require no BASIC lifetime. This keeps hot idle exact.
    a='@27\nD=M\n@FS_STEP\nD;JEQ\n// Invalidate any previous published sector before consuming a new request.\n'
    h=replace_once(h,a,a+zero(PHASE))
    # Fold the phase guard into the existing ordinary no-overlap poll.
    # With both zero we take the original fast path in six instructions
    # instead of eight; the rare overlapping-command path rechecks phase
    # before its existing command discard. No state is touched on denial.
    a=label('SECTOR_ACTIVE')+'// No implicit queue/replay, and no caller mutation of the in-flight LBA.\n@27\nD=M\n@SECTOR_CHECK_LIMIT\nD;JEQ\n'
    h=replace_once(h,a,label('SECTOR_ACTIVE')+f'@{PHASE}\nD=M\n@27\nD=D|M\n@SECTOR_CHECK_LIMIT\nD;JEQ\n'+zero(PHASE))
    # Busy sector waits are genuine no-op polling. Guard only the
    # terminal (non-busy) wait before inspecting data or error state.
    for k in ('DIR_WAIT','FS_WAIT','FILE_READ_WAIT'):
        a=label(k)+'@43\nM=0\n@27\nD=M\n@CONSOLE_STEP\nD;JNE\n@31\nD=M\nD=D-1\n@CONSOLE_STEP\nD;JEQ\n'
        h=replace_once(h,a,a+zero(PHASE)+'@31\nD=M\nD=D-1\n')
    a='@43\nD=M\n@CONSOLE_STEP\nD;JEQ\n@91\nM=D\n'
    h=replace_once(h,a,a.replace('@91\nM=D\n',zero(PHASE)+'@43\nD=M\n@91\nM=D\n'))
    # Cold service entries cannot consume the BASIC-owned index.
    for k in ('DOS1D_ENTER','DOS_OWNER_REVOKE','GFX_REUSE_ENTER'):
        a=label(k);c=replace_once(c,a,a+zero(PHASE))
    a=label('GFX_CURSOR_INIT')
    if c.count(a)==1:c=replace_once(c,a,a+zero(PHASE))
    else:h=replace_once(h,a,a+zero(PHASE))
    h=replace_once(h,label('DOS1D_COLD_DONE'),label('BP_PHASE_COLD_CLEAR')+clear(*range(PHASE,PTR+1))+label('DOS1D_COLD_DONE'))
    if graphics:
        for k in ('DC_CALL_CAPTURE','DC_CALL_COMMIT'):
            a=label(k);c=replace_once(c,a,a+zero(PHASE))
    c+=label(TRAP)+jump(TRAP) # no clearing unknown state on rejection
    return h,c,p,m

def build(source):
    old,*_=prior_build(source)
    if sha(old)!=BASE:raise ValueError('unreviewed DOS1f0 predecessor')
    h,c,p,m=protect_components(*components(source))
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
