"""Checked relocation of native GUI renderer into existing editor page0.

Experimental successor of protected Terminal modal. Keep shared record
reader common for app hit testing and keep editor syntax lex return local.
No selected physical ROM/authority change.
"""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_file_integration import F
from build_atlas_os_overlay_candidate import SELECTOR
from hackasm import strip_line,PREDEFINED,DECIMAL
BASE='72ca19450341b170b00f43caae1b11df01f6d1805d19c7a478b7398bb31db461'
BUSY,EV,PAGE=11,23,0
SCRATCH=(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE)
TRAP='PGUI_TRAP'

def caller():
 return '@3040\nD=M\n@SHELL_APP_GUI_DRAWN\nD=D-A\n@'+TRAP+'\nD;JNE\n'
def scope():
 # Live app ownership is intentionally *not* rejected; ordinary native
 # render consumes its existing verified frame. Deny only overlapping
 # exclusive gate/data-bank and foreign BASIC/modal lifetime.
 return caller()+nonzero((9926,14104,F.BANK_BUSY),TRAP)
def irq(tag):
 return ('@IRQ_STATUS\nD=M\n@1\nD=D&A\n@'+TRAP+'\nD;JNE\n'
         '@IRQ_CTRL\nD=M\n@PGUI_IRQ_'+tag+'\nD;JEQ\n'
         +check_ne('IRQ_MASK',4,TRAP)+'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@'+TRAP+'\nD;JNE\n'+label('PGUI_IRQ_'+tag))
def token():
 return (check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)
         +check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)
         +f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n')
def transform(h,c,other):
 a=h.index(label('ATX3_GUI_DRAW'));z=h.index(label('SHELL_APP_BEGIN'),a)
 body=h[a:z];outside=h[:a]+h[z:]+c+''.join(other)
 # AG_RECORD has an existing independent common pointer-hit caller.
 # Keep it unchanged and common, including its trusted indirect return.
 a1=body.index(label('AG_RECORD'));b1=body.index(label('AG_HALF_CLAMP'),a1)
 record=body[a1:b1];body=body[:a1]+body[b1:]
 locals={strip_line(t)[1:-1] for t in body.splitlines() if strip_line(t).startswith('(')}
 for name in locals:
  want=1 if name=='ATX3_GUI_DRAW' else 0
  if outside.count('@'+name+'\n')!=want:raise ValueError('external GUI interior reference '+name)
 assert outside.count('@AG_RECORD\n')==1
 allowed={'ATX3_FONT_METRICS','EDITOR_LEX_VIEW','GFX_NATIVE_FILL','GFX_NATIVE_GLYPH','AG_RECORD'}
 exits=set()
 for line in body.splitlines():
  t=strip_line(line)
  if t.startswith('@') and t[1:] not in locals and t[1:] not in PREDEFINED and not DECIMAL.fullmatch(t[1:]):exits.add(t[1:])
 assert exits==allowed,exits
 # Lex renderer returns through a page-local recorded PC. Its entry is
 # already in page0 (SETUP_LOAD through final source segment).
 assert h.index(label('EDITOR_LEX_VIEW'))>h.index(label('SETUP_LOAD'))>z
 body=replace_once(body,label('ATX3_GUI_DRAW'),label('PGUI_BODY'))
 assert body.count('@3040\nA=M\n0;JMP\n')==4
 body=body.replace('@3040\nA=M\n0;JMP\n',jump('PGUI_RESTORE'))
 # Original renderer's final status paths and algorithms remain unchanged;
 # only four fixed continuation sites are routed through checked restore.
 h=h[:a]+record+h[z:]
 c+=label('ATX3_GUI_DRAW')+caller()+f'@20\nD=M\n@2\nD=D-A\n@PGUI_UNAVAILABLE\nD;JNE\n'
 c+=scope()+nonzero(SCRATCH,TRAP)+require_range(SELECTOR,7,TRAP)+irq('ENTRY')
 c+=f'@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('PGUI_PAGE')
 c+=label('PGUI_RESTORE')+token()+scope()+irq('RETURN')+f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('PGUI_RESTORE_WRITE')+f'M=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'+clear(*SCRATCH)+jump('SHELL_APP_GUI_DRAWN')
 # Classic has no instruction selector mapping; retain original
 # unavailable return without switching or touching app buffers.
 c+=label('PGUI_UNAVAILABLE')+clear(13744)+put(3041,3)+jump('SHELL_APP_GUI_DRAWN')
 c+=label(TRAP)+clear(13744)+put(13747,1)+label('PGUI_STOP')+jump('PGUI_STOP')
 h+=label('PGUI_PAGE')+token()+scope()+irq('PAGE')+jump('PGUI_BODY')+body+jump(TRAP)
 return h,c
