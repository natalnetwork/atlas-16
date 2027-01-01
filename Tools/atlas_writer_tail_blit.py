"""Experimental native retained back-surface two-character append draw.

Requires the synthetic reserve, exact current image, full current font,
old pair and exact new frame. All other cases use the previous full draw.
No released surface/physical memory authority.
"""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import put,require_range
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK,TRAP
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from atlas_writer_marker_live import MARKER,PRE,BUSY,token,witness
from atlas_writer_receipt_pair_live import P,BAD,PTR,RET
from atlas_writer_render_frame import STATUS,LENGTH,TEXT,RET as FRAME_RET,SLOT,OWNER,FRONT
from build_atlas_os_overlay_candidate import SELECTOR
BASE='425b664833cd3ebb0f8748d813cbfce4da73ae315ea77ddffc59343d386adfe4'
READY=28671
PLAN,X,LINE,C1,C2,BASELINE,BLEN,FLEN,BPTR,FPTR,CPTR,COUNT,IDX,TMP=range(5860,5874)
NO='WR_TAIL_NO_PLAN'
DRAW='WR_TAIL_DRAW'
SCRUB='WR_TAIL_SCRUB_FRAME'
def copy_prefix(ptr,n,tag):
    return put(CPTR,TEXT)+move([n],[COUNT])+label(tag)+f'@{COUNT}\nD=M\n@{tag}_DONE\nD;JEQ\n@{ptr}\nA=M\nD=M\n@{CPTR}\nA=M\nD=D-M\n@{NO}\nD;JNE\n@{ptr}\nM=M+1\n@{CPTR}\nM=M+1\n@{COUNT}\nM=M-1\n'+jump(tag)+label(tag+'_DONE')
