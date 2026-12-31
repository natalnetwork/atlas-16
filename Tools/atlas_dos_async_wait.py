"""Opt-in protected native pending continuation over exact DOS2l ROM.
Private candidate only, no public SYS or scheduler integration."""
from atlas_dos_metadata import label,jump,move,branch_equal,check_ne,replace_once,clear
from atlas_modal_alert_link import put,nonzero,require_range
from atlas_dos_write_gate import phase,ARM,RESULT,TRAP,FAIL,BAD,BUSY,EVENT_ID
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from build_atlas_os_overlay_candidate import SELECTOR

BASE='c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad'
WAIT=4501
START_LO,START_HI,NOW_LO,NOW_HI=4510,4511,4512,4513
PENDING='DOS2O_PENDING';RESUME='DOS2O_RESUME';POLL='DOS2O_POLL'
YIELD='DOS2O_PENDING_RETURN';MAX_TICKS=5000;MAX_RESUMES=32767

def timer_guard(fail):
    # Existing common ISR is 1 ms model at 50 MHz, exact reload.
    return check_ne('IRQ_CTRL',1,fail)+check_ne('TMR_CTRL',1,fail)+(
        '@15536\nD=!A\n@TMR_RELOAD\nD=D-M\n@'+fail+'\nD;JNE\n')
def sample(lo,hi,tag,fail):
    # Actual ISR increments 21 then carry 22; precise nonnested IRQ.
    # Retry a bounded number of high-low-high samples around wrap.
    loop='DOS2O_SAMPLE_'+tag;done=loop+'_OK'
    return put(4500,4)+label(loop)+move([22],[hi])+move([21],[lo])+(
        f'@22\nD=M\n@{hi}\nD=D-M\n@{done}\nD;JEQ\n'
        f'@4500\nMD=M-1\n@{loop}\nD;JGT\n'+jump(fail)+label(done))
def deadline():
    # Unsigned low-word ordering determines exactly whether a carry
    # should have occurred. Require high delta 0/1 accordingly, then
    # bounded modulo low delta. Also fail on backwards time.
    return f'''@{NOW_LO}
D=M
@DOS2O_CUR_NEG
D;JLT
@{START_LO}
D=M
@DOS2O_WRAPPED
D;JLT
@DOS2O_LOW_DIFF
0;JMP
(DOS2O_CUR_NEG)
@{START_LO}
D=M
@DOS2O_NOT_WRAPPED
D;JGE
(DOS2O_LOW_DIFF)
@{NOW_LO}
D=M
@{START_LO}
D=D-M
@DOS2O_WRAPPED
D;JLT
(DOS2O_NOT_WRAPPED)
@{NOW_HI}
D=M
@{START_HI}
D=D-M
@{FAIL}
D;JNE
@DOS2O_DELTA
0;JMP
(DOS2O_WRAPPED)
@{NOW_HI}
D=M
@{START_HI}
D=D-M
D=D-1
@{FAIL}
D;JNE
(DOS2O_DELTA)
@{NOW_LO}
D=M
@{START_LO}
D=D-M
@{FAIL}
D;JLT
@{MAX_TICKS}
D=D-A
@{FAIL}
D;JGE
'''
def common():
    # Restore the original selector before publishing PENDING while
    # retaining the complete exclusive ticket. Resume consumes marker,
    # checks owner/gate/selector again and accepts only fixed entry.
    s=label(YIELD)+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EVENT_ID,TRAP)+check_ne(SELECTOR,5,TRAP)+require_range(SAVE_PAGE,7,TRAP)
    s+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('DOS2O_PENDING_WRITE')+'M=D\nD=M\n@'+str(SAVE_PAGE)+'\nD=D-M\n@'+TRAP+'\nD;JNE\n'
    s+=put(RESULT,4)+label(PENDING)+jump(PENDING)
    s+=label(RESUME)+check_ne(RESULT,4,TRAP)+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EVENT_ID,TRAP)+check_ne(ARM,1,TRAP)+require_range(SAVE_PAGE,7,TRAP)+branch_equal(SELECTOR,SAVE_PAGE,TRAP)+nonzero([SAVE_D,9926],TRAP)+clear(RESULT)+jump(POLL)
    return s
def transform(c,page):
    init=label('DOS2K_PAGE')+phase()
    page=replace_once(page,init,init+timer_guard(BAD))
    start='@2\nD=A\n@26304\nM=D\n@1024\nD=A\n@4501\nM=D\n'
    page=replace_once(page,start,sample(START_LO,START_HI,'START',FAIL)+put(WAIT,MAX_RESUMES)+'@2\nD=A\n@26304\nM=D\n')
    old='@4501\nMD=M-1\n@DOS2K_WAIT_REPLY\nD;JGT\n@'+FAIL+'\n0;JMP\n'
    page=replace_once(page,old,f'@{WAIT}\nMD=M-1\n@{FAIL}\nD;JLE\n'+jump(YIELD))
    recheck=phase().replace('DOS2K_TEXT','DOS2O_TEXT').replace('DOS2K_MODE_OK','DOS2O_MODE_OK').replace('DOS2K_IRQ_OK','DOS2O_IRQ_OK')
    page+=label(POLL)+recheck+timer_guard(FAIL)+f'@{WAIT}\nD=M\n@{FAIL}\nD;JLE\n'+sample(NOW_LO,NOW_HI,'NOW',FAIL)+deadline()+jump('DOS2K_WAIT_REPLY')
    return c+common(),page
