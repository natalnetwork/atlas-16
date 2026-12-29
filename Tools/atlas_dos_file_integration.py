"""DOS1d3b: candidate checked record-to-file service in real SDK32/0.39.

Fixture-only common FILE gate. No production scheduler or app syscall.
The isolated DOS1d3a and preceding DOS1d2 remain unchanged.
"""
from atlas_dos_metadata import clear,label,jump,move,branch_equal,replace_once,check_ne
from atlas_dos_snapshot import LOW_RELOCATION,CANDIDATE_LAYOUT as L
from atlas_dos_snapshot_integration import STATE,COUNT,EVENT,GATE_BUSY,EVENTS,event_test,gate_source
from atlas_dos_snapshot_reader import components as reader_components,ready_check,clear_results,revoke,revoke_handles,status,OUT as QOUT,QUERY_ID
from build_atlas_os_overlay_candidate import partition
import atlas_dos_file_data as F

FILE_ID=QUERY_ID+1
TOWNER,TTOKEN,TINDEX,TVALID=range(3574,3578)
TICKET=range(TOWNER,TVALID+1)
META=[LOW_RELOCATION[a] for a in range(439,444)]
INPUT_META=list(range(F.LB,F.ARM+1))
def clear_ticket():return clear(*TICKET)
def clear_file():return F.revoke()+clear(*INPUT_META)
def revoke_all():return revoke()+clear_ticket()+clear_file()
def file_status(v):return F.setv(F.OUT,v)+jump('DOS1D_RETURN')
def file_ready():
    return ready_check().replace('META_CORRUPT','DATA_CORRUPT')+check_ne(43,0,'DATA_CORRUPT')
def query_ticket():
    return clear_ticket()+move([L['OWNER'],L['HANDLE'],L['RESULT_INDEX']],[TOWNER,TTOKEN,TINDEX])+ready_check()+F.setv(TVALID,1)+ready_check()
def file_entry():
    # Pending complete-file scan owns the one HAL and is not interrupted
    # by any other operation. Actual FS_STEP is suppressed until drain.
    s=label('DOS1D_FILE')+check_ne(F.STATE,1,'FILE_IDLE')+jump('DATA_ENTRY')
    s+=label('FILE_IDLE')+clear(*range(F.OUT,F.OUT+5))+check_ne(F.OP,1,'DATA_ENTRY')
    # OPEN may not replace an existing verified file. It consumes a
    # ticket only on the idle path; no fixture-provided metadata used.
    s+=check_ne(F.STATE,0,'DATA_BUSY')+clear(*INPUT_META)+check_ne(TVALID,1,'FILE_BAD_TICKET')
    s+=clear(TVALID)+ready_check()+branch_equal(TOWNER,F.OWNER,'FILE_BAD_TICKET')+branch_equal(TTOKEN,F.TOKEN,'FILE_BAD_TICKET')
    s+=F.nonzero(TOWNER,'FILE_BAD_TICKET')+F.nonzero(TTOKEN,'FILE_BAD_TICKET')
    s+=check_ne(QOUT,1,'FILE_BAD_TICKET')+branch_equal(TINDEX,QOUT+2,'FILE_BAD_TICKET')
    # The retained private index/name belong to the successful STEP;
    # re-read the exact protected record, check CRC/name/size/extent,
    # and compare the five metadata words to the first result.
    s+=branch_equal(TINDEX,L['RESULT_INDEX'],'FILE_BAD_TICKET')
    for a,b in zip(range(QOUT+3,QOUT+12),range(L['RESULT_NAME'],L['RESULT_NAME']+9)):
        s+=branch_equal(a,b,'FILE_BAD_TICKET')
    s+=check_ne(43,0,'FILE_BUSY')+check_ne(27,0,'FILE_BUSY')+check_ne(33,0,'FILE_BUSY')+f'@31\nD=M-1\n@FILE_BUSY\nD;JEQ\n'
    s+=jump('SNAP_READ')
    s+=label('FILE_MATCH_DONE')+ready_check()+check_ne(F.OP,1,'FILE_BAD_TICKET')+branch_equal(TOWNER,F.OWNER,'FILE_BAD_TICKET')+branch_equal(TTOKEN,F.TOKEN,'FILE_BAD_TICKET')
    for a,b in zip(META,range(QOUT+12,QOUT+17)):s+=branch_equal(a,b,'META_CORRUPT')
    s+=move(META,range(F.LB,F.SUM+1))+clear_ticket()+F.setv(F.ARM,1)+jump('DATA_ENTRY')
    s+=label('FILE_BAD_TICKET')+clear_ticket()+file_status(F.BAD_HANDLE)
    s+=label('FILE_BUSY')+clear_ticket()+file_status(F.BUSY)
    s+=label('FILE_META_CORRUPT')+file_status(F.CORRUPT)
    return s
