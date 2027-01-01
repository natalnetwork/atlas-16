"""Opt-in live read-only frame extraction after exact render identity.

The frame is observed only inside the fixed gate; all candidate transient
staging words are scrubbed before any continuation. No external data writes,
receipt publication, replay, or physical storage authority.
"""
from atlas_writer_render_identity import token,context
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK,TRAP
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import put
from build_atlas_os_overlay_candidate import SELECTOR
from atlas_writer_damage_overlay import relocate
from atlas_writer_frame_capture import source
BASE='7f32136a8c3ded21a4aa33e4d46c1b7d4de62e8dd4565e2839dda5e7374dbe42'
PTR,RETURN=5911,6000
LO,HI=5912,5995
RET,SLOT,OWNER,FRONT,STATUS,LENGTH,TEXT=range(5912,5919)
def page_token():
    return token().replace(check_ne(SELECTOR,6,TRAP),check_ne(SELECTOR,4,TRAP))
def witness():
    return branch_equal('3610',OWN,TRAP)+branch_equal(13722,MODE,TRAP)+branch_equal(2806,BANK,TRAP)
def transform(wide,p6):
    # Both original exact render identity and document save paths retain
    # their existing gate discriminants; only successful render proof goes
    # through the live read-only extractor.
    anchor=label('WR_RENDER_ID_DONE')+token()+context('POST',TRAP)+branch_equal(3610,OWN,TRAP)+branch_equal(13722,MODE,TRAP)+branch_equal(2806,BANK,TRAP)+jump('WR_RENDER_ID_RETURN')
    new=anchor[:-len(jump('WR_RENDER_ID_RETURN'))]+f'@{RESULT}\nD=M\n@WR_RENDER_ID_RETURN\nD;JEQ\n'+jump('WR_RENDER_FRAME_PAGE')
    p6=replace_once(p6,anchor,new)
    p6+=label('WR_RENDER_FRAME_RESTORED')+token()+context('FRAME_RETURN',TRAP)+witness()+jump('WR_RENDER_ID_RETURN')
    # Avoid duplicating the full context in the almost full page6.
    # Return is from fixed page4 and its own complete postvalidation, so
    # only the fixed gate/page token and owner/frame/front are required.
    p6=replace_once(p6,label('WR_RENDER_FRAME_RESTORED')+token()+context('FRAME_RETURN',TRAP)+witness(),label('WR_RENDER_FRAME_RESTORED')+token()+witness())
    wide+=label('WR_RENDER_FRAME_PAGE')+page_token()+context('FRAME_ENTRY',TRAP)+witness()+check_ne(RESULT,1,TRAP)
    wide+=move([BANK,OWN,MODE],[SLOT,OWNER,FRONT])+f'@WR_RENDER_FRAME_READ\nD=A\n@{RET}\nM=D\n'+jump('WR_FRAME_EXTRACT')
    mapped,_=relocate(source(),((12412,12495),),old_last=12495)
    wide+=mapped
    wide+=label('WR_RENDER_FRAME_READ')+page_token()+witness()+label('WR_RENDER_FRAME_OBSERVED')
    # 0 qualified; deterministic incompatible shape/context/busy is
    # deliberately a fallback, and uncertain selector remains fail-stop.
    wide+=f'@{STATUS}\nD=M\n@WR_RENDER_FRAME_OK\nD;JEQ\n@{RESULT}\nM=0\n'+f'@{STATUS}\nD=M\n@4\nD=D-A\n@WR_RENDER_FRAME_TRAP\nD;JEQ\n'
    wide+=label('WR_RENDER_FRAME_OK')+'@WR_RENDER_FRAME_CLEAN\nD=A\n'+jump('WR_RENDER_FRAME_CLEAN_BEGIN')
    wide+=label('WR_RENDER_FRAME_TRAP')+'@'+TRAP+'\nD=A\n'
    wide+=label('WR_RENDER_FRAME_CLEAN_BEGIN')+f'@{RETURN}\nM=D\n'+put(PTR,LO)+label('WR_RENDER_FRAME_ZERO')+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@{HI+1}\nD=D-A\n@WR_RENDER_FRAME_ZERO\nD;JLT\n'
    wide+=put(PTR,LO)+label('WR_RENDER_FRAME_VERIFY')+f'@{PTR}\nA=M\nD=M\n@{TRAP}\nD;JNE\n@{PTR}\nMD=M+1\n@{HI+1}\nD=D-A\n@WR_RENDER_FRAME_VERIFY\nD;JLT\n'
    wide+=clear(PTR)+f'@{RETURN}\nD=M\nM=0\nA=D\n0;JMP\n'
    wide+=label('WR_RENDER_FRAME_CLEAN')+page_token()+context('FRAME_EXIT',TRAP)+witness()+label('WR_RENDER_FRAME_SCRUBBED')+jump('WR_RENDER_FRAME_RESTORED')
    return wide,p6
