"""DOS2t opt-in: borrow bank7 for immutable cold desktop scene staging.

The original fixed RAM stores, common renderer and normal DOS/app paths
remain unchanged. Exclusive scene gate rejects outstanding app staging,
file leases and requests before touching the overlapping RAM.
"""
from hackasm import strip_line
from atlas_desktop_scene_banked import GUARDS,audit
from atlas_dos_metadata import check_ne,clear,label,jump
from atlas_dos_snapshot_integration import SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_file_integration import F
from atlas_dos_native_owner_publish import AUTH_MODE,REQUEST_OWNER
from atlas_dos_owner import BUSY as REVOKE_BUSY,LAUNCH_ARM
from atlas_dos_write_gate import ARM,PENDING
from atlas_atx3_file_stage import MARK,ROLE
from build_atlas_os_overlay_candidate import SELECTOR

BASE='b4a6d30f0b0b215b65d70a9b97683ca2db750b4b11a7a49ae98754748e027994'
TRAP='DOS2T_SCENE_TRAP';DENY='DOS2T_SCENE_DENIED'
BUSY,EV,PAGE=8,15,7
SCRATCH=(SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY)
IDLE=tuple(dict.fromkeys([a for a in GUARDS if a not in SCRATCH]+[
 REQUEST_OWNER,AUTH_MODE,REVOKE_BUSY,LAUNCH_ARM,ARM,PENDING,
 F.STATE,F.HANDLE,F.OWN,F.OWNER,F.BANK_BUSY,*range(MARK,ROLE+1)]))

def caller():
 return '@14048\nD=M\n@GFX_DESKTOP_DREW\nD=D-A\n@'+TRAP+'\nD;JNE\n'

def scope(fail):
 return nonzero(IDLE,fail)+check_ne('BLIT_BUSY',0,fail)

def irq(tag,fail):
 return ('@IRQ_STATUS\nD=M\n@1\nD=D&A\n@'+fail+'\nD;JNE\n'
         '@IRQ_CTRL\nD=M\n@DOS2T_IRQ_OK_'+tag+'\nD;JEQ\n'
         +check_ne('IRQ_MASK',4,fail)+'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@'+fail+'\nD;JNE\n'
         +label('DOS2T_IRQ_OK_'+tag))

def token():
 return (check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)
         +check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)
         +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')

def transform(h,c,page):
 lines=h.splitlines(keepends=True)
 t=[strip_line(s).replace(' ','') for s in lines]
 a=t.index('(GFX_DEMO_DRAW)');b=t.index('(GFX_RUN_NEXT)')
 body=[x for x in t[a+1:b] if x];audit(body)
 assert '@GFX_RUN_CLEAR' not in t[:a]+t[b:]
 # The only legal caller is the audited common shell continuation.
 anchor='@GFX_DESKTOP_DREW\nD=A\n@14048\nM=D\n@GFX_DEMO_DRAW\n0;JMP\n'
 if h.count(anchor)!=1 or t.count('@GFX_DEMO_DRAW')!=1:
  raise ValueError('desktop scene caller drift')
 entry=(label('GFX_DEMO_DRAW')+caller()+nonzero(IDLE+SCRATCH,DENY)+check_ne('BLIT_BUSY',0,DENY)
        +irq('ENTRY',DENY)+require_range(SELECTOR,7,DENY))
 entry+=f'@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\nD=!D\n@{SAVE_D}\nM=D\n'
 entry+=put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('DOS2T_SCENE_PAGE')
 # A rejected entry cannot write stage, scratch or an untrusted target.
 # Return a failure only to the sole fixed caller, without indirect PC.
 entry+=label(DENY)+'@14050\nM=1\n'+jump('GFX_DESKTOP_DREW')
 lines[a:b]=[entry]
 c+=label('DOS2T_SCENE_RETURN')+token()+caller()+scope(TRAP)+irq('RETURN',TRAP)
 c+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('DOS2T_SCENE_RESTORE_WRITE')+f'M=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
 c+=clear(*SCRATCH)+jump('GFX_RUN_NEXT')+label(TRAP)+jump(TRAP)
 page+=label('DOS2T_SCENE_PAGE')+token()+caller()+scope(TRAP)+irq('PAGE',TRAP)
 page+='\n'.join(body)+'\n'+jump('DOS2T_SCENE_RETURN')
 return ''.join(lines),c,page
