"""Current executable/full font proof inside synthetic PRE phase.

Separate opt-in from verified pair capture; no partial draw or real
storage allocation. Reuses the exact pinned executable comparison.
"""
import re
from hackasm import strip_line
from atlas_dos_metadata import check_ne,label,jump,clear,move,replace_once
from atlas_modal_alert_link import put,require_range
from atlas_native_writer_gate import RESULT,OWN,TRAP
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from atlas_writer_marker_live import PRE,BUSY,token,witness
from atlas_writer_receipt_pair_live import ROOT,BAD,END,PTR
from atlas_writer_storage_irq import allow_timer
BASE='42b3df04d47b90105b38632e096d2ac3385d3ffd72c5d21fbe4a349197675d23'
F=5800;FEND=5852
def font_compare_body():
    raw=(ROOT/'Software/os/graphics_writer_font_capture.asm').read_text()
    raw=allow_timer(raw,'WFC_CLEAR','WFC_IRQ_OK')
    raw=re.sub(r'\bWFC_', 'WPFC_',raw).replace('WR_FONT_CAPTURE','WR_PAIR_FONT_CAPTURE_UNUSED').replace('WR_FONT_COMPARE','WR_PAIR_FONT_COMPARE')
    out=[]
    for line in raw.splitlines():
        v=strip_line(line)
        if (ma:=re.fullmatch(r'@(\d+)',v)) and 12140<=int(ma[1])<=12192:
            line=f'@{int(ma[1])-12140+F}'
        out.append(line)
    return '\n'.join(out)+'\n'
def transform(m,p6):
    # Existing cross-page gate back to WR_MARKER_PAGE, not another new
    # common trampoline. Internal RESULT=1/2 uniquely marks identity
    # continuation; all normal common marker entries require RESULT=0.
    m=replace_once(m,label('WR_MARKER_PAGE'),label('WR_MARKER_PAGE')+f'@{RESULT}\nD=M\n@WR_PAIR_ID_RETURN\nD;JNE\n')
    p6=replace_once(p6,label('WRITER_ID_DONE')+f'@{RESULT}\nM=D\n',
        label('WRITER_ID_DONE')+f'@{RESULT}\nM=D\n'+check_ne(GATE_BUSY,BUSY,'WR_PAIR_ID_ORDINARY')+check_ne(EVENT,PRE,TRAP)+require_range(RESULT,1,TRAP)+f'@{RESULT}\nM=M+1\n'+jump('WR_MARKER_PAGE')+label('WR_PAIR_ID_ORDINARY'))
    anchor=label('WR_PAIR_MARKER_CHECKED')+token()+witness()+check_ne(5517,0,BAD)
    s=anchor+jump('WRITER_ID')+label('WR_PAIR_ID_RETURN')+token()+witness()+check_ne(EVENT,PRE,TRAP)+require_range(RESULT,2,TRAP)
    s+=f'@{RESULT}\nM=M-1\n'+label('WR_PAIR_ID_OBSERVED')+f'@{RESULT}\nD=M\nM=0\n@{BAD}\nD;JEQ\n'
    s+=move([3001,OWN],[F+1,F+2])+put(F+3,1)+f'@WR_PAIR_FONT_RETURN\nD=A\n@{F}\nM=D\n'+jump('WR_PAIR_FONT_COMPARE')
    s+=label('WR_PAIR_FONT_RETURN')+token()+witness()+check_ne(EVENT,PRE,TRAP)+label('WR_PAIR_FONT_OBSERVED')
    s+=f'@{F+4}\nD=M\n@WR_PAIR_FONT_OK\nD;JEQ\n@4\nD=D-A\n@WR_PAIR_CLEAN_TRAP\nD;JEQ\n'+jump(BAD)+label('WR_PAIR_FONT_OK')
    m=replace_once(m,anchor,s)
    # Both temporaries are owned sequentially by the same PRE phase.
    old=f'@{END+1}\nD=D-A\n'
    assert m.count(old)==2
    m=m.replace(old,f'@{FEND+1}\nD=D-A\n')
    return m+font_compare_body(),p6
