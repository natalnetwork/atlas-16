"""Opt-in ROMBANK9i cold static diagnostic-message relocation.

Only fixed, audited literal stores are moved. Existing common labels and
hot output routines remain callable from all previous caller pages.
No new RAM words: the private DOS gate scratch is exclusively shared
with BUSY=2 (DOS uses BUSY=1); BASIC ownership and bank activity exclude
entry. A single linker gate enters page4. The known fixed continuation
restores the original selector before any common renderer executes.
"""
import re
from hackasm import strip_line
from atlas_dos_metadata import check_ne,clear,label,jump
from atlas_dos_snapshot_integration import SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY,event_test
from build_atlas_os_overlay_candidate import SELECTOR

NAMES=('VERSION','MON_USAGE','MON_MONITOR','MON_SYMFULL','STORAGE_UNAVAILABLE',
'BASIC_MODE','MON_UNRESOLVED','FONT_REQUIRED','FILE_TOO_LARGE','RUN_BAD_GRAPHICS',
'SETUP_ERROR','MOUNT_FIRST','INVALID_NAME','DIR_MASK_ERROR','NOT_FOUND','READ_ERROR',
'BAD_VOLUME','RUN_BAD_STACK','RUN_BAD_PC','RUN_BAD_BUDGET','RUN_BAD_OUTPUT',
'RUN_USAGE_TEXT','RUNGUI_USAGE','BEEP_BUSY','BEEP_TIMEOUT','MON_FULL','MON_RANGE',
'MON_FORWARD','MON_DUPLICATE')
TRAP='COLD_TRAP'
PACKED='SHELL_PACKED_NEXT'
PROMPT='SHELL_SHARED_PROMPT'
TAIL=re.compile(r'ATLAS_ROMTAIL_\d+')
WRITES=frozenset((158,159,188,3615,9917,*range(193,225)))

def static_body(tokens,*,initial_d=False):
    """Check that the only memory effects are explicit literal stores."""
    if len(tokens)<4 or tokens[-1]!='0;JMP' or not tokens[-2].startswith('@'):
        raise ValueError('cold message lacks fixed tail')
    a=None;d=initial_d
    for t in tokens[:-2]:
        if re.fullmatch(r'@\d+',t):
            a=int(t[1:])
            if not 0<=a<32768:raise ValueError('cold literal range')
        elif t in ('D=A','D=0','D=1'):
            if t=='D=A' and a is None:raise ValueError('cold undefined A')
            d=True
        elif t in ('M=D','M=0','M=1'):
            if a not in WRITES:raise ValueError('cold message write escapes allowlist')
            if t=='M=D' and not d:raise ValueError('cold prefix depends on caller D')
        else:raise ValueError('cold message not a static prefix: '+t)
    if not d:raise ValueError('cold prefix has no defined final D')
    target=tokens[-2][1:]
    if target not in (PACKED,PROMPT) and not TAIL.fullmatch(target):
        raise ValueError('unexpected cold tail '+target)
    return target

