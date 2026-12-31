"""Opt-in cold exact Writer identity gate on the pinned DOS2aa IR2 profile.
No guest entry, new syscall, capture allocation or hardware map. D result
exists only at the fixed return, not as a reusable grant.
"""
from atlas_native_writer_identity import source
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_atx3_file_begin import irq
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,STATE
from atlas_dos_native_owner_publish import AUTH_OWNER,AUTH_MODE,REQUEST_OWNER
from atlas_dos_owner import ACTIVE,HIGH,LAUNCH_ARM
from atlas_dos_file_integration import F,TVALID
from atlas_atx3_file_stage import MARK
from atlas_atx3_file_begin_dispatch import BSTATE
from atlas_dos_write_gate import ARM,PENDING
from build_atlas_os_overlay_candidate import SELECTOR
BUSY,EV,PAGE=10,22,6
RESULT,OWN,MODE,BANK=3760,3761,3762,3763
TRAP='WRITER_GATE_TRAP'
BASE='9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b'

def token():
    return (check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)
            +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')
def context(tag):
    s=nonzero([9926,ARM,PENDING,F.STATE,F.HANDLE,F.BANK_BUSY,F.OWN,F.OWNER,TVALID,REQUEST_OWNER,LAUNCH_ARM,MARK,BSTATE],TRAP)
    for a,v in ((20,2),(155,14),(STATE,2),(3254,1),(2804,1),(2785,1)):
        s+=check_ne(a,v,TRAP)
    s+=f'@{ACTIVE}\nD=M\n@{TRAP}\nD;JEQ\n'+branch_equal(ACTIVE,AUTH_OWNER,TRAP)+branch_equal(ACTIVE,HIGH,TRAP)+branch_equal(2805,AUTH_MODE,TRAP)
    s+=f'@2805\nD=M-1\n@WRITER_MODE_{tag}\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+label('WRITER_MODE_'+tag)+require_range(2806,1,TRAP)
    s+=irq('WRITER_'+tag).replace('@DOS2U_TRAP\n','@'+TRAP+'\n')
    return s

def transform(c,p6):
    # No normal application/event route is changed. Fixture calls this
    # explicit cold entry from an already established app lifecycle.
    c+=label('WRITER_GATE_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK],TRAP)+require_range(SELECTOR,7,TRAP)
    c+=move([SELECTOR],[SAVE_PAGE])+f'@{SAVE_PAGE}\nD=M\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('WRITER_GATE_PAGE')
    c+=label('WRITER_GATE_RETURN')+token()+require_range(RESULT,1,TRAP)+f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=clear(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,OWN,MODE,BANK)+f'@{RESULT}\nD=M\nM=0\n'+label('WRITER_GATE_DONE')+jump('KEY_POLL')
    c+=label(TRAP)+clear(RESULT,OWN,MODE,BANK)+label('WRITER_GATE_STOP')+jump('WRITER_GATE_STOP')
    p6+=label('WRITER_GATE_PAGE')+token()+context('FIRST')+move([ACTIVE,2805,2806],[OWN,MODE,BANK])+jump('WRITER_ID')
    body,_,_=source();p6+=body+label('WRITER_ID_DONE')+f'@{RESULT}\nM=D\n'+token()+context('LAST')+branch_equal(ACTIVE,OWN,TRAP)+branch_equal(2805,MODE,TRAP)+branch_equal(2806,BANK,TRAP)+jump('WRITER_GATE_RETURN')
    return c,p6
