"""DOS2z: explicit native continuation of the retained SYS43 transaction.

Private SYS45 envelope: little-endian operation 2 + 1..510 bytes,
or 4/5 alone. Offset and transaction are kernel-held, never supplied by
the app. COMMIT and ABORT release only after a verified terminal receipt.
"""
import re
from atlas_dos_metadata import check_ne,branch_equal,label,jump,move,clear,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from atlas_atx3_file_begin import TYPE,JOB,scope,irq
from atlas_atx3_file_stage import MARK,LENGTH,OWNER,MODE,START,END,PTR,LEFT,SRC,DST,scrub_loop
from atlas_dos_write_gate import ARM,RESULT,BOOT,EPOCH,OP,FLAGS,LENGTH as WLEN,TX,OFFSET,NAME,PENDING,PAYLOAD,max32,le32,required_nonzero
from atlas_atx3_file_begin_dispatch import TRAP,BSTATE,BOWNER,BMODE,BBOOT,BEPOCH,BTX,BTOTAL,BNAME,BLOCAL,BCODE
from atlas_atx3_file_dispatch_bank import SCRATCH,remove_exclusive_checks
from atlas_atx3_file_save import BOP,BOUT,BGEN,BSECT,BDIG,NEXT,BDIAG,BAD,SAVE_TYPE

BASE='df29473fdc95da9e69c75ef833a98f202d7a6e6b572ef14625c265ef34e30b25'
STREAM_TYPE,STAGE_EVENT,DISPATCH_EVENT=6,20,21
BPOS,BEND=3707,3709
EXTRA=tuple(range(BPOS,BEND+2))
LOCAL='DOS2Z_LOCAL_DENY';SCOPE_FAIL='DOS2Z_SCOPE_FAIL'

def bank_scope(fail,tag):
    s=scope().replace(check_ne(TYPE,2,'DOS2U_TRAP'),check_ne(TYPE,STREAM_TYPE,'DOS2U_TRAP'))
    return remove_exclusive_checks(s).replace('@DOS2U_TRAP\n','@'+fail+'\n')+irq(tag).replace('@DOS2U_TRAP\n','@'+fail+'\n')

def stage_cleanup(tag):
    return scrub_loop(START,END,'DOS2Z_'+tag+'_DATA')+scrub_loop(LENGTH,PTR,'DOS2Z_'+tag+'_META')+clear(PTR,MARK,TYPE,JOB,BOP,NEXT,*range(BEND,BEND+2))

def entry():
    s=label('DOS2Z_BODY')+bank_scope(SCOPE_FAIL,'Z_BODY')+check_ne(MARK,3,SCOPE_FAIL)+check_ne(JOB,1,SCOPE_FAIL)
    s+=nonzero([*range(OP,PENDING),BOP,NEXT,*range(BEND,BEND+2)],SCOPE_FAIL)
    s+=f'@{BSTATE}\nD=M\n@DOS2Z_NO_TX\nD;JEQ\n'+check_ne(BSTATE,2,SCOPE_FAIL)+branch_equal(BOWNER,OWNER,SCOPE_FAIL)+branch_equal(BMODE,MODE,SCOPE_FAIL)
    s+=required_nonzero([BTX,BTX+1],SCOPE_FAIL)+max32(BPOS,SCOPE_FAIL)+max32(BTOTAL,SCOPE_FAIL)+le32(BPOS,BTOTAL,'DOS2Z_POS_BOUND',SCOPE_FAIL)
    s+=require_range(LENGTH,512,LOCAL)+f'@{LENGTH}\nD=M\n@2\nD=D-A\n@{LOCAL}\nD;JLT\n@{START}\nD=M\n@2\nD=D-A\n@DOS2Z_CHUNK\nD;JEQ\n@2\nD=D-A\n@DOS2Z_COMMIT\nD;JEQ\nD=D-1\n@DOS2Z_ABORT\nD;JEQ\n'+jump(LOCAL)
    s+=label('DOS2Z_CHUNK')+f'@{LENGTH}\nD=M\n@2\nD=D-A\n@{LOCAL}\nD;JLE\n@{LEFT}\nM=D\n@{BPOS}\nD=D+M\n@{BEND}\nM=D\n'+move([BPOS+1],[BEND+1])
    s+=f'@{BEND}\nD=M\n@DOS2Z_END_CARRY_OK\nD;JLT\n@{LEFT}\nD=D-M\n@DOS2Z_END_CARRY_OK\nD;JGE\n@{BEND+1}\nM=M+1\n'+label('DOS2Z_END_CARRY_OK')
    s+=max32(BEND,LOCAL)+le32(BEND,BTOTAL,'DOS2Z_END_BOUND',LOCAL)+clear(LEFT)+put(BOP,2)+jump('DOS2Z_SUBMIT')
    s+=label('DOS2Z_COMMIT')+check_ne(LENGTH,2,LOCAL)+branch_equal(BPOS,BTOTAL,LOCAL)+branch_equal(BPOS+1,BTOTAL+1,LOCAL)+put(BOP,4)+jump('DOS2Z_SUBMIT')
    s+=label('DOS2Z_ABORT')+check_ne(LENGTH,2,LOCAL)+put(BOP,5)+jump('DOS2Z_SUBMIT')
    # Only after all local checks is the previous open state transitioned to
    # awaiting reply. Every actual submission uses the independent echo.
    s+=label('DOS2Z_SUBMIT')+clear(BLOCAL,BCODE)+put(BSTATE,1)+jump('DOS2Y_SEND')
    s+=label('DOS2Z_NO_TX')+jump(LOCAL)
    # No transport state changed. Preserve an open transaction and let
    # the app supply another valid event or ABORT. BCODE denotes local
    # invalid request (46); BLOCAL=2 distinguishes it from host response.
    s+=label(LOCAL)+clear(LEFT)+put(BLOCAL,2)+put(BCODE,46)+stage_cleanup('DENY')+jump('DOS2X_RETURN')
    s+=label(SCOPE_FAIL)+put(BSTATE,3)+put(BLOCAL,3)+jump(TRAP)
    return s

