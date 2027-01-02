"""Isolated native inverse ADC1 v3 receiver and actual same-mode import.
Addresses are cold fixture allocations; not an integrated owner gate.
"""
from pathlib import Path
from atlas_native_office_combined import source as office
from atlas_native_office_shared_sender import SHAPES
from atlas_native_document_sender import retag
from atlas_dos_write_gate import request_crc,clear_span,required_nonzero
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import put,nonzero
ROOT=Path(__file__).resolve().parents[1]
PHASE,STATUS,OP,OFF,FLAGS,TOTAL,VLO,VHI,SESSION,FREEZE,PROFILE,NEXT=range(3808,3820)
ECHO=range(3820,3826);CRC=range(3826,3828);RECEIPT=range(3828,3834)
N,WORDS,DEST,END,COUNTWORD,PHASEWORD,SOURCE,STOP=range(3834,3842)
FAIL='OPN_FAIL'
def ret(s,prefix):return retag(s,prefix).replace('DOCW_FAIL',FAIL)
def eq(pairs):return ''.join(branch_equal(a,b,FAIL) for a,b in pairs)
def stage(tag):return clear_span(5500,5649,tag)
def buffers(tag):return clear_span(4096,4378,tag+'_Q')+clear_span(4380,4442,tag+'_R')+clear(*range(4500,4520))
def guard():
    return (check_ne(3786,3,FAIL)+check_ne(3780,0,FAIL)+check_ne(3738,0,FAIL)+check_ne(3776,0,FAIL)+branch_equal(3782,PROFILE,FAIL)+
            f'@2806\nD=M\nD=D+M\n@2806\nD=D+M\nD=D+M\n@2805\nD=D+M\n@{FLAGS}\nD=D-M\n@{FAIL}\nD;JNE\n')
def entry():
    s=label('OPN_ENTRY')+check_ne(PHASE,0,'OPN_BUSY')+check_ne(3786,0,'OPN_BUSY')+check_ne(3780,0,'OPN_BUSY')+check_ne(3738,0,'OPN_BUSY')+check_ne(3776,0,'OPN_BUSY')
    s+='@3765\nD=M-1\n@OPN_BUSY\nD;JEQ\n'
    s+=clear(STATUS,*range(OP,3852))+put(PHASE,1)+put(3786,3)+stage('OPN_STAGE_ZERO')+label('OPN_STAGE_READY')
    s+=check_ne(2785,1,FAIL)+check_ne(20,2,FAIL)+move([3800,3801,3802,3803,3782],[VLO,VHI,SESSION,FREEZE,PROFILE])
    s+=required_nonzero([VLO,VHI],FAIL)+required_nonzero([SESSION],FAIL)+required_nonzero([FREEZE],FAIL)
    for a in (SESSION,FREEZE):s+=f'@{a}\nD=M\n@{FAIL}\nD;JLT\n'
    s+='@2805\nD=M-1\n@OPN_MODE\nD;JEQ\nD=D-1\n@'+FAIL+'\nD;JNE\n(OPN_MODE)\n'
    s+='@2806\nD=M\n@OPN_BANK\nD;JEQ\nD=D-1\n@'+FAIL+'\nD;JNE\n(OPN_BANK)\n'
    s+='@2806\nD=M\nD=D+M\n@2806\nD=D+M\nD=D+M\n@2805\nD=D+M\n@'+str(FLAGS)+'\nM=D\n'
    for i,_,size,instr in SHAPES:s+=f'@{PROFILE}\nD=M\n@{i}\nD=D-A\n@OPN_SHAPE_{i}\nD;JEQ\n'
    s+=jump(FAIL)
    for i,_,size,instr in SHAPES:s+=label(f'OPN_SHAPE_{i}')+check_ne(14756,instr,FAIL)+check_ne(14760,size-64,FAIL)+put(TOTAL,size*2)+put(END,5500+size)+jump('OPN_SHAPE_OK')
    s+=label('OPN_SHAPE_OK')+put(DEST,5500)+label('OPN_ECHO_BEGIN')+check_ne(26320,1,FAIL)+branch_equal(26321,3610,FAIL)+move(range(26322,26328),ECHO)
    s+=eq(zip(range(26322,26328),ECHO))+check_ne(26320,1,FAIL)+branch_equal(26321,3610,FAIL)+label('OPN_ECHO_END')
    s+=required_nonzero(range(3820,3824),FAIL)+required_nonzero(range(3824,3826),FAIL)+put(OP,1)
    return s
