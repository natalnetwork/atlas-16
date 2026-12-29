"""DOS1d3a isolated native complete-file staging using the real sector HAL.

Fixture-only request, trusted metadata from a checked directory record,
exclusive HAL/bank ownership; no linked public ABI or allocation yet.
"""
from pathlib import Path
from atlas_dos_metadata import clear,move,branch_equal,check_ne,label,jump,replace_once,first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
BANK=219; WP=16384+BANK; WINDOW=28672
# Candidate adjacent words, no global allocation claimed. Input op/owner/token/
# word index/metadata/authorisation separate from retained state and output.
OP,OWNER,TOKEN,INDEX,LB,NS,SIZE,HI,SUM,ARM=range(3530,3540)
OUT=3540 # status, token, length bytes, word, valid bytes
STATE,HW,OWN,HANDLE,START,SECTORS,LENGTH,EXPECT,NEXT,LEFT,REMAIN,TOTAL=range(3545,3557)
SRC,DST,WORDS,VALUE,SAVED_BANK,BANK_BUSY,DATA_WORDS,OFFSET=range(3557,3565)
LEASE=3250; SAVED=3565; HEADER=3569
OK,BAD_HANDLE,BAD_REQUEST,CORRUPT,BUSY,LARGE,IO,EXHAUSTED=1,5,9,10,11,12,13,14
def setv(a,n):return f'@{n}\nD=A\n@{a}\nM=D\n'
def nonzero(a,fail):return f'@{a}\nD=M\n@{fail}\nD;JEQ\n'
def zero(a,fail):return check_ne(a,0,fail)
def less(a,b,fail):return f'@{a}\nD=M\n@{b}\nD=D-M\n@{fail}\nD;JLT\n'
def status(value):return setv(OUT,value)+jump('DATA_RETURN')
def revoke():return clear(STATE,OWN,HANDLE,LENGTH,DATA_WORDS,*range(OUT,OUT+5))
def authority():
    out=check_ne(ARM,1,'DATA_CORRUPT')+check_ne(20,2,'DATA_CORRUPT')+check_ne(LEASE+4,1,'DATA_CORRUPT')
    out+=f'@{LEASE}\nD=M\n'+''.join(f'@{a}\nD=D|M\n' for a in range(LEASE+1,LEASE+4))+'@DATA_CORRUPT\nD;JEQ\n'
    return out
def ready():
    return authority()+''.join(branch_equal(a,b,'DATA_CORRUPT') for a,b in zip(range(LEASE,LEASE+4),range(SAVED,SAVED+4)))+''.join(branch_equal(a,b,'DATA_CORRUPT') for a,b in zip(range(45,50),range(HEADER,HEADER+5)))
def select(v):return setv('BANK_CTRL',v)+check_ne('BANK_CTRL',v,'DATA_RESTORE_ERROR')
def bank_start():return move(['BANK_CTRL'],[SAVED_BANK])+setv(BANK_BUSY,1)
def restore():return move([SAVED_BANK],['BANK_CTRL'])+branch_equal(SAVED_BANK,'BANK_CTRL','DATA_FATAL')+clear(BANK_BUSY)
def bounds(a,maxval,fail):
    return f'@{a}\nD=M\n@{fail}\nD;JLT\n@{maxval}\nD=D-A\n@{fail}\nD;JGT\n'
