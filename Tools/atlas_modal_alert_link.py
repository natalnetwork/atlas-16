"""AES1b opt-in actual shell help: source-pinned, phase-local, no public SYS."""
from pathlib import Path
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from build_atlas_os_overlay_candidate import SELECTOR
from hackasm import strip_line
ROOT=Path(__file__).resolve().parents[1]
BASE='c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40'
R=lambda x:3616+x-32
DESC=3737;PAYLOAD=3773
RET=3830;SAVED=3831;BUSY=3832;INDEX=3833;OWNER=3834;LAST=3835;ARMED=3836;FAULT=3837;FRONT=3838;TEMP=3839
MARK=R(140);PHASE=R(122);GEN=R(123);STATUS=R(121);INSTALL=R(141)

def put(a,v):return f'@{v}\nD=A\n@{a}\nM=D\n'
def move(a,b):return f'@{a}\nD=M\n@{b}\nM=D\n'
def call(name,ret,slot=RET):return f'@{ret}\nD=A\n@{slot}\nM=D\n'+jump(name)+label(ret)
def nonzero(addrs,trap):
    a,*rest=addrs
    return f'@{a}\nD=M\n'+''.join(f'@{x}\nD=D|M\n' for x in rest)+f'@{trap}\nD;JNE\n'
def require_range(a,hi,trap):return f'@{a}\nD=M\n@{trap}\nD;JLT\n@{hi}\nD=D-A\n@{trap}\nD;JGT\n'
def same(a,b,trap):return f'@{a}\nD=M\n@{b}\nD=D-M\n@{trap}\nD;JNE\n'

def relocate(s):
    """Map only memory operands, plus explicitly audited address literals.

    Numeric key/ASCII constants and rectangle coordinates remain literal.
    Sparse stage's logical offsets are emitted into compact phase-local
    RAM; window offsets stay the original ATX3 values.
    """
    lines=s.splitlines();count={37:0,41:0,512:0,513:0,514:0,515:0,516:0,772:0}
    for i,raw in enumerate(lines[:-1]):
        t=strip_line(raw);n=strip_line(lines[i+1])
        if not t.startswith('@') or not t[1:].isdigit():continue
        a=int(t[1:]);dest=None
        if 32<=a<=152:
            # A following M in a computation/destination is a direct local
            # memory access. Explicit address constants for input walkers.
            if 'M' in n or (a in (37,41) and n=='D=A') or (a==41 and n=='D=D-A'):
                dest=R(a)
                if a in count:count[a]+=1
        elif 512<=a<=516:dest=DESC+a-512;count[a]+=1
        elif a==772:dest=PAYLOAD;count[a]+=1
        if dest is not None:lines[i]=f'@{dest}'
    out='\n'.join(lines)+'\n'
    assert count[512] and count[772]
    return replace_once(out,'@RETURN\n0;JMP\n',f'@{RET}\nA=M\n0;JMP\n')

def routines():
    c=(ROOT/'Software/os/atlas_modal_alert_candidate.asm').read_text()
    # In linked private help profile, two lines, OK only. Enforce this
    # before any writes even if the trusted request preparation drifts.
    a=label('AES_OPEN')+'@122\nD=M\n@AES_STATE\nD;JNE\n'
    c=replace_once(c,a,a+check_ne(33,1,'AES_RETURN')+check_ne(36,2,'AES_RETURN'))
    i=(ROOT/'Software/os/atlas_modal_alert_install_candidate.asm').read_text()
    a=label('AES_INSTALL_STYLE')
    i=replace_once(i,a,a+check_ne(125,1,'AES_INSTALL_RETURN')+check_ne(512,4,'AES_INSTALL_RETURN')+require_range(513,57,'AES_INSTALL_RETURN'))
    return relocate(c)+relocate(i)