def builder():
    s=label('OPN_BUILD')+guard()+clear_span(4096,4378,'OPN_ZERO_REQ')+put(4096,17473)+put(4097,12611)
    s+=f'@{OP}\nD=M-1\n@OPN_READ\nD;JEQ\n'+check_ne(OP,2,FAIL)+put(4098,515)+move(CRC,[4116,4117])+clear(N,WORDS)+move([TOTAL],[NEXT])+put(PHASEWORD,3)+jump('OPN_HEADER')
    s+=label('OPN_READ')+put(4098,259)
    # remaining byte count; profile totals all even, normal chunks 60.
    s+=f'@{TOTAL}\nD=M\n@{OFF}\nD=D-M\n@{FAIL}\nD;JLE\n@{N}\nM=D\n@60\nD=D-A\n@OPN_READ_LAST\nD;JLE\n'+put(N,60)+put(WORDS,30)+put(PHASEWORD,1)+jump('OPN_READ_NEXT')
    s+=label('OPN_READ_LAST')+put(WORDS,0)+f'@{N}\nD=M\n@{STOP}\nM=D\n(OPN_HALF)\n@{STOP}\nD=M\n@OPN_HALF_DONE\nD;JEQ\n@2\nD=D-A\n@{STOP}\nM=D\n@{FAIL}\nD;JLT\n@{WORDS}\nM=M+1\n'+jump('OPN_HALF')+label('OPN_HALF_DONE')+put(PHASEWORD,2)
    s+=label('OPN_READ_NEXT')+f'@{OFF}\nD=M\n@{N}\nD=D+M\n@{NEXT}\nM=D\n'
    s+=label('OPN_HEADER')+move([FLAGS,*ECHO,3610,TOTAL,VLO,VHI,OFF],range(4099,4111))+move([SESSION,FREEZE,PROFILE],[4112,4113,4114])
    s+=f'@{N}\nD=M\n@{COUNTWORD}\nM=D\n'+f'@{COUNTWORD}\nMD=D+M\n'*8+f'@{PROFILE}\nD=D+M\n@{COUNTWORD}\nM=D\n'
    s+=f'@{FLAGS}\nD=M\n@{STOP}\nM=D\n'+f'@{STOP}\nMD=D+M\n'*8+f'@{PHASEWORD}\nMD=D+M\n'
    return s+ret(request_crc(),'OPN_REQ_')
def response_checks():
    f=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text();s=ret(f[f.index('(CRC_INIT)'):],'OPN_RSP_')
    s+=check_ne(4380,17473,FAIL)+check_ne(4381,12626,FAIL)+branch_equal(4382,4098,FAIL)+check_ne(4383,0,FAIL)
    s+=eq(zip(range(4384,4391),range(4100,4107)))
    s+=eq(((4391,PHASEWORD),(4392,VLO),(4393,VHI),(4394,NEXT),(4396,TOTAL),(4404,SESSION),(4405,FREEZE),(4406,COUNTWORD)))
    s+=nonzero([4395,4397,4407],FAIL)
    s+=f'@{OFF}\nD=M\n@OPN_FIRST\nD;JEQ\n'+eq(zip(range(4398,4404),RECEIPT))+eq(zip(range(4408,4410),CRC))+jump('OPN_REPLY_COPY')
    s+=label('OPN_FIRST')+check_ne(4403,0,FAIL)+'@4402\nD=M\n@2\nD=D-A\n@'+FAIL+'\nD;JLT\n'+move(range(4398,4404),RECEIPT)+move(range(4408,4410),CRC)
    s+=label('OPN_REPLY_COPY')+guard()
    s+=put(SOURCE,4410)+f'@{WORDS}\nD=M\n@4410\nD=D+A\n@{STOP}\nM=D\n(OPN_COPY)\n@{SOURCE}\nD=M\n@{STOP}\nD=D-M\n@OPN_PADDING\nD;JEQ\n@{DEST}\nD=M\n@{END}\nD=D-M\n@{FAIL}\nD;JGE\n@{SOURCE}\nA=M\nD=M\n@{DEST}\nA=M\n(OPN_STAGE_WRITE)\nM=D\n@{SOURCE}\nM=M+1\n@{DEST}\nM=M+1\n'+jump('OPN_COPY')
    s+=label('OPN_PADDING')+f'@{SOURCE}\nD=M\n@4440\nD=D-A\n@OPN_REPLY_DONE\nD;JEQ\n@{SOURCE}\nA=M\nD=M\n@{FAIL}\nD;JNE\n@{SOURCE}\nM=M+1\n'+jump('OPN_PADDING')+label('OPN_REPLY_DONE')
    return s
def transport():
    p=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text();s=ret(p[p.index('// Scrub any previous reply'):p.index('@11\nM=1\n')],'OPN_TX_')
    a='@3\nD=A\n@26304\nM=D\n@26305';s=replace_once(s,a,response_checks()+a)
    s=replace_once(s,'@1024\nD=A\n@4501\nM=D\n',clear(4501,4512))
    old='@4501\nMD=M-1\n@OPN_TX_WAIT_REPLY\nD;JGT\n@'+FAIL+'\n0;JMP\n'
    s=replace_once(s,old,'@4501\nMD=M+1\n@OPN_TX_WAIT_REPLY\nD;JNE\n@4512\nMD=M+1\n@256\nD=D-A\n@OPN_TX_WAIT_REPLY\nD;JLT\n'+jump(FAIL))
    return label('OPN_TX_BEGIN')+s+label('OPN_TX_END')
