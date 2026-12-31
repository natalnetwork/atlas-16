"""DOS2y opt-in one-event bounded SAVE, actual native BEGIN/CHUNK/COMMIT/RELEASE."""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,move,clear,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_atx3_file_begin import TYPE,JOB,scope,irq,BAD as LOCAL_BAD
from atlas_atx3_file_stage import MARK,LENGTH,OWNER,MODE,START,END,PTR,ROLE,LEFT,SRC,DST,TEMP,scrub_loop
from atlas_dos_write_gate import ARM,RESULT,BOOT,EPOCH,OP,FLAGS,LENGTH as WLEN,TX,OFFSET,NAME,PENDING,PAYLOAD
from atlas_atx3_file_begin_dispatch import TRAP,BSTATE,BOWNER,BMODE,BBOOT,BEPOCH,BTX,BTOTAL,BNAME,BLOCAL,BCODE,ECHO
from atlas_atx3_file_dispatch_bank import SCRATCH,remove_exclusive_checks

BASE='deb67adf97f3e08e9388392d8a6e19e97ac54eb57dbda13c9553e194fad68f74'
SAVE_TYPE,SAVE_EVENT=5,19
BOP,BOUT,BGEN,BSECT,BDIG,NEXT=3682,3683,3684,3688,3690,3706
BDIAG=3720;EXTRA=tuple(range(BOP,NEXT+1))+tuple(range(BDIAG,BDIAG+12))
BAD='DOS2W_REPLY_BAD'

def allow_type(s,segment):
 for trap in ('DOS2U_TRAP','DOS2W_TRAP','DOS2W_LOST','DOS2W_REPLY_BAD'):
  a=check_ne(TYPE,2,trap)
  for i in range(s.count(a)):
   ok=f'DOS2Y_TYPE_{segment}_{trap}_{i}'
   s=s.replace(a,f'@{TYPE}\nD=M\n@2\nD=D-A\n@{ok}\nD;JEQ\n@3\nD=D-A\n@{trap}\nD;JNE\n'+label(ok),1)
 return s

def length_guard(tag,fail):
 # Generic typed BEGIN remains exactly 56 bytes. SAVE adds at most
 # 456 bytes to that protected fixed envelope, exact uint32 length.
 ok='DOS2Y_LENGTH_OK_'+tag;save='DOS2Y_LENGTH_SAVE_'+tag
 return (f'@{TYPE}\nD=M\n@{SAVE_TYPE}\nD=D-A\n@{save}\nD;JEQ\n'+check_ne(LENGTH,56,fail)+jump(ok)+label(save)
         +require_range(LENGTH,512,fail)+check_ne(START+3,0,fail)+f'@{LENGTH}\nD=M\n@56\nD=D-A\n@{fail}\nD;JLT\n@{START+2}\nD=D-M\n@{fail}\nD;JNE\n'+label(ok))

def echo_check():
 # Existing transport has completed and acknowledged the preceding
 # verified reply. Each next sub-operation still needs the coherent
 # independently offered grant (no silent replay on revoked grant).
 s=label('DOS2Y_ECHO_BEGIN')
 for _ in range(2):
  s+=check_ne(ECHO,1,BAD)+branch_equal(ECHO+1,BOWNER,BAD)
  s+=''.join(branch_equal(a,b,BAD) for a,b in zip(range(ECHO+2,ECHO+8),range(BBOOT,BEPOCH+2)))
 s+=check_ne(ECHO,1,BAD)+branch_equal(ECHO+1,BOWNER,BAD)+label('DOS2Y_ECHO_END')
 return s

