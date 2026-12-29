"""DOS1c native protected-bank metadata snapshot fixture.

Uses the actual validated parser, and the actual DOS1a owner iterator.
The 4096-word test bank contains 256 fixed 16-word records (exact name,
five metadata words and CRC32 over those + immutable lease/index).
No final bank/ROM/ABI assignment, data sectors, physical media or writes.
"""
import re
from atlas_dos_metadata import (source as baseline_source,crc_source,replace_once,label,jump,move,clear,branch_equal,
    check_ne,LAYOUT,public_clear,raw_clear,set_status,first_pass,second_pass)
BANK=218;WP=BANK+16384;WINDOW=28672
LEASE=420;VALID=424;SAVED=425;BUSY=447;SAVED_SELECTOR=448;INIT_SEL=449
RECORD=430;CRC_BUF=450
# Source-only relocation candidate in previously reserved kernel area,
# distinct from the test placement. No change to actual SDK allocation.
LOW_RELOCATION={249:3200,250:3201,260:3202,
    **{a:3203+a-263 for a in range(263,268)},
    **{a:3210+a-280 for a in range(280,300)},
    **{a:3230+a-400 for a in range(400,417)},
    **{a:3250+a-420 for a in range(420,470)}}
DOS_RELOCATION={**{a:a+2300 for a in range(1000,1090)},**{a:a+2190 for a in range(1200,1329)}}
RELOCATION=LOW_RELOCATION|DOS_RELOCATION
CANDIDATE_LAYOUT={k:DOS_RELOCATION.get(v,v) if k!='SLOT_SIZE' else v for k,v in LAYOUT.items()}
assert CANDIDATE_LAYOUT['SLOTS']==3390 and CANDIDATE_LAYOUT['SLOTS_END']==3518

def call(target,ret,slot=299):
    return f'@{ret}\nD=A\n@{slot}\nM=D\n@{target}\n0;JMP\n({ret})\n'
def lease_check():
    code=check_ne(VALID,1,'META_CORRUPT')
    for a,b in zip(range(LEASE,VALID),range(SAVED,SAVED+4)):code+=branch_equal(a,b,'META_CORRUPT')
    return code
def save_lease():
    code=check_ne(VALID,1,'META_CORRUPT')+f'@{LEASE}\nD=M\n'
    for a in range(LEASE+1,VALID):code+=f'@{a}\nD=D|M\n'
    return code+'@META_CORRUPT\nD;JEQ\n'+move(range(LEASE,VALID),range(SAVED,SAVED+4))
def bank_start():
    return '@BANK_CTRL\nD=M\n@448\nM=D\n@447\nM=1\n'
def select(value):
    return f'@{value}\nD=A\n@BANK_CTRL\nM=D\n@BANK_CTRL\nD=M\n@{value}\nD=D-A\n@SNAP_RESTORE_CORRUPT\nD;JNE\n'
def restore():
    return '@448\nD=M\n@BANK_CTRL\nM=D\n@BANK_CTRL\nD=M\n@448\nD=D-M\n@SNAP_FATAL\nD;JNE\n@447\nM=0\n'
def copy_loop(src,dst,count,tag):
    return f'@{src}\nD=A\n@291\nM=D\n@{dst}\nD=A\n@292\nM=D\n@{count}\nD=A\n@293\nM=D\n({tag})\n@291\nA=M\nD=M\n@292\nA=M\nM=D\n@291\nM=M+1\n@292\nM=M+1\n@293\nMD=M-1\n@{tag}\nD;JGT\n'
def point_index():
    # 296 holds a proved index 0..255; multiply by 16, no wrap.
    return '''@296
D=M
@META_CORRUPT
D;JLT
@256
D=D-A
@META_CORRUPT
D;JGE
@296
D=M
@294
M=D
D=D+M
M=D
D=D+M
M=D
D=D+M
M=D
D=D+M
@28672
D=D+A
@294
M=D
'''
def crc_setup(ret):
    # 14 canonical exact words + four lease words + exact index.
    return copy_loop(RECORD,CRC_BUF,14,ret+'_COPY')+move(range(SAVED,SAVED+4),range(CRC_BUF+14,CRC_BUF+18))+move([296],[CRC_BUF+18])+call('SNAP_CRC',ret)
def crc_routine():
    s=crc_source(True)
    start=s.index('(META_CRC_WORD)\n')
    end=s.index('@250\nD=M\n@1\nD=D-A\n@META_CRC_COMPARE\n')
    body=s[start:end].replace('META_CRC','SNAP_CRC')
    body=replace_once(body,'@4096\nD=D-A\n@SNAP_CRC_WORD','@469\nD=D-A\n@SNAP_CRC_WORD')
    return label('SNAP_CRC')+'@450\nD=A\n@280\nM=D\n@281\nM=-1\n@282\nM=-1\n'+body+'@299\nA=M\n0;JMP\n'