def finish():
    s=buffers('OPN_CLEAR')+guard()+f'@{OP}\nD=M-1\n@OPN_NEXT\nD;JEQ\n'+check_ne(OP,2,FAIL)+branch_equal(DEST,END,FAIL)
    # Only after validated and ACKed commit reply can the native import run.
    s+=put(PHASE,3)+f'@{END}\nD=M\n@5500\nD=D-A\n@3787\nM=D\n'+put(3786,1)+jump('OFFICE_IMPORT')
    s+=label('OPN_NEXT')+move([NEXT],[OFF])+f'@{OFF}\nD=M\n@{TOTAL}\nD=D-M\n@OPN_VERIFY\nD;JEQ\n@{FAIL}\nD;JGT\n'+jump('OPN_BUILD')
    s+=label('OPN_VERIFY')+branch_equal(DEST,END,FAIL)
    # Original typed state scratch must be zero, not arbitrary guest memory.
    s+=put(SOURCE,5500)+label('OPN_SCRATCH')+f'@{SOURCE}\nA=M\nD=M\n@{FAIL}\nD;JNE\n@{SOURCE}\nMD=M+1\n@5570\nD=D-A\n@OPN_SCRATCH\nD;JLT\n'
    f=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text()
    crc=f[f.index('(CRC_INIT)'):].replace('@4380\n','@5500\n').replace('@4440\nD=D-A\n','@'+str(END)+'\nD=D-M\n').replace('(CRC_COMPARE_WORD)\n','(CRC_COMPARE_WORD)\n',1)
    # First enter comparison with pointer to the two received expected CRC words.
    marker='// The reflected final CRC'
    pos=crc.index(marker);crc=crc[:pos]+put(4505,CRC.start)+crc[pos:];crc=crc.replace('@4442\n','@'+str(CRC.stop)+'\n')
    s+=ret(crc,'OPN_STATE_')+label('OPN_CRC_VERIFIED')+put(PHASE,2)+put(OP,2)+jump('OPN_BUILD')
    s+=label('OPN_IMPORT_DONE')+check_ne(3788,1,FAIL)+check_ne(3786,0,FAIL)
    # Check mode unchanged and bank toggled relative to the initial flags.
    s+=f'@{FLAGS}\nD=M\n@4\nD=D&A\n@OPN_OLD0\nD;JEQ\n'+check_ne(2806,0,FAIL)+jump('OPN_BANK_CHANGED')+label('OPN_OLD0')+check_ne(2806,1,FAIL)
    s+=label('OPN_BANK_CHANGED')+f'@{FLAGS}\nD=M\n@3\nD=D&A\n@2805\nD=D-M\n@{FAIL}\nD;JNE\n'
    s+=put(SOURCE,5500)+label('OPN_SCRUB_READ')+f'@{SOURCE}\nA=M\n(OPN_SCRUB_WORD)\nD=M\n@{FAIL}\nD;JNE\n@{SOURCE}\nMD=M+1\n@5649\nD=D-A\n@OPN_SCRUB_READ\nD;JLT\n'
    s+=label('OPN_SCRUB_DONE')+clear(*range(OP,3852),*range(3800,3804))+put(STATUS,1)+put(PHASE,4)+jump('OPN_SUCCESS')
    s+=label(FAIL)+put(26304,4)+stage('OPN_FAIL_STAGE')+buffers('OPN_FAIL_CLEAR')+clear(3786,3787,*range(OP,3852),*range(3800,3804))+put(STATUS,2)
    # After the import has started a failed verification is not proof that
    # the old bank is still active. Report uncertain rather than unchanged.
    s+='@'+str(PHASE)+'\nD=M-1\nD=D-1\nD=D-1\n@OPN_FAIL_STATUS\nD;JLT\n'+put(STATUS,4)+label('OPN_FAIL_STATUS')+clear(PHASE)+jump('OPN_STOP')
    s+=label('OPN_BUSY')+put(STATUS,3)+jump('OPN_STOP')
    return s+label('OPN_SUCCESS')+jump('OPN_SUCCESS')+label('OPN_STOP')+jump('OPN_STOP')
def source():
    s=office();i=s.index('(OFFICE_IMPORT)\n')
    s=s[:i]+s[i:].replace('@RETURN\n0;JMP\n','@OPN_IMPORT_DONE\n0;JMP\n')
    return s+entry()+builder()+transport()+finish()
