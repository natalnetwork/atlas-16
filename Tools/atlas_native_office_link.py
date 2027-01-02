"""Opt-in cold Office SAVE entry linked into the exact protected GUI ROM.

No ordinary guest, scheduler, keyboard or hardware entry is added. The
fixture must supply a qualified grant and HPS route separately. The old
Writer route and persistent version-owner counter continue unchanged.
"""
import contextlib,hashlib,io,re
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move
from atlas_modal_alert_link import nonzero,require_range,put
from atlas_native_writer_gate import context as writer_context
from atlas_native_document_lease import VLO,VHI,VOWNER,FREEZE,MARK,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_owner import ACTIVE,HIGH,BUSY as REVOKE_BUSY
from build_atlas_os_overlay_candidate import SELECTOR
from atlas_native_office_wire import source
from atlas_native_office_shared_sender import SHAPES
from hackasm import strip_line
BASE='d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e'
PAGE,BUSY,EV=4,11,23
TRAP='OFFICE_LINK_TRAP'
# Preserve actual Writer highwater and modal 3830..3839/FS3840 onwards.
PERSIST=(VLO,VHI,VOWNER)

def body_and_map():
    s=source(compact=True)
    s=s[s.index('(OFFICE_FREEZE)'):s.index('(OFFICE_IMPORT)')]+s[s.index('(OFFW_ENTRY)'):]
    # All return paths in the isolated sender have fixed continuations;
    # the fixture RETURN fallback is never a legitimate link target.
    assert s.count('@RETURN\n')==1
    s=s.replace('@RETURN\n','@OFFW_FAIL\n')
    # Import owner flag 3786 is read by the combined freeze admission.
    # Keep it explicitly zero; never invoke the inverse transport here.
    used={int(x[1:]) for x in s.splitlines() if x.startswith('@') and x[1:].isdigit() and 3732<=int(x[1:])<3852}|{3786}
    old=set(PERSIST)&used|{x for x in used if x>=3830}
    holes=sorted(set(range(3732,3830))-used-set(PERSIST))
    assert len(holes)>=len(old)
    mapping=dict(zip(sorted(old),holes))
    def translate(a):return mapping.get(a,a)
    assert len({translate(x) for x in used})==len(used) and set(PERSIST).isdisjoint(map(translate,used)) and max(map(translate,used))<3830
    # Exact numeric operands within this frozen source are RAM operands,
    # not bounds or immediates; verify their next instruction shape.
    lines=s.splitlines()
    for i,x in enumerate(lines[:-1]):
        if x.startswith('@') and x[1:].isdigit() and int(x[1:]) in mapping:
            assert 'M' in lines[i+1],(x,lines[i+1])
    s=re.sub(r'(?m)^@(\d+)$',lambda m:'@'+str(translate(int(m[1]))),s)
    assert s.count('(OFFW_SUCCESS)\n@OFFW_SUCCESS\n0;JMP\n')==1
    s=s.replace('(OFFW_SUCCESS)\n@OFFW_SUCCESS\n0;JMP\n','(OFFW_SUCCESS)\n@OFFICE_LINK_FINISH\n0;JMP\n')
    return s,mapping,tuple(sorted(map(translate,used)))

BODY,REMAP,SCRATCH=body_and_map()
def addr(x):return REMAP.get(x,x)
# All old Writer transient lease/transport words must be idle, unlike
# the three durable owner-scoped counter words (shared monotonically).
OLD_TRANSIENT=tuple(sorted({3760,3761,3762,3763,FREEZE,3733,3734,*range(MARK,3756),ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI,*range(3773,3807)}))
assert set(OLD_TRANSIENT).isdisjoint(PERSIST)

# The same foreground gate primitives as Writer; distinct token so a v1
# witness cannot recognize this as the v2 route, and conversely.
def token():
    return check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)+f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n'
def context(tag):
    return writer_context('OFFICE_'+tag).replace('@WRITER_GATE_TRAP\n','@'+TRAP+'\n')+nonzero([REVOKE_BUSY,14104,14105,14106,3832],TRAP)+check_ne('BLIT_BUSY',0,TRAP)

