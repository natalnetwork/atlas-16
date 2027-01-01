"""Conservative deterministic fallback/failure cleanup for synthetic tail."""
from atlas_dos_metadata import check_ne,label,jump,clear,replace_once
from atlas_modal_alert_link import put
from atlas_native_writer_gate import TRAP
from atlas_dos_snapshot_integration import EVENT
from atlas_writer_marker_live import PRE
from atlas_writer_tail_blit import PLAN,TMP,READY,DRAW
BASE='2344d3a9f7336629359df2a3afc5a891e76c27e0b19d88889f8c1fb4ec2bf60f'
FAIL='WR_TAIL_DRAW_FAIL'
def transform(m):
    # A rejected PRE may rebind the marker with no pending target (for
    # example at exhausted 32-bit generation). It must not start a
    # partial draw. Discard its plan and continue with the full renderer.
    old=label('WR_MARKER_STORED')+check_ne(EVENT,PRE,'WR_MARKER_SCRUB')+check_ne(PLAN,READY,'WR_MARKER_SCRUB')+jump(DRAW)
    new=label('WR_MARKER_STORED')+check_ne(EVENT,PRE,'WR_MARKER_SCRUB')+check_ne(5521,1,'WR_TAIL_DISCARD_PLAN')+check_ne(PLAN,READY,'WR_TAIL_DISCARD_PLAN')+jump(DRAW)+label('WR_TAIL_DISCARD_PLAN')+clear(*range(PLAN,TMP+1))+jump('WR_MARKER_SCRUB')
    m=replace_once(m,old,new)
    # Any other rejected marker state must also discard live tail plan.
    m=replace_once(m,label('WR_MARKER_CLEAR_STATE'),label('WR_MARKER_CLEAR_STATE')+check_ne(EVENT,PRE,'WR_TAIL_MARKER_CLEAR_CONTINUE')+clear(*range(PLAN,TMP+1))+label('WR_TAIL_MARKER_CLEAR_CONTINUE'))
    # Only deterministic status returns reach this cleanup. Actual
    # backend bus error may halt the core prior to any software cleanup.
    start=m.index(label(DRAW));prefix=m[:start];draw=m[start:]
    for k in ('WR_TAIL_PAPER_DONE','WR_TAIL_CARET_DONE'):
        draw=replace_once(draw,label(k)+check_ne(13723,0,TRAP),label(k)+check_ne(13723,0,FAIL))
    for k in ('WR_TAIL_GLYPH1_DONE','WR_TAIL_GLYPH2_DONE'):
        draw=replace_once(draw,label(k)+check_ne(3021,0,TRAP),label(k)+check_ne(3021,0,FAIL))
    s=label(FAIL)+clear(13744,*range(PLAN,TMP+1))+put(13747,1)+put(6010,5500)+label('WR_TAIL_FAIL_ZERO')+f'@6010\nA=M\nM=0\n@6010\nMD=M+1\n@5562\nD=D-A\n@WR_TAIL_FAIL_ZERO\nD;JLT\n'+clear(6010)+jump(TRAP)
    return prefix+draw+s