def common():
    s=label('AES_MODAL_COLD')+clear(PHASE,GEN,MARK,INSTALL,R(151),R(152),BUSY,SAVED,FAULT)+'D=1\n@17\nM=D\n'+jump('AES_MODAL_AFTER_COLD')
    s+=label('AES_EXT_KEY')+'@16\nD=D-A\n@KEY_POLL\nD;JNE\n'
    # Do not acquire or even enter another page when existing bank/gate
    # or BASIC owns the scratch; former ignored keys stay ignored.
    s+=nonzero((9926,3526,3562,3598,3601,BUSY,9905,9909,3254,3521,3527,3528,3529,3545,3341,3342,3277,27,33,43,13744,13747),'KEY_POLL')
    s+=check_ne(155,14,'KEY_POLL')+check_ne(2805,2,'KEY_POLL')+require_range(2806,1,'KEY_POLL')+require_range(SELECTOR,3,'KEY_POLL')
    s+=move(SELECTOR,SAVED)+move(2806,INDEX)+move(3610,OWNER)+move(13722,FRONT)+f'@{BUSY}\nM=1\n'+jump('AES_MODAL_ENTER')
    s+=label('AES_CLEAR_DISPATCH')+f'@{MARK}\nD=M\n@AG_CLEARED\nD;JEQ\nD=D-1\n@AG_BAD\nD;JNE\n'+check_ne(BUSY,1,'AG_BAD')+check_ne(SELECTOR,5,'AG_BAD')+jump('AES_MODAL_DECORATE')
    s+=label('AES_MODAL_EXIT')+check_ne(BUSY,1,'AES_MODAL_TRAP')+check_ne(SELECTOR,5,'AES_MODAL_TRAP')+same(2806,INDEX,'AES_MODAL_TRAP')+require_range(SAVED,3,'AES_MODAL_TRAP')
    s+=f'@{SAVED}\nD=M\n@{SELECTOR}\n(AES_MODAL_RETURN_WRITE)\nM=D\nD=M\n@{SAVED}\nD=D-M\n@AES_MODAL_TRAP\nD;JNE\n'
    s+=clear(MARK,INSTALL,R(151),R(152),RET,SAVED,INDEX,OWNER,LAST,ARMED,FRONT,TEMP,BUSY)+jump('KEY_POLL')
    s+=label('AES_MODAL_TRAP')+clear(13744)+put(13747,1)+put(BUSY,2)+label('AES_MODAL_STOP')+jump('AES_MODAL_STOP')
    return s

def fail(code):return put(FAULT,code)+jump('AES_MODAL_TRAP')
def modal_call(op,continuation,*,value=None):
    s=put(R(32),op)+move(GEN,R(34))
    if value is not None:s+=put(R(35),value)
    return s+call('AES_ALERT_CALL',continuation)
def temp_select():return f'@{INDEX}\nD=M\n@1\nD=A-D\n@2806\nM=D\n'
def restore_index():return move(INDEX,2806)
def checked_scene(ok,fail_label):
    # Actual current VGA source AND acknowledged front; scene ownership
    # cannot be accepted just because a previous call returned success.
    return check_ne(13746,0,fail_label)+check_ne(13744,0,fail_label)+check_ne(13747,0,fail_label)+same(13721,13722,fail_label)+jump(ok)