# Fixed trusted cold entry, not called by normal OS flow. Before acquiring
# the exclusive token, fail-stop on outstanding phase state. No stage
# clearing occurs on entry denial.
def common():
    s=label('OFFICE_GATE_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,*OLD_TRANSIENT],TRAP)+require_range(SELECTOR,7,TRAP)
    s+=move([SELECTOR],[SAVE_PAGE])+f'@{SAVE_PAGE}\nD=M\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('OFFICE_GATE_PAGE')
    # D is 0 or 1 from a checked page4 completion. Save it in STATUS
    # scratch until the restored common selector is verified, then clear.
    s+=label('OFFICE_GATE_EXIT')+f'@{addr(3809)}\nM=D\n'+token()+require_range(addr(3809),1,TRAP)
    s+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    s+=clear(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE)+f'@{addr(3809)}\nD=M\nM=0\n'+label('OFFICE_GATE_DELIVERED')+jump('KEY_POLL')
    s+=label(TRAP)+label('OFFICE_GATE_STOP')+jump('OFFICE_GATE_STOP')
    return s

def page():
    s=label('OFFICE_GATE_PAGE')+token()+context('ENTRY')
    # No exact-length app? Return a normal could-not-save indication;
    # source, stage and highwater remain unchanged. The exact executable
    # digest is checked on the HPS against the protected split stream.
    for p,n,sz,instr in SHAPES:
        s+=f'@14760\nD=M\n@{sz-64}\nD=D-A\n@OFFICE_LINK_SHAPE_{p}\nD;JEQ\n'
    s+=jump('OFFICE_LINK_DENIED')
    for p,n,sz,instr in SHAPES:
        s+=label(f'OFFICE_LINK_SHAPE_{p}')+check_ne(14756,instr,'OFFICE_LINK_DENIED')+jump(f'OFFICE_LINK_BEGIN_{p}')
    for p,_,_,_ in SHAPES:
        s+=label(f'OFFICE_LINK_BEGIN_{p}')+clear(*SCRATCH)+put(addr(3782),p)+jump('OFFICE_LINK_COUNTER')
    # Reuse Writer's persistent version/owner. Office protocol has a
    # shorter, positive 15-bit freeze ID, so refuse exhaustion without
    # wrapping; ordinary Writer can still use its full 32-bit counter.
    s+=label('OFFICE_LINK_COUNTER')+check_ne(VHI,0,TRAP)+f'@{VOWNER}\nD=M\n@OFFICE_LINK_OLD_OWNER\nD;JNE\n'+check_ne(VLO,0,TRAP)+move([ACTIVE],[VOWNER])+jump('OFFICE_LINK_INC')
    s+=label('OFFICE_LINK_OLD_OWNER')+branch_equal(VOWNER,ACTIVE,TRAP)+label('OFFICE_LINK_INC')+f'@{VLO}\nD=M\n@{TRAP}\nD;JLT\n@32767\nD=D-A\n@{TRAP}\nD;JEQ\n@{VLO}\nD=M\n@{addr(3774)}\nM=D\n@{VLO}\nMD=M+1\n@{addr(3733)}\nM=D\n'+jump('OFFW_ENTRY')
    s+=BODY
    # Re-check gate and owner/mode publication after native scrub and ACK.
    # Retire all private Office values (including last session) before
    # ordinary code resumes; persistent version/owner survive.
    s+=label('OFFICE_LINK_FINISH')+token()+context('RETURN')+branch_equal(VOWNER,ACTIVE,TRAP)+check_ne(addr(3809),1,TRAP)+nonzero([addr(3780),addr(3732),addr(3776),addr(3738)],TRAP)
    s+=clear(*SCRATCH)+'D=1\n'+jump('OFFICE_GATE_EXIT')
    s+=label('OFFICE_LINK_DENIED')+'D=0\n'+jump('OFFICE_GATE_EXIT')
    return s

def build(font):
    import atlas_dos_native_check as n
    from test_atlas_protected_app_errors import FLAGS,profile_source
    captured=[];original=n.partition
    def capture(h,**opts):
        result=original(h,**opts);captured.append((h,opts,result));return result
    n.partition=capture
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            base=n.build(profile_source(font,True),**FLAGS,protected_desktop_menu_font=font,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
    finally:n.partition=original
    assert hashlib.sha256(base[0]).hexdigest()==BASE and captured[-1][2][0]==base[0]
    h,o,_=captured[-1];o=o.copy();p=o['extra_pages'].copy()
    # All original page source retained verbatim; only append cold
    # entry/exit and page4. Linker produces the explicit bank gates.
    o['extra_common']+=common();p[0]+=page();o['extra_pages']=p
    new=original(h,**o)
    return base,new
