"""GFX1c: bounded generic GUI receipt, current SDK32/DOS four-page candidate.

No production ABI or hardware release. Editor/Writer and TEXTVIEW always
redraw; retain the exact acknowledged front only for generic GUI frames.
"""
from pathlib import Path
import re
from atlas_dos_file_integration import components as dos_components
from atlas_dos_metadata import clear,label,jump,check_ne,replace_once
from build_atlas_os_overlay_candidate import partition,SELECTOR
from hackasm import strip_line
ROOT=Path(__file__).resolve().parents[1]
STATE=3590;OUT=3589;RET=3588;SAVED=3597;BUSY=3598;KIND=3599
SCRATCH=range(3580,3600)

def relocate(s):
    # 3504 is also a literal payload capacity. Keep that single compare.
    return re.sub(r'(?m)^@(35(?:0[0-9]|1[0-6]))$',lambda m:m[0] if m[1]=='3504' and s[m.end():].startswith('\nD=D-A') else '@'+str(int(m[1])+80),s)

def routines():
    cmp=(ROOT/'Software/os/atx3_gui_frame_compare_candidate.asm').read_text()
    # Only view-flag zero; the patched TEXTVIEW renderer can consult other
    # state. Guard against ever inheriting validity for that frame class.
    cmp=replace_once(cmp,'@28674\nD=M\n@AFC_RESTORE\nD;JLT\n@1\nD=D-A\n@AFC_RESTORE\nD;JGT\n','@28674\nD=M\n@AFC_RESTORE\nD;JNE\n')
    guard=(ROOT/'Software/os/atx3_gui_reuse_guard_candidate.asm').read_text()
    guard=replace_once(guard,'(GR_CONTEXT)\n','(GR_CONTEXT)\n'+check_ne(9905,0,'GR_RETURN')+check_ne(9909,0,'GR_RETURN'))
    # Existing shell GUI draw accepts exactly this timer-only context.
    # The common TIMER_ISR does not access selectors, scratch or graphics.
    guard=replace_once(guard,'@IRQ_CTRL\nD=M\n@GR_RETURN\nD;JNE\n','''@IRQ_CTRL
D=M
@GR_IRQ_OK
D;JEQ
@IRQ_MASK
D=M
@4
D=D-A
@GR_RETURN
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@GR_RETURN
D;JNE
(GR_IRQ_OK)
''')
    return relocate(cmp+'\n'+guard)

def gate_common():
    s=''
    for i,k in enumerate(('BEGIN','TRY','ARM'),1):
        s+=label('GFX_REUSE_CALL_'+k)+f'@{i}\nD=A\n@{KIND}\nM=D\n'+jump('GFX_REUSE_ENTER')
    s+=label('GFX_REUSE_ENTER')+check_ne(BUSY,0,'GFX_REUSE_ROM_FATAL')+check_ne(3526,0,'GFX_REUSE_ROM_FATAL')+check_ne(3562,0,'GFX_REUSE_ROM_FATAL')
    s+='''@IRQ_STATUS
D=M
@1
D=D&A
@REUSE_BYPASS
D;JNE
@IRQ_CTRL
D=M
@REUSE_IRQ_SAFE
D;JEQ
@IRQ_MASK
D=M
@4
D=D-A
@REUSE_BYPASS
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@REUSE_BYPASS
D;JNE
(REUSE_IRQ_SAFE)
'''
    s+=f'@{SELECTOR}\nD=M\n@GFX_REUSE_ROM_FATAL\nD;JLT\n@4\nD=D-A\n@GFX_REUSE_ROM_FATAL\nD;JGE\n@{SELECTOR}\nD=M\n@{SAVED}\nM=D\n@{BUSY}\nM=1\n'+jump('GFX_REUSE_PAGE_ENTRY')
    s+=label('GFX_REUSE_EXIT')+check_ne(BUSY,1,'GFX_REUSE_ROM_FATAL')+check_ne(SELECTOR,3,'GFX_REUSE_ROM_FATAL')
    s+=f'@{SAVED}\nD=M\n@GFX_REUSE_ROM_FATAL\nD;JLT\n@4\nD=D-A\n@GFX_REUSE_ROM_FATAL\nD;JGE\n@{SAVED}\nD=M\n@{SELECTOR}\n(GFX_REUSE_RETURN_WRITE)\nM=D\nD=M\n@{SAVED}\nD=D-M\n@GFX_REUSE_ROM_FATAL\nD;JNE\n'
    s+=clear(BUSY,SAVED)+jump("REUSE_DISPATCH")+label("REUSE_BYPASS")+clear(STATE,OUT)+label("REUSE_DISPATCH")
    for i,k in enumerate(('BEGIN','TRY','ARM'),1):
        s+=f'@{KIND}\nD=M\n@{i}\nD=D-A\n@REUSE_RESUME_{k}\nD;JEQ\n'
    s+=jump('GFX_REUSE_ROM_FATAL')
    for k in ('BEGIN','TRY','ARM'):s+=label('REUSE_RESUME_'+k)+clear(KIND)+jump('REUSE_AFTER_'+k)
    return s+label('GFX_REUSE_ROM_FATAL')+clear(STATE,OUT)+label('GFX_REUSE_ROM_TRAP')+jump('GFX_REUSE_ROM_TRAP')

def gate_page():
    s=label('GFX_REUSE_PAGE_ENTRY')+check_ne(BUSY,1,'GFX_REUSE_ROM_FATAL')+check_ne(SELECTOR,3,'GFX_REUSE_ROM_FATAL')
    s+=f'@GFX_REUSE_EXIT\nD=A\n@{RET}\nM=D\n'
    for i,k in enumerate(('BEGIN','TRY','ARM'),1):
        s+=f'@{KIND}\nD=M\n@{i}\nD=D-A\n@GFX_REUSE_{k}\nD;JEQ\n'
    return s+jump('GFX_REUSE_ROM_FATAL')+routines()

def components(source):
    h,c,p=dos_components(source)
    for body in (h,c,p):
        for line in body.splitlines():
            token=strip_line(line)
            if token.startswith('@') and token[1:].isdigit() and int(token[1:]) in SCRATCH:
                raise ValueError('GFX receipt scratch collision: '+token)
    # Cold reset, setup/font, application and all alternative producers.
    for k in ('GFX_NATIVE_INIT','SHELL_APP_BEGIN','ATX3_FONT_LOAD','SHELL_APP_TEXT_SELECT',
              'SHELL_APP_EXIT_SELECT','SHELL_APP_QUARANTINE','GFX_NATIVE_EXECUTE','GFX_DESKTOP_DRAW','SETUP_LOAD','FAIL'):
        a=label(k);h=replace_once(h,a,a+clear(STATE))
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear(*SCRATCH)+label('DOS1D_COLD_DONE'))
    for k,point in [('BEGIN','SHELL_APP_EVENT'),('TRY','SHELL_APP_GUI_DRAW'),('ARM','SHELL_APP_GUI_OK')]:
        a=label(point);h=replace_once(h,a,a+jump('GFX_REUSE_CALL_'+k)+label('REUSE_AFTER_'+k))
    a=label('REUSE_AFTER_TRY')
    h=replace_once(h,a,a+f'''@{OUT}
D=M
@REUSE_FULL
D;JEQ
@1
D=D-A
@SHELL_APP_GUI_OK
D;JEQ
@1
D=D-A
@SHELL_APP_EXIT_ERROR
D;JEQ
@SHELL_APP_QUARANTINE
0;JMP
(REUSE_FULL)
''')
    return h,c+gate_common(),p+gate_page()

def build(source):
    h,c,p=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p)