def page():
    s=label('AES_MODAL_ENTER')+check_ne(BUSY,1,'AES_MODAL_TRAP')+check_ne(SELECTOR,5,'AES_MODAL_TRAP')+clear(FAULT)
    # This first slice is intentionally disarmed: don't suspend a live
    # private directory/file authority or pending transport.
    idle=(27,33,43,146,3254,3277,3341,3342,3521,3526,3527,3528,3529,3545,3562,3598,3601,9926,13744,13747,14460,14461)
    s+=nonzero(idle,'AES_MODAL_EXIT')+check_ne(20,2,'AES_MODAL_EXIT')+check_ne(155,14,'AES_MODAL_EXIT')+check_ne(2785,1,'AES_MODAL_EXIT')+check_ne(2805,2,'AES_MODAL_EXIT')+check_ne(3000,1,'AES_MODAL_EXIT')+require_range(FRONT,1,'AES_MODAL_EXIT')
    s+=f'@{OWNER}\nD=M\n@AES_MODAL_EXIT\nD;JEQ\n'+same(3610,OWNER,'AES_MODAL_EXIT')+same(2806,INDEX,'AES_MODAL_EXIT')+check_ne(PHASE,0,'AES_MODAL_EXIT')
    s+='''@IRQ_STATUS\nD=M\n@1\nD=D&A\n@AES_MODAL_EXIT\nD;JNE\n@IRQ_CTRL\nD=M\n@AES_IRQ_OK\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@AES_MODAL_EXIT\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@AES_MODAL_EXIT\nD;JNE\n(AES_IRQ_OK)\n@BLIT_BUSY\nD=M\n@AES_MODAL_EXIT\nD;JNE\n@VGA_STATUS\nD=M\n@1\nD=D&A\n@AES_MODAL_EXIT\nD;JNE\n@24709\nD=M\n@AES_MODE_SIGN\nD;JLT\n@AES_MODAL_EXIT\n0;JMP\n(AES_MODE_SIGN)\n@7\nD=D&A\n@4\nD=D-A\n@AES_MODAL_EXIT\nD;JNE\n'''
    s+=clear(3590,3589,MARK,R(32),R(34),R(35),R(39),R(40))+put(R(32),1)+put(R(33),1)+put(R(36),2)
    for i,line in enumerate(('F1: dual-mode view','Esc: close app')):
        assert 1<=len(line)<=20
        s+=put(R(37+i),len(line))
        for j,ch in enumerate(line):s+=put(R(41+20*i+j),ord(ch))
    s+=call('AES_ALERT_CALL','AES_MODAL_OPENED')+check_ne(STATUS,1,'AES_MODAL_EXIT')+move(GEN,R(34))
    s+=call('AES_ALERT_INSTALL','AES_MODAL_INSTALLED')+f'@{INSTALL}\nD=M\n@1\nD=D-A\n@AES_MODAL_DRAW\nD;JEQ\n@3\nD=D-A\n@AES_MODAL_INSTALL_UNCERTAIN\nD;JEQ\n'+jump('AES_MODAL_ABORT')+label('AES_MODAL_INSTALL_UNCERTAIN')+fail(1)
    s+=label('AES_MODAL_DRAW')+put(MARK,1)+temp_select()+call('ATX3_GUI_DRAW','AES_MODAL_DRAWN',3040)+restore_index()+clear(MARK)
    s+=f'@3041\nD=M\n@AES_MODAL_PRESENT\nD;JEQ\n@13747\nD=M\n@AES_MODAL_DRAW_UNCERTAIN\nD;JNE\n'+jump('AES_MODAL_ABORT')+label('AES_MODAL_DRAW_UNCERTAIN')+fail(2)
    s+=label('AES_MODAL_PRESENT')+call('GFX_NATIVE_PRESENT','AES_MODAL_PRESENTED',13745)+f'@13746\nD=M\n@AES_MODAL_VISIBLE_ACK\nD;JEQ\n@13747\nD=M\n@AES_MODAL_PRESENT_UNCERTAIN\nD;JNE\n'+same(13722,FRONT,'AES_MODAL_PRESENT_UNCERTAIN')+jump('AES_MODAL_ABORT')+label('AES_MODAL_PRESENT_UNCERTAIN')+fail(3)
    s+=label('AES_MODAL_VISIBLE_ACK')+checked_scene('AES_MODAL_VISIBLE_PROVEN','AES_MODAL_PRESENT_UNCERTAIN')+label('AES_MODAL_VISIBLE_PROVEN')+f'@{FRONT}\nD=M\n@13722\nD=D-M\n@AES_MODAL_PRESENT_UNCERTAIN\nD;JEQ\n'
    s+=modal_call(2,'AES_MODAL_VISIBLE',value=0)+check_ne(STATUS,1,'AES_MODAL_TRAP')+clear(ARMED,LAST)+call('GFX_DESKTOP_INPUT_INIT','AES_MODAL_REARMED',14070)
    s+=label('AES_MODAL_POLL')+check_ne(BUSY,1,'AES_MODAL_TRAP')+same(2806,INDEX,'AES_MODAL_TRAP')+same(3610,OWNER,'AES_MODAL_TRAP')+check_ne(155,14,'AES_MODAL_TRAP')+check_ne(PHASE,2,'AES_MODAL_TRAP')+check_ne(9926,0,'AES_MODAL_TRAP')
    # The current-key mailbox is not a FIFO. Rearm only after key-up, no
    # modal-suppressed key enters the app. A held F2 cannot dismiss.
    s+=f'@KBD\nD=M\n@{TEMP}\nM=D\n@23\nD=D-M\n@AES_MODAL_KEY_SAMPLE\nD;JEQ\n@{TEMP}\nD=M\n@23\nM=D\n@AES_MODAL_KEY_SAMPLE\nD;JEQ\n@25\nM=D\n@24\nMD=M+1\n@156\nM=D\n'+label('AES_MODAL_KEY_SAMPLE')+f'@{TEMP}\nD=M\n@AES_MODAL_KEY_DOWN\nD;JNE\n@{LAST}\nM=0\n@{ARMED}\nM=1\n'+jump('AES_MODAL_POINTER')+label('AES_MODAL_KEY_DOWN')+f'@{ARMED}\nD=M\n@AES_MODAL_POINTER\nD;JEQ\n@{TEMP}\nD=M\n@{LAST}\nD=D-M\n@AES_MODAL_POINTER\nD;JEQ\n@{TEMP}\nD=M\n@{LAST}\nM=D\n@{R(35)}\nM=D\n'+modal_call(3,'AES_MODAL_KEY_RESULT')+f'@{STATUS}\nD=M-1\n@AES_MODAL_RESOLVED\nD;JEQ\n'+check_ne(STATUS,5,'AES_MODAL_TRAP')
    s+=label('AES_MODAL_POINTER')+clear(3102)+temp_select()+call('GFX_DESKTOP_INPUT_POLL','AES_MODAL_POINTER_POLLED',14070)+restore_index()+check_ne(3102,0,'AES_MODAL_TRAP')+call('GFX_CURSOR_UPDATE','AES_MODAL_CURSOR_READY',14087)
    s+=f'@14071\nD=M\n@AES_MODAL_POLL\nD;JEQ\n@{R(35)}\nM=D\n'+modal_call(4,'AES_MODAL_ACTION_RESULT')+f'@{STATUS}\nD=M-1\n@AES_MODAL_RESOLVED\nD;JEQ\n'+check_ne(STATUS,5,'AES_MODAL_TRAP')+jump('AES_MODAL_POLL')
    s+=label('AES_MODAL_RESOLVED')+check_ne(PHASE,3,'AES_MODAL_TRAP')+check_ne(R(124),1,'AES_MODAL_TRAP')+same(2806,INDEX,'AES_MODAL_TRAP')+clear(MARK)+call('ATX3_GUI_DRAW','AES_MODAL_RESTORE_DRAWN',3040)+check_ne(3041,0,'AES_MODAL_RESTORE_FAILED')
    s+=call('GFX_NATIVE_PRESENT','AES_MODAL_RESTORE_PRESENTED',13745)+checked_scene('AES_MODAL_RESTORE_PROVEN','AES_MODAL_RESTORE_FAILED')+label('AES_MODAL_RESTORE_PROVEN')+same(13722,FRONT,'AES_MODAL_RESTORE_FAILED')+modal_call(5,'AES_MODAL_RESTORED',value=0)+check_ne(STATUS,1,'AES_MODAL_TRAP')+call('GFX_DESKTOP_INPUT_INIT','AES_MODAL_APP_REARMED',14070)+call('GFX_CURSOR_HIDE','AES_MODAL_APP_CURSOR_HIDDEN',14087)
    s+='@KBD\nD=M\n@23\nM=D\n@24\nD=M\n@156\nM=D\n'+jump('AES_MODAL_EXIT')+label('AES_MODAL_RESTORE_FAILED')+fail(4)
    s+=label('AES_MODAL_ABORT')+same(13722,FRONT,'AES_MODAL_PRESENT_UNCERTAIN')+check_ne(13747,0,'AES_MODAL_PRESENT_UNCERTAIN')+modal_call(6,'AES_MODAL_ABORTED',value=0)+check_ne(STATUS,1,'AES_MODAL_TRAP')+jump('AES_MODAL_EXIT')
    # Renderer calls this after its full validation/ordinary back clear.
    # All decorations use already-qualified shared AG_FILL and back target.
    s+=label('AES_MODAL_DECORATE')+check_ne(PHASE,1,'AG_BAD')+check_ne(INSTALL,1,'AG_BAD')+same(GEN,R(151),'AG_BAD')+f'@2806\nD=M\n@210\nD=D+A\n@{R(152)}\nD=D-M\n@AG_BAD\nD;JNE\n'+same(3610,OWNER,'AG_BAD')
    for i,rect in enumerate(((0,0,854,480,22),(48,40,758,388,36),(50,42,754,384,219),(50,42,754,52,182))):
        for addr,v in zip(range(13700,13705),rect):s+=put(addr,v)
        s+=call('AG_FILL',f'AES_MODAL_RECT_{i}',3066)
    s+=jump('AG_CLEARED')+routines()
    # Linker segment final label must end with symbolic direct jump; last
    # routine is an indirect return, which is not a fallthrough path.
    return s+jump('FAIL')

