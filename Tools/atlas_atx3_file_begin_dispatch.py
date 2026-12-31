"""DOS2w: consume an independently bound grant for native prepared BEGIN."""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,move,clear,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_atx3_file_begin import scope,irq,TYPE,JOB,FIRST,SEEN,VALUE,NPTR
from atlas_atx3_file_stage import MARK,LENGTH,OWNER,MODE,BANK,IDX,START,END,PTR,ROLE,scrub_loop
from atlas_dos_write_gate import ARM,RESULT,BOOT,EPOCH,OP,FLAGS,LENGTH as WLEN,TX,OFFSET,NAME,PENDING,PAYLOAD,required_nonzero

BASE='ce83caa94aa68c490edcccab1db4350142a1ef27d6a3e66fbc62409c4e8005e5'
# Fixture-only aperture immediately following the private CRC candidate.
ECHO=26320;TRAP='DOS2W_TRAP';LOST='DOS2W_LOST'
BSTATE,BOWNER,BMODE,BBOOT,BEPOCH,BTX,BTOTAL,BNAME,BLOCAL,BCODE=3659,3660,3661,3662,3666,3668,3670,3672,3680,3681
BWORDS=range(BSTATE,BCODE+1)

def same_stage():
 s=check_ne(MARK,3,TRAP)+check_ne(JOB,1,TRAP)+check_ne(LENGTH,56,TRAP)+check_ne(OP,1,TRAP)+check_ne(START,1,TRAP)+check_ne(WLEN,32,TRAP)+nonzero(range(TX,TX+2),TRAP)
 for a,b in [(FLAGS,START+1),(OFFSET,START+2),(OFFSET+1,START+3),*zip(range(NAME,NAME+8),range(START+4,START+12)),*zip(range(PAYLOAD,PAYLOAD+16),range(START+12,START+28))]:
  s+=branch_equal(a,b,TRAP)
 return s

def scope_after_echo():
 # All existing native scope checks except the six echo words we have
 # just obtained from the independently qualified read-only aperture.
 a=nonzero(range(BOOT,EPOCH+2),'DOS2U_TRAP')
 s=scope();return replace_once(s,a,'')

def entry():
 s=label('DOS2W_BEGIN')+scope()+check_ne(BSTATE,0,TRAP)+check_ne(MARK,3,TRAP)+check_ne(JOB,1,TRAP)+irq('W_BEGIN')
 s+=label('DOS2W_ECHO_BEGIN')+f'@{ECHO}\nD=M\n@KEY_POLL\nD;JEQ\nD=D-1\n@{LOST}\nD;JNE\n'+branch_equal(ECHO+1,OWNER,LOST)
 s+=move(range(ECHO+2,ECHO+8),range(BOOT,EPOCH+2))
 # Read every echo word again; check status and owner last. No use of
 # opaque lease, no app-supplied echo, no writes to the aperture.
 s+=''.join(branch_equal(a,b,LOST) for a,b in zip(range(ECHO+2,ECHO+8),range(BOOT,EPOCH+2)))
 s+=check_ne(ECHO,1,LOST)+branch_equal(ECHO+1,OWNER,LOST)+label('DOS2W_ECHO_END')
 s+=scope_after_echo().replace('@DOS2U_TRAP\n','@'+LOST+'\n')+same_stage().replace('@'+TRAP+'\n','@'+LOST+'\n')+check_ne(BSTATE,0,LOST)+irq('W_ARM').replace('@DOS2U_TRAP\n','@'+LOST+'\n')+required_nonzero(range(BOOT,EPOCH),LOST)+required_nonzero(range(EPOCH,EPOCH+2),LOST)
 # Native transaction context is retained separately from the transient
 # wire descriptor that DOS2K scrubs on every complete call.
 s+=clear(*BWORDS)+move([OWNER,MODE,*range(BOOT,EPOCH+2),OFFSET,OFFSET+1],
                          [BOWNER,BMODE,*range(BBOOT,BEPOCH+2),BTOTAL,BTOTAL+1])
 s+=move(range(NAME,NAME+8),range(BNAME,BNAME+8))+put(BSTATE,1)+label('DOS2W_ARM')+put(ARM,1)+jump('DOS2K_CALL')
 s+=label(LOST)+clear(*range(BOOT,EPOCH+2))+jump(TRAP)
 return s