def data_page():
    s=F.source()
    # Exclude isolated entry jump/embedded HAL. The linked source's
    # actual SECTOR_STEP runs in common ROM with FS_STEP continuation.
    s=s[len(jump('DATA_ENTRY')):s.index(label('SECTOR_STEP'))]
    s=s.replace(F.ready(),F.ready()+file_ready())
    s=replace_once(s,label('DATA_CORRUPT')+F.revoke(),label('DATA_CORRUPT')+revoke_all())
    # IO faults revoke only the slot (mount metadata remains usable);
    # clear internal raw metadata/ARM whenever no file remains.
    tail=label('DATA_RETURN')+jump('DATA_RETURN')+label('DATA_YIELD')+jump('DATA_YIELD')+label('DATA_FATAL')+clear(*range(F.OUT,F.OUT+5),F.STATE,F.HANDLE)+label('DATA_TRAP')+jump('DATA_TRAP')
    new=label('DATA_RETURN')+check_ne(F.STATE,0,'DATA_RETURN_LIVE')+clear(*INPUT_META)+label('DATA_RETURN_LIVE')+jump('DOS1D_RETURN')+label('DATA_YIELD')+jump('DOS1D_RETURN')+label('DATA_FATAL')+jump('DOS1D_FATAL')
    return replace_once(s,tail,new)
def components(source):
    h,_,page=reader_components(source)
    # No normal SDK path requests the FILE gate. Pending staged reader
    # consumes HAL responses via the normal SECTOR_STEP, but legacy
    # FS_STEP cannot claim a pending read or consume a queued command.
    h=replace_once(h,label('FS_STEP'),label('FS_STEP')+f'@{F.STATE}\nD=M-1\n@CONSOLE_STEP\nD;JEQ\n')
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear_file()+clear_ticket()+clear(F.HW,F.BANK_BUSY)+label('DOS1D_COLD_DONE'))
    h=replace_once(h,label('FAIL')+revoke(),label('FAIL')+revoke_all())
    # Fatal gate retains no visible file result. If HAL is outstanding
    # the fixture stops further kernel work; real reset/drain proof future.
    common=gate_source(events=EVENTS+('QUERY','FILE'),fatal_extra=revoke_handles()+clear_ticket()+clear_file())
    common+=label('DOS1D_AFTER_QUERY')+jump('DOS1D_AFTER_QUERY')+label('DOS1D_AFTER_FILE')+jump('DOS1D_AFTER_FILE')
    page=replace_once(page,event_test(QUERY_ID,'DOS1D_QUERY'),event_test(QUERY_ID,'DOS1D_QUERY')+event_test(FILE_ID,'DOS1D_FILE'))
    # Existing parser event dispatch precedes QUERY test, so guard every
    # internal parser entry before any event dispatch.
    start=label('DOS1D_PAGE_ENTRY')+check_ne(GATE_BUSY,1,'DOS1D_FATAL')+check_ne(25760,3,'DOS1D_FATAL')
    guard=check_ne(F.BANK_BUSY,0,'DOS1D_FATAL')+check_ne(F.STATE,1,'DOS1D_DISPATCH')+event_test(QUERY_ID,'DOS1D_DISPATCH')+event_test(FILE_ID,'DOS1D_DISPATCH')+jump('DOS1D_FATAL')+label('DOS1D_DISPATCH')
    page=replace_once(page,start,start+guard)
    page=page.replace(revoke(),revoke_all())
    page=replace_once(page,label('META_CORRUPT')+revoke_all()+event_test(QUERY_ID,'DOS1D_QUERY_CORRUPT'),label('META_CORRUPT')+revoke_all()+event_test(FILE_ID,'FILE_META_CORRUPT')+event_test(QUERY_ID,'DOS1D_QUERY_CORRUPT'))
    page=replace_once(page,label('DOS1D_QUERY')+clear_results(),label('DOS1D_QUERY')+clear_results()+clear_ticket()+check_ne(F.STATE,1,'DOS1D_QUERY_IDLE')+status(F.BUSY)+label('DOS1D_QUERY_IDLE'))
    # Owner teardown, only after the actual iterator accepts the owner.
    # A verified file survives independent queries, but not its owner's
    # successful teardown. Pending open rejected above.
    tail=label('DOS1D_STATUS_ONLY')+ready_check()+move([L['STATUS']],[QOUT])+jump('DOS1D_RETURN')
    new=label('DOS1D_STATUS_ONLY')+ready_check()+check_ne(L['STATUS'],1,'FILE_QUERY_STATUS')+check_ne(L['OP'],4,'FILE_QUERY_STATUS')+check_ne(F.STATE,2,'FILE_QUERY_STATUS')+branch_equal(F.OWN,L['OWNER'],'FILE_QUERY_STATUS')+clear_file()+label('FILE_QUERY_STATUS')+move([L['STATUS']],[QOUT])+jump('DOS1D_RETURN')
    page=replace_once(page,tail,new)
    # Only a successfully matched STEP creates a one-use ticket.
    page=replace_once(page,move(META,range(QOUT+12,QOUT+17))+ready_check()+status(1),move(META,range(QOUT+12,QOUT+17))+query_ticket()+status(1))
    # Single checked record reader; select fixed continuation according
    # to the checked common gate event, never a request-supplied PC.
    page=replace_once(page,jump('DOS1D_MATCH_DONE'),event_test(FILE_ID,'FILE_MATCH_DONE')+jump('DOS1D_MATCH_DONE'))
    page+=file_entry()+data_page()
    return h,common,page
def build(source):
    h,common,page=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=common,extra_page=page)