def record_capture():
    code=label('SNAP_CAPTURE')+lease_check()+'''@245
D=M-1
@296
M=D
@86
D=M+1
@291
M=D
@430
D=A
@292
M=D
@14
D=A
@293
M=D
(SNAP_SECTOR_COPY)
@291
A=M
D=M
@292
A=M
M=D
@291
M=M+1
@292
M=M+1
@293
MD=M-1
@SNAP_SECTOR_COPY
D;JGT
'''
    code+=crc_setup('SNAP_CAPTURE_CRC')+move([281,282],[444,445])+point_index()+bank_start()+select(BANK)
    code+='''@430
D=A
@291
M=D
@294
D=M
@292
M=D
@16
D=A
@293
M=D
(SNAP_WRITE)
@291
A=M
D=M
@292
A=M
M=D
@291
M=M+1
@292
M=M+1
@293
MD=M-1
@SNAP_WRITE
D;JGT
'''
    code+=select(WP)+'''@430
D=A
@291
M=D
@294
D=M
@292
M=D
@16
D=A
@293
M=D
(SNAP_READBACK)
@291
A=M
D=M
@292
A=M
D=D-M
@SNAP_RESTORE_CORRUPT
D;JNE
@291
M=M+1
@292
M=M+1
@293
MD=M-1
@SNAP_READBACK
D;JGT
'''
    return code+restore()+lease_check()+jump('META_CACHE_ENTRY_DONE')
def record_read(layout):
    code=label('SNAP_READ')+lease_check()+move([layout['RESULT_INDEX']],[296])+f'@296\nD=M\n@{layout["COUNT"]}\nD=D-M\n@META_CORRUPT\nD;JGE\n'+point_index()+bank_start()+select(WP)
    code+='''@294
D=M
@291
M=D
@430
D=A
@292
M=D
@16
D=A
@293
M=D
(SNAP_READ_RECORD)
@291
A=M
D=M
@292
A=M
M=D
@291
M=M+1
@292
M=M+1
@293
MD=M-1
@SNAP_READ_RECORD
D;JGT
'''
    code+=restore()+lease_check()
    for a,b in zip(range(430,439),range(layout['RESULT_NAME'],layout['RESULT_NAME']+9)):code+=branch_equal(a,b,'META_CORRUPT')
    code+=crc_setup('SNAP_READ_CRC')+branch_equal(281,444,'META_CORRUPT')+branch_equal(282,445,'META_CORRUPT')
    # Independently recheck returned size/extent against the validated
    # volume before internal publication. Exact mount parser proves
    # chained extents; this protects later bounds even if record altered.
    code+='''@442
D=M
@META_CORRUPT
D;JLT
@255
D=D-A
@META_CORRUPT
D;JGT
@442
D=M
@297
M=D
'''
    code+='@297\nD=M\nMD=D+M\n'*7
    code+='''@441
D=M
@298
M=D
@SNAP_LOW_POS
D;JGE
@32767
D=D&A
@298
M=D
@64
D=A
@297
M=D+M
(SNAP_LOW_POS)
@298
D=M
@512
D=D-A
@SNAP_SIZE_REM
D;JLT
@298
M=D
@297
M=M+1
@SNAP_LOW_POS
0;JMP
(SNAP_SIZE_REM)
@298
D=M
@SNAP_SIZE_DONE
D;JEQ
@297
M=M+1
(SNAP_SIZE_DONE)
@297
D=M
@META_CORRUPT
D;JLT
@440
D=D-M
@META_CORRUPT
D;JNE
@440
D=M
@SNAP_NONEMPTY
D;JNE
@439
D=M
@443
D=D|M
@META_CORRUPT
D;JNE
@SNAP_META_OK
0;JMP
(SNAP_NONEMPTY)
@439
D=M
@META_CORRUPT
D;JLT
@48
D=D-M
@META_CORRUPT
D;JLT
@45
D=M
@439
D=D-M
@META_CORRUPT
D;JLT
@440
D=D-M
@META_CORRUPT
D;JLT
(SNAP_META_OK)
'''
    return code+lease_check()+move(range(439,444),range(110,115))+'@9\nD=A\n@44\nM=D\n'+jump('META_PROBE_OK')
def remove_through(s,start,end):
    if s.count(start)!=1 or s.count(end)!=1:raise ValueError("unexpected actual parser hook: "+start[:70])
    a=s.index(start);b=s.index(end,a)+len(end)
    return s[:a]+s[b:]