def transform(h,c,wide):
    # Read exact instruction blocks. Do not remove any shared tail label,
    # even when an adjacent message happens to fall through into it.
    lines=h.splitlines(keepends=True)
    tokens=[strip_line(s).replace(' ','') for s in lines]
    labels={t[1:-1]:i for i,t in enumerate(tokens) if t.startswith('(') and t.endswith(')')}
    common_limit=labels['SHELL_BASIC_USAGE']
    mon_start,mon_end=labels['MON_ASSEMBLE'],labels['SHELL_BEEP']
    replacements=[];prefixes=[];tails={}
    def block(n):
        pos=labels[n]
        end=next((i for i in range(pos+1,len(tokens)) if tokens[i].startswith('(')),len(tokens))
        return pos,end,[t for t in tokens[pos+1:end] if t]
    def tail(n):
        if n in (PACKED,PROMPT):return n
        if n in tails:return tails[n][1]
        if n not in labels:raise ValueError('missing tail')
        _,_,body=block(n)
        dest=static_body(body,initial_d=True)
        if dest==n:raise ValueError('recursive cold tail')
        # Set sentinel before recursion to reject even multi-node cycles.
        tails[n]=(body,None)
        terminal=tail(dest)
        if terminal not in (PACKED,PROMPT):raise ValueError('cold tail cycle')
        tails[n]=(body,terminal)
        return terminal
    for i,n in enumerate(NAMES,1):
        orig='SHELL_'+n;pos,end,body=block(orig)
        if pos>=common_limit or mon_start<=pos<mon_end:raise ValueError('cold prefix not common')
        # Previous code must not fall through. Nor may the prefix consume
        # any embedded label used by a different branch.
        prev=next(t for t in reversed(tokens[:pos]) if t)
        if prev!='0;JMP':raise ValueError('cold prefix has incoming fallthrough: '+orig)
        dest=static_body(body);terminal=tail(dest)
        if terminal!=(PROMPT if i==1 else PACKED):raise ValueError('cold continuation drift')
        replacements.append((pos,end,label(orig)+f'@9926\nD=M\n@{GATE_BUSY}\nD=D|M\n@{TRAP}\nD;JNE\n@{i}\nD=A\n'+jump('COLD_ENTER')))
        prefixes.append(label('COLD_MESSAGE_'+n)+'\n'.join(body[:-2])+'\n'+jump('COLD_TAIL_'+dest if dest in tails else 'COLD_RETURN'))
    for pos,end,new in sorted(replacements,reverse=True):lines[pos:end]=[new]
    # Each public entry tests both phase and BUSY before any scratch
    # access. The shared wrapper repeats the checks and validates the
    # idle return fields before acquiring the known ordinal.
    c+=label('COLD_ENTER')+f'@{SAVE_D}\nM=D\n'
    for a in (GATE_BUSY,EVENT,SAVE_PAGE,9926,3277):
        c+=check_ne(a,0,TRAP)
    c+=f'@{SELECTOR}\nD=M\n@{TRAP}\nD;JLT\n@4\nD=D-A\n@{TRAP}\nD;JGE\n@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\n@{SAVE_D}\nD=M\n@{EVENT}\nM=D\n@2\nD=A\n@{GATE_BUSY}\nM=D\n'+jump('COLD_PAGE_ENTRY')
    # One common return: preserve exactly final D, validate state and
    # original selector, restore/readback before branching to renderer.
    c+=label('COLD_RETURN')+f'@{SAVE_D}\nM=D\n'+check_ne(GATE_BUSY,2,TRAP)+check_ne(SELECTOR,4,TRAP)
    c+=f'@{EVENT}\nD=M\n@{TRAP}\nD;JLE\n@{len(NAMES)}\nD=D-A\n@{TRAP}\nD;JGT\n@{SAVE_PAGE}\nD=M\n@{TRAP}\nD;JLT\n@4\nD=D-A\n@{TRAP}\nD;JGE\n@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('COLD_RETURN_WRITE')+f'M=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=event_test(1,'COLD_RESUME_PROMPT')+jump('COLD_RESUME_PACKED')
    for n,target in (('PROMPT',PROMPT),('PACKED',PACKED)):
        c+=label('COLD_RESUME_'+n)+clear(EVENT,SAVE_PAGE,GATE_BUSY)+f'@{SAVE_D}\nD=M\nM=0\n'+jump(target)
    c+=label(TRAP)+jump(TRAP)
    wide+=label('COLD_PAGE_ENTRY')+check_ne(GATE_BUSY,2,TRAP)+check_ne(SELECTOR,4,TRAP)+f'@{SAVE_PAGE}\nD=M\n@{TRAP}\nD;JLT\n@4\nD=D-A\n@{TRAP}\nD;JGE\n'
    # Validate range before a balanced, fixed direct-branch tree. No
    # table address or computed PC: worst case five ordinal comparisons.
    wide+=f'@{EVENT}\nD=M\n@{TRAP}\nD;JLE\n@{len(NAMES)}\nD=D-A\n@{TRAP}\nD;JGT\n'
    def dispatch(lo,hi):
        if lo==hi:return jump('COLD_MESSAGE_'+NAMES[lo-1])
        mid=(lo+hi)//2
        lower=f'COLD_DISPATCH_{lo}_{mid}'
        return (f'@{EVENT}\nD=M\n@{mid}\nD=D-A\n@{lower}\nD;JLE\n'+
                dispatch(mid+1,hi)+label(lower)+dispatch(lo,mid))
    wide+=dispatch(1,len(NAMES))+''.join(prefixes)
    for n,(body,terminal) in tails.items():
        dest=body[-2][1:]
        wide+=label('COLD_TAIL_'+n)+'\n'.join(body[:-2])+'\n'+jump('COLD_TAIL_'+dest if dest in tails else 'COLD_RETURN')
    return ''.join(lines),c,wide
