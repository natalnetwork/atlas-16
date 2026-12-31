"""DOS2s: opt-in experimental ATX3 SYS42 payload capture only.
No public ABI, no storage operation, no HPS credentials, no released ROM.
"""
import atlas_atx3_loader_bank as L
from atlas_dos_metadata import label,jump,move,branch_equal,check_ne,replace_once,clear
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,STATE
from atlas_dos_native_owner_publish import AUTH_OWNER,AUTH_MODE
from atlas_dos_owner import ACTIVE,HIGH
from atlas_dos_file_integration import F
from build_atlas_os_overlay_candidate import SELECTOR
BASE='c81b4299e2e1430a60a320c42020f3df5205b64aa1c5927d59ff00a3817ad8b8'
TRAP=L.TRAP;MARK,LENGTH,OWNER,MODE,BANK,IDX,SRC,DST,LEFT,TEMP,ERR,PTR,ROLE=range(3640,3653)
START,END=4992,5248
EV=14;BUSY=L.BUSY

def token():
 return L.token_guard().replace(check_ne(EVENT,L.EV,TRAP),'')
def scrub_loop(start,end,prefix):
 return put(PTR,start)+label(prefix)+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@{end}\nD=D-A\n@{prefix}\nD;JLT\n'
def stage_scope():
 # Genuine KEY/ACTION within already granted owner. No public ARM.
 return nonzero([9926,3616,F.STATE,F.HANDLE,F.BANK_BUSY,F.OWNER],TRAP)+check_ne(STATE,2,TRAP)+check_ne(3254,1,TRAP)+f'@{ACTIVE}\nD=M\n@{TRAP}\nD;JEQ\n'+branch_equal(ACTIVE,AUTH_OWNER,TRAP)+branch_equal(ACTIVE,HIGH,TRAP)+branch_equal(2802,2805,TRAP)+branch_equal(2805,AUTH_MODE,TRAP)+f'@2801\nD=M-1\n@DOS2S_KIND_OK\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+label('DOS2S_KIND_OK')
def stage_body():
 s=label('DOS2S_STAGE_BODY')+stage_scope()+f'@{MARK}\nD=M\n@DOS2S_MARK_EMPTY\nD;JEQ\nD=D-1\n@DOS2S_BAD\nD;JEQ\n@{TRAP}\n0;JMP\n'+label('DOS2S_MARK_EMPTY')
 s+=require_range(2807,64,'DOS2S_BAD')+'@2807\nD=M\n@2\nD=D-A\n@DOS2S_BAD\nD;JLT\n'
 s+=f'@2807\nD=M-1\n@2850\nA=D+A\nD=M\n@{LENGTH}\nM=D\n@2807\nD=M-1\nD=D-1\n@2850\nA=D+A\nD=M\n@{IDX}\nM=D\n'
 s+=require_range(LENGTH,512,'DOS2S_BAD')+f'@{LENGTH}\nD=M\n@DOS2S_BAD\nD;JEQ\n'+require_range(IDX,2048,'DOS2S_BAD')+require_range(14760,2048,'DOS2S_BAD')
 s+=f'@14760\nD=M\n@{IDX}\nD=D-M\n@DOS2S_BAD\nD;JLT\n@{TEMP}\nM=D\nD=D+M\n@{LENGTH}\nD=D-M\n@DOS2S_BAD\nD;JLT\n'
 s+=scrub_loop(START,END,'DOS2S_ZERO_STAGE')
 s+=f'@{IDX}\nD=M\n@320\nD=D+A\n@{SRC}\nM=D\n'+put(DST,START)+move([LENGTH],[LEFT])
 s+=label('DOS2S_COPY')+f'@{LEFT}\nD=M\n@DOS2S_COPIED\nD;JLE\n@{SRC}\nA=M\nD=M\n@{TEMP}\nM=D\n@{LEFT}\nD=M-1\n@DOS2S_WHOLE\nD;JNE\n@255\nD=A\n@{TEMP}\nM=D&M\n'+label('DOS2S_WHOLE')+f'@{TEMP}\nD=M\n@{DST}\nA=M\nM=D\n@{SRC}\nM=M+1\n@{DST}\nM=M+1\n@{LEFT}\nM=M-1\nM=M-1\n'+jump('DOS2S_COPY')
 s+=label('DOS2S_COPIED')+move([ACTIVE,2802,2822],[OWNER,MODE,BANK])+clear(SRC,DST,LEFT,TEMP,PTR,ERR)+'@2807\nM=M-1\nM=M-1\n'+put(MARK,1)+jump('DOS2R_LOADER_RETURN')
 s+=label('DOS2S_BAD')+clear(LENGTH,OWNER,MODE,BANK,IDX,SRC,DST,LEFT,TEMP,PTR)+put(ERR,1)+jump('DOS2R_LOADER_RETURN')
 return s

