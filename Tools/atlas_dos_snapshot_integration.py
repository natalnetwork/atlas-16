"""DOS1d1: source-only fourth page staging in the actual SDK32 parser.

No public ABI, real immutable-media lease, or board allocation. The
ordinary parser continues to own all visible status/error results.
Only a test-fixture lease can arm the private staging candidate.
"""
import re
from atlas_dos_metadata import clear,label,jump,replace_once,check_ne
from atlas_dos_snapshot import (LOW_RELOCATION,record_capture,crc_routine,
    restore,save_lease,lease_check)
from build_atlas_os_overlay_candidate import partition,SELECTOR
from hackasm import strip_line

STATE=3521;COUNT=3522;SAVE_D=3523;SAVE_PAGE=3524;EVENT=3525;GATE_BUSY=3526
EVENTS=('HEADER','INIT','ENTRY','VERIFY','FAIL','LOOKUP')
def relocate(code):
    return re.sub(r'(?m)^@(\d+)$',lambda m:'@'+str(LOW_RELOCATION.get(int(m.group(1)),int(m.group(1)))),code)
def event_test(i,target):
    return f'@{EVENT}\nD=M\n@{i}\nD=D-A\n@{target}\nD;JEQ\n'
def gate_source(events=EVENTS,fatal_extra=""):
    out=''
    for i,event in enumerate(events,1):
        out+=label('DOS1D_CALL_'+event)+f'@{SAVE_D}\nM=D\n@{GATE_BUSY}\nD=M\n@DOS1D_FATAL\nD;JNE\n@{i}\nD=A\n@{EVENT}\nM=D\n'+jump('DOS1D_ENTER')
    out+=label('DOS1D_ENTER')+f'@{LOW_RELOCATION[447]}\nD=M\n@DOS1D_FATAL\nD;JNE\n@{SELECTOR}\nD=M\n@DOS1D_FATAL\nD;JLT\n@4\nD=D-A\n@DOS1D_FATAL\nD;JGE\n@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\n@{GATE_BUSY}\nM=1\n'+jump('DOS1D_PAGE_ENTRY')
    out+=label('DOS1D_RETURN')+check_ne(GATE_BUSY,1,'DOS1D_FATAL')+check_ne(SELECTOR,3,'DOS1D_FATAL')+f'@{SAVE_PAGE}\nD=M\n@DOS1D_FATAL\nD;JLT\n@4\nD=D-A\n@DOS1D_FATAL\nD;JGE\n@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n(DOS1D_RETURN_WRITE)\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@DOS1D_FATAL\nD;JNE\n'
    for i,event in enumerate(events,1):out+=event_test(i,'DOS1D_RESUME_'+event)
    out+=jump('DOS1D_FATAL')
    for event in events:
        out+=label('DOS1D_RESUME_'+event)+clear(EVENT,SAVE_PAGE,GATE_BUSY)+f'@{SAVE_D}\nD=M\nM=0\n'+jump('DOS1D_AFTER_'+event)
    return out+label('DOS1D_FATAL')+clear(STATE,COUNT)+fatal_extra+label('DOS1D_TRAP')+jump('DOS1D_TRAP')
def page_source():
    out=label('DOS1D_PAGE_ENTRY')+check_ne(GATE_BUSY,1,'DOS1D_FATAL')+check_ne(SELECTOR,3,'DOS1D_FATAL')
    for i,event in enumerate(EVENTS,1):
        out+=event_test(i,'DOS1D_'+event if event in ('INIT','ENTRY','VERIFY') else 'META_CORRUPT')
    out+=jump('DOS1D_FATAL')
    out+=label('DOS1D_INIT')+clear(STATE,COUNT)+f'@92\nD=M\n@DOS1D_RETURN\nD;JNE\n'+relocate(save_lease())+f'@{STATE}\nM=1\n'+jump('DOS1D_RETURN')
    out+=label('DOS1D_ENTRY')+f'@{STATE}\nD=M\nD=D-1\n@DOS1D_RETURN\nD;JNE\n@245\nD=M-1\n@{COUNT}\nD=D-M\n@META_CORRUPT\nD;JNE\n'+jump('SNAP_CAPTURE')
    out+=label('DOS1D_VERIFY')+f'@{STATE}\nD=M\nD=D-1\n@DOS1D_RETURN\nD;JNE\n@245\nD=M\n@{COUNT}\nD=D-M\n@META_CORRUPT\nD;JNE\n'+relocate(lease_check())+f'@2\nD=A\n@{STATE}\nM=D\n'+jump('DOS1D_RETURN')
    out+=label('META_CACHE_ENTRY_DONE')+f'@{COUNT}\nM=M+1\n'+jump('DOS1D_RETURN')
    out+=label('META_CORRUPT')+clear(STATE,COUNT)+jump('DOS1D_RETURN')
    out+=relocate(label('SNAP_RESTORE_CORRUPT')+restore()+jump('META_CORRUPT')+label('SNAP_FATAL')+jump('DOS1D_FATAL')+record_capture()+crc_routine())
    # Last instruction is CRC indirect return; explicit no-fallthrough guard.
    return out+jump('DOS1D_FATAL')
def hooked(source):
    raw=[strip_line(s) for s in source.splitlines() if strip_line(s)]
    for x in raw:
        if x.startswith('@') and x[1:].isdigit():
            if STATE<=int(x[1:])<=GATE_BUSY:raise ValueError('candidate scratch literal already present: '+x)
    def hook(needle,event):
        nonlocal source
        code=jump('DOS1D_CALL_'+event)+label('DOS1D_AFTER_'+event)
        source=replace_once(source,needle,needle+code)
    # Cold bootstrap explicitly disables candidate state and fixture lease;
    # normal physical boot cannot arm this candidate. This is not a trusted
    # reset/lifetime provider. Actual bank reset is still the existing boot path.
    cold='@THAT\nM=0\n'
    source=replace_once(source,cold,cold+clear(STATE,COUNT,SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY,LOW_RELOCATION[447],*range(LOW_RELOCATION[420],LOW_RELOCATION[424]+1))+label('DOS1D_COLD_DONE'))
    source=replace_once(source,'(FAIL)\n','(FAIL)\n'+clear(STATE,COUNT))
    hook('(FS_HEADER_BEGIN)\n','HEADER')
    hook('@6912\nD=A\n@244\nM=D\n@245\nM=0\n','INIT')
    hook('@245\nM=M+1\n','ENTRY')
    # Must appear after all original total/checksum/cache validations and
    # before either lookup's public result or ordinary status=8.
    hook('@245\nD=M\n@47\nD=D-M\n@DIR_INVALID\nD;JNE\n','VERIFY')
    hook('(DIR_FAIL)\n','FAIL')
    hook('(LOOKUP_BEGIN)\n','LOOKUP')
    return source
def build(source):
    return partition(hooked(source),extended=True,monitor_page=True,basic_expr_common=True,
                     extra_common=gate_source(),extra_page=page_source())