def fill():
    # Descriptor common header already contains only retained native
    # identity. CHUNK has app bytes but its offset is kernel progress.
    s=label('DOS2Z_FILL')+f'@{BOP}\nD=M\n@2\nD=D-A\n@DOS2Y_READY\nD;JNE\n'+move([BPOS,BPOS+1],[OFFSET,OFFSET+1])
    s+=f'@{LENGTH}\nD=M\n@2\nD=D-A\n@{WLEN}\nM=D\n@{LEFT}\nM=D\n'+put(SRC,START+1)+put(DST,PAYLOAD)+jump('DOS2Y_COPY')
    return s

def receipt():
    s=label('DOS2Z_REPLY')+bank_scope(BAD,'Z_REPLY')+check_ne(BSTATE,1,BAD)+check_ne(MARK,3,BAD)+check_ne(JOB,1,BAD)+branch_equal(BOWNER,OWNER,BAD)+branch_equal(BMODE,MODE,BAD)+check_ne(RESULT,1,BAD)
    s+=''.join(branch_equal(a,b,BAD) for a,b in zip(range(4384,4391),[*range(BBOOT,BEPOCH+2),BOWNER]))
    s+=branch_equal(4392,BTX,BAD)+branch_equal(4393,BTX+1,BAD)
    s+=f'@{BOP}\nD=M\n@2\nD=D-A\n@DOS2Z_CHUNK_REPLY\nD;JEQ\n@2\nD=D-A\n@DOS2Y_COMMIT_REPLY\nD;JEQ\nD=D-1\n@DOS2Z_ABORT_REPLY\nD;JEQ\nD=D-1\n@DOS2Y_RELEASE_REPLY\nD;JEQ\n'+jump(BAD)
    def data_match(pos):
        return branch_equal(4394,pos,BAD)+branch_equal(4395,pos+1,BAD)+branch_equal(4396,BTOTAL,BAD)+branch_equal(4397,BTOTAL+1,BAD)+''.join(branch_equal(a,b,BAD) for a,b in zip(range(4424,4432),range(BNAME,BNAME+8)))
    s+=label('DOS2Z_CHUNK_REPLY')+check_ne(4382,513,BAD)+check_ne(4383,0,BAD)+check_ne(4391,256,BAD)+data_match(BEND)
    s+=move([BEND,BEND+1],[BPOS,BPOS+1])+put(BLOCAL,1)+clear(BCODE)+stage_cleanup('CHUNK')+put(BSTATE,2)+jump('DOS2X_RETURN')
    s+=label('DOS2Z_ABORT_REPLY')+check_ne(4382,1281,BAD)+check_ne(4383,30,BAD)+check_ne(4391,514,BAD)+data_match(BPOS)+put(BOUT,2)+jump('DOS2Y_RETAIN')
    return s

def widen(s):
    # W/Y exact prior branches use a distinct typed-allow label. Stream
    # has a separate checked entry; widening only the shared gate markers
    # permits the same guard to accept its already materialized stage.
    pat=r'@3\nD=D-A\n@(DOS2(?:U_TRAP|W_TRAP|W_LOST|W_REPLY_BAD))\nD;JNE\n\((DOS2Y_TYPE_[^\n]+)\)\n'
    s,n=re.subn(pat,lambda m:f'@3\nD=D-A\n@{m[2]}\nD;JEQ\nD=D-1\n@{m[1]}\nD;JNE\n({m[2]})\n',s)
    return s

