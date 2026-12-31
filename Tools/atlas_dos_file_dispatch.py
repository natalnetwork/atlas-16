"""DOS2q opt-in render-boundary file dispatch and autonomous idle resume.

This is a private candidate; the typed request still comes from a trusted
fixture, and the actual board scheduler/trust adapter and public SYS are open.
"""
from atlas_dos_metadata import label,jump,move,branch_equal,check_ne,replace_once,clear
from atlas_modal_alert_link import require_range
from atlas_dos_write_gate import ARM,TRAP,FAIL
from atlas_dos_async_wait import PENDING,RESUME,YIELD,POLL,WAIT,START_LO,START_HI,NOW_LO,NOW_HI,sample,deadline,MAX_RESUMES
BASE='4af06c652bdabb372946a4a555b18fbe2c3002f7e4ae3023ebe2ebd0002c25d3'
LAST_LO,LAST_HI,STALE=4506,4507,4508
MAX_STALE=4

def transform(c,page):
    # The existing completed-render boundary previously handled only owner
    # publication. Admit the private arm marker there, not in hot KEY_POLL.
    boundary=label('DOS1D_APP_BOUNDARY')+'@3254\nD=M\n@6\nD=D-A\n@KEY_POLL\nD;JNE\n'
    c=replace_once(c,boundary,boundary.replace('@KEY_POLL\n','@DOS2Q_APP_REQUEST\n'))
    c+=label('DOS2Q_APP_REQUEST')+'@3254\nD=M-1\n@KEY_POLL\nD;JNE\n'+f'@{ARM}\nD=M\n@KEY_POLL\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+jump('DOS2K_CALL')
    # No external continuation-PC placement. The precise hold gate lets
    # this fixed A/jump pair retire on response, IRQ, invalid scope or
    # bounded hardware watchdog. The original common resume guard runs.
    c=replace_once(c,label(PENDING)+jump(PENDING),label(PENDING)+jump(RESUME))
    c=replace_once(c,label('DOS2K_DONE')+jump('DOS2K_DONE'),label('DOS2K_DONE')+jump('KEY_POLL'))
    start=sample(START_LO,START_HI,'START',FAIL)
    page=replace_once(page,start,start+move([START_LO,START_HI],[LAST_LO,LAST_HI])+clear(STALE))
    # If hardware wakes without advancing the ISR tick repeatedly (e.g.
    # timer event lost), a second independent bound cannot be defeated by
    # merely leaving timer enable set. Count consecutive no-progress resumes.
    delta=deadline()
    fresh=label('DOS2Q_TICK_CHANGED')+move([NOW_LO,NOW_HI],[LAST_LO,LAST_HI])+clear(STALE)+label('DOS2Q_WAIT_CHECKED')
    update=require_range(STALE,MAX_STALE,FAIL)+branch_equal(NOW_LO,LAST_LO,'DOS2Q_TICK_CHANGED')+branch_equal(NOW_HI,LAST_HI,'DOS2Q_TICK_CHANGED')+f'@{STALE}\nM=M+1\n'+jump('DOS2Q_WAIT_CHECKED')+fresh
    page=replace_once(page,delta+jump('DOS2K_WAIT_REPLY'),delta+update+jump('DOS2K_WAIT_REPLY'))
    # A ready answer may be validated even if its wake is within the same
    # tick. Only a still-waiting transport is subject to the stale guard.
    wait=f'@{WAIT}\nMD=M-1\n@{FAIL}\nD;JLE\n'+jump(YIELD)
    watchdog=f'@{STALE}\nD=M\n@{FAIL}\nD;JLT\n@{MAX_STALE}\nD=D-A\n@{FAIL}\nD;JGE\n'
    page=replace_once(page,wait,watchdog+wait)
    return c,page