def source():
    code=jump('DATA_ENTRY')+label('DATA_ENTRY')+zero(BANK_BUSY,'DATA_FATAL')
    code+=f'@{STATE}\nD=M-1\n@DATA_IDLE\nD;JNE\n'+check_ne(OP,2,'DATA_YIELD')+jump('DATA_RESUME')
    code+=label('DATA_IDLE')+clear(*range(OUT,OUT+5))
    for op,dest in [(1,'DATA_OPEN'),(3,'DATA_FETCH'),(4,'DATA_CLOSE')]:
        code+=f'@{OP}\nD=M\n@{op}\nD=D-A\n@{dest}\nD;JEQ\n'
    code+=jump('DATA_BAD_REQUEST')
    code+=label('DATA_OPEN')+authority()+check_ne(STATE,0,'DATA_BUSY')+nonzero(OWNER,'DATA_BAD_REQUEST')
    # Never submit while legacy HAL owns a command, active phase or pending status.
    code+=zero(27,'DATA_BUSY')+zero(33,'DATA_BUSY')+f'@31\nD=M-1\n@DATA_BUSY\nD;JEQ\n'
    code+=f'@{HW}\nD=M+1\n@DATA_EXHAUSTED\nD;JEQ\n'+zero(HI,'DATA_LARGE')+bounds(SIZE,4096,'DATA_LARGE')
    code+=move([OWNER,LB,NS,SIZE,SUM],[OWN,START,SECTORS,LENGTH,EXPECT])+move(range(LEASE,LEASE+4),range(SAVED,SAVED+4))+move(range(45,50),range(HEADER,HEADER+5))
    # Exact sector count from byte size; fetch independently bounds 2*index.
    code+=clear(LEFT)+move([LENGTH],[REMAIN])+label('DATA_COUNT')+f'@{REMAIN}\nD=M\n@DATA_COUNT_DONE\nD;JLE\n@{LEFT}\nM=M+1\n@512\nD=D-A\n@{REMAIN}\nM=D\n'+jump('DATA_COUNT')+label('DATA_COUNT_DONE')+branch_equal(LEFT,SECTORS,'DATA_CORRUPT')
    code+=f'@{LENGTH}\nD=M\n@DATA_NONEMPTY\nD;JNE\n'+zero(START,'DATA_CORRUPT')+zero(EXPECT,'DATA_CORRUPT')+jump('DATA_SUCCESS')
    code+=label('DATA_NONEMPTY')+bounds(START,32767,'DATA_CORRUPT')+bounds(45,32767,'DATA_CORRUPT')+bounds(48,32767,'DATA_CORRUPT')+nonzero(48,'DATA_CORRUPT')+less(START,48,'DATA_CORRUPT')
    code+=f'@45\nD=M\n@{START}\nD=D-M\n@DATA_CORRUPT\nD;JLT\n@{SECTORS}\nD=D-M\n@DATA_CORRUPT\nD;JLT\n'
    code+=move([START,LENGTH],[NEXT,REMAIN])+clear(TOTAL)+setv(STATE,1)+jump('DATA_SUBMIT')
    code+=label('DATA_SUBMIT')+ready()+move([NEXT],[28])+clear(29,30)+setv(27,1)+jump('DATA_YIELD')
    # Always drain the existing HAL handshake before rejecting loss of lease.
    code+=label('DATA_RESUME')+zero(27,'DATA_YIELD')+zero(33,'DATA_YIELD')+f'@31\nD=M-1\n@DATA_YIELD\nD;JEQ\n'+ready()+check_ne(31,2,'DATA_IO')
    # Check bounds and compute fixed bank sector offset independently from
    # the remaining sector count; no caller-supplied pointer or LBA.
    code+=branch_equal(NEXT,28,'DATA_CORRUPT')+zero(29,'DATA_CORRUPT')+zero(30,'DATA_CORRUPT')+bounds(LENGTH,4096,'DATA_CORRUPT')+bounds(REMAIN,4096,'DATA_CORRUPT')+less(LENGTH,REMAIN,'DATA_CORRUPT')+bounds(LEFT,8,'DATA_CORRUPT')+nonzero(LEFT,'DATA_CORRUPT')+bounds(SECTORS,8,'DATA_CORRUPT')+less(SECTORS,LEFT,'DATA_CORRUPT')
    code+=f'@{START}\nD=M\n@{SECTORS}\nD=D+M\n@{LEFT}\nD=D-M\n@{NEXT}\nD=D-M\n@DATA_CORRUPT\nD;JNE\n'
    code+=f'@{SECTORS}\nD=M\n@{LEFT}\nD=D-M\n@{OFFSET}\nM=D\n'+f'@{OFFSET}\nMD=D+M\n'*8+f'@{WINDOW}\nD=D+A\n@{DST}\nM=D\n'
    code+=bank_start()+select(BANK)+setv(SRC,3840)+setv(WORDS,256)
    # Derive the actual payload/odd/padding check and sum16 from the
    # existing native file parser, only relocating private working words
    # and its destination to the candidate protected stage.
    raw=(ROOT/'Software/os/fs_file_read.asm').read_text()
    segment=raw[raw.index('(FILE_WORD)'):raw.index('@133\nMD=M-1\n')]
    import re
    mapping={138:SRC,140:VALUE,136:TOTAL,134:REMAIN,137:DST,139:WORDS}
    segment=re.sub(r'(?m)^@(\d+)$',lambda m:'@'+str(mapping.get(int(m[1]),int(m[1]))),segment)
    segment=segment.replace('FILE_INVALID','DATA_RESTORE_ERROR').replace('FILE_','DATA_')
    code+=segment
    # Read back exactly the 256 words while write-protected and compare
    # to the HAL buffer before giving up sector ownership.
    code+=select(WP)+f'@{DST}\nD=M\n@256\nD=D-A\n@{DST}\nM=D\n'+setv(SRC,3840)+setv(WORDS,256)+label('DATA_READBACK')
    code+=f'@{SRC}\nA=M\nD=M\n@{DST}\nA=M\nD=D-M\n@DATA_RESTORE_ERROR\nD;JNE\n@{SRC}\nM=M+1\n@{DST}\nM=M+1\n@{WORDS}\nMD=M-1\n@DATA_READBACK\nD;JGT\n'+restore()+ready()
    code+=f'@{LEFT}\nMD=M-1\n@DATA_FINAL\nD;JEQ\n@{NEXT}\nM=M+1\n'+jump('DATA_SUBMIT')
    code+=label('DATA_FINAL')+zero(REMAIN,'DATA_CORRUPT')+branch_equal(TOTAL,EXPECT,'DATA_CORRUPT')+label('DATA_SUCCESS')+ready()
    code+=f'@{HW}\nMD=M+1\n@{HANDLE}\nM=D\n'+setv(STATE,2)+move([HANDLE,LENGTH],[OUT+1,OUT+2])+ready()+status(OK)
    for name in ('FETCH','CLOSE'):
        code+=label('DATA_'+name)+check_ne(STATE,2,'DATA_BAD_HANDLE')+ready()+branch_equal(OWNER,OWN,'DATA_BAD_HANDLE')+branch_equal(TOKEN,HANDLE,'DATA_BAD_HANDLE')+nonzero(TOKEN,'DATA_BAD_HANDLE')
        if name=='CLOSE':code+=revoke()+status(OK);continue
        code+=bounds(LENGTH,4096,'DATA_CORRUPT')+bounds(INDEX,2047,'DATA_BAD_REQUEST')+f'@{INDEX}\nD=M\nD=D+M\n@{LENGTH}\nD=D-M\n@DATA_BAD_REQUEST\nD;JGE\n'
        code+=bank_start()+select(WP)+f'@{WINDOW}\nD=A\n@{INDEX}\nA=D+M\nD=M\n@{VALUE}\nM=D\n'+restore()+ready()
        code+=move([HANDLE,LENGTH,VALUE],[OUT+1,OUT+2,OUT+3])+setv(OUT+4,2)
        code+=f'@{INDEX}\nD=M\nD=D+M\nD=D+1\n@{LENGTH}\nD=D-M\n@DATA_FETCH_DONE\nD;JNE\n'+f'@255\nD=!A\n@{VALUE}\nD=D&M\n@DATA_CORRUPT\nD;JNE\n'+setv(OUT+4,1)+label('DATA_FETCH_DONE')+ready()+status(OK)
    code+=label('DATA_RESTORE_ERROR')+restore()+jump('DATA_CORRUPT')
    for name,v,revoke_state in [('BAD_HANDLE',BAD_HANDLE,False),('BAD_REQUEST',BAD_REQUEST,False),('BUSY',BUSY,False),('LARGE',LARGE,False),('EXHAUSTED',EXHAUSTED,False),('CORRUPT',CORRUPT,True),('IO',IO,True)]:
        code+=label('DATA_'+name)+(revoke() if revoke_state else '')+status(v)
    # Real unmodified cooperative sector HAL; only fixed continuation
    # changed. No physical device or producer is represented by this ROM.
    code+=label('DATA_RETURN')+jump('DATA_RETURN')+label('DATA_YIELD')+jump('DATA_YIELD')+label('DATA_FATAL')+clear(*range(OUT,OUT+5),STATE,HANDLE)+label('DATA_TRAP')+jump('DATA_TRAP')
    code+=(ROOT/'Software/os/storage.asm').read_text().replace('{{STORAGE_NEXT}}','DATA_HAL_RETURN')+label('DATA_HAL_RETURN')+jump('DATA_HAL_RETURN')
    return code
def assembled():
    lines=source().splitlines();labels=first_pass(lines);before=dict(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    if labels!=before:raise ValueError('implicit symbol')
    return words,labels