def source(*,relocated=False):
    layout=CANDIDATE_LAYOUT if relocated else LAYOUT
    s=baseline_source(layout=layout)
    # Remove the old per-sector fingerprint routine. Mount uses actual
    # parser plus exact per-record staged bank transfer/readback; match
    # now never enters the sector parser.
    a=s.index('(META_CRC)\n');b=s.index('(DIR_BEGIN)\n',a);s=s[:a]+s[b:]
    s=replace_once(s,'(DIR_PARSE)\n@META_CRC\n0;JMP\n(META_PARSE_ORIGINAL)\n','(DIR_PARSE)\n')
    # Dispatch: a CPU reset during claimed bank ownership is detected
    # by retained BUSY; restore selector first, revoke before new work.
    s=replace_once(s,'(META_DISPATCH)\n','(META_DISPATCH)\n@447\nD=M\n@SNAP_RESTORE_CORRUPT\nD;JNE\n')
    s=replace_once(s,'@3\nD=D-A\n@DIR_WAIT\nD;JEQ\n','@3\nD=D-A\n@SNAP_RESUME\nD;JEQ\n')
    s=replace_once(s,'(META_DISPATCH_IDLE)\n','(META_DISPATCH_IDLE)\n@249\nD=M\n@6\nD=D-A\n@SNAP_INIT_BANK\nD;JEQ\n')
    s=replace_once(s,'(META_MOUNT)\n'+public_clear()+raw_clear(),'(META_MOUNT)\n'+public_clear()+raw_clear()+save_lease())
    s=replace_once(s,'(META_MOUNT_OK)\n','(META_MOUNT_OK)\n'+lease_check())
    s=replace_once(s,check_ne(layout['MOUNTED'],1,'META_CORRUPT')+check_ne(20,2,'META_CORRUPT'),
                        check_ne(layout['MOUNTED'],1,'META_CORRUPT')+check_ne(20,2,'META_CORRUPT')+lease_check())
    s=replace_once(s,'(META_OWNER_END)\n'+public_clear()+raw_clear(),
                   '(META_OWNER_END)\n'+public_clear()+raw_clear()+
                   f'@{layout["MOUNTED"]}\nD=M\n@SNAP_OWNER_UNMOUNTED\nD;JEQ\n'+lease_check()+label('SNAP_OWNER_UNMOUNTED'))
    # Replace matched STEP with bounded snapshot read. This profile
    # never dispatches the old full directory lookup.

    old=move(range(layout['RESULT_NAME'],layout['RESULT_NAME']+9),range(93,102))+f'@2\nD=A\n@{250}\nM=D\n@8\nD=A\n@44\nM=D\n'+jump('LOOKUP_BEGIN')
    s=replace_once(s,old,jump('SNAP_READ'))
    # Wrap actual parser's name-cache production edge. The original
    # count increments only after the canonical entry passed all
    # checks, and directory checksum still finalizes after all entries.
    s=replace_once(s,'@245\nM=M+1\n@META_CACHE_ENTRY_DONE\n0;JMP\n','@245\nM=M+1\n'+jump('SNAP_CAPTURE'))
    # Strip only now-unused lookup hooks, not canonical parser checks.
    s=replace_once(s,'@260\nM=0\n@250\nD=M\n@2\nD=D-A\n@META_CACHE_INIT_DONE\nD;JEQ\n@245\nM=0\n(META_CACHE_INIT_DONE)\n','@245\nM=0\n')
    s=remove_through(s,'@108\nM=0\n@92\nD=M\n@L_ENTRY_DONE\n','(L_ENTRY_DONE)\n')
    s=remove_through(s,'@108\nD=M\n@L_COMPARE_DONE\n','(L_COMPARE_DONE)\n')
    s=remove_through(s,'@108\nD=M\n@L_CAPTURE_DONE\n','(L_CAPTURE_DONE)\n')
    s=replace_once(s,'@250\nD=M\n@2\nD=D-A\n@META_CACHE_PROBE\nD;JEQ\n','')
    a=s.index('(META_CACHE_PROBE)\n');b=s.index('(META_CACHE_ENTRY_DONE)\n',a);s=s[:a]+s[b:]
    s=remove_through(s,'@250\nD=M\n@2\nD=D-A\n@META_CACHE_VERIFY_DONE\n','(META_CACHE_VERIFY_DONE)\n')
    s=replace_once(s,'@92\nD=M\n@LOOKUP_RESULT\nD;JNE\n','')
    a=s.index('(LOOKUP_BEGIN)\n');b=s.index('(DOS_CALL)\n',a);s=s[:a]+s[b:]

    s+=label('SNAP_RESUME')+lease_check()+jump('DIR_WAIT')
    # Setup only for test harness, no arbitrary caller bank selector.
    s+=label('SNAP_INIT_BANK')+public_clear()+raw_clear()+'@449\nD=M\n@BANK_CTRL\nM=D\n'+set_status(1)+jump('META_RETURN')
    s+=label('SNAP_RESTORE_CORRUPT')+restore()+jump('META_CORRUPT')+label('SNAP_FATAL')+jump('SNAP_FATAL')
    s+=record_capture()+record_read(layout)+crc_routine()
    if relocated:
        # Exact low-address operands are fixture-owned words only.
        # DOS1a's literals are preserved by its named-layout generator
        # (not numerical rewriting; e.g. 1024 and CRC polynomial 1217).
        s=re.sub(r"(?m)^@(\d+)$",lambda m:"@"+str(LOW_RELOCATION.get(int(m.group(1)),int(m.group(1)))),s)
    return s
def assembled(*,relocated=False):
    lines=source(relocated=relocated).splitlines();labels=first_pass(lines);before=dict(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    if labels!=before:raise ValueError('implicit assembler symbol: '+str(labels.keys()-before.keys()))
    return words,labels
