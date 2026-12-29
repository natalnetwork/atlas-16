"""Isolated native AtlasDOS iterator + actual directory parser metadata gate.

Builds from the actual generated directory/lookup source and actual DOS1a
iterator. Test-only RAM layout, dispatcher and abstract read-only sector HAL.
No released SYS binding, no data sector reads, no writes, no physical claim.
"""
from pathlib import Path
import tempfile
from atlas_dos_find import ADDRESS, source as find_source
from build_atlas_os_boot import build_boot
from hackasm import first_pass, second_pass

# Separate private DOS1a working/handle area for co-resident parser fixture.
LAYOUT={k:(v+968 if 32<=v<=120 and k!='SLOT_SIZE' else v+944 if k in ('SLOTS','SLOTS_END') else v) for k,v in ADDRESS.items()}
assert (LAYOUT['OP'],LAYOUT['STATUS'],LAYOUT['SLOTS'],LAYOUT['SLOTS_END'])==(1000,1027,1200,1328)
MODE=250
SCAN=260
HEADER=263
CRC_TABLE=320
OUT=400
RESULT_COUNT=17
def clear(*addresses):return ''.join(f'@{a}\nM=0\n' for a in addresses)
def move(src,dst):return ''.join(f'@{a}\nD=M\n@{b}\nM=D\n' for a,b in zip(src,dst))
def jump(label):return f'@{label}\n0;JMP\n'
def branch_equal(a,b,label):return f'@{a}\nD=M\n@{b}\nD=D-M\n@{label}\nD;JNE\n'
def label(s):return f'({s})\n'
def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError(f'actual parser hook changed: {old[:80]!r}')
    return s.replace(old,new,1)
def public_clear():return clear(*range(OUT,OUT+RESULT_COUNT))
def raw_clear():return clear(*range(110,115),131)
def demote_raw_status(tag):
    return f'@44\nD=M\n@9\nD=D-A\n@META_RAW_{tag}\nD;JNE\n@8\nD=A\n@44\nM=D\n(META_RAW_{tag})\n'
def revoke(layout=None):
    if layout is None:layout=LAYOUT
    return clear(245,MODE,layout['MOUNTED'],layout['COUNT'],*range(layout['SLOTS'],layout['SLOTS_END'],layout['SLOT_SIZE']))
def set_status(v):return f'@{v}\nD=A\n@{OUT}\nM=D\n'
def check_ne(a,n,fail):return f'@{a}\nD=M\n@{n}\nD=D-A\n@{fail}\nD;JNE\n'
def xor_word(addr,operand,kind='M'):
    return f'@{addr}\nD=M\n@{operand}\nD=D|{kind}\n@284\nM=D\n@{addr}\nD=M\n@{operand}\nD=D&{kind}\nD=!D\n@284\nD=D&M\n@{addr}\nM=D\n'

