"""DOS1d2: internal native owner iterator using the real in-ROM snapshot.

Opt-in derived source, not a released ABI or a real lease provider. Query
is a fixed fixture-only common entry. No public raw parser status/metadata,
sector requests, file payload data or device writes from the reader.
"""
from atlas_dos_metadata import clear,label,jump,move,branch_equal,replace_once,check_ne
from atlas_dos_snapshot import LOW_RELOCATION,RELOCATION,CANDIDATE_LAYOUT as L,save_lease,lease_check,record_read
from atlas_dos_snapshot_integration import (STATE,COUNT,EVENT,GATE_BUSY,EVENTS,relocate,
    event_test,gate_source,page_source,hooked)
from atlas_dos_find import source as iterator_source
from build_atlas_os_overlay_candidate import partition
OUT=RELOCATION[400];HEADER=RELOCATION[263]
QUERY_ID=len(EVENTS)+1
SLOTS=list(range(L['SLOTS'],L['SLOTS_END'],L['SLOT_SIZE']))
def clear_results():
    return clear(*range(OUT,OUT+17),*range(L['STATUS'],L['RESULT_END']))
def revoke_handles():
    return clear(L['MOUNTED'],L['COUNT'],*SLOTS)+clear_results()
def revoke():
    return clear(STATE,COUNT)+revoke_handles()
def header_check():
    code=check_ne(20,2,'META_CORRUPT')
    for a,b in zip(range(45,50),range(HEADER,HEADER+5)):code+=branch_equal(a,b,'META_CORRUPT')
    return code
def ready_check():
    return (check_ne(STATE,2,'META_CORRUPT')+check_ne(L['MOUNTED'],1,'META_CORRUPT')
        +header_check()+relocate(lease_check())+branch_equal(COUNT,L['COUNT'],'META_CORRUPT')
        +branch_equal(COUNT,245,'META_CORRUPT')+branch_equal(COUNT,47,'META_CORRUPT')
        +f'@{COUNT}\nD=M\n@META_CORRUPT\nD;JLT\n@256\nD=D-A\n@META_CORRUPT\nD;JGT\n')
def status(v):
    return f'@{v}\nD=A\n@{OUT}\nM=D\n'+jump('DOS1D_RETURN')
def query_source():
    code=label('DOS1D_QUERY')+clear_results()+f'@{STATE}\nD=M\n@DOS1D_NO_MOUNT\nD;JEQ\nD=D-1\n@DOS1D_NO_MOUNT\nD;JEQ\n'
    code+=ready_check()+f'@{L["OP"]}\nD=M\n@DOS1D_BAD_REQUEST\nD;JLE\n@4\nD=D-A\n@DOS1D_BAD_REQUEST\nD;JGT\n'+jump('DOS_CALL')
    code+=label('DOS1D_NO_MOUNT')+revoke_handles()+status(6)
    code+=label('DOS1D_BAD_REQUEST')+status(9)
    code+=label('DOS1D_AFTER_DOS')+check_ne(L['STATUS'],10,'DOS1D_DOS_NOT_CORRUPT')+jump('META_CORRUPT')+label('DOS1D_DOS_NOT_CORRUPT')+ready_check()
    code+=f'@{L["STATUS"]}\nD=M-1\n@DOS1D_STATUS_ONLY\nD;JNE\n@{L["OP"]}\nD=M\n@2\nD=D-A\n@SNAP_READ\nD;JEQ\n'
    # OPEN alone emits a new token. STEP's result has a fully checked
    # name and metadata. No other request can publish either.
    code+=move([L['RESULT_HANDLE']],[OUT+1])+label('DOS1D_STATUS_ONLY')+ready_check()+move([L['STATUS']],[OUT])+jump('DOS1D_RETURN')
    code+=label('DOS1D_MATCH_DONE')+ready_check()+move(range(L['RESULT_HANDLE'],L['RESULT_END']),range(OUT+1,OUT+12))+move([LOW_RELOCATION[a] for a in range(439,444)],range(OUT+12,OUT+17))+ready_check()+status(1)
    return code