def reply():
 s=label('DOS2W_REPLY')+scope()+check_ne(BSTATE,1,TRAP)+check_ne(MARK,3,TRAP)+check_ne(JOB,1,TRAP)+branch_equal(BOWNER,OWNER,TRAP)+branch_equal(BMODE,MODE,TRAP)+irq('W_REPLY')
 s+=f'@{RESULT}\nD=M-1\n@DOS2W_VERIFIED\nD;JEQ\nD=D-1\n@DOS2W_LOCAL_DENIAL\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'
 # A transport/receipt failure is not proof nothing was saved. Preserve
 # context and stage for trusted reconciliation; never retry implicitly.
 s+=jump(TRAP)
 s+=label('DOS2W_VERIFIED')+check_ne(4382,257,TRAP)
 for a,b in zip(range(4384,4391),[*range(BBOOT,BEPOCH+2),BOWNER]):s+=branch_equal(a,b,TRAP)
 s+=f'@4383\nD=M\n@DOS2W_HOST_DENIAL\nD;JNE\n'+check_ne(4391,256,TRAP)+nonzero([4394,4395],TRAP)+required_nonzero([4392,4393],TRAP)
 s+=branch_equal(4396,BTOTAL,TRAP)+branch_equal(4397,BTOTAL+1,TRAP)+''.join(branch_equal(a,b,TRAP) for a,b in zip(range(4424,4432),range(BNAME,BNAME+8)))
 s+=move([4392,4393],[BTX,BTX+1])+put(BCODE,0)+put(BLOCAL,1)+put(ROLE,2)+jump('DOS2W_CLEAR_STAGE')
 # Verified C rejection of the BEGIN leaves no transaction.
 s+=label('DOS2W_HOST_DENIAL')+check_ne(4391,0,TRAP)+nonzero([4392,4393],TRAP)+move([4383],[BCODE])+put(BLOCAL,1)+clear(ROLE)+jump('DOS2W_CLEAR_STAGE')
 s+=label('DOS2W_LOCAL_DENIAL')+put(BLOCAL,2)+clear(BCODE,ROLE)+jump('DOS2W_CLEAR_STAGE')
 s+=label('DOS2W_CLEAR_STAGE')+scrub_loop(START,END,'DOS2W_STAGE_ZERO')+scrub_loop(LENGTH,PTR,'DOS2W_META_ZERO')+clear(PTR,MARK,TYPE,JOB,FIRST,SEEN,VALUE,NPTR)
 # State/role are never app controlled. Owner teardown guards even
 # partially finished calls; successful transaction has no public
 # follow-up operations yet and is kept for future CHUNK/ABORT.
 s+=f'@{ROLE}\nD=M\nM=0\n@DOS2W_KEEP_TX\nD;JNE\n'+clear(*range(BOWNER,BLOCAL),BSTATE)+jump('KEY_POLL')
 s+=label('DOS2W_KEEP_TX')+put(BSTATE,2)+jump('KEY_POLL')
 # Any failed extra receipt or owner comparison after submission is
 # unresolved, never an implicit local denial or transaction release.
 s=s.replace('@DOS2U_TRAP\n','@DOS2W_REPLY_BAD\n').replace('@'+TRAP+'\n','@DOS2W_REPLY_BAD\n')
 s+=label('DOS2W_REPLY_BAD')+put(BSTATE,3)+put(BLOCAL,3)+jump(TRAP)+label(TRAP)+jump(TRAP)
 return s

def transform(h,c,page):
 # Preserve preceding local candidate as a separately selectable
 # profile. This profile attempts the handoff only once at real
 # completed-render boundary or an explicitly repeated render.
 a=put(JOB,1)+put(MARK,3)+jump('KEY_POLL')
 c=replace_once(c,a,a.replace('@KEY_POLL\n','@DOS2W_BEGIN\n'))
 a=label('DOS2U_ALREADY')+check_ne(JOB,1,'DOS2U_TRAP')+jump('KEY_POLL')
 c=replace_once(c,a,a.replace('@KEY_POLL\n','@DOS2W_BEGIN\n'))
 a=label('DOS2U_PREPARE')+scope()+irq('ENTRY')
 c=replace_once(c,a,a+check_ne(BSTATE,0,TRAP))
 a=label('DOS2K_DONE')+jump('KEY_POLL')
 c=replace_once(c,a,label('DOS2K_DONE')+f'@{BSTATE}\nD=M\n@KEY_POLL\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+jump('DOS2W_REPLY'))
 a=label('DOS2K_CALL')
 c=replace_once(c,a,a+f'@{BSTATE}\nD=M\n@DOS2W_CALL_OK\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+check_ne(MARK,3,TRAP)+check_ne(TYPE,2,TRAP)+label('DOS2W_CALL_OK'))
 # A live or uncertain transaction may not be silently abandoned by
 # a launch/close/resume; later explicit release must drain it.
 a=label('DOS_OWNER_REVOKE')
 c=replace_once(c,a,a+check_ne(BSTATE,0,TRAP)+clear(BLOCAL,BCODE))
 # Do not silently drop a live transaction via mode change or enter
 # an overlapping BASIC/desktop phase. No public abort yet.
 for name in ('SHELL_APP_TOGGLE','BP_PHASE_ENTER','SHELL_DESKTOP','GFX_DEMO_DRAW'):
  h=replace_once(h,label(name),label(name)+check_ne(BSTATE,0,TRAP))
 # New boot with independent supervisor recovery; no stale RAM grant.
 a=label('DOS1D_COLD_DONE')
 h=replace_once(h,a,clear(*BWORDS)+a)
 return h,c+entry()+reply(),page
