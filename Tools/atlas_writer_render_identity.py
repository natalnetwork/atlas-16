"""Opt-in read-only exact Writer proof at successful GUI present.

Distinct render-only gate; never enters the existing document-save lease.
No persistent identity grant, bank allocation, or changed pixels.
"""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK,TRAP,PAGE
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_native_owner_publish import REQUEST_OWNER
from atlas_dos_owner import ACTIVE,HIGH,LAUNCH_ARM
from atlas_dos_file_integration import F,TVALID
from atlas_atx3_file_stage import MARK
from atlas_atx3_file_begin_dispatch import BSTATE
from atlas_dos_write_gate import ARM,PENDING
from atlas_native_document_lease import FREEZE,LOW,HIGHWORD,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI
from atlas_atx3_file_begin import irq
from build_atlas_os_overlay_candidate import SELECTOR
BASE="00455aa9c1d839a9d8b40daf049df4ea0b1d2503b8abab81c04455edba33be0b"
BUSY,EV=12,24
SKIP='WR_RENDER_ID_SKIP'
# This is intentionally not the document context: GUI_OK still has shell
# state 13 (render pending); the read-only app path may have no file grant.
# Pending transfers, snapshots, foreign or unclear owners are excluded.
def context(tag,deny):
    s=nonzero([9926,ARM,PENDING,F.STATE,F.HANDLE,F.BANK_BUSY,F.OWN,F.OWNER,TVALID,REQUEST_OWNER,LAUNCH_ARM,MARK,BSTATE,FREEZE,LOW,HIGHWORD,3738,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI],deny)
    for a,v in ((20,2),(155,13),(2804,1),(2785,1),(2805,2),(14109,2),(9905,2),(13746,0),(13744,0),(13747,0),(3000,1)):
        s+=check_ne(a,v,deny)
    s+=f'@{ACTIVE}\nD=M\n@{deny}\nD;JEQ\n'+branch_equal(ACTIVE,HIGH,deny)+require_range(2806,1,deny)+require_range(13722,1,deny)+require_range(3001,1,deny)
    s+=f'@24709\nD=M\n@{deny}\nD;JGE\n@7\nD=D&A\n@4\nD=D-A\n@{deny}\nD;JNE\n'
    s+=f'@BLIT_BUSY\nD=M\n@1\nD=D&A\n@{deny}\nD;JNE\n@VGA_STATUS\nD=M\n@1\nD=D&A\n@{deny}\nD;JNE\n'
    return s+irq('WR_RENDER_'+tag).replace('@DOS2U_TRAP\n','@'+deny+'\n')
def token():
    return check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)+f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n'
def transform(h,c,p6):
    # The only automatic callsite is actual successful confirmed GUI_OK.
    h=replace_once(h,label('SHELL_APP_GUI_OK'),label('SHELL_APP_GUI_OK')+jump('WR_RENDER_ID_ENTRY')+label(SKIP))
    c+=label('WR_RENDER_ID_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK],SKIP)+require_range(SELECTOR,7,SKIP)+context('PRE',SKIP)
    c+=move([SELECTOR],[SAVE_PAGE])+f'@{SAVE_PAGE}\nD=M\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('WR_RENDER_ID_PAGE')
    c+=label('WR_RENDER_ID_RETURN')+token()+require_range(RESULT,1,TRAP)
    c+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=clear(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,OWN,MODE,BANK)+f'@{RESULT}\nD=M\nM=0\n'+label('WR_RENDER_ID_RESUME')+jump(SKIP)
    # Share exact executable comparison, not the existing save entry.
    # D is saved before dispatch; original save continuation untouched.
    original=label('WRITER_ID_DONE')+f'@{RESULT}\nM=D\n'
    p6=replace_once(p6,original,original+check_ne(GATE_BUSY,BUSY,'WR_RENDER_ID_DOCUMENT')+jump('WR_RENDER_ID_DONE')+label('WR_RENDER_ID_DOCUMENT'))
    p6+=label('WR_RENDER_ID_PAGE')+token()+context('PAGE',TRAP)+move([ACTIVE,13722,2806],[OWN,MODE,BANK])+jump('WRITER_ID')
    p6+=label('WR_RENDER_ID_DONE')+token()+context('POST',TRAP)+branch_equal(ACTIVE,OWN,TRAP)+branch_equal(13722,MODE,TRAP)+branch_equal(2806,BANK,TRAP)+jump('WR_RENDER_ID_RETURN')
    return h,c,p6
