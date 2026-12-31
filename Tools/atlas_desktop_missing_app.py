"""AES1c: native launcher preflight and graphical missing-app alert.

Private desktop-only fixed dialog. No public GUI SYS or file authority.
The real native lookup and verified file read run before any text-mode transition.
"""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import put,move,call,nonzero,require_range,same
from atlas_desktop_scene_banked import GUARDS
from atlas_dos_snapshot_integration import SAVE_PAGE,GATE_BUSY
from build_atlas_os_overlay_candidate import SELECTOR
from atlas_desktop_demo import Rect,GlyphDraw,streamline_draw_asm
from hackasm import strip_line
PHASE,APP,REASON,FRONT,ARMED,TEMP=range(14104,14110)
NAMES=('Editor','Writer','Calculator','Terminal')
FILES=('EDIT.ATX','WRITER.ATX','CALC.ATX')
REASONS=('Application not found.','Could not read or load.','Not available yet.')

def commands(font):
    def text(x,y,s,c):
        out=[]
        for ch in s:
            g=font.glyphs[ord(ch)]
            if any(g.rows):out.append(GlyphDraw(x+g.left,y+g.top,g.width,g.height,c,g.rows))
            x+=g.advance
        return out
    chrome=[Rect(248,168,364,151,73),Rect(242,162,364,151,0),Rect(244,164,360,147,219),Rect(244,164,360,24,10),Rect(367,260,120,35,0),Rect(369,262,116,31,182)]+text(254,182,'AtlasOS',255)+text(417,282,'OK',0)
    return [chrome]+[text(270,218,n,0) for n in NAMES]+[text(270,242,r,0) for r in REASONS]

