"""DOS2aa opt-in read-only VM status query (SYS46).
Only explicit bounded fields of the current native owner's retained record.
No boot, epoch, transaction, grant, pointers, or arbitrary memory reads.
"""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,replace_once
from atlas_modal_alert_link import nonzero,require_range
from atlas_atx3_file_stage import stage_scope,MARK,TRAP
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_atx3_file_begin_dispatch import BSTATE,BOWNER,BMODE,BLOCAL,BCODE,BTOTAL
from atlas_atx3_file_save import BOUT,BDIAG
from atlas_atx3_file_stream import BPOS
from atlas_dos_owner import ACTIVE
from atlas_dos_write_gate import PENDING

BASE='5104d677ad0daad6947976e74ae7f9f97f3b1ad17e9fcf74298c3cea30f471b9'
FIELDS=(BSTATE,BLOCAL,BCODE,BOUT,BPOS,BPOS+1,BTOTAL,BTOTAL+1,BDIAG,BDIAG+1,BDIAG+2,BDIAG+3)
DENY='A3E_UI'

def query():
    # The query runs in the real VM before the event commits, not in
    # the storage transport. Invalid scope returns the normal VM error.
    s=label('DOS2AA_QUERY')+stage_scope().replace('DOS2S_KIND_OK','DOS2AA_KIND_OK').replace('@'+TRAP+'\n','@'+DENY+'\n')
    s+=nonzero([GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,MARK,PENDING],DENY)+check_ne(155,14,DENY)
    s+=f'@{BSTATE}\nD=M\n@DOS2AA_STATE_OK\nD;JEQ\n@2\nD=D-A\n@{DENY}\nD;JNE\n'+label('DOS2AA_STATE_OK')
    s+=f'@{BOWNER}\nD=M\n@DOS2AA_NO_OWNER\nD;JEQ\n'+branch_equal(BOWNER,ACTIVE,DENY)+branch_equal(BMODE,2805,DENY)+jump('DOS2AA_OWNER_OK')
    s+=label('DOS2AA_NO_OWNER')+check_ne(BSTATE,0,DENY)+check_ne(BMODE,0,DENY)+label('DOS2AA_OWNER_OK')
    s+=require_range(BLOCAL,2,DENY)+require_range(BOUT,2,DENY)
    s+=f'@DOS2AA_POPPED\nD=A\n@2816\nM=D\n@A3E_POP\n0;JMP\n'+label('DOS2AA_POPPED')+require_range(2817,len(FIELDS)-1,DENY)
    # Static field selection: never add caller input to a kernel address.
    for i,addr in enumerate(FIELDS):
        s+=f'@2817\nD=M\n@{i}\nD=D-A\n@DOS2AA_FIELD_{i}\nD;JEQ\n'
    s+=jump(DENY)
    for i,addr in enumerate(FIELDS):
        s+=label('DOS2AA_FIELD_'+str(i))+f'@{addr}\nD=M\n'+jump('DOS2AA_PUSH')
    s+=label('DOS2AA_PUSH')+'@2817\nM=D\n@A3E_SYS_KIND_DONE\nD=A\n@2816\nM=D\n@A3E_PUSH\n0;JMP\n'
    return s

def transform(h,c,p6):
    a=label('A3E_SYS')
    h=replace_once(h,a,a+'@2811\nD=M\n@46\nD=D-A\n@DOS2AA_QUERY\nD;JEQ\n')
    a=label('ATX3_CHECK_SYS')+'@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@13\nD=D-A\n'
    p6=replace_once(p6,a,a.replace('@13\n','@14\n'))
    return h,c+query(),p6