def extend(h,c,p,m,wide):
    # Audit exact old direct references to candidate phase-local workspace.
    hits=[]
    for source in (h,c,p,m,wide):
        tokens=[strip_line(x) for x in source.splitlines() if strip_line(x)]
        for j,t in enumerate(tokens[:-1]):
            if t.startswith('@') and t[1:].isdigit() and 3616<=int(t[1:])<=3839:hits.append((t,tokens[j+1]))
    assert sorted(hits)==sorted([('@3628','D=D-A')]*5+[('@3712','D=A'),('@3839','D=A')]),hits
    # Preserve all old common PCs: equal-length substitutions, plus a
    # symbolic continuation label at the next original cold instruction.
    h=replace_once(h,label('DOS1D_COLD_DONE')+'D=1\n@17\nM=D\n',label('DOS1D_COLD_DONE')+jump('AES_MODAL_COLD')+'@0\n'+label('AES_MODAL_AFTER_COLD'))
    anchor='@25\nD=M\n@126\nD=D-A\n@KEY_POLL\nD;JGT\n@25\nD=M\n(SHELL_APP_SEND_KEY)'
    h=replace_once(h,anchor,anchor.replace('@KEY_POLL','@AES_EXT_KEY'))
    h=replace_once(h,'@AG_CLEARED\nD=A\n@3066\nM=D\n@AG_FILL\n0;JMP\n(AG_CLEARED)','@AES_CLEAR_DISPATCH\nD=A\n@3066\nM=D\n@AG_FILL\n0;JMP\n(AG_CLEARED)')
    return h,c+common(),page()