def transform(c,m,wide):
    # Reuse two existing overlay gates. No additional cross-page gate.
    # A private result=3 from the page4 reader dispatches back to page2.
    anchor=label('WR_MARKER_PAGE')+f'@{RESULT}\nD=M\n@WR_PAIR_ID_RETURN\nD;JNE\n'
    m=replace_once(m,anchor,label('WR_MARKER_PAGE')+f'@{RESULT}\nD=M\n@WR_TAIL_MARKER_NORMAL\nD;JEQ\n@2\nD=D-A\n@WR_TAIL_FRAME_BACK\nD;JGT\n'+jump('WR_PAIR_ID_RETURN')+label('WR_TAIL_MARKER_NORMAL'))
    m=replace_once(m,label('WR_PAIR_PRE_ENTRY'),label('WR_PAIR_PRE_ENTRY')+clear(*range(PLAN,TMP+1)))
    anchor=f'@{P+10}\nD=M\n@WR_PAIR_CLEAN_CONTINUE\nD;JEQ\n'
    m=replace_once(m,anchor,f'@{P+10}\nD=M\n@WR_TAIL_FRAME_ENTRY\nD;JEQ\n')
    wide=replace_once(wide,label('WR_RENDER_FRAME_PAGE'),label('WR_RENDER_FRAME_PAGE')+f'@{GATE_BUSY}\nD=M\n@{BUSY}\nD=D-A\n@WR_TAIL_FRAME_PAGE\nD;JEQ\n')
    t4=replace_once(token(),check_ne(SELECTOR,2,TRAP),check_ne(SELECTOR,4,TRAP))
    wide+=label('WR_TAIL_FRAME_PAGE')+t4+witness()+check_ne(EVENT,PRE,TRAP)+check_ne(RESULT,0,TRAP)+move([BANK,OWN,MODE],[SLOT,OWNER,FRONT])+f'@WR_TAIL_FRAME_RETURN\nD=A\n@{FRAME_RET}\nM=D\n'+jump('WR_FRAME_EXTRACT')
    wide+=label('WR_TAIL_FRAME_RETURN')+t4+witness()+check_ne(EVENT,PRE,TRAP)+put(RESULT,3)+jump('WR_MARKER_PAGE')
    s=label('WR_TAIL_FRAME_ENTRY')+jump('WR_RENDER_FRAME_PAGE')
    s+=label('WR_TAIL_FRAME_BACK')+token()+witness()+check_ne(EVENT,PRE,TRAP)+check_ne(RESULT,3,TRAP)+clear(RESULT)+label('WR_TAIL_CURRENT_OBSERVED')
    s+=f'@{STATUS}\nD=M\n@WR_TAIL_PLAN\nD;JEQ\n@4\nD=D-A\n@WR_TAIL_PLAN_TRAP\nD;JEQ\n'+jump(NO)
    s+=label('WR_TAIL_PLAN')+f'@{MODE}\nD=M\n@WR_TAIL_FRONT_B\nD;JNE\n'
    s+=move([P+10+1+64+7,P+10+1+7],[BLEN,FLEN])+put(BPTR,P+10+1+64+8)+put(FPTR,P+10+1+8)+jump('WR_TAIL_LENGTHS')
    s+=label('WR_TAIL_FRONT_B')+check_ne(MODE,1,NO)+move([P+11+7,P+11+64+7],[BLEN,FLEN])+put(BPTR,P+11+8)+put(FPTR,P+11+64+8)
    s+=label('WR_TAIL_LENGTHS')+f'@{BLEN}\nD=M+1\n@{FLEN}\nD=D-M\n@{NO}\nD;JNE\n@{FLEN}\nD=M+1\n@{LENGTH}\nD=D-M\n@{NO}\nD;JNE\n'
    # Restrict to exactly two append events; compare both prefixes.
    s+=copy_prefix(BPTR,BLEN,'WR_TAIL_BACK_PREFIX')+copy_prefix(FPTR,FLEN,'WR_TAIL_FRONT_PREFIX')
    s+=f'@{TEXT}\nD=A\n@{BLEN}\nD=D+M\n@{CPTR}\nM=D\nA=D\nD=M\n@{C1}\nM=D\n@{CPTR}\nM=M+1\nA=M\nD=M\n@{C2}\nM=D\n'
    # X=35+14*back length. Width42 covers old/new two glyphs + caret.
    s+=move([BLEN],[X])+f'@{X}\nD=M\nM=D+M\nD=M\nM=D+M\nD=M\nM=D+M\nD=M\n@{BLEN}\nD=D-M\n@{X}\nM=D\nD=D+M\n@35\nD=D+A\n@{X}\nM=D\n'
    s+=require_range(3034,16,NO)+f'@3034\nD=M\n@{NO}\nD;JEQ\n'+require_range(3035,32,NO)+f'@3035\nD=M\n@3034\nD=D-M\n@{NO}\nD;JLT\n@3035\nD=M\n@17\nD=D-A\n@WR_TAIL_LINE_FONT\nD;JGT\n'+put(LINE,17)+jump('WR_TAIL_LINE_SET')+label('WR_TAIL_LINE_FONT')+move([3035],[LINE])+label('WR_TAIL_LINE_SET')
    s+=f'@3034\nD=M\n@66\nD=D+A\n@{BASELINE}\nM=D\n'
    # Every unchanged prefix glyph must also fit its cell, otherwise a
    # tail fill could erase overflow from a neighboring character.
    s+=put(CPTR,TEXT)+move([LENGTH],[COUNT])+label('WR_TAIL_METRICS_LOOP')+f'@{COUNT}\nD=M\n@WR_TAIL_PLAN_OK\nD;JEQ\n@{CPTR}\nA=M\nD=M\n@3022\nM=D\n'+clear(3023,3025)+move([3034],[3024])+'@WR_TAIL_METRICS_DONE\nD=A\n@3020\nM=D\n'+jump('ATX3_FONT_METRICS')
    s+=label('WR_TAIL_METRICS_DONE')+f'@3021\nD=M\n@WR_TAIL_METRICS_OK\nD;JEQ\n@6\nD=D-A\n@WR_TAIL_PLAN_TRAP\nD;JEQ\n'+jump(NO)+label('WR_TAIL_METRICS_OK')
    s+=f'@14000\nD=M\n@{NO}\nD;JLT\n@14002\nD=D+M\n@14\nD=D-A\n@{NO}\nD;JGT\n@14001\nD=M\n@{NO}\nD;JLT\n@14003\nD=D+M\n@{LINE}\nD=D-M\n@{NO}\nD;JGT\n@{CPTR}\nM=M+1\n@{COUNT}\nM=M-1\n'+jump('WR_TAIL_METRICS_LOOP')
    s+=label('WR_TAIL_PLAN_OK')+token()+witness()+check_ne(EVENT,PRE,TRAP)+clear(*range(BLEN,TMP+1))+put(PLAN,READY)+'@WR_PAIR_CLEAN_CONTINUE\nD=A\n'+jump(SCRUB)
    s+=label(NO)+clear(*range(PLAN,TMP+1))+'@WR_PAIR_CLEAN_CONTINUE\nD=A\n'+jump(SCRUB)
    s+=label('WR_TAIL_PLAN_TRAP')+clear(*range(PLAN,TMP+1))+'@WR_PAIR_CLEAN_TRAP\nD=A\n'
    s+=label(SCRUB)+f'@{RET}\nM=D\n'+put(PTR,5911)+label('WR_TAIL_ZERO_FRAME')+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@5996\nD=D-A\n@WR_TAIL_ZERO_FRAME\nD;JLT\n'
    s+=put(PTR,5911)+label('WR_TAIL_CHECK_FRAME')+f'@{PTR}\nA=M\nD=M\n@{TRAP}\nD;JNE\n@{PTR}\nMD=M+1\n@5996\nD=D-A\n@WR_TAIL_CHECK_FRAME\nD;JLT\n'+clear(PTR,6000)+f'@{RET}\nD=M\nM=0\nA=D\n0;JMP\n'
    # Only after the native Prepare has actually invalidated the target
    # may the trusted back-surface primitives operate.
    m=replace_once(m,label('WR_MARKER_STORED')+jump('WR_MARKER_SCRUB'),label('WR_MARKER_STORED')+check_ne(EVENT,PRE,'WR_MARKER_SCRUB')+check_ne(PLAN,READY,'WR_MARKER_SCRUB')+jump(DRAW))
    s+=label(DRAW)+token()+witness()+check_ne(EVENT,PRE,TRAP)+check_ne(13744,0,TRAP)+check_ne(13747,0,TRAP)+f'@2\nD=A\n@{MODE}\nD=D-M\n@{MARKER+12}\nD=D-M\n@{TRAP}\nD;JNE\n@1\nD=A\n@{MODE}\nD=D-M\n@13721\nM=D\n'
    s+=move([X,LINE],[13700,13703])+put(13701,66)+put(13702,42)+put(13704,255)+'@WR_TAIL_PAPER_DONE\nD=A\n@13720\nM=D\n'+jump('GFX_NATIVE_FILL')
    s+=label('WR_TAIL_PAPER_DONE')+check_ne(13723,0,TRAP)+move([C1,X,BASELINE],[3022,3023,3024])+clear(3025)+'@WR_TAIL_GLYPH1_DONE\nD=A\n@3020\nM=D\n'+jump('ATX3_FONT_GLYPH')
    s+=label('WR_TAIL_GLYPH1_DONE')+check_ne(3021,0,TRAP)+move([C2,BASELINE],[3022,3024])+f'@{X}\nD=M\n@14\nD=D+A\n@3023\nM=D\n'+clear(3025)+'@WR_TAIL_GLYPH2_DONE\nD=A\n@3020\nM=D\n'+jump('ATX3_FONT_GLYPH')
    s+=label('WR_TAIL_GLYPH2_DONE')+check_ne(3021,0,TRAP)+f'@{X}\nD=M\n@28\nD=D+A\n@13700\nM=D\n'+put(13701,66)+put(13702,2)+move([LINE],[13703])+put(13704,22)+'@WR_TAIL_CARET_DONE\nD=A\n@13720\nM=D\n'+jump('GFX_NATIVE_FILL')
    s+=label('WR_TAIL_CARET_DONE')+check_ne(13723,0,TRAP)+token()+witness()+clear(3041)+put(13744,1)+label('WR_TAIL_DRAW_DONE')+clear(*range(PLAN,TMP+1))+put(EVENT,29)+jump('WR_MARKER_SCRUB')
    # Only the existing trusted common return can choose the present
    # continuation: event29 is emitted after successful back draw.
    t2=replace_once(token(),f'@2\nD=D-A\n@{TRAP}\nD;JGT\n',f'@3\nD=D-A\n@{TRAP}\nD;JGT\n')
    t3=replace_once(t2,f'@3\nD=D-A\n@{TRAP}\nD;JGT\n',f'@4\nD=D-A\n@{TRAP}\nD;JGT\n')
    c=replace_once(c,t2,t3);assert m.count(t2)==3;m=m.replace(t2,t3)
    anchor=f'@{PRE}\nD=D-A\n@WR_MARKER_PRE_RESUME\nD;JEQ\n'+jump('WR_RENDER_ID_SKIP')
    c=replace_once(c,anchor,anchor[:-len(jump('WR_RENDER_ID_SKIP'))]+'@4\nD=D-A\n@SHELL_APP_GUI_DRAWN\nD;JEQ\n'+jump('WR_RENDER_ID_SKIP'))
    return c,m+s,wide
