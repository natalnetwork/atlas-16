"""DOS2u: private app-originated typed BEGIN, no file transport authority."""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,move,clear,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,STATE
from atlas_atx3_file_stage import MARK,LENGTH,OWNER,MODE,BANK,IDX,START,END,PTR,ROLE,ERR,scrub_loop
from atlas_dos_native_owner_publish import AUTH_OWNER,AUTH_MODE,REQUEST_OWNER
from atlas_dos_owner import ACTIVE,HIGH,LAUNCH_ARM
from atlas_dos_file_integration import F
from atlas_dos_write_gate import ARM,RESULT,BOOT,EPOCH,OP,FLAGS,LENGTH as WLEN,TX,OFFSET,NAME,PENDING,PAYLOAD,max32,required_nonzero

BASE='f6cf6e5292ce90b328426c89f4916c349d39995762e134c67443504c92005402'
TYPE,JOB,FIRST,SEEN,VALUE,NPTR=range(3653,3659)
EV=16;TRAP='DOS2U_TRAP';BAD='DOS2U_BAD'
PREPARED,MATERIALIZING=3,4
SCRATCH=(TYPE,JOB,FIRST,SEEN,VALUE,NPTR)

def scope():
 # Only successful actual committed event under the installed native
 # owner grant, after accepted render. No boot/epoch or transmission.
 s=nonzero([9926,GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,ARM,PENDING,F.STATE,F.HANDLE,F.BANK_BUSY,F.OWN,F.OWNER,REQUEST_OWNER,LAUNCH_ARM],TRAP)
 for addr,val in ((155,14),(STATE,2),(3254,1),(2804,1),(2785,1),(TYPE,2)):
  s+=check_ne(addr,val,TRAP)
 s+=required_nonzero([ACTIVE],TRAP)
 for a,b in ((ACTIVE,AUTH_OWNER),(ACTIVE,HIGH),(ACTIVE,OWNER),(MODE,2805),(MODE,AUTH_MODE),(BANK,2806)):
  s+=branch_equal(a,b,TRAP)
 s+=require_range(MODE,2,TRAP)+required_nonzero([MODE],TRAP)+require_range(BANK,1,TRAP)+nonzero(range(BOOT,EPOCH+2),TRAP)
 return s

def irq(tag):
 return ('@IRQ_STATUS\nD=M\n@1\nD=D&A\n@'+TRAP+'\nD;JNE\n'
         '@IRQ_CTRL\nD=M\n@DOS2U_IRQ_OK_'+tag+'\nD;JEQ\n'
         +check_ne('IRQ_MASK',4,TRAP)+'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@'+TRAP+'\nD;JNE\n'+label('DOS2U_IRQ_OK_'+tag))

def check_byte(tag,scale):
 # D contains low byte or the high byte scaled by 256. Reject sign bit;
 # C-side name16 uses precisely these ASCII rules, including zero suffix.
 z='DOS2U_ZERO_'+tag;ok='DOS2U_CHAR_OK_'+tag;num='DOS2U_NUM_'+tag;special='DOS2U_SPECIAL_'+tag;end='DOS2U_CHAR_END_'+tag
 s=f'@{VALUE}\nM=D\n@{BAD}\nD;JLT\n@{z}\nD;JEQ\n'+check_ne(SEEN,0,BAD)
 s+=f'@{VALUE}\nD=M\n@{65*scale}\nD=D-A\n@{num}\nD;JLT\n@{25*scale}\nD=D-A\n@{ok}\nD;JLE\n'+jump(special)
 s+=label(num)+f'@{VALUE}\nD=M\n@{48*scale}\nD=D-A\n@{special}\nD;JLT\n@{9*scale}\nD=D-A\n@{ok}\nD;JLE\n'
 s+=label(special)+check_ne(FIRST,0,BAD)
 for ch in '.-_':
  s+=f'@{VALUE}\nD=M\n@{ord(ch)*scale}\nD=D-A\n@{ok}\nD;JEQ\n'
 s+=jump(BAD)+label(z)+check_ne(FIRST,0,BAD)+put(SEEN,1)+jump(end)
 s+=label(ok)+clear(FIRST)+label(end)
 return s

def name_check():
 s=put(NPTR,START+4)+put(FIRST,1)+clear(SEEN)
 s+=label('DOS2U_NAME_LOOP')+f'@255\nD=A\n@{NPTR}\nA=M\nD=D&M\n'+check_byte('LOW',1)
 s+=f'@255\nD=!A\n@{NPTR}\nA=M\nD=D&M\n'+check_byte('HIGH',256)
 s+=f'@{NPTR}\nMD=M+1\n@{START+12}\nD=D-A\n@DOS2U_NAME_LOOP\nD;JLT\n'+clear(FIRST,SEEN,VALUE,NPTR)
 return s

