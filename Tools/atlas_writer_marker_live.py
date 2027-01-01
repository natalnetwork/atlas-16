"""Opt-in real Writer marker lifecycle, no valid receipt publication.

Prepare-before-full-draw and rebind after successful read-only capture.
Marker belongs to the inactive ATX2 queue only inside this experiment.
No external storage, no reuse authority, no released pin.
"""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_writer_render_identity import context
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK,TRAP
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_owner import ACTIVE,HIGH
from build_atlas_os_overlay_candidate import SELECTOR
BASE='ac47f06845fd14a90a9a745e5dee702459808267f466bac706d1fc2bb762e600'
MARKER=13800
MAGIC=0x5752
BUSY=13
PRE,GOOD,BAD=25,26,27
QUEUE=(13960,13961,13963)
SHARED=(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK)
SLOT=3001
PTR=5561
# Relocated test helper ABI: 5500 inner return, old marker5501..5516,
# 5520 transition return and 5521..5534 inputs, status5535,
# new marker5536..5551. Never live concurrently with other scratch helper.
def clear_valid():
    return clear(*(MARKER+i for i in (6,7,8,9,10,12,13,14)))
def inline(h,hook,all_):
    # All selected original labels start by setting their own A/D or
    # immediately jump to a routine which does; this is foreground entry.
    skip='WR_MARKER_INVALIDATE_NEXT_'+hook
    body=nonzero(QUEUE,skip)
    if all_:body+=clear(*range(MARKER,MARKER+16))
    else:body+=check_ne(MARKER,MAGIC,skip)+clear_valid()
    return replace_once(h,label(hook),label(hook)+body+label(skip))
