"""Source-only native Writer capture trial, with a synthetic reserve fixture.

Cannot grant physical bank222 access. The three test fixture words are
cleared at entry and accepted only when injected by the synthetic test at
the observed confirmed frame. No validity publication or damage replay.
"""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,put
from atlas_native_writer_gate import OWN,MODE,BANK,TRAP
from atlas_writer_render_frame import STATUS,LENGTH,TEXT,page_token,witness
from atlas_writer_marker_live import MARKER,QUEUE,MAGIC
from atlas_writer_storage_irq import allow_timer
BASE='8c41b7fac6a9c5970325811e6c3a246378713b431293e8dfc852c62daa668428'
FIXTURE=(6001,6002,6003)
FIX_MAGIC=0x5b22
R=5540
F=5640
PTR=6004
RET=6005
SKIP='WR_STORAGE_SKIP'
CLEAN='WR_STORAGE_CLEAN'
def transform(wide):
    wide=allow_timer(wide,'WFC_CLEAR','WFC_IRQ_OK')
    wide=allow_timer(wide,'WRC_RETURN','WRC_IRQ_OK')
    wide=replace_once(wide,label('WR_RENDER_FRAME_PAGE'),label('WR_RENDER_FRAME_PAGE')+clear(*FIXTURE,PTR,RET))
    wide=replace_once(wide,label('WR_RENDER_FRAME_OBSERVED'),label('WR_RENDER_FRAME_OBSERVED')+jump('WR_STORAGE_ENTRY')+label('WR_STORAGE_CONTINUE'))
    s=label('WR_STORAGE_ENTRY')+page_token()+witness()+check_ne(STATUS,0,SKIP)+check_ne(FIXTURE[0],FIX_MAGIC,SKIP)
    s+=f'@{FIXTURE[1]}\nD=!M\n@{FIX_MAGIC}\nD=D-A\n@{SKIP}\nD;JNE\n'+branch_equal(FIXTURE[2],OWN,SKIP)
    s+=nonzero(QUEUE,SKIP)+check_ne(MARKER,MAGIC,SKIP)+branch_equal(MARKER+1,OWN,SKIP)+branch_equal(MARKER+2,OWN,SKIP)+check_ne(MARKER+3,1,SKIP)
    s+=nonzero(range(MARKER+6,MARKER+11),SKIP)+branch_equal(MARKER+15,3001,SKIP)
    s+=f'@{MARKER+4}\nD=M\n@{MARKER+5}\nD=D|M\n@{SKIP}\nD;JEQ\n'
    s+=f'@{MODE}\nD=M+1\n@{MARKER+12}\nD=D-M\n@{SKIP}\nD;JNE\n@{MODE}\nD=M\n@{MARKER+11}\nD=D+M\nD=D-1\n@{SKIP}\nD;JNE\n'
    s+=branch_equal(MARKER+13,MARKER+4,SKIP)+branch_equal(MARKER+14,MARKER+5,SKIP)
    # Strictly a trial: no valid snapshot exists yet; recapture all words.
    s+=clear(*FIXTURE)+move([3001,OWN],[F+1,F+2])+put(F+3,1)+'@WR_STORAGE_FONT_DONE\nD=A\n@5640\nM=D\n'+jump('WR_FONT_CAPTURE')
    s+=label('WR_STORAGE_FONT_DONE')+page_token()+witness()+f'@{F+4}\nD=M\n@WR_STORAGE_RECORD\nD;JEQ\n@4\nD=D-A\n@WR_STORAGE_TRAP\nD;JEQ\n'+jump('WR_STORAGE_DONE')
    s+=label('WR_STORAGE_RECORD')+put(R,21079)+move([MODE,OWN,MARKER+2,MARKER+3,MARKER+4,MARKER+5,LENGTH],range(R+1,R+8))
    # Header/witness are bound to independently checked current marker.
    s+=move(range(R+1,R+7),range(R+65,R+71))+put(R+71,1)+move(range(TEXT,TEXT+56),range(R+8,R+64))
    s+='@WR_STORAGE_RECEIPT_DONE\nD=A\n@5604\nM=D\n'+jump('WR_CAPTURE_STORE')
    s+=label('WR_STORAGE_RECEIPT_DONE')+page_token()+witness()+f'@{R+72}\nD=M\n@4\nD=D-A\n@WR_STORAGE_TRAP\nD;JEQ\n'
    s+=label('WR_STORAGE_DONE')+'@WR_STORAGE_CONTINUE\nD=A\n'+jump(CLEAN)
    s+=label('WR_STORAGE_TRAP')+'@'+TRAP+'\nD=A\n'
    s+=label(CLEAN)+f'@{RET}\nM=D\n'+put(PTR,R)+label('WR_STORAGE_ZERO')+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@5693\nD=D-A\n@WR_STORAGE_ZERO\nD;JLT\n'
    s+=put(PTR,R)+label('WR_STORAGE_VERIFY')+f'@{PTR}\nA=M\nD=M\n@{TRAP}\nD;JNE\n@{PTR}\nMD=M+1\n@5693\nD=D-A\n@WR_STORAGE_VERIFY\nD;JLT\n'
    s+=clear(PTR,*FIXTURE)+f'@{RET}\nD=M\nM=0\nA=D\n0;JMP\n'
    s+=label(SKIP)+clear(*FIXTURE,PTR,RET)+jump('WR_STORAGE_CONTINUE')
    return wide+s
