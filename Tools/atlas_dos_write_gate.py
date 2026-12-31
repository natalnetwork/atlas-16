"""DOS2k private bank5 native file-call candidate.

No public SYS, deployed MMIO decode or guest-trusted physical ingress.
Only the explicit cold owner-publication profile has this callable entry.
"""
import re
from pathlib import Path
from atlas_dos_metadata import clear,label,jump,move,branch_equal,check_ne,replace_once
from atlas_dos_snapshot_reader import ready_check
from atlas_dos_native_owner_publish import bind,AUTH_OWNER,AUTH_MODE
from atlas_dos_snapshot_integration import GATE_BUSY,SAVE_PAGE,SAVE_D,EVENT
from atlas_dos_snapshot import LOW_RELOCATION
from atlas_dos_file_integration import F,TVALID
from atlas_modal_alert_link import put,nonzero,require_range
from build_atlas_os_overlay_candidate import SELECTOR
from hackasm import strip_line

ROOT=Path(__file__).resolve().parents[1]
BASE='c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40'
ARM,RESULT=3616,3617
BOOT,EPOCH=3618,3622 # 4,2 words, trusted echo inputs only
OP,FLAGS,LENGTH,TX,OFFSET,NAME=3624,3625,3626,3627,3629,3631
PENDING=3639
PAYLOAD=4736; REQUEST=4096; REPLY=4380; SCRATCH=4500
END_REQ=4378; END_REPLY=4442
TRAP='DOS2K_TRAP'; BAD='DOS2K_LOCAL_BAD'; FAIL='DOS2K_WIRE_FAIL'
BUSY=6; EVENT_ID=12

def or_words(addrs):
    a,*b=addrs
    return f'@{a}\nD=M\n'+''.join(f'@{x}\nD=D|M\n' for x in b)
def required_nonzero(addrs,fail):
    return or_words(addrs)+f'@{fail}\nD;JEQ\n'
def max32(lo,fail):
    # unsigned 4 MiB inclusive; high 64 permits only low zero.
    hi=lo+1;tag=f'DOS2K_BOUND_{lo}_{fail}'
    return require_range(hi,64,fail)+f'@{hi}\nD=M\n@64\nD=D-A\n@{tag}\nD;JNE\n'+check_ne(lo,0,fail)+label(tag)
def clear_span(start,end,tag):
    return put(4500,start)+label(tag)+f'@4500\nA=M\nM=0\n@4500\nMD=M+1\n@{end}\nD=D-A\n@{tag}\nD;JLT\n'
def le32(a,b,tag,fail):
    # Validated high words in [0,64]. Equal highs require unsigned
    # low compare (signed subtract alone is wrong across bit15).
    return f'''@{a+1}
D=M
@{b+1}
D=D-M
@{fail}
D;JGT
@{tag}_OK
D;JLT
@{a}
D=M
@{tag}_A_NEG
D;JLT
@{b}
D=M
@{tag}_OK
D;JLT
@{tag}_DIFF
0;JMP
({tag}_A_NEG)
@{b}
D=M
@{fail}
D;JGE
({tag}_DIFF)
@{a}
D=M
@{b}
D=D-M
@{fail}
D;JGT
({tag}_OK)
'''
def phase():
    s=ready_check().replace('META_CORRUPT',TRAP)+bind(TRAP)
    for a,v in ((155,14),(44,12),(189,1),(43,0),(27,0),(33,0),(31,2),(92,1),
                ('STORAGE_STATUS',1),(F.STATE,0),(F.HANDLE,0),(F.OWN,0),(F.BANK_BUSY,0),
                (TVALID,0),(3615,0),(3614,0),(2785,1),(9926,0),(LOW_RELOCATION[447],0),
                (GATE_BUSY,BUSY),(EVENT,EVENT_ID),(3277,0),(SELECTOR,5),(ARM,1)):
        s+=check_ne(a,v,TRAP)
    s+=branch_equal(AUTH_OWNER,3611,TRAP)+branch_equal(2802,2805,TRAP)+required_nonzero(range(3250,3254),TRAP)
    s+='@2805\nD=M-1\n@DOS2K_TEXT\nD;JEQ\nD=D-1\n@DOS2K_TRAP\nD;JNE\n'+check_ne(9664,3,TRAP)+jump('DOS2K_MODE_OK')+label('DOS2K_TEXT')+check_ne(9664,1,TRAP)+label('DOS2K_MODE_OK')
    s+='@IRQ_STATUS\nD=M\n@1\nD=D&A\n@DOS2K_TRAP\nD;JNE\n@IRQ_CTRL\nD=M\n@DOS2K_IRQ_OK\nD;JEQ\n'+check_ne('IRQ_MASK',4,TRAP)+'@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@DOS2K_TRAP\nD;JNE\n(DOS2K_IRQ_OK)\n'
    return s