def crc_source(full=False):
    # Normal (MSB-first) CRC-32 polynomial 0x04C11DB7; init FFFFFFFF;
    # no final xor. Input is the five variable metadata words per slot,
    # including zero-padded unused slots, in address order, MSB first.
    # All other words are independently checked exactly by the actual
    # parser plus immutable packed-name comparison. Full-sector profile
    # remains a performance reference, not the default.
    code= '''(META_CRC)
@54
D=M
@META_CORRUPT
D;JLE
@16
D=D-A
@META_CORRUPT
D;JGT
@54
D=M-1
@288
M=D
D=D+M
@320
D=D+A
@288
M=D
@3840
D=A
@280
M=D
@281
M=-1
@282
M=-1
(META_CRC_WORD)
@280
A=M
D=M
@283
M=D
'''+xor_word(281,283)+'''@16
D=A
@285
M=D
(META_CRC_BIT)
@281
D=M
@286
M=D
@282
D=M
@287
M=D
@282
MD=D+M
@281
D=M
MD=D+M
@287
D=M
@META_CRC_LO
D;JGE
@281
M=M+1
(META_CRC_LO)
@286
D=M
@META_CRC_NOXOR
D;JGE
'''+xor_word(281,0x04c1,'A')+xor_word(282,0x1db7,'A')+'''(META_CRC_NOXOR)
@285
MD=M-1
@META_CRC_BIT
D;JGT
@280
MD=M+1
@4096
D=D-A
@META_CRC_WORD
D;JLT
@250
D=M
@1
D=D-A
@META_CRC_COMPARE
D;JNE
@281
D=M
@288
A=M
M=D
@282
D=M
@288
A=M+1
M=D
@META_CRC_DONE
0;JMP
(META_CRC_COMPARE)
@288
A=M
D=M
@281
D=D-M
@META_CORRUPT
D;JNE
@288
A=M+1
D=M
@282
D=D-M
@META_CORRUPT
D;JNE
(META_CRC_DONE)
@META_PARSE_ORIGINAL
0;JMP
'''
    if not full:
        code=replace_once(code,'@3840\nD=A\n@280\nM=D\n',
                          '@3850\nD=A\n@280\nM=D\n@5\nD=A\n@290\nM=D\n')
        code=replace_once(code,'@280\nMD=M+1\n@4096\nD=D-A\n@META_CRC_WORD\nD;JLT\n',
                          '''@280
M=M+1
@290
MD=M-1
@META_CRC_WORD
D;JGT
@11
D=A
@280
MD=D+M
@4096
D=D-A
@META_CRC_FIELDS_DONE
D;JGE
@5
D=A
@290
M=D
@META_CRC_WORD
0;JMP
(META_CRC_FIELDS_DONE)
''')
    return code

def parser_source(layout=None):
    if layout is None:layout=LAYOUT
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_dir=True,source_only=True)
        s=(Path(td)/'atlas_boot.asm').read_text()
    s=s[s.index('(DIR_BEGIN)\n'):s.index('(FILE_READ_BEGIN)\n')]
    # Only replace the scheduler return in this isolated build. The
    # actual source, default ROM generator and production HAL stay unchanged.
    s=s.replace('@CONSOLE_STEP\n','@META_YIELD\n')
    s=replace_once(s,'(DIR_PARSE)\n','(DIR_PARSE)\n'+jump('META_CRC')+label('META_PARSE_ORIGINAL'))
    # Same cache pointer, but lookup probes use the existing count and
    # compare all nine words of every active entry, never writing cache.
    init='@6912\nD=A\n@244\nM=D\n@245\nM=0\n'
    s=replace_once(s,init,'''@6912
D=A
@244
M=D
@260
M=0
@250
D=M
@2
D=D-A
@META_CACHE_INIT_DONE
D;JEQ
@245
M=0
(META_CACHE_INIT_DONE)
''')
    a=s.index('@245\nD=M\n@256\nD=D-A\n@DIR_INVALID\nD;JGE\n')
    b=s.index('@55\nM=M-1\n',a)
    original=s[a:b]
    assert '(DIR_CACHE_LOOP)' in original and original.endswith('@245\nM=M+1\n')
    compare=f'''@260
D=M
@245
D=D-M
@DIR_INVALID
D;JGE
@108
D=M
@META_CACHE_MATCH_DONE
D;JEQ
@260
D=M
@{layout['RESULT_INDEX']}
D=D-M
@DIR_INVALID
D;JNE
(META_CACHE_MATCH_DONE)
@86
D=M+1
@58
M=D
@9
D=A
@87
M=D
(META_CACHE_COMPARE)
@58
A=M
D=M
@244
A=M
D=D-M
@DIR_INVALID
D;JNE
@58
M=M+1
@244
M=M+1
@87
MD=M-1
@META_CACHE_COMPARE
D;JGT
@260
M=M+1
'''
    s=s[:a]+'''@250
D=M
@2
D=D-A
@META_CACHE_PROBE
D;JEQ
'''+original+jump('META_CACHE_ENTRY_DONE')+label('META_CACHE_PROBE')+compare+label('META_CACHE_ENTRY_DONE')+s[b:]
    check='@245\nD=M\n@47\nD=D-M\n@DIR_INVALID\nD;JNE\n'
    s=replace_once(s,check,check+'''@250
D=M
@2
D=D-A
@META_CACHE_VERIFY_DONE
D;JNE
@260
D=M
@245
D=D-M
@DIR_INVALID
D;JNE
@102
D=M
@DIR_INVALID
D;JEQ
(META_CACHE_VERIFY_DONE)
''')
    # The original final branches to LOOKUP_RESULT on lookup; on
    # directory-only mount, capture trusted snapshot and enable handles.
    s=replace_once(s,'@8\nD=A\n@44\nM=D\n@META_YIELD\n0;JMP\n', '@8\nD=A\n@44\nM=D\n'+jump('META_MOUNT_OK'))
    s=replace_once(s,'@9\nD=A\n@44\nM=D\n@META_YIELD\n0;JMP\n','@9\nD=A\n@44\nM=D\n'+jump('META_PROBE_OK'))
    s=replace_once(s,'@10\nD=A\n@44\nM=D\n@META_YIELD\n0;JMP\n',jump('META_CORRUPT'))
    s=replace_once(s,'@49\nM=0\n@44\nM=D\n@META_YIELD\n0;JMP\n','@49\nM=0\n@44\nM=D\n'+jump('META_CORRUPT'))
    return s