def sequence():
 s=label('DOS2Y_AFTER_BEGIN')+f'@{BTOTAL}\nD=M\n@DOS2Y_COMMIT_NEXT\nD;JEQ\n'+put(BOP,2)+jump('DOS2Y_SEND')
 s+=label('DOS2Y_COMMIT_NEXT')+put(BOP,4)+jump('DOS2Y_SEND')
 s+=label('DOS2Y_RELEASE_NEXT')+put(BOP,6)+jump('DOS2Y_SEND')
 s+=label('DOS2Y_SEND')+check_ne(TYPE,SAVE_TYPE,BAD)+check_ne(BSTATE,1,BAD)+check_ne(MARK,3,BAD)+check_ne(JOB,1,BAD)+branch_equal(BOWNER,OWNER,BAD)+branch_equal(BMODE,MODE,BAD)
 s+=nonzero([*range(BOOT,PENDING),ARM,PENDING,NEXT],BAD)+echo_check()
 s+=move([BOP,*range(BBOOT,BEPOCH+2),BTX,BTX+1],[OP,*range(BOOT,EPOCH+2),TX,TX+1])+clear(FLAGS,WLEN,OFFSET,OFFSET+1,*range(NAME,NAME+8))
 s+=f'@{BOP}\nD=M\n@2\nD=D-A\n@DOS2Y_READY\nD;JNE\n'+move([BTOTAL,BTOTAL],[WLEN,LEFT])+put(SRC,START+28)+put(DST,PAYLOAD)
 s+=label('DOS2Y_COPY')+f'@{LEFT}\nD=M\n@DOS2Y_COPY_DONE\nD;JLE\n@{SRC}\nA=M\nD=M\n@{DST}\nA=M\nM=D\n@{SRC}\nM=M+1\n@{DST}\nM=M+1\n@{LEFT}\nM=M-1\nM=M-1\n'+jump('DOS2Y_COPY')
 s+=label('DOS2Y_COPY_DONE')+clear(LEFT,SRC,DST)+label('DOS2Y_READY')+put(NEXT,1)+jump('DOS2X_RETURN')
 # New receipt handler only for subsequent SAVE operations. The
 # original verified BEGIN path validates exact identity/name/total.
 s+=label('DOS2Y_OTHER_REPLY')
 for a,b in zip(range(4384,4391),[*range(BBOOT,BEPOCH+2),BOWNER]):s+=branch_equal(a,b,BAD)
 s+=branch_equal(4392,BTX,BAD)+branch_equal(4393,BTX+1,BAD)
 s+=f'@{BOP}\nD=M\n@2\nD=D-A\n@DOS2Y_CHUNK_REPLY\nD;JEQ\n@2\nD=D-A\n@DOS2Y_COMMIT_REPLY\nD;JEQ\n@2\nD=D-A\n@DOS2Y_RELEASE_REPLY\nD;JEQ\n'+jump(BAD)
 def data_match():
  return branch_equal(4394,BTOTAL,BAD)+branch_equal(4395,BTOTAL+1,BAD)+branch_equal(4396,BTOTAL,BAD)+branch_equal(4397,BTOTAL+1,BAD)+''.join(branch_equal(a,b,BAD) for a,b in zip(range(4424,4432),range(BNAME,BNAME+8)))
 s+=label('DOS2Y_CHUNK_REPLY')+check_ne(4382,513,BAD)+check_ne(4383,0,BAD)+check_ne(4391,256,BAD)+data_match()+jump('DOS2Y_COMMIT_NEXT')
 s+=label('DOS2Y_COMMIT_REPLY')+check_ne(4382,1025,BAD)+data_match()
 s+=f'@4391\nD=M\n@513\nD=D-A\n@DOS2Y_COMMITTED\nD;JEQ\nD=D-1\n@{BAD}\nD;JNE\n'+put(BOUT,2)+jump('DOS2Y_RETAIN')
 s+=label('DOS2Y_COMMITTED')+check_ne(4383,0,BAD)+put(BOUT,1)+label('DOS2Y_RETAIN')
 s+=move([4383,*range(4398,4420),*range(4420,4424),*range(4432,4440)],[BCODE,*range(BGEN,BDIG+16),*range(BDIAG,BDIAG+12)])+jump('DOS2Y_RELEASE_NEXT')
 s+=label('DOS2Y_RELEASE_REPLY')+check_ne(4382,1537,BAD)+check_ne(4383,0,BAD)+check_ne(4391,0,BAD)+nonzero([4394,4395,4396,4397],BAD)
 # Complete RELEASE alone permits owner teardown; retain committed
 # result/diagnostic record until next storage request or owner revoke.
 s+=clear(BOP,NEXT)+put(BLOCAL,1)+scrub_loop(START,END,'DOS2Y_STAGE_ZERO')+scrub_loop(LENGTH,PTR,'DOS2Y_META_ZERO')+clear(PTR,MARK,TYPE,JOB)+put(BSTATE,0)+jump('DOS2X_RETURN')
 return s