def builder():
    s=clear(RESULT,PENDING)+clear_span(REQUEST,END_REQ,'DOS2K_CLEAR_REQ')+clear_span(REPLY,END_REPLY,'DOS2K_INIT_REPLY')
    s+=required_nonzero(range(BOOT,BOOT+4),BAD)+required_nonzero(range(EPOCH,EPOCH+2),BAD)
    s+=require_range(OP,6,BAD)+required_nonzero([OP],BAD)+require_range(LENGTH,512,BAD)+max32(OFFSET,BAD)
    s+=f'@{OP}\nD=M-1\n@DOS2K_BEGIN\nD;JEQ\n'+nonzero([FLAGS,*range(NAME,NAME+8)],BAD)+required_nonzero(range(TX,TX+2),BAD)
    s+=f'@{OP}\nD=M-1\nD=D-1\n@DOS2K_CHUNK\nD;JEQ\n'+nonzero([LENGTH,*range(OFFSET,OFFSET+2)],BAD)+jump('DOS2K_HEADER')
    s+=label('DOS2K_CHUNK')+required_nonzero([LENGTH],BAD)
    # Calculate expected accepted end in two words. As length is <=512,
    # unsigned carry occurs iff sum wrapped to a value < length.
    s+=f'@{OFFSET}\nD=M\n@{LENGTH}\nD=D+M\n@4514\nM=D\n@{OFFSET+1}\nD=M\n@4515\nM=D\n@4514\nD=M\n@DOS2K_CHUNK_END\nD;JLT\n@{LENGTH}\nD=D-M\n@DOS2K_CHUNK_END\nD;JGE\n@4515\nM=M+1\n'+label('DOS2K_CHUNK_END')+max32(4514,BAD)+jump('DOS2K_HEADER')
    s+=label('DOS2K_BEGIN')+require_range(FLAGS,1,BAD)+nonzero(range(TX,TX+2),BAD)+check_ne(LENGTH,32,BAD)
    s+=move(range(NAME,NAME+8),range(REQUEST+16,REQUEST+24))
    # Header is assembled from native scalars, never copied from a raw frame.
    s+=label('DOS2K_HEADER')+put(REQUEST,17985)+put(REQUEST+1,12631)
    s+=f'@{OP}\nD=M\n@4500\nM=D\n'+'@4500\nMD=D+M\n'*8+f'D=D+1\n@{REQUEST+2}\nM=D\n'
    s+=move([FLAGS,*range(BOOT,BOOT+4),*range(EPOCH,EPOCH+2),AUTH_OWNER,LENGTH,*range(TX,TX+2),*range(OFFSET,OFFSET+2)],range(REQUEST+3,REQUEST+16))
    s+=move([LENGTH],[4516])+put(4517,PAYLOAD)+put(4518,REQUEST+24)
    s+=label('DOS2K_COPY')+'@4516\nD=M\n@DOS2K_REQUEST_CRC\nD;JLE\n@4517\nA=M\nD=M\n@4519\nM=D\n@4516\nD=M-1\n@DOS2K_COPY_FULL\nD;JNE\n@255\nD=A\n@4519\nM=D&M\n(DOS2K_COPY_FULL)\n@4519\nD=M\n@4518\nA=M\nM=D\n@4517\nM=M+1\n@4518\nM=M+1\n@4516\nM=M-1\nM=M-1\n'+jump('DOS2K_COPY')
    return s

def request_crc():
    # Reuse the proven DOS2g polynomial and input bit order; use the
    # complete 560-byte request body and serialize complemented reversal.
    f=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text()
    s=f[f.index('(CRC_INIT)'):f.index('// The reflected final CRC')]
    s=s.replace('@4380\n','@4096\n').replace('@4440\n','@4376\n')
    s=re.sub(r'\bCRC_([A-Z_]+)\b',r'REQCRC_\1',s)
    s=label('DOS2K_REQUEST_CRC')+s
    # CRC accumulator high then low, each scanned MSB-first; wire LSB
    # masks enumerate reflected bits. Output words start cleared.
    s+='''(REQCRC_OUTPUT_WORD)
@4505
A=M
M=0
@4506
M=1
(REQCRC_OUTPUT_BIT)
@4503
D=M
@REQCRC_OUTPUT_SHIFT
D;JLT
@4506
D=M
@4505
A=M
M=D|M
(REQCRC_OUTPUT_SHIFT)
@4509
M=0
@4504
D=M
@REQCRC_OUTPUT_NO_CARRY
D;JGE
@4509
M=1
(REQCRC_OUTPUT_NO_CARRY)
@4503
D=M
M=D+M
@4509
D=M
@4503
M=D+M
@4504
D=M
M=D+M
@4506
D=M
MD=D+M
@REQCRC_OUTPUT_BIT
D;JNE
@4505
MD=M+1
@4378
D=D-A
@REQCRC_OUTPUT_WORD
D;JLT
'''
    return s