def token():
    return (check_ne(GATE_BUSY,BUSY,TRAP)+f'@{EVENT}\nD=M\n@{PRE}\nD=D-A\n@{TRAP}\nD;JLT\n@2\nD=D-A\n@{TRAP}\nD;JGT\n'
            +check_ne(SELECTOR,2,TRAP)+require_range(SAVE_PAGE,7,TRAP)
            +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')
def witness():return branch_equal(ACTIVE,OWN,TRAP)+branch_equal(13722,MODE,TRAP)+branch_equal(2806,BANK,TRAP)
def common_entry(name,event,skip,need_magic):
    s=label(name)+nonzero(SHARED,skip)+nonzero(QUEUE,skip)+check_ne(14109,2,skip)+require_range(SELECTOR,7,skip)
    if need_magic:s+=check_ne(MARKER,MAGIC,skip)
    return s+put(EVENT,event)+jump('WR_MARKER_COMMON_ENTER')
def transform(h,c,m):
    h=replace_once(h,label('DOS1D_COLD_DONE'),label('DOS1D_COLD_DONE')+clear(MARKER))
    for hook in ('SHELL_APP_BEGIN','SHELL_APP_RESTORE'):h=inline(h,hook,True)
    for hook in ('WRITER_FONT_POLL','SHELL_APP_TEXT_SELECT'):h=inline(h,hook,False)
    h=replace_once(h,label('SHELL_APP_GUI_DRAW'),label('SHELL_APP_GUI_DRAW')+jump('WR_MARKER_PRE_ENTRY')+label('WR_MARKER_PRE_RESUME'))
    # A directly skipped read-only proof cannot leave a pending marker.
    # This candidate never permits either stored valid bit to be published.
    h=replace_once(h,label('WR_RENDER_ID_SKIP'),label('WR_RENDER_ID_SKIP')+nonzero(QUEUE,'WR_MARKER_SKIP_DONE')+
                  f'@{MARKER+12}\nD=M\n@WR_MARKER_SKIP_DONE\nD;JEQ\n'+clear_valid()+label('WR_MARKER_SKIP_DONE'))
    anchor=label('WR_RENDER_ID_RESUME')+jump('WR_RENDER_ID_SKIP')
    c=replace_once(c,anchor,label('WR_RENDER_ID_RESUME')+'@WR_MARKER_POST_GOOD\nD;JNE\n'+jump('WR_MARKER_POST_BAD'))
    c+=common_entry('WR_MARKER_PRE_ENTRY',PRE,'WR_MARKER_PRE_RESUME',True)
    c+=common_entry('WR_MARKER_POST_GOOD',GOOD,'WR_RENDER_ID_SKIP',False)
    c+=common_entry('WR_MARKER_POST_BAD',BAD,'WR_RENDER_ID_SKIP',True)
    c+=label('WR_MARKER_COMMON_ENTER')+move([SELECTOR,ACTIVE,13722,2806],[SAVE_PAGE,OWN,MODE,BANK])
    c+=f'@{SAVE_PAGE}\nD=M\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+jump('WR_MARKER_PAGE')
    c+=label('WR_MARKER_COMMON_RETURN')+token()+witness()+f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=f'@{EVENT}\nD=M\n'+clear(*SHARED)+f'@{PRE}\nD=D-A\n@WR_MARKER_PRE_RESUME\nD;JEQ\n'+jump('WR_RENDER_ID_SKIP')
    m+=label('WR_MARKER_PAGE')+token()+context('MARKER_ENTRY','WR_MARKER_PAGE_SKIP')+nonzero(QUEUE,'WR_MARKER_PAGE_SKIP')+witness()
    # Candidate volatile epoch is owner*identity lifetime within this
    # reset/launch-invalidated profile, not a document/HPS epoch. This
    # source-only path never publishes any receipt-valid bits.
    m+=move(list(range(MARKER,MARKER+16)),list(range(5501,5517)))
    m+=move([OWN,OWN,SLOT,MODE],[5522,5523,5525,5526])+put(5524,1)+put(5527,0)
    m+=f'@{MODE}\nD=M\n@WR_MARKER_TARGET_SET\nD;JNE\n@5527\nM=1\n'+label('WR_MARKER_TARGET_SET')
    m+=clear(5528,5529,5532,5533,5534)+put(5530,1)+put(5531,1)
    m+=f'@{EVENT}\nD=M\n@{PRE}\nD=D-A\n@WR_MARKER_DO_PRE\nD;JEQ\n'
    m+=check_ne(MARKER,MAGIC,'WR_MARKER_DO_BEGIN')+branch_equal(MARKER+1,OWN,'WR_MARKER_DO_BEGIN')+jump('WR_MARKER_DO_REBIND')
    m+=label('WR_MARKER_DO_BEGIN')+check_ne(EVENT,GOOD,'WR_MARKER_CLEAR_STATE')+put(5521,0)+jump('WR_MARKER_CALL')
    m+=label('WR_MARKER_DO_PRE')+put(5521,1)+jump('WR_MARKER_CALL')
    m+=label('WR_MARKER_DO_REBIND')+put(5521,7)
    m+=label('WR_MARKER_CALL')+'@WR_MARKER_DONE\nD=A\n@5520\nM=D\n'+jump('WR_MARKER_TRANSITION')
    m+=label('WR_MARKER_DONE')+token()+witness()+f'@5535\nD=M\n@WR_MARKER_ACCEPT\nD;JEQ\n'
    # On a rejected prepare (e.g. font/front change), rebind in the same
    # owner epoch with no receipts. Invalid state itself is discarded.
    m+=check_ne(5521,1,'WR_MARKER_CLEAR_STATE')+jump('WR_MARKER_DO_REBIND')
    m+=label('WR_MARKER_ACCEPT')+check_ne(5542,0,'WR_MARKER_CLEAR_STATE')+clear(MARKER)
    m+=move(list(range(5537,5552)),list(range(MARKER+1,MARKER+16)))+move([5536],[MARKER])+label('WR_MARKER_STORED')+jump('WR_MARKER_SCRUB')
    m+=label('WR_MARKER_CLEAR_STATE')+clear(*range(MARKER,MARKER+16))
    m+=label('WR_MARKER_SCRUB')+put(PTR,5500)+label('WR_MARKER_ZERO')+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@5561\nD=D-A\n@WR_MARKER_ZERO\nD;JLT\n'
    m+=put(PTR,5500)+label('WR_MARKER_VERIFY')+f'@{PTR}\nA=M\nD=M\n@{TRAP}\nD;JNE\n@{PTR}\nMD=M+1\n@5561\nD=D-A\n@WR_MARKER_VERIFY\nD;JLT\n'+clear(PTR)+label('WR_MARKER_SCRUBBED')
    m+=label('WR_MARKER_PAGE_SKIP')+token()+witness()+jump('WR_MARKER_COMMON_RETURN')
    return h,c,m
