"""Synthetic capture/verified commit experiment. Never a real bank grant."""
from atlas_dos_metadata import check_ne,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,put,require_range
from atlas_native_writer_gate import RESULT,OWN,MODE,TRAP
from atlas_dos_snapshot_integration import EVENT
from atlas_writer_marker_live import MARKER,SHARED,QUEUE,PRE,GOOD,token,common_entry
from atlas_writer_storage_trial import R,F,PTR,RET,SKIP
from atlas_writer_render_frame import TEXT
from atlas_writer_render_identity import token as render_token
from build_atlas_os_overlay_candidate import SELECTOR
BASE='61ce45597680fa05d731557942c73bafa8f6ead8f85b0c963dbf61e822f73b33'
COMMIT=28
SAVED=5562
def transform(c,m,wide):
    # The producer's result 2 is private to the successful synthetic
    # storage proof, not an app input; 0/1 retain prior fallback semantics.
    c=replace_once(c,label('WR_RENDER_ID_RETURN')+render_token()+require_range(RESULT,1,TRAP),label('WR_RENDER_ID_RETURN')+render_token()+require_range(RESULT,2,TRAP))
    t=token()
    t2=replace_once(t,f'@2\nD=D-A\n@{TRAP}\nD;JGT\n',f'@3\nD=D-A\n@{TRAP}\nD;JGT\n')
    assert c.count(t)==1 and m.count(t)==3
    c=c.replace(t,t2);m=m.replace(t,t2)
    original=common_entry('WR_MARKER_POST_GOOD',GOOD,'WR_RENDER_ID_SKIP',False)
    new=label('WR_MARKER_POST_GOOD')+f'@{SAVED}\nM=D\n'+nonzero(SHARED,'WR_MARKER_POST_DROP')+nonzero(QUEUE,'WR_MARKER_POST_DROP')+check_ne(14109,2,'WR_MARKER_POST_DROP')+require_range(SELECTOR,7,'WR_MARKER_POST_DROP')
    new+=f'@{SAVED}\nD=M\nM=0\n@2\nD=D-A\n@WR_MARKER_CAPTURE_COMMIT\nD;JEQ\n'+put(EVENT,GOOD)+jump('WR_MARKER_COMMON_ENTER')
    new+=label('WR_MARKER_CAPTURE_COMMIT')+put(EVENT,COMMIT)+jump('WR_MARKER_COMMON_ENTER')+label('WR_MARKER_POST_DROP')+clear(SAVED)+jump('WR_RENDER_ID_SKIP')
    c=replace_once(c,original,new)
    anchor=f'@{EVENT}\nD=M\n@{PRE}\nD=D-A\n@WR_MARKER_DO_PRE\nD;JEQ\n'
    m=replace_once(m,anchor,anchor+check_ne(EVENT,COMMIT,'WR_MARKER_NOT_COMMIT')+jump('WR_MARKER_DO_COMMIT')+label('WR_MARKER_NOT_COMMIT'))
    anchor=label('WR_MARKER_DO_PRE')+put(5521,1)+jump('WR_MARKER_CALL')
    m=replace_once(m,anchor,anchor+label('WR_MARKER_DO_COMMIT')+put(5521,2)+move([MODE,MARKER+4,MARKER+5],[5527,5528,5529])+put(5532,1)+jump('WR_MARKER_CALL'))
    anchor=label('WR_MARKER_ACCEPT')+check_ne(5542,0,'WR_MARKER_CLEAR_STATE')
    m=replace_once(m,anchor,label('WR_MARKER_ACCEPT')+f'@5521\nD=M-1\n@WR_MARKER_ALLOW_VALID\nD;JEQ\nD=D-1\n@WR_MARKER_ALLOW_VALID\nD;JEQ\n'+check_ne(5542,0,'WR_MARKER_CLEAR_STATE')+label('WR_MARKER_ALLOW_VALID'))
    # Existing marker native transition previously validated state and
    # invalidated exactly the target. Recheck the mask/target relation
    # and zero generations before any storage. The only other valid
    # receipt may be preserved for compare-only font verification.
    anchor=nonzero(range(MARKER+6,MARKER+11),SKIP)
    valid=f'@{MARKER+6}\nD=M\n@WR_STORAGE_VALID_ZERO\nD;JEQ\nD=D-1\n@WR_STORAGE_VALID_A\nD;JEQ\nD=D-1\n@{SKIP}\nD;JNE\n'+check_ne(MODE,0,SKIP)+nonzero((MARKER+7,MARKER+8),SKIP)
    valid+=f'@{MARKER+9}\nD=M\n@{MARKER+10}\nD=D|M\n@{SKIP}\nD;JEQ\n'+jump('WR_STORAGE_VALID_DONE')
    valid+=label('WR_STORAGE_VALID_A')+check_ne(MODE,1,SKIP)+nonzero((MARKER+9,MARKER+10),SKIP)+f'@{MARKER+7}\nD=M\n@{MARKER+8}\nD=D|M\n@{SKIP}\nD;JEQ\n'+jump('WR_STORAGE_VALID_DONE')
    valid+=label('WR_STORAGE_VALID_ZERO')+nonzero(range(MARKER+7,MARKER+11),SKIP)+label('WR_STORAGE_VALID_DONE')
    wide=replace_once(wide,anchor,valid)
    anchor='@WR_STORAGE_FONT_DONE\nD=A\n@5640\nM=D\n'+jump('WR_FONT_CAPTURE')
    wide=replace_once(wide,anchor,anchor[:-len(jump('WR_FONT_CAPTURE'))]+f'@{MARKER+6}\nD=M\n@WR_FONT_COMPARE\nD;JNE\n'+jump('WR_FONT_CAPTURE'))
    # Replace fixed literal copies with a bounded 56-word loop to fit
    # the complete page; pointers are independently scrubbed below.
    anchor=move(range(TEXT,TEXT+56),range(R+8,R+64))
    wide=replace_once(wide,anchor,put(PTR,TEXT)+put(RET,R+8)+label('WR_STORAGE_COPY')+f'@{PTR}\nA=M\nD=M\n@{RET}\nA=M\nM=D\n@{RET}\nM=M+1\n@{PTR}\nMD=M+1\n@{TEXT+56}\nD=D-A\n@WR_STORAGE_COPY\nD;JLT\n'+clear(PTR,RET))
    anchor=f'@{R+72}\nD=M\n@4\nD=D-A\n@WR_STORAGE_TRAP\nD;JEQ\n'
    wide=replace_once(wide,anchor,f'@{R+72}\nD=M\n@WR_STORAGE_VERIFIED\nD;JEQ\n@4\nD=D-A\n@WR_STORAGE_TRAP\nD;JEQ\n'+jump('WR_STORAGE_DONE')+label('WR_STORAGE_VERIFIED')+put(RESULT,2))
    return c,m,wide