def transform(h,c,font):
    # Audit newly allocated private desktop words do not occur in old source.
    for t in (strip_line(x) for x in h.splitlines()+c.splitlines()):
        if t.startswith('@') and t[1:].isdigit() and PHASE<=int(t[1:])<=TEMP:raise ValueError('desktop alert scratch collision '+t)
    h=replace_once(h,label('SHELL_INIT'),label('SHELL_INIT')+clear(*range(PHASE,TEMP+1)))
    a=h.index(label('DESKTOP_LAUNCH_EVENT'));b=h.index(label('DESKTOP_EDITOR'))
    body=h[a:b];assert body.count('@SHELL_MODE_TEXT\nD;JEQ\n')==2
    h=h[:a]+body.replace('@SHELL_MODE_TEXT\nD;JEQ\n','@DESKTOP_ALERT_TERMINAL\nD;JEQ\n')+h[b:]
    # App icon preflight starts in GRAPHICS, Files retains its original DIR
    # behavior. Only successful verified file read authorizes the legacy text transition.
    a=label('DESKTOP_LAUNCH_BEGIN')+'@14461\nM=D\n@SHELL_MODE_TEXT\n0;JMP\n'
    h=replace_once(h,a,label('DESKTOP_LAUNCH_BEGIN')+'@14461\nM=D\n@4\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n'+put(14462,2)+jump('DESKTOP_LAUNCH_CONTINUE'))
    a=label('DESKTOP_LAUNCH_CONTINUE')
    h=replace_once(h,a,a+'@14461\nD=M\n@6\nD=D-A\n@DESKTOP_PREFLIGHT_RESUME\nD;JEQ\n')
    a='@3000\nD=M\nD=D-1\n@DESKTOP_LAUNCH_FONT\nD;JNE\n'
    h=replace_once(h,a,a+'@14462\nD=M\n@2\nD=D-A\n@DESKTOP_PREFLIGHT_NAME\nD;JEQ\n')
    # Native verified file reader completes before mode change. Font load
    # remains its own prerequisite and runs while graphics stays visible.
    a=label('SHELL_RUN_START');h=replace_once(h,a,a+'@14462\nD=M\n@2\nD=D-A\n@DESKTOP_PREFLIGHT_FILE\nD;JEQ\n'+label('DESKTOP_PREFLIGHT_NORMAL_RUN'))
    a=label('SHELL_START_OUTPUT');h=replace_once(h,a,a+'@14462\nD=M\n@2\nD=D-A\n@DESKTOP_PREFLIGHT_OUTPUT_ERROR\nD;JEQ\n')
    a=label('APP_STATIC_HIT');h=replace_once(h,a,a+f'@{PHASE}\nD=M\n@2\nD=D-A\n@DESKTOP_ALERT_HIT\nD;JEQ\n')
    # Use the exact existing bounded filename packing, lookup and file
    # checksum path once. The existing app loader only runs after a confirmed
    # text-mode transition, with the verified bytes still in staging.
    s=label('DESKTOP_PREFLIGHT_NAME')
    for i in range(1,4):s+=f'@14461\nD=M\n@{i}\nD=D-A\n@DESKTOP_PREFLIGHT_NAME_{i}\nD;JEQ\n'
    s+=jump('DESKTOP_PREFLIGHT_ERROR')
    for i,name in enumerate(FILES,1):
        s+=label('DESKTOP_PREFLIGHT_NAME_'+str(i))
        for j,ch in enumerate(name):s+=put(167+j,ord(ch))
        s+=put(157,7+len(name))+clear(158)+jump('SHELL_RUNGUI')
    s+=label('DESKTOP_PREFLIGHT_FILE')+'@9664\nD=M\n@3\nD=D-A\n@DESKTOP_PREFLIGHT_NORMAL_RUN\nD;JNE\n'
    s+='@131\nD=M\n@4\nD=D-A\n@DESKTOP_PREFLIGHT_ERROR\nD;JLT\n'+check_ne(4096,21569,'DESKTOP_PREFLIGHT_ERROR')+check_ne(4097,13144,'DESKTOP_PREFLIGHT_ERROR')+check_ne(44,12,'DESKTOP_PREFLIGHT_ERROR')+put(14461,6)+put(14462,1)+jump('SHELL_MODE_TEXT')
    s+=label('DESKTOP_PREFLIGHT_RESUME')+check_ne(14462,1,'DESKTOP_ALERT_TRAP')+check_ne(44,12,'DESKTOP_ALERT_TRAP')+check_ne(9664,3,'DESKTOP_ALERT_TRAP')+clear(14461)+jump('DESKTOP_PREFLIGHT_NORMAL_RUN')
    s+=label('DESKTOP_PREFLIGHT_ERROR')+put(REASON,2)+jump('DESKTOP_PREFLIGHT_ALERT')+label('DESKTOP_PREFLIGHT_OUTPUT_ERROR')+put(REASON,2)+f'@9664\nD=M\n@3\nD=D-A\n@DESKTOP_PREFLIGHT_ALERT\nD;JNE\n@188\nD=M\n@9\nD=D-A\n@DESKTOP_PREFLIGHT_ALERT\nD;JNE\n'+put(REASON,1)
    s+=label('DESKTOP_PREFLIGHT_ALERT')+require_range(14461,3,'DESKTOP_ALERT_TRAP')+'@14461\nD=M\n@DESKTOP_ALERT_TRAP\nD;JEQ\n'+move(14461,APP)+clear(14461,14462,157,158,14172)+jump('DESKTOP_ALERT_START')
    # MODE_STATUS includes sign capability, applied graphics bit; mask the
    # exact low busy/reject bits, do not emit an out-of-range A constant.
    s+=label('DESKTOP_ALERT_TERMINAL')+put(APP,4)+put(REASON,3)+label('DESKTOP_ALERT_START')+nonzero(GUARDS,'DESKTOP_ALERT_TRAP')+check_ne(PHASE,0,'DESKTOP_ALERT_TRAP')+require_range(13722,1,'DESKTOP_ALERT_TRAP')+check_ne(14084,1,'DESKTOP_ALERT_TRAP')
    s+='@24709\nD=M\n@DESKTOP_ALERT_TRAP\nD;JGE\n@7\nD=D&A\n@4\nD=D-A\n@DESKTOP_ALERT_TRAP\nD;JNE\n'
    s+=put(155,1)+put(PHASE,1)+move(13722,FRONT)+clear(ARMED,TEMP)+call('GFX_CURSOR_HIDE','DESKTOP_ALERT_HIDDEN',14087)
    s+=label('DESKTOP_ALERT_DRAW_BACK')+'@13722\nD=M\n@1\nD=A-D\n@13721\nM=D\n'+call('GFX_DEMO_DRAW','DESKTOP_ALERT_BACK_READY',14048)+check_ne(14050,0,'DESKTOP_ALERT_TRAP')
    s+=f'@{PHASE}\nD=M\n@3\nD=D-A\n@DESKTOP_ALERT_PRESENT\nD;JEQ\n'+check_ne(PHASE,1,'DESKTOP_ALERT_TRAP')+require_range(SELECTOR,3,'DESKTOP_ALERT_TRAP')+nonzero(GUARDS,'DESKTOP_ALERT_TRAP')+move(SELECTOR,SAVE_PAGE)+put(GATE_BUSY,4)+jump('DESKTOP_ALERT_PAGE')
    s+=label('DESKTOP_ALERT_RETURN')+check_ne(GATE_BUSY,4,'DESKTOP_ALERT_TRAP')+check_ne(SELECTOR,7,'DESKTOP_ALERT_TRAP')+require_range(SAVE_PAGE,3,'DESKTOP_ALERT_TRAP')+f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n(DESKTOP_ALERT_RETURN_WRITE)\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@DESKTOP_ALERT_TRAP\nD;JNE\n'+clear(SAVE_PAGE,GATE_BUSY)+check_ne(14050,0,'DESKTOP_ALERT_TRAP')
    s+=label('DESKTOP_ALERT_PRESENT')+put(13744,1)+call('GFX_NATIVE_PRESENT','DESKTOP_ALERT_PRESENTED',13745)+check_ne(13746,0,'DESKTOP_ALERT_TRAP')+check_ne(13747,0,'DESKTOP_ALERT_TRAP')+same(13721,13722,'DESKTOP_ALERT_TRAP')
    s+=f'@{PHASE}\nD=M\n@3\nD=D-A\n@DESKTOP_ALERT_RESTORED\nD;JEQ\n'+check_ne(PHASE,1,'DESKTOP_ALERT_TRAP')+f'@{FRONT}\nD=M\n@13722\nD=D-M\n@DESKTOP_ALERT_TRAP\nD;JEQ\n'+put(PHASE,2)+call('GFX_DESKTOP_INPUT_INIT','DESKTOP_ALERT_INPUT_READY',14070)
    # Poll coherent pointer and the direct keyboard mailbox; fresh key-up
    # needed before keyboard close, same press/release semantics as GUI.
    s+=label('DESKTOP_ALERT_POLL')+check_ne(PHASE,2,'DESKTOP_ALERT_TRAP')+'@KBD\nD=M\n@23\nD=D-M\n@DESKTOP_ALERT_KEY_STABLE\nD;JEQ\n@KBD\nD=M\n@23\nM=D\n@DESKTOP_ALERT_KEY_STABLE\nD;JEQ\n@25\nM=D\n@24\nMD=M+1\n@156\nM=D\n'+label('DESKTOP_ALERT_KEY_STABLE')+'@23\nD=M\n@DESKTOP_ALERT_KEY_UP\nD;JEQ\n'+check_ne(ARMED,1,'DESKTOP_ALERT_MOUSE')
    for k in (128,13,10,140,27):s+=f'@23\nD=M\n@{k}\nD=D-A\n@DESKTOP_ALERT_CLOSE\nD;JEQ\n'
    s+=jump('DESKTOP_ALERT_MOUSE')+label('DESKTOP_ALERT_KEY_UP')+put(ARMED,1)+label('DESKTOP_ALERT_MOUSE')+call('GFX_DESKTOP_INPUT_POLL','DESKTOP_ALERT_MOUSE_POLLED',14070)+call('GFX_CURSOR_UPDATE','DESKTOP_ALERT_CURSOR_READY',14087)+'@14071\nD=M\n@28673\nD=D-A\n@DESKTOP_ALERT_POLL\nD;JNE\n'
    s+=label('DESKTOP_ALERT_CLOSE')+put(PHASE,3)+call('GFX_CURSOR_HIDE','DESKTOP_ALERT_CLOSE_HIDDEN',14087)+jump('DESKTOP_ALERT_DRAW_BACK')
    s+=label('DESKTOP_ALERT_RESTORED')+same(FRONT,13722,'DESKTOP_ALERT_TRAP')+call('GFX_DESKTOP_INPUT_INIT','DESKTOP_ALERT_REARMED',14070)+clear(*range(PHASE,TEMP+1),157,158,14071,14075)+jump('KEY_POLL')
    # Half-open bounds use the real pointer state machine, not a browser hit.
    s+=label('DESKTOP_ALERT_HIT')+clear(14079)
    for addr,lo,hi in ((14076,367,487),(14077,260,295)):
        s+=f'@{addr}\nD=M\n@{lo}\nD=D-A\n@DESKTOP_ALERT_HIT_RETURN\nD;JLT\n@{hi-lo}\nD=D-A\n@DESKTOP_ALERT_HIT_RETURN\nD;JGE\n'
    s+=put(14079,28673)+label('DESKTOP_ALERT_HIT_RETURN')+'@14081\nA=M\n0;JMP\n'+label('DESKTOP_ALERT_TRAP')+clear(13744)+put(13747,1)+label('DESKTOP_ALERT_STOP')+jump('DESKTOP_ALERT_STOP')
    # Independent static draw routines use the existing bounded native
    # rectangle/glyph drivers. They return only within page7, then common
    # checked selector restore; no app font or ATX state is required.
    p=label('DESKTOP_ALERT_PAGE')+check_ne(GATE_BUSY,4,'DESKTOP_ALERT_TRAP')+check_ne(SELECTOR,7,'DESKTOP_ALERT_TRAP')+check_ne(PHASE,1,'DESKTOP_ALERT_TRAP')+require_range(APP,4,'DESKTOP_ALERT_TRAP')+require_range(REASON,3,'DESKTOP_ALERT_TRAP')+require_range(SAVE_PAGE,3,'DESKTOP_ALERT_TRAP')+nonzero(tuple(a for a in GUARDS if a not in (SAVE_PAGE,GATE_BUSY)),'DESKTOP_ALERT_TRAP')
    p+=call('DA0_DRAW','DA_CHROME_READY',14048)+check_ne(14050,0,'DESKTOP_ALERT_RETURN')
    for i in range(1,5):p+=f'@{APP}\nD=M\n@{i}\nD=D-A\n@DA_APP_{i}\nD;JEQ\n'
    p+=jump('DESKTOP_ALERT_TRAP')
    for i in range(1,5):p+=label('DA_APP_'+str(i))+call('DA'+str(i)+'_DRAW','DA_APP_READY_'+str(i),14048)+check_ne(14050,0,'DESKTOP_ALERT_RETURN')+jump('DA_REASON')
    p+=label('DA_REASON')
    for i in range(1,4):p+=f'@{REASON}\nD=M\n@{i}\nD=D-A\n@DA_REASON_{i}\nD;JEQ\n'
    p+=jump('DESKTOP_ALERT_TRAP')
    for i in range(1,4):p+=label('DA_REASON_'+str(i))+call('DA'+str(4+i)+'_DRAW','DA_REASON_READY_'+str(i),14048)+jump('DESKTOP_ALERT_RETURN')
    for i,cmds in enumerate(commands(font)):p+=streamline_draw_asm(cmds).replace('GFX_DEMO',f'DA{i}')
    return h,c+s,p+jump('DESKTOP_ALERT_TRAP')