def prepare():
 s=label('DOS2U_PREPARE')+scope()+irq('ENTRY')
 s+=f'@{MARK}\nD=M\n@{PREPARED}\nD=D-A\n@DOS2U_ALREADY\nD;JEQ\n'+check_ne(MARK,2,TRAP)
 s+=nonzero([*range(OP,PENDING),RESULT,JOB,FIRST,SEEN,VALUE,NPTR],TRAP)
 # Fixed op/flags/size/name/digest, total exactly 56 bytes. No guest
 # pointer, boot, epoch, transaction, offset or raw transport frame.
 s+=check_ne(LENGTH,56,BAD)+check_ne(START,1,BAD)+require_range(START+1,1,BAD)+max32(START+2,BAD)+name_check()
 s+=put(MARK,MATERIALIZING)+scrub_loop(PAYLOAD,PAYLOAD+256,'DOS2U_ZERO_DIGEST')
 s+=move([START,START+1,START+2,START+3],[OP,FLAGS,OFFSET,OFFSET+1])
 s+=put(WLEN,32)+clear(TX,TX+1,PTR)+move(range(START+4,START+12),range(NAME,NAME+8))
 s+=move(range(START+12,START+28),range(PAYLOAD,PAYLOAD+16))
 s+=label('DOS2U_PUBLISH')+scope()+irq('PUBLISH')+check_ne(MARK,MATERIALIZING,TRAP)+check_ne(JOB,0,TRAP)+put(JOB,1)+put(MARK,PREPARED)+jump('KEY_POLL')
 # Unconsumed private job remains stable. No automatic HPS submission.
 s+=label('DOS2U_ALREADY')+check_ne(JOB,1,TRAP)+jump('KEY_POLL')
 # Malformed complete event is a local typed denial, no descriptor
 # writes or file transport. The fixed stage is scrubbed before status.
 s+=label(BAD)+scrub_loop(START,END,'DOS2U_BAD_DATA')+scrub_loop(LENGTH,PTR,'DOS2U_BAD_META')
 s+=clear(PTR,MARK,TYPE,FIRST,SEEN,VALUE,NPTR)+put(JOB,2)+jump('KEY_POLL')
 s+=label(TRAP)+jump(TRAP)
 return s

def transform(h,c,page):
 # New experimental SYS43 and explicit role, old SYS42 stays generic.
 a='@4\nD=D-A\n@DOS2S_ENTRY\nD;JEQ\n@A3E_FORMAT\n'
 h=replace_once(h,a,a.replace('@A3E_FORMAT\n','D=D-1\n@DOS2U_ENTRY\nD;JEQ\n@A3E_FORMAT\n'))
 a=label('DOS2S_SHARED_ENTER')
 c=replace_once(c,a,jump('DOS2S_SHARED_ENTER')+label('DOS2U_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D],'DOS2R_LOADER_TRAP')+put(EVENT,EV)+a)
 a=label('DOS2S_RET_STAGE')+'D=D-1\n@DOS2R_LOADER_TRAP\nD;JNE\n'
 c=replace_once(c,a,label('DOS2S_RET_STAGE')+'D=D-1\n@DOS2S_RET_COMMON\nD;JEQ\n@2\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n')
 a=label('DOS2S_PAGE_STAGE')+check_ne(EVENT,14,'DOS2R_LOADER_TRAP')
 b=label('DOS2S_PAGE_STAGE')+f'@{EVENT}\nD=M\n@14\nD=D-A\n@DOS2U_PAGE_OK\nD;JEQ\n@2\nD=D-A\n@DOS2R_LOADER_TRAP\nD;JNE\n'+label('DOS2U_PAGE_OK')
 page=replace_once(page,a,b)
 a=label('ATX3_CHECK_SYS')+'@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@10\nD=D-A\n'
 page=replace_once(page,a,a.replace('@10\n','@11\n'))
 a=put(MARK,1)+jump('DOS2R_LOADER_RETURN')
 # Type is published from the checked exclusive role, never app data.
 page=replace_once(page,a,f'@{EVENT}\nD=M\n@14\nD=D-A\n@{TYPE}\nM=D\n'+clear(JOB)+a)
 # Stage bad clears the role even for a rejected duplicate.
 a=label('DOS2S_BAD')
 page=replace_once(page,a,a+clear(TYPE,JOB))
 # Detect typed stage even before the existing fixture ARM branch.
 a=label('DOS2Q_APP_REQUEST')+'@3254\nD=M-1\n@KEY_POLL\nD;JNE\n'
 c=replace_once(c,a,label('DOS2Q_APP_REQUEST')+f'@{TYPE}\nD=M\n@DOS2U_PREPARE\nD;JNE\n'+a[len(label('DOS2Q_APP_REQUEST')):])
 # On actual owner teardown, remove a prepared descriptor before
 # releasing its overlapping RAM; stale launch still traps first.
 a=label('DOS2S_REVOKE_CONT')
 c=replace_once(c,a,a+clear(JOB))
 a=label('DOS2S_SCRUB')
 c=replace_once(c,a,a+f'@{MARK}\nD=M\n@{PREPARED}\nD=D-A\n@DOS2U_SCRUB_JOB\nD;JEQ\nD=D-1\n@DOS2U_SKIP_JOB_SCRUB\nD;JNE\n'+label('DOS2U_SCRUB_JOB')+nonzero([ARM,PENDING,*range(BOOT,EPOCH+2)],TRAP)
                +clear(*range(OP,PENDING))+scrub_loop(PAYLOAD,PAYLOAD+256,'DOS2U_REVOKE_DIGEST')+label('DOS2U_SKIP_JOB_SCRUB')+clear(*SCRATCH))
 return h,c+prepare(),page