def source(*,full_fingerprint=False,layout=None):
    if layout is None:layout=LAYOUT
    dos=find_source(layout=layout)
    dos=replace_once(dos,'(DOS_RETURN)\n@DOS_RETURN\n0;JMP\n',label('DOS_RETURN')+jump('META_AFTER_DOS'))
    # PC zero fixture dispatcher. Real OS would route through a trusted
    # owner/lease/event scheduler instead; no RAM-mapped external command.
    code='''(META_DISPATCH)
@250
D=M
@META_DISPATCH_IDLE
D;JEQ
@249
D=M
@3
D=D-A
@DIR_WAIT
D;JEQ
@META_YIELD
0;JMP
(META_DISPATCH_IDLE)
'''
    for i,lab in enumerate(('META_MOUNT','META_CALL','META_BAD_REQUEST','META_UNMOUNT','META_OWNER_END'),1):
        code+=f'@249\nD=M\n@{i}\nD=D-A\n@{lab}\nD;JEQ\n'
    code+=jump('META_BAD_REQUEST')
    code+=label('META_MOUNT')+public_clear()+raw_clear()+revoke(layout)
    # Caller must own validated header from real FS_WAIT. Defense in
    # depth bounds CRC/cache pointers even if metadata scratch is corrupt.
    code+=check_ne(44,2,'META_CORRUPT')+'''@47
D=M
@META_CORRUPT
D;JLT
@256
D=D-A
@META_CORRUPT
D;JGT
@46
D=M
@META_CORRUPT
D;JLE
@16
D=D-A
@META_CORRUPT
D;JGT
@46
D=M-1
@289
M=D
D=D+M
M=D
D=D+M
M=D
D=D+M
M=D
D=D+M
M=D
@47
D=M
@META_SHAPE_EMPTY
D;JEQ
@289
D=D-M
@META_CORRUPT
D;JLE
@16
D=D-A
@META_CORRUPT
D;JGT
@META_SHAPE_DONE
0;JMP
(META_SHAPE_EMPTY)
@46
D=M-1
@META_CORRUPT
D;JNE
(META_SHAPE_DONE)
@46
D=M+1
@48
D=D-M
@META_CORRUPT
D;JNE
@45
D=M
@META_CORRUPT
D;JLT
@48
D=D-M
@META_CORRUPT
D;JLT
'''
    code+=move(range(45,50),range(HEADER,HEADER+5))+f'@1\nD=A\n@{MODE}\nM=D\n'+jump('DIR_BEGIN')
    code+=label('META_MOUNT_OK')+move([245],[layout['COUNT']])+f'@{layout["MOUNTED"]}\nM=1\n@{MODE}\nM=0\n'+set_status(1)+jump('META_RETURN')
    code+=label('META_CALL')+public_clear()+raw_clear()+f'@{MODE}\nM=0\n'
    code+=f"@{layout['MOUNTED']}\nD=M\n@META_CALL_UNMOUNTED\nD;JEQ\n"
    code+=check_ne(layout['MOUNTED'],1,'META_CORRUPT')+check_ne(20,2,'META_CORRUPT')
    for a,b in zip(range(45,50),range(HEADER,HEADER+5)):code+=branch_equal(a,b,'META_CORRUPT')
    code+=branch_equal(245,layout['COUNT'],'META_CORRUPT')+branch_equal(245,47,'META_CORRUPT')
    code+='@8\nD=A\n@44\nM=D\n'+label('META_CALL_UNMOUNTED')
    code+=f'''@{layout['OP']}
D=M
@META_BAD_REQUEST
D;JLE
@3
D=D-A
@META_BAD_REQUEST
D;JGT
'''+jump('DOS_CALL')
    code+=label('META_OWNER_END')+public_clear()+raw_clear()+demote_raw_status('OWNER')+f'@4\nD=A\n@{layout["OP"]}\nM=D\n'+jump('DOS_CALL')
    code+=label('META_AFTER_DOS')+f'''
@{layout['STATUS']}
D=M
@10
D=D-A
@META_CORRUPT
D;JEQ
@{layout['STATUS']}
D=M-1
@META_DOS_RESULT
D;JNE
@{layout['OP']}
D=M
@2
D=D-A
@META_DOS_RESULT
D;JNE
'''
    # Matches: not externally published until all sectors validated.
    code+=check_ne(layout['MOUNTED'],1,'META_CORRUPT')
    for a,b in zip(range(45,50),range(HEADER,HEADER+5)):code+=branch_equal(a,b,'META_CORRUPT')
    code+=branch_equal(245,layout['COUNT'],'META_CORRUPT')+branch_equal(245,47,'META_CORRUPT')
    code+=move(range(layout['RESULT_NAME'],layout['RESULT_NAME']+9),range(93,102))
    code+=f'@2\nD=A\n@{MODE}\nM=D\n@8\nD=A\n@44\nM=D\n'+jump('LOOKUP_BEGIN')
    code+=label('META_DOS_RESULT')+move([layout['RESULT_HANDLE'],layout['STATUS']],[OUT+1,OUT])+jump('META_RETURN')
    code+=label('META_PROBE_OK')+move(range(layout['RESULT_HANDLE'],layout['RESULT_END']),range(OUT+1,OUT+12))+move(range(110,115),range(OUT+12,OUT+17))+clear(MODE)+set_status(1)+jump('META_RETURN')
    code+=label('META_BAD_REQUEST')+public_clear()+raw_clear()+demote_raw_status('BAD')+set_status(9)+jump('META_RETURN')
    code+=label('META_UNMOUNT')+public_clear()+raw_clear()+revoke(layout)+clear(44,*range(45,50))+set_status(1)+jump('META_RETURN')
    code+=label('META_CORRUPT')+public_clear()+raw_clear()+revoke(layout)+clear(*range(45,50),*range(103,108),102,108,92)+ '@4\nD=A\n@44\nM=D\n'+set_status(10)+jump('META_RETURN')
    code+=label('META_YIELD')+jump('META_YIELD')+label('META_RETURN')+jump('META_RETURN')
    return code+crc_source(full_fingerprint)+parser_source(layout)+dos

def assembled(*,full_fingerprint=False):
    lines=source(full_fingerprint=full_fingerprint).splitlines();labels=first_pass(lines);before=dict(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    if labels!=before:raise ValueError('implicit assembler symbol: '+str(labels.keys()-before.keys()))
    return words,labels