def checked_iterator():
    s=iterator_source(layout=L)
    # Under the candidate trusted memory boundary, protect indirect
    # cursor and saved-mask traversal even if a private record is malformed.
    old=f'@{L["INDEX"]}\nM=D\n@{L["COUNT"]}\nD=D-M\n@DOS_END\nD;JGE\n'
    new=f'@{L["INDEX"]}\nM=D\n@DOS_CORRUPT\nD;JLT\n@{L["COUNT"]}\nD=D-M\n@DOS_CORRUPT\nD;JGT\n@DOS_END\nD;JEQ\n'
    # Revalidate normalized mask termination/character set in the
    # fixed 21-word field before any matcher follows stored pointers.
    new+=f'''@{L["SLOT"]}
D=M
@3
D=D+A
@{L["PTR"]}
M=D
@21
D=A
@{L["LEFT"]}
M=D
(DOS_CHECK_MASK)
@{L["PTR"]}
A=M
D=M
@{L["CH"]}
M=D
@DOS_CHECK_MASK_ZERO
D;JEQ
@DOS_CORRUPT
D;JLT
@48
D=D-A
@DOS_CHECK_MASK_LETTER
D;JLT
@9
D=D-A
@DOS_CHECK_MASK_NEXT
D;JLE
(DOS_CHECK_MASK_LETTER)
@{L["CH"]}
D=M
@65
D=D-A
@DOS_CHECK_MASK_SPECIAL
D;JLT
@25
D=D-A
@DOS_CHECK_MASK_NEXT
D;JLE
(DOS_CHECK_MASK_SPECIAL)
'''
    for n in (42,63,45,46,95):
        new+=f'@{L["CH"]}\nD=M\n@{n}\nD=D-A\n@DOS_CHECK_MASK_NEXT\nD;JEQ\n'
    new+=jump('DOS_CORRUPT')+label('DOS_CHECK_MASK_NEXT')+f'@{L["PTR"]}\nM=M+1\n@{L["LEFT"]}\nMD=M-1\n@DOS_CHECK_MASK\nD;JGT\n'+jump('DOS_CORRUPT')+label('DOS_CHECK_MASK_ZERO')+f'@{L["LEFT"]}\nD=M\n@21\nD=D-A\n@DOS_CORRUPT\nD;JEQ\n'
    s=replace_once(s,old,new)
    # No app or public entry can reach DOS_CALL; its former test-only
    # terminal return is now a fixed internal dispatch continuation.
    return replace_once(s,label('DOS_RETURN')+jump('DOS_RETURN'),label('DOS_RETURN')+jump('DOS1D_AFTER_DOS'))
def reader_page():
    s=page_source()
    s=replace_once(s,jump('DOS1D_FATAL')+label('DOS1D_INIT'),event_test(QUERY_ID,'DOS1D_QUERY')+jump('DOS1D_FATAL')+label('DOS1D_INIT'))
    s=replace_once(s,label('DOS1D_INIT')+clear(STATE,COUNT),label('DOS1D_INIT')+revoke())
    s=replace_once(s,relocate(save_lease())+f'@{STATE}\nM=1\n',relocate(save_lease())+move(range(45,50),range(HEADER,HEADER+5))+f'@{STATE}\nM=1\n')
    s=replace_once(s,jump('SNAP_CAPTURE'),header_check()+jump('SNAP_CAPTURE'))
    s=replace_once(s,relocate(lease_check())+f'@2\nD=A\n@{STATE}\nM=D\n',header_check()+relocate(lease_check())+move([COUNT],[L['COUNT']])+f'@{L["MOUNTED"]}\nM=1\n@2\nD=A\n@{STATE}\nM=D\n')
    s=replace_once(s,label('META_CORRUPT')+clear(STATE,COUNT)+jump('DOS1D_RETURN'),label('META_CORRUPT')+revoke()+event_test(QUERY_ID,'DOS1D_QUERY_CORRUPT')+jump('DOS1D_RETURN')+label('DOS1D_QUERY_CORRUPT')+status(10))
    # Reuse exact record read+CRC+extent routine, but never expose its
    # isolated fixture's legacy raw HAL output/status in the shared OS.
    raw=record_read(L)
    tail=move(range(439,444),range(110,115))+'@9\nD=A\n@44\nM=D\n'+jump('META_PROBE_OK')
    raw=replace_once(raw,tail,jump('DOS1D_MATCH_DONE'))
    return s+query_source()+relocate(raw)+checked_iterator()+jump('DOS1D_FATAL')
def components(source):
    h=hooked(source)
    h=replace_once(h,label('DOS1D_COLD_DONE'),revoke_handles()+clear(L['HIGH_WATER'])+label('DOS1D_COLD_DONE'))
    h=replace_once(h,label('FAIL')+clear(STATE,COUNT),label('FAIL')+revoke())
    common=gate_source(events=EVENTS+('QUERY',),fatal_extra=revoke_handles())
    # No call site in the ordinary SDK, only the explicitly test-only
    # entry PC; a fixed return stop permits real CPU verification.
    common+=label('DOS1D_AFTER_QUERY')+jump('DOS1D_AFTER_QUERY')
    return h,common,reader_page()
def build(source):
    h,common,page=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=common,extra_page=page)