def transform(h,c,page):
 # Old UI cases branch before the new unknown-service check. Only SYS42
 # when actual UI frame stage is open can reach this private experiment.
 a='@A3E_UI_BUTTON\nD;JEQ\n@A3E_FORMAT\n0;JMP\n(A3E_UI_LABEL)'
 h=replace_once(h,a,'@A3E_UI_BUTTON\nD;JEQ\n@4\nD=D-A\n@DOS2S_ENTRY\nD;JEQ\n@A3E_FORMAT\n0;JMP\n(A3E_UI_LABEL)')
 # Reject a second event until kernel consumes or revokes the copied payload.
 a='@BANK_CTRL\nD=M\n@2914\nM=D\n@2785'
 h=replace_once(h,a,'@BANK_CTRL\nD=M\n@2914\nM=D\n'+f'@{MARK}\nD=M\n@A3E_UNSUPPORTED\nD;JNE\n@2785')
 a=label('A3B_RESTORED_COMMIT')+'@2822\nD=M\n'
 guard=f'@{MARK}\nD=M\n@DOS2S_COMMIT_EMPTY\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'+branch_equal(OWNER,ACTIVE,TRAP)+branch_equal(MODE,2802,TRAP)+branch_equal(BANK,2822,TRAP)+label('DOS2S_COMMIT_EMPTY')
 h=replace_once(h,a,label('A3B_RESTORED_COMMIT')+guard+'@2822\nD=M\n')
 a='@2805\nM=D\n@2804\nM=1\n@A3B_RETURN_RAW'
 commit=f'@{MARK}\nD=M\n@DOS2S_COMMIT_STATUS\nD;JEQ\n@{MARK}\nM=M+1\n'+label('DOS2S_COMMIT_STATUS')
 h=replace_once(h,a,'@2805\nM=D\n'+commit+'@2804\nM=1\n@A3B_RETURN_RAW')
 # Only speculative marker1 scrubbed on failed VM return. Committed
 # marker2 remains private and blocks a second event until revoke.
 a=label('A3B_RETURN_RAW')+'@2800\nA=M\n0;JMP\n'
 h=replace_once(h,a,label('A3B_RETURN_RAW')+f'@{MARK}\nD=M-1\n@DOS2S_RETURN_RAW\nD;JNE\n@{ROLE}\nM=0\n'+jump('DOS2S_SCRUB')+label('DOS2S_RETURN_RAW')+'@2800\nA=M\n0;JMP\n')
 # Ordered actual owner teardown must clear any staging before reuse.
 a=check_ne(GATE_BUSY,0,'DOS_OWNER_TRAP')+check_ne(F.BANK_BUSY,0,'DOS_OWNER_TRAP')
 c=replace_once(c,a,a+f'@{MARK}\nD=M\n@DOS2S_REVOKE_CONT\nD;JEQ\n@3612\nD=M\n@DOS_OWNER_AFTER_BEGIN\nD=D-A\n@{TRAP}\nD;JEQ\n@{ROLE}\nM=1\n'+jump('DOS2S_SCRUB')+label('DOS2S_REVOKE_CONT'))
 # Shared cleanup, no arbitrary return pointer.
 c+=label('DOS2S_SCRUB')+scrub_loop(START,END,'DOS2S_SCRUB_DATA')+scrub_loop(LENGTH,PTR,'DOS2S_SCRUB_META')+clear(PTR,MARK)+f'@{ROLE}\nD=M\nM=0\n@DOS2S_RETURN_RAW\nD;JEQ\n'+jump('DOS2S_REVOKE_CONT')
 # Let both private roles enter the same bank6 gate. A different role
 # cannot change a caller-supplied return address.
 a=label('ATX3_LOAD')+L.scope()+nonzero([GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D],TRAP)+require_range(SELECTOR,7,TRAP)
 b=label('ATX3_LOAD')+L.scope()+nonzero([GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D],TRAP)+put(EVENT,L.EV)+jump('DOS2S_SHARED_ENTER')
 b+=label('DOS2S_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D],TRAP)+put(EVENT,EV)+label('DOS2S_SHARED_ENTER')+require_range(SELECTOR,7,TRAP)
 c=replace_once(c,a,b)
 c=replace_once(c,put(GATE_BUSY,BUSY)+put(EVENT,L.EV)+jump('DOS2R_LOADER_PAGE'),put(GATE_BUSY,BUSY)+jump('DOS2R_LOADER_PAGE'))
 a=label('DOS2R_LOADER_RETURN')+L.token_guard()+L.scope()+L.irq_guard('RETURN')
 b=label('DOS2R_LOADER_RETURN')+token()+f'@{EVENT}\nD=M\n@{L.EV}\nD=D-A\n@DOS2S_RET_STAGE\nD;JNE\n'+L.scope()+jump('DOS2S_RET_COMMON')
 b+=label('DOS2S_RET_STAGE')+'D=D-1\n@'+TRAP+'\nD;JNE\n'+label('DOS2S_RET_COMMON')+L.irq_guard('RETURN')
 c=replace_once(c,a,b)
 a=clear(GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D)+jump('SHELL_APP_LOADED')+label(TRAP)
 b=clear(GATE_BUSY,SAVE_PAGE,SAVE_D)+f'@{EVENT}\nD=M\nM=0\n@{L.EV}\nD=D-A\n@SHELL_APP_LOADED\nD;JEQ\n@{ERR}\nD=M\nM=0\n@A3E_MEMORY\nD;JNE\n'+jump('A3E_NEXT')+label(TRAP)
 c=replace_once(c,a,b)
 a=label('DOS2R_LOADER_PAGE')+L.token_guard()+L.scope()+L.irq_guard('PAGE')+jump('DOS2R_LOADER_BODY')
 b=label('DOS2R_LOADER_PAGE')+token()+f'@{EVENT}\nD=M\n@{L.EV}\nD=D-A\n@DOS2S_PAGE_STAGE\nD;JNE\n'+L.scope()+L.irq_guard('PAGE')+jump('DOS2R_LOADER_BODY')
 b+=label('DOS2S_PAGE_STAGE')+check_ne(EVENT,EV,TRAP)+L.irq_guard('STAGE')+jump('DOS2S_STAGE_BODY')
 page=replace_once(page,a,b)+stage_body()
 # Permit SYS42 only on the explicit experimental image.
 a=label('ATX3_CHECK_SYS')+'@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@9\nD=D-A\n'
 page=replace_once(page,a,a.replace('@9\n','@10\n'))
 return h,c,page

