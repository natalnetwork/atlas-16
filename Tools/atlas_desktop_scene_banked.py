"""ROMBANK9j: move only audited fixed desktop scene staging into IR2 page6.

The shared renderer remains unmodified. One cold checked call/return, no
new RAM or public ABI. Existing DOS/cold gate scratch is exclusive BUSY=3.
"""
import hashlib
from hackasm import strip_line
from atlas_dos_metadata import check_ne,clear,label,jump
from atlas_dos_snapshot_integration import SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY
from build_atlas_os_overlay_candidate import SELECTOR
from atlas_modal_alert_link import nonzero,require_range

# Only this audit-approved static staging range. The image is synthesized
# from the pinned font; no app payload, computed target or pointer writes.
GUARDS=(27,33,43,146,3254,3277,SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY,3527,3562,3598,3610,3832,9905,9926,13744,13747,14460,14461,14462)
PREFIX=('@4096','D=A','@14097','M=D','(GFX_RUN_CLEAR)','@14097','A=M','M=0','@14097','MD=M+1','@5436','D=D-A','@GFX_RUN_CLEAR','D;JLT')
SUFFIX=('@4096','D=A','@14097','M=D')

def audit(tokens):
    if tuple(tokens[:len(PREFIX)])!=PREFIX or tuple(tokens[-len(SUFFIX):])!=SUFFIX:
        raise ValueError('desktop staging bounds/continuation drift')
    static=tokens[len(PREFIX):-len(SUFFIX)]
    if len(static)!=2726:raise ValueError('desktop staging literal count drift')
    a=d=None;seen={}
    for t in static:
        if t.startswith('@') and t[1:].isdigit():
            a=int(t[1:]);assert 0<=a<32768
        elif t in ('D=A','D=!A') and a is not None:d=a if t=='D=A' else ~a&65535
        elif t in ('M=D','M=-1','M=1'):
            if a is None or not 4096<=a<5436 or a in seen:raise ValueError('nonexclusive desktop literal write')
            v={'M=D':d,'M=-1':65535,'M=1':1}[t]
            if v is None or v==0:raise ValueError('undefined/redundant desktop literal')
            seen[a]=v
        else:raise ValueError('unexpected desktop literal instruction '+t)
    if len(seen)!=1143:raise ValueError('desktop staging write count drift')
    return seen

def transform(h,c):
    lines=h.splitlines(keepends=True);t=[strip_line(s).replace(' ','') for s in lines]
    a=t.index('(GFX_DEMO_DRAW)');b=t.index('(GFX_RUN_NEXT)');body=[x for x in t[a+1:b] if x]
    audit(body)
    # The only internal label may not be jumped to from outside this slice.
    if '@GFX_RUN_CLEAR' in t[:a]+t[b:]:raise ValueError('external staging loop entry')
    deny='SCENE_STAGE_DENIED';trap='SCENE_STAGE_TRAP'
    irq='''@IRQ_STATUS\nD=M\n@1\nD=D&A\n@SCENE_STAGE_DENIED\nD;JNE\n@IRQ_CTRL\nD=M\n@SCENE_STAGE_IRQ_SAFE\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@SCENE_STAGE_DENIED\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@SCENE_STAGE_DENIED\nD;JNE\n(SCENE_STAGE_IRQ_SAFE)\n'''
    # Failure before ownership acquisition cannot touch staging or selector.
    entry=label('GFX_DEMO_DRAW')+nonzero(GUARDS,deny)+irq+check_ne('BLIT_BUSY',0,deny)+require_range(SELECTOR,3,deny)
    entry+=f'@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\n@3\nD=A\n@{GATE_BUSY}\nM=D\n'+jump('SCENE_STAGE_PAGE')
    entry+=label(deny)+'D=1\n'+jump('GFX_DEMO_DRAW_RESULT')
    lines[a:b]=[entry]
    c+=label('SCENE_STAGE_RETURN')+check_ne(GATE_BUSY,3,trap)+check_ne(SELECTOR,6,trap)+require_range(SAVE_PAGE,3,trap)
    c+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n(SCENE_STAGE_RETURN_WRITE)\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{trap}\nD;JNE\n'+clear(SAVE_PAGE,GATE_BUSY)+jump('GFX_RUN_NEXT')+label(trap)+jump(trap)
    # Repeat the ownership and selector checks before touching data.
    p=label('SCENE_STAGE_PAGE')+check_ne(GATE_BUSY,3,trap)+check_ne(SELECTOR,6,trap)+require_range(SAVE_PAGE,3,trap)
    p+=nonzero(tuple(a for a in GUARDS if a not in (SAVE_PAGE,GATE_BUSY)),trap)
    p+='\n'.join(body)+'\n'+jump('SCENE_STAGE_RETURN')
    return ''.join(lines),c,p
