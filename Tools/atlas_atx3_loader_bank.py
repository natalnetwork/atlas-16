"""DOS2r opt-in: cold ATX3 loader in a checked bank6, fixed shell return.

The actual original loader body and validation/copy algorithm remain
unchanged. No application request, new SYS ID or physical ROM is published.
"""
from atlas_dos_metadata import label,jump,move,check_ne,replace_once,clear
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from build_atlas_os_overlay_candidate import SELECTOR
from atlas_dos_native_owner_publish import AUTH_OWNER,AUTH_MODE,REQUEST_OWNER
from atlas_dos_file_integration import F
from atlas_dos_owner import ACTIVE,LAUNCH_ARM
BASE='66f660dd28abd4c1b40023b9a4659b42305f9195796e1bf08be69118482f7864'
TRAP='DOS2R_LOADER_TRAP'
BUSY,EV=7,13

def caller_guard():
    return '@2784\nD=M\n@SHELL_APP_LOADED\nD=D-A\n@'+TRAP+'\nD;JNE\n'

def scope():
    # The preceding native application-launch revoke must have completed.
    # An inert checked directory snapshot may remain; no live owner/file
    # authority, BASIC lifetime or outstanding request may cross the bank.
    return nonzero([9926,ACTIVE,AUTH_OWNER,AUTH_MODE,REQUEST_OWNER,LAUNCH_ARM,
                    3616,F.STATE,F.HANDLE,F.BANK_BUSY,F.OWNER],TRAP)+caller_guard()

def irq_guard(tag):
    return ('@IRQ_STATUS\nD=M\n@1\nD=D&A\n@'+TRAP+'\nD;JNE\n'
            '@IRQ_CTRL\nD=M\n@DOS2R_IRQ_OK_'+tag+'\nD;JEQ\n'
            +check_ne('IRQ_MASK',4,TRAP)+'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@'+TRAP+'\nD;JNE\n'
            +label('DOS2R_IRQ_OK_'+tag))

def token_guard():
    # SAVE_D is the redundant complement of the saved page in this
    # exclusive gate; no arbitrary app data or caller PC is trusted.
    return (check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)
            +check_ne(SELECTOR,6,TRAP)+require_range(SAVE_PAGE,7,TRAP)
            +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')

def transform(h,c,page):
    a=h.index(label('ATX3_LOAD'));z=h.index(label('ATX3_EVENT'),a)
    body=h[a:z];assert '@2784\nA=M\n0;JMP' in body
    outside=h[:a]+h[z:];assert outside.count('@ATX3_LOAD\n')==1
    body=replace_once(body,label('ATX3_LOAD'),label('DOS2R_LOADER_BODY'))
    body=replace_once(body,label('ATX3_RETURN')+'@2784\nA=M\n0;JMP\n',label('ATX3_RETURN')+jump('DOS2R_LOADER_RETURN'))
    h=h[:a]+h[z:]
    c+=label('ATX3_LOAD')+scope()+nonzero([GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D],TRAP)+require_range(SELECTOR,7,TRAP)
    c+=irq_guard('ENTRY')+move([SELECTOR],[SAVE_PAGE])+f'@{SAVE_PAGE}\nD=!M\n@{SAVE_D}\nM=D\n'
    c+=put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('DOS2R_LOADER_PAGE')
    c+=label('DOS2R_LOADER_RETURN')+token_guard()+scope()+irq_guard('RETURN')
    c+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n(DOS2R_LOADER_RESTORE_WRITE)\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=clear(GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D)+jump('SHELL_APP_LOADED')+label(TRAP)+jump(TRAP)
    page+=label('DOS2R_LOADER_PAGE')+token_guard()+scope()+irq_guard('PAGE')+jump('DOS2R_LOADER_BODY')+body
    return h,c,page