def transform(h,c,p6,p7):
 # New experimental SYS44 captures a one-shot SAVE envelope using the
 # same checked heap bounds, marker ordering and immutable stage.
 a='D=D-1\n@DOS2U_ENTRY\nD;JEQ\n@A3E_FORMAT\n'
 h=replace_once(h,a,a.replace('@A3E_FORMAT\n','D=D-1\n@DOS2Y_ENTRY\nD;JEQ\n@A3E_FORMAT\n'))
 a=label('DOS2S_SHARED_ENTER')
 c=replace_once(c,a,jump('DOS2S_SHARED_ENTER')+label('DOS2Y_ENTRY')+nonzero(SCRATCH,'DOS2R_LOADER_TRAP')+put(EVENT,SAVE_EVENT)+a)
 a=label('DOS2S_RET_STAGE')+'D=D-1\n@DOS2S_RET_COMMON\nD;JEQ\n@2\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'
 c=replace_once(c,a,a.replace('@DOS2R_LOADER_TRAP\nD;JNE\n','@DOS2S_RET_COMMON\nD;JEQ\n@3\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'))
 a=f'@{EVENT}\nD=M\n@14\nD=D-A\n@DOS2U_PAGE_OK\nD;JEQ\n@2\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'
 p6=replace_once(p6,a,a.replace('@DOS2R_LOADER_TRAP\nD;JNE\n','@DOS2U_PAGE_OK\nD;JEQ\n@3\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'))
 a=label('ATX3_CHECK_SYS')+'@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@11\nD=D-A\n'
 p6=replace_once(p6,a,a.replace('@11\n','@12\n'))
 c=replace_once(c,check_ne(LENGTH,56,LOCAL_BAD),length_guard('LOCAL',LOCAL_BAD))
 p7=replace_once(p7,check_ne(LENGTH,56,'DOS2W_LOST'),length_guard('HANDOFF','DOS2W_LOST'))
 a=put(BSTATE,1)+jump('DOS2X_RETURN')
 p7=replace_once(p7,a,clear(*EXTRA)+f'@{TYPE}\nD=M\n@{SAVE_TYPE}\nD=D-A\n@DOS2Y_INIT_SKIP\nD;JNE\n'+put(BOP,1)+label('DOS2Y_INIT_SKIP')+a)
 a=label('DOS2W_VERIFIED')
 p7=replace_once(p7,a,a+f'@{TYPE}\nD=M\n@{SAVE_TYPE}\nD=D-A\n@DOS2Y_OLD_VERIFIED\nD;JNE\n@{BOP}\nD=M-1\n@DOS2Y_OTHER_REPLY\nD;JNE\n'+label('DOS2Y_OLD_VERIFIED'))
 a=move([4392,4393],[BTX,BTX+1])
 p7=replace_once(p7,a,a+f'@{TYPE}\nD=M\n@{SAVE_TYPE}\nD=D-A\n@DOS2Y_AFTER_BEGIN\nD;JEQ\n')
 # BEGIN denial is not an opened transaction.
 for n in ('DOS2W_HOST_DENIAL','DOS2W_LOCAL_DENIAL'):
  p7=replace_once(p7,label(n),label(n)+clear(*EXTRA))
 a=f'@{EVENT}\nD=M\n@17\nD=D-A\n@DOS2X_BEGIN_RETURN\nD;JEQ\n'+clear(*SCRATCH)+jump('KEY_POLL')
 c=replace_once(c,a,a[:-len(jump('KEY_POLL'))]+f'@{NEXT}\nD=M\n@KEY_POLL\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+check_ne(BSTATE,1,TRAP)+check_ne(MARK,3,TRAP)+check_ne(TYPE,SAVE_TYPE,TRAP)+clear(NEXT)+jump('DOS2W_ARM'))
 a=label('DOS_OWNER_REVOKE')+check_ne(BSTATE,0,TRAP)+clear(BLOCAL,BCODE)
 c=replace_once(c,a,a+clear(*range(BOWNER,BLOCAL),*EXTRA))
 a=label('DOS1D_COLD_DONE')
 h=replace_once(h,a,clear(*EXTRA)+a)
 # Scope type checks in these exact predecessor pages are widened only
 # to the new checked role, never arbitrary guest-supplied values.
 h=allow_type(h,'H');c=allow_type(c,'C');p6=allow_type(p6,'P6');p7=allow_type(p7,'P7')+sequence()
 return h,c,p6,p7