def semantic():
    # DOS2g already checks exact magic/version/op/boot/epoch/owner/tx
    # and CRC. Here tie response shape and allowed outcomes to op.
    # No trusted recovery reply (4..6) may masquerade as guest result.
    s=label('DOS2K_RESPONSE_SEMANTIC')
    s+=f'@4391\nD=M\n@DOS2K_EMPTY\nD;JEQ\n@256\nD=D-A\n@DOS2K_STAGING\nD;JEQ\n@4391\nD=M\n@513\nD=D-A\n@DOS2K_COMMITTED\nD;JEQ\n@4391\nD=M\n@514\nD=D-A\n@DOS2K_TERMINAL_ERROR\nD;JEQ\nD=D-1\n@{FAIL}\nD;JNE\n'+jump('DOS2K_TERMINAL_ERROR')
    empty_receipt=list(range(4398,4420));empty_diag=[4422,4423,*range(4432,4440)]
    def nodiag():
        return nonzero(empty_diag,FAIL)+'@4420\nD=M+1\n@'+FAIL+'\nD;JNE\n@4421\nD=M+1\n@'+FAIL+'\nD;JNE\n'
    s+=label('DOS2K_EMPTY')+nonzero(list(range(4394,4420))+list(range(4424,4432)),FAIL)+nodiag()
    s+='@4383\nD=M\n@DOS2K_EMPTY_ERROR\nD;JNE\n'+check_ne(OP,6,FAIL)+jump('DOS2K_SEM_OK')+label('DOS2K_EMPTY_ERROR')+f'@{OP}\nD=M-1\n@DOS2K_SEM_OK\nD;JNE\n'+nonzero([4392,4393],FAIL)+jump('DOS2K_SEM_OK')
    s+=label('DOS2K_STAGING')+check_ne(4383,0,FAIL)+nonzero(empty_receipt,FAIL)+nodiag()+max32(4394,FAIL)+max32(4396,FAIL)+le32(4394,4396,'DOS2K_STG_SIZE',FAIL)
    s+=f'@{OP}\nD=M-1\n@DOS2K_STG_BEGIN\nD;JEQ\nD=D-1\n@DOS2K_STG_CHUNK\nD;JEQ\nD=D-1\n@{FAIL}\nD;JNE\n'+jump('DOS2K_SEM_OK')
    s+=label('DOS2K_STG_BEGIN')+nonzero([4394,4395],FAIL)+branch_equal(4396,OFFSET,FAIL)+branch_equal(4397,OFFSET+1,FAIL)+''.join(branch_equal(a,b,FAIL) for a,b in zip(range(4424,4432),range(NAME,NAME+8)))+jump('DOS2K_SEM_OK')
    s+=label('DOS2K_STG_CHUNK')+branch_equal(4394,4514,FAIL)+branch_equal(4395,4515,FAIL)+jump('DOS2K_SEM_OK')
    # Terminal states are available only from STATUS/COMMIT/ABORT.
    def terminal_op(tag):
        return f'@{OP}\nD=M\n@3\nD=D-A\n@{FAIL}\nD;JLT\n@2\nD=D-A\n@{FAIL}\nD;JGT\n'+max32(4394,tag)+max32(4396,tag)+le32(4394,4396,'DOS2K_TERM_'+tag,FAIL)
    # unique local bound labels when comparing in more than one branch
    s+=label('DOS2K_COMMITTED')+check_ne(4383,0,FAIL)+terminal_op('DOS2K_COMMIT_BOUND_FAIL')+branch_equal(4394,4396,FAIL)+branch_equal(4395,4397,FAIL)
    s+=check_ne(4403,0,FAIL)+require_range(4402,32767,FAIL)+'@4402\nD=M\n@2\nD=D-A\n@'+FAIL+'\nD;JLT\n'+nodiag()+jump('DOS2K_SEM_OK')
    s+=label('DOS2K_TERMINAL_ERROR')+required_nonzero([4383],FAIL)+terminal_op('DOS2K_ERROR_BOUND_FAIL')+nonzero(empty_receipt,FAIL)
    s+='@4422\nD=M\n@'+FAIL+'\nD;JLT\n@2074\nD=D-A\n@'+FAIL+'\nD;JGT\n@4422\nD=M\n@255\nD=D&A\n@26\nD=D-A\n@'+FAIL+'\nD;JGT\n'
    s+='@4421\nD=M+1\n@DOS2K_DIAG_LBA\nD;JNE\n@4420\nD=M+1\n@'+FAIL+'\nD;JNE\n'+jump('DOS2K_SEM_OK')+label('DOS2K_DIAG_LBA')+check_ne(4421,0,FAIL)+require_range(4420,32766,FAIL)+jump('DOS2K_SEM_OK')
    s+=label('DOS2K_COMMIT_BOUND_FAIL')+jump(FAIL)+label('DOS2K_ERROR_BOUND_FAIL')+jump(FAIL)+label('DOS2K_SEM_OK')
    # Correct label ordering: max32 called for each low with common fail,
    # but staging and terminal use distinct fail labels. Both terminal
    # bound-fail stubs route to the same cancel path.
    return s

