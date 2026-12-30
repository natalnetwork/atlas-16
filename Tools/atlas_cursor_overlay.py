"""GFX1d: move only cold cursor initialization into page2, keep updates common."""
from atlas_gui_reuse_banked import components as prior_components
from atlas_dos_metadata import clear,label,jump,check_ne,replace_once
from build_atlas_os_overlay_candidate import partition,SELECTOR
from hackasm import PREDEFINED,strip_line

SAVED=3600;BUSY=3601;SAVED_D=3602
RETURN='CURSOR_OVERLAY_EXIT'
TRAP='CURSOR_OVERLAY_TRAP'
SCRATCH=range(3600,3603)

def allowed_return(ok):
    return f'''@14087
D=M
@DESKTOP_CURSOR_ENTRY_READY
D=D-A
@{ok}
D;JEQ
@14087
D=M
@APP_CURSOR_READY
D=D-A
@{TRAP}
D;JNE
({ok})
'''

def common_gate(preflight):
    s=label('GFX_CURSOR_INIT')
    for addr in (BUSY,3526,3562,3598):
        s+=check_ne(addr,0,TRAP)
    s+=allowed_return('CURSOR_OVERLAY_CALLER_OK')
    # Capability absence is the original common-only early return.
    # Avoid a page round trip on machines without a sprite unit.
    s+=preflight
    s+=f'''@IRQ_STATUS
D=M
@1
D=D&A
@{TRAP}
D;JNE
@IRQ_CTRL
D=M
@CURSOR_OVERLAY_IRQ_OK
D;JEQ
@IRQ_MASK
D=M
@4
D=D-A
@{TRAP}
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@{TRAP}
D;JNE
(CURSOR_OVERLAY_IRQ_OK)
@{SELECTOR}
D=M
@{TRAP}
D;JLT
@4
D=D-A
@{TRAP}
D;JGE
@{SELECTOR}
D=M
@{SAVED}
M=D
@{BUSY}
M=1
@GFX_CURSOR_INIT_PAGE
0;JMP
'''
    # Preserve the returned D exactly, including unsupported capability
    # and corrupted tile exits. The original common indirect return
    # restores A to the validated continuation, not a banked address.
    s+=label(RETURN)+f'@{SAVED_D}\nM=D\n'
    s+=check_ne(BUSY,1,TRAP)+check_ne(SELECTOR,2,TRAP)
    s+=allowed_return('CURSOR_OVERLAY_RETURN_OK')
    s+=f'''@{SAVED}
D=M
@{TRAP}
D;JLT
@4
D=D-A
@{TRAP}
D;JGE
@{SAVED}
D=M
@{SELECTOR}
(CURSOR_OVERLAY_RETURN_WRITE)
M=D
D=M
@{SAVED}
D=D-M
@{TRAP}
D;JNE
'''
    s+=clear(SAVED,BUSY)+f'@{SAVED_D}\nD=M\nM=0\n'+jump('GFX_CURSOR_RETURN')
    return s+label(TRAP)+jump(TRAP)

def components(source):
    h,c,p=prior_components(source)
    for body in (h,c,p):
        for line in body.splitlines():
            tok=strip_line(line)
            if tok.startswith('@') and tok[1:].isdigit() and int(tok[1:]) in SCRATCH:
                raise ValueError('cursor scratch collision: '+tok)
    start=h.index(label('GFX_CURSOR_INIT'));end=h.index(label('GFX_CURSOR_UPDATE'))
    old=h[start:end]
    assert old.rstrip().endswith('@GFX_CURSOR_RETURN\n0;JMP')
    # No named interior label escapes to any other routine. Internal
    # table-run return addresses are valid only on page2 throughout.
    labels={strip_line(t)[1:-1] for t in old.splitlines() if strip_line(t).startswith('(')}
    outside=h[:start]+h[end:]+c+p
    for line in outside.splitlines():
        token=strip_line(line)
        if token.startswith('@') and token[1:] in labels and token!='@GFX_CURSOR_INIT':
            raise ValueError('cursor relocation has external interior reference '+token)
    assert sum(strip_line(x)=='@GFX_CURSOR_INIT' for x in outside.splitlines())==2
    for caller in ('DESKTOP_CURSOR_ENTRY_READY','APP_CURSOR_READY'):
        site=f'@{caller}\nD=A\n@14087\nM=D\n@GFX_CURSOR_INIT\n0;JMP\n'
        if outside.count(site)!=1:raise ValueError('cursor fixed call site drift: '+caller)
    # No unresolved control target is allowed to be reached from page2.
    for line in old.splitlines():
        token=strip_line(line)
        if token.startswith('@') and not token[1:].isdigit():
            if token[1:] not in labels|set(PREDEFINED)|{'GFX_CURSOR_RETURN'}:
                raise ValueError('unexpected cursor relocation dependency '+token)
    split=old.index('// Before touching tile memory, publish a disabled known descriptor.')
    preflight=old[len(label('GFX_CURSOR_INIT')):split]
    assert preflight.rstrip().endswith('@GFX_CURSOR_RETURN\nD;JNE')
    body=label('GFX_CURSOR_INIT_PAGE')+check_ne(BUSY,1,TRAP)+check_ne(SELECTOR,2,TRAP)+old[split:]
    assert body.count('@GFX_CURSOR_RETURN\n')==1
    body=body.replace('@GFX_CURSOR_RETURN\n','@'+RETURN+'\n')
    h=h[:start]+common_gate(preflight)+h[end:]
    h=replace_once(h,label('DOS1D_COLD_DONE'),clear(*SCRATCH)+label('DOS1D_COLD_DONE'))
    return h,c,p,body

def build(source):
    h,c,p,m=components(source)
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
