"""DOS2x: cold typed grant/receipt processing in protected IR2 bank7."""
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_atx3_file_begin import scope,irq,TYPE,JOB
from atlas_atx3_file_stage import MARK,OWNER,MODE
from atlas_dos_write_gate import ARM,PENDING
from atlas_atx3_file_begin_dispatch import entry,reply,scope_after_echo,TRAP,BSTATE,BOWNER,BMODE
from atlas_dos_owner import ACTIVE
from build_atlas_os_overlay_candidate import SELECTOR

BASE='5413c4251cc87d2d93294f204fda8fc73171d4fbe5f4c9f0412fcbd0aa36c1cd'
BUSY,BEGIN,REPLY,PAGE=9,17,18,7
SCRATCH=(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE)

def token():
 return (check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)
         +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')
def remove_exclusive_checks(s):
 # W's protected bodies originally run common with a zero gate.
 # Their banked version validates the exclusive gate separately.
 for a in SCRATCH:
  t=f'@{a}\nD=D|M\n'
  assert t in s,(a,'scope changed')
  s=s.replace(t,'')
 return s

def transform(h,c,page):
 old_entry=entry();old_reply=reply();assert c.count(old_entry+old_reply)==1
 body=replace_once(old_entry,label('DOS2W_BEGIN'),label('DOS2X_BEGIN_BODY'))
 body=replace_once(body,scope(),remove_exclusive_checks(scope()))
 after=scope_after_echo().replace('@DOS2U_TRAP\n','@DOS2W_LOST\n')
 body=replace_once(body,after,remove_exclusive_checks(after))
 body=replace_once(body,'@KEY_POLL\nD;JEQ\n','@DOS2X_RETURN\nD;JEQ\n')
 body=replace_once(body,label('DOS2W_ARM')+put(ARM,1)+jump('DOS2K_CALL'),jump('DOS2X_RETURN'))
 tail=label(TRAP)+jump(TRAP);assert old_reply.endswith(tail)
 rsp=replace_once(old_reply[:-len(tail)],label('DOS2W_REPLY'),label('DOS2X_REPLY_BODY'))
 rs=scope().replace('@DOS2U_TRAP\n','@DOS2W_REPLY_BAD\n')
 rsp=replace_once(rsp,rs,remove_exclusive_checks(rs))
 rsp=rsp.replace('@KEY_POLL\n','@DOS2X_RETURN\n')
 # Shared cold bank gate, known fixed destinations only.
 common=label('DOS2W_BEGIN')+check_ne(BSTATE,0,TRAP)+nonzero(SCRATCH+(9926,ARM,PENDING),TRAP)+put(EVENT,BEGIN)+jump('DOS2X_ENTER')
 common+=label('DOS2W_REPLY')+check_ne(BSTATE,1,TRAP)+nonzero(SCRATCH+(9926,ARM,PENDING),TRAP)+put(EVENT,REPLY)
 common+=label('DOS2X_ENTER')+check_ne(MARK,3,TRAP)+check_ne(TYPE,2,TRAP)+check_ne(JOB,1,TRAP)+branch_equal(OWNER,ACTIVE,TRAP)+irq('X_ENTER')+require_range(SELECTOR,7,TRAP)
 common+=f'@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+jump('DOS2X_PAGE')
 common+=label('DOS2X_RETURN')+token()+nonzero([ARM,PENDING,9926],TRAP)+irq('X_RETURN')
 common+=f'@{EVENT}\nD=M\n@{BEGIN}\nD=D-A\n@DOS2X_ROLE_VALID\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+label('DOS2X_ROLE_VALID')
 common+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('DOS2X_RESTORE_WRITE')+f'M=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
 common+=f'@{EVENT}\nD=M\n@{BEGIN}\nD=D-A\n@DOS2X_BEGIN_RETURN\nD;JEQ\n'+clear(*SCRATCH)+jump('KEY_POLL')
 common+=label('DOS2X_BEGIN_RETURN')+clear(*SCRATCH)+f'@{BSTATE}\nD=M\n@KEY_POLL\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+check_ne(MARK,3,TRAP)+check_ne(TYPE,2,TRAP)+check_ne(JOB,1,TRAP)+branch_equal(BOWNER,ACTIVE,TRAP)+branch_equal(BMODE,MODE,TRAP)+label('DOS2W_ARM')+put(ARM,1)+jump('DOS2K_CALL')+tail
 c=replace_once(c,old_entry+old_reply,common)
 page+=label('DOS2X_PAGE')+token()+f'@{EVENT}\nD=M\n@{BEGIN}\nD=D-A\n@DOS2X_BEGIN_BODY\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+jump('DOS2X_REPLY_BODY')+body+rsp
 return h,c,page