def transform(h,c,p6,p7):
    a='D=D-1\n@DOS2Y_ENTRY\nD;JEQ\n@A3E_FORMAT\n'
    h=replace_once(h,a,a.replace('@A3E_FORMAT\n','D=D-1\n@DOS2Z_ENTRY\nD;JEQ\n@A3E_FORMAT\n'))
    a=label('DOS2S_SHARED_ENTER')
    c=replace_once(c,a,jump('DOS2S_SHARED_ENTER')+label('DOS2Z_ENTRY')+nonzero(SCRATCH,'DOS2R_LOADER_TRAP')+put(EVENT,STAGE_EVENT)+a)
    a='@3\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'+label('DOS2S_RET_COMMON')
    c=replace_once(c,a,'@3\nD=D-A\n@DOS2S_RET_COMMON\nD;JEQ\nD=D-1\n@DOS2R_LOADER_TRAP\nD;JNE\n'+label('DOS2S_RET_COMMON'))
    a='@3\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'+label('DOS2U_PAGE_OK')
    p6=replace_once(p6,a,'@3\nD=D-A\n@DOS2U_PAGE_OK\nD;JEQ\nD=D-1\n@DOS2R_LOADER_TRAP\nD;JNE\n'+label('DOS2U_PAGE_OK'))
    a=label('ATX3_CHECK_SYS')+'@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@12\nD=D-A\n'
    p6=replace_once(p6,a,a.replace('@12\n','@13\n'))
    # Select the new role before legacy prepare, after successful render.
    a=label('DOS2Q_APP_REQUEST')+f'@{TYPE}\nD=M\n@DOS2U_PREPARE\nD;JNE\n'
    c=replace_once(c,a,label('DOS2Q_APP_REQUEST')+f'@{TYPE}\nD=M\n@6\nD=D-A\n@DOS2Z_PREPARE\nD;JEQ\n'+a[len(label('DOS2Q_APP_REQUEST')):])
    c+=label('DOS2Z_PREPARE')+nonzero(SCRATCH+(9926,ARM,PENDING),TRAP)+check_ne(MARK,2,TRAP)+check_ne(JOB,0,TRAP)+put(MARK,3)+put(JOB,1)+put(EVENT,DISPATCH_EVENT)+jump('DOS2X_ENTER')
    # X common gate must accept exactly 17/18/21; no arbitrary return.
    a='@DOS2X_ROLE_VALID\nD;JEQ\nD=D-1\n@'+TRAP+'\nD;JNE\n'+label('DOS2X_ROLE_VALID')
    c=replace_once(c,a,'@DOS2X_ROLE_VALID\nD;JEQ\nD=D-1\n@DOS2X_ROLE_VALID\nD;JEQ\n@3\nD=D-A\n@'+TRAP+'\nD;JNE\n'+label('DOS2X_ROLE_VALID'))
    a='@DOS2X_BEGIN_BODY\nD;JEQ\nD=D-1\n@'+TRAP+'\nD;JNE\n'+jump('DOS2X_REPLY_BODY')
    p7=replace_once(p7,a,'@DOS2X_BEGIN_BODY\nD;JEQ\nD=D-1\n@DOS2X_REPLY_BODY\nD;JEQ\n@3\nD=D-A\n@'+TRAP+'\nD;JNE\n'+jump('DOS2Z_BODY'))
    # Shared SEND and final return accept the explicit stream role.
    def shared(s,tag):
        a=check_ne(TYPE,SAVE_TYPE,BAD if tag=='SEND' else TRAP)
        fail=BAD if tag=='SEND' else TRAP
        ok='DOS2Z_SHARED_'+tag
        return replace_once(s,a,f'@{TYPE}\nD=M\n@{SAVE_TYPE}\nD=D-A\n@{ok}\nD;JEQ\nD=D-1\n@{fail}\nD;JNE\n'+label(ok))
    c=shared(c,'RETURN');p7=shared(p7,'SEND')
    a=clear(FLAGS,WLEN,OFFSET,OFFSET+1,*range(NAME,NAME+8))
    # This anchor is unique to the Y subsequent-op descriptor.
    p7=replace_once(p7,a,a+f'@{TYPE}\nD=M\n@{STREAM_TYPE}\nD=D-A\n@DOS2Z_FILL\nD;JEQ\n')
    # New reply is checked separately, including local transport denial.
    a=label('DOS2X_REPLY_BODY')
    p7=replace_once(p7,a,a+f'@{TYPE}\nD=M\n@{STREAM_TYPE}\nD=D-A\n@DOS2Z_REPLY\nD;JEQ\n')
    # New native transaction resets progress atomically before BEGIN.
    a=put(BSTATE,1)+jump('DOS2X_RETURN')
    p7=replace_once(p7,a,clear(*EXTRA)+a)
    # Terminal release retains receipt but clears expected end.
    a=clear(BOP,NEXT)+put(BLOCAL,1)
    p7=replace_once(p7,a,clear(*range(BEND,BEND+2))+a)
    a=label('DOS1D_COLD_DONE');h=replace_once(h,a,clear(*EXTRA)+a)
    a=label('DOS_OWNER_REVOKE')+check_ne(BSTATE,0,TRAP)+clear(BLOCAL,BCODE)
    c=replace_once(c,a,a+clear(*EXTRA))
    return widen(h),widen(c),widen(p6),widen(p7)+entry()+fill()+receipt()