def transport():
    probe=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text()
    s=probe[probe.index('// Scrub any previous reply'):probe.index('@11\nM=1\n')]
    # Initial probe's clear loop is redundant but retains proven sequence.
    fragment=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text()
    anchor='@3\nD=A\n@26304\nM=D\n@26305'
    s=replace_once(s,anchor,fragment+'\n'+semantic()+anchor)
    # Prefix all original diagnostic branch labels to avoid collision
    # with the linked ROM. Semantic labels already DOS2K_ are retained.
    labels=re.findall(r'(?m)^\(([A-Z_]+)\)$',s)
    for n in sorted(set(labels)-{x for x in labels if x.startswith('DOS2K_')},key=len,reverse=True):
        s=re.sub(r'\b'+n+r'\b','DOS2K_'+n,s)
    s=re.sub(r'\bFAIL\b',FAIL,s)
    return s+jump('DOS2K_SUCCESS')

def common():
    # No result/scratch stores before exclusivity (BASIC index overlaps
    # descriptor). All other ownership checks run inside selected page5.
    s=label('DOS2K_CALL')+nonzero([9926,SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY],TRAP)+check_ne(ARM,1,TRAP)+require_range(SELECTOR,7,TRAP)
    s+=move([SELECTOR],[SAVE_PAGE])+put(EVENT,EVENT_ID)+put(GATE_BUSY,BUSY)+jump('DOS2K_PAGE')
    s+=label('DOS2K_RETURN')+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EVENT_ID,TRAP)+check_ne(SELECTOR,5,TRAP)+require_range(SAVE_PAGE,7,TRAP)
    s+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('DOS2K_RETURN_WRITE')+'M=D\nD=M\n@'+str(SAVE_PAGE)+'\nD=D-M\n@'+TRAP+'\nD;JNE\n'
    s+=clear(SAVE_PAGE,EVENT,GATE_BUSY)+f'@{PENDING}\nD=M\nM=0\n@{RESULT}\nM=D\n'+label('DOS2K_DONE')+jump('DOS2K_DONE')+label(TRAP)+jump(TRAP)
    return s

def page():
    s=label('DOS2K_PAGE')+phase()+builder()+request_crc()+label('DOS2K_TRANSPORT')+transport()
    s+=label('DOS2K_SUCCESS')+put(PENDING,1)+jump('DOS2K_SCRUB')
    # Malformed local typed request never begins transport, so no CANCEL.
    s+=label(BAD)+put(PENDING,2)+jump('DOS2K_WIPE_REPLY')
    s+=label(FAIL)+put(26304,4)+put(PENDING,3)+label('DOS2K_WIPE_REPLY')+clear_span(REPLY,END_REPLY,'DOS2K_FAIL_REPLY')
    s+=label('DOS2K_SCRUB')+clear_span(REQUEST,END_REQ,'DOS2K_SCRUB_REQ')+clear_span(PAYLOAD,PAYLOAD+256,'DOS2K_SCRUB_PAYLOAD')+clear(*range(BOOT,PENDING),ARM,*range(4500,4520))+jump('DOS2K_RETURN')
    return s

def extend(h,c,p,m,wide,reserved):
    # This alternative profile deliberately excludes later desktop
    # phase-local scratch users. Prove no original direct descriptor use.
    numeric_bounds=0
    for body in (h,c,p,m,wide,*reserved):
        lines=[strip_line(line) for line in body.splitlines() if strip_line(line)]
        for i,t in enumerate(lines):
            if t.startswith('@') and t[1:].isdigit() and ARM<=int(t[1:])<=PENDING:
                if t=='@3628' and i+1<len(lines) and lines[i+1]=='D=D-A':
                    numeric_bounds+=1;continue # BASIC array bound, not an access
                raise ValueError('write gate descriptor overlaps literal '+t)
    if numeric_bounds!=5:raise ValueError('BASIC bound inventory drift')
    return c+common(),page()
