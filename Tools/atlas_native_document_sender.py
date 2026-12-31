"""Opt-in native ADC1/ADR1 sender on the existing retired AFSB port.
Cold snapshot gate only. No raw guest addresses or filename; the host
scope witness/board wiring is a separate explicitly pinned profile.
"""
from pathlib import Path
import re
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,put
from atlas_dos_write_gate import request_crc,clear_span,required_nonzero
from atlas_native_document_lease import page_token,phase,FREEZE,LOW,HIGHWORD,MARK,ACK,ACKLO,ACKHI,ACKOWNER
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK,TRAP
ROOT=Path(__file__).resolve().parents[1]
BASE='d2274c9a6d4cc7faabbe1429973f489a27891f7cef65b66194126542fbfffc7c'
OP,OFF,FLAGS,LENGTH,VLO,VHI=range(3773,3779)
ECHO_WORDS=range(3779,3785);DIGEST=range(3785,3801);RECEIPT=range(3801,3807)
SCRATCH=range(OP,3807);ECHO=26320;FAIL='DOCW_FAIL';PREFAIL='DOCW_PREFAIL'

def retag(s,prefix):
    labels=re.findall(r'(?m)^\(([A-Z0-9_]+)\)$',s)
    for name in sorted(set(labels),key=len,reverse=True):s=re.sub(r'\b'+name+r'\b',prefix+name,s)
    return re.sub(r'\bFAIL\b',FAIL,s)

def start():
    s=label('DOCW_START')+page_token()+phase('WIRE_START')+check_ne(MARK,1,PREFAIL)+check_ne(FREEZE,1,PREFAIL)+nonzero(SCRATCH,PREFAIL)
    s+=move([3739,LOW,HIGHWORD],[LENGTH,VLO,VHI])+f'@{BANK}\nD=M\nD=D+M\nD=D+M\nD=D+M\n@{MODE}\nD=D+M\n@{FLAGS}\nM=D\n'
    s+=label('DOCW_ECHO_BEGIN')+check_ne(ECHO,1,PREFAIL)+branch_equal(ECHO+1,OWN,PREFAIL)+move(range(ECHO+2,ECHO+8),ECHO_WORDS)
    s+=''.join(branch_equal(a,b,PREFAIL) for a,b in zip(range(ECHO+2,ECHO+8),ECHO_WORDS))+check_ne(ECHO,1,PREFAIL)+branch_equal(ECHO+1,OWN,PREFAIL)+label('DOCW_ECHO_END')
    s+=required_nonzero(range(3779,3783),PREFAIL)+required_nonzero(range(3783,3785),PREFAIL)+put(OP,1)+clear(OFF)+jump('DOCW_BUILD')
    return s

def builder():
    s=label('DOCW_BUILD')+page_token()+phase('WIRE_BUILD')
    # Full fixed frame: zero reserved, payload and CRC first. Current
    # source is still immutable for op1; after scrub op2 is all zero.
    s+=clear_span(4096,4378,'DOCW_ZERO_REQ')+put(4096,17473)+put(4097,12611)
    s+=f'@{OP}\nD=M-1\n@DOCW_HEADER_BLOCK\nD;JEQ\nD=D-1\n@{FAIL}\nD;JNE\n'+put(4098,513)+jump('DOCW_HEADER_COMMON')+label('DOCW_HEADER_BLOCK')+put(4098,257)+label('DOCW_HEADER_COMMON')
    s+=move([FLAGS,*ECHO_WORDS,OWN,LENGTH,VLO,VHI,OFF],range(4099,4111))
    s+=f'@{OP}\nD=M-1\n@DOCW_COPY_SETUP\nD;JEQ\n'+check_ne(OFF,1024,FAIL)+jump('DOCW_CRC')
    s+=label('DOCW_COPY_SETUP')+check_ne(MARK,1,FAIL)+check_ne(FREEZE,1,FAIL)+branch_equal(VLO,LOW,FAIL)+branch_equal(VHI,HIGHWORD,FAIL)
    s+=f'@{OFF}\nD=M\n@DOCW_COPY_FIRST\nD;JEQ\n'+check_ne(OFF,512,FAIL)+put(4517,5756)+jump('DOCW_COPY_INIT')+label('DOCW_COPY_FIRST')+put(4517,5500)+label('DOCW_COPY_INIT')+put(4518,4120)
    s+=label('DOCW_COPY')+'@4517\nA=M\nD=M\n@4518\nA=M\nM=D\n@4517\nM=M+1\n@4518\nMD=M+1\n@4376\nD=D-A\n@DOCW_COPY\nD;JLT\n'
    s+=label('DOCW_CRC')+retag(request_crc(),'DOCW_REQ_')
    return s

def response_checks():
    # CRC of all 120 response body bytes before evaluating semantic fields.
    receipt=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text();crc=receipt[receipt.index('(CRC_INIT)'):]
    s=retag(crc,'DOCW_RSP_')+check_ne(4380,17473,FAIL)+check_ne(4381,12626,FAIL)+branch_equal(4382,4098,FAIL)+check_ne(4383,0,FAIL)
    s+=''.join(branch_equal(a,b,FAIL) for a,b in zip(range(4384,4391),range(4100,4107)))
    s+=branch_equal(4392,VLO,FAIL)+branch_equal(4393,VHI,FAIL)+branch_equal(4396,LENGTH,FAIL)+check_ne(4397,0,FAIL)+check_ne(4395,0,FAIL)+nonzero(range(4420,4440),FAIL)
    # Reply word11 holds stage and flags. Exact phase follows exact offset.
    s+=f'@{OFF}\nD=M\n@DOCW_RSP_FIRST\nD;JEQ\n@512\nD=D-A\n@DOCW_RSP_SECOND\nD;JEQ\n'+check_ne(OFF,1024,FAIL)+check_ne(OP,2,FAIL)+check_ne(4394,1024,FAIL)+put(4500,3)+jump('DOCW_RSP_MATCH')
    s+=label('DOCW_RSP_SECOND')+check_ne(OP,1,FAIL)+check_ne(4394,1024,FAIL)+put(4500,2)+jump('DOCW_RSP_MATCH')
    s+=label('DOCW_RSP_FIRST')+check_ne(OP,1,FAIL)+check_ne(4394,512,FAIL)+put(4500,1)
    s+=label('DOCW_RSP_MATCH')+f'@{FLAGS}\nD=M\n@4501\nM=D\n'+'@4501\nMD=D+M\n'*8+'@4500\nD=D+M\n@4391\nD=D-M\n@'+FAIL+'\nD;JNE\n'
    # Receipt generation/sectors from the trusted host first reply;
    # exact equality for following replies. No host-provided native ID.
    s+=f'@{OFF}\nD=M\n@DOCW_RSP_RECEIPT_FIRST\nD;JEQ\n'+''.join(branch_equal(a,b,FAIL) for a,b in zip(range(4398,4404),RECEIPT))+jump('DOCW_RSP_DIGEST')
    s+=label('DOCW_RSP_RECEIPT_FIRST')+check_ne(4403,0,FAIL)+'@4402\nD=M\n@'+FAIL+'\nD;JLT\n@2\nD=D-A\n@'+FAIL+'\nD;JLT\n'+move(range(4398,4404),RECEIPT)+nonzero(range(4404,4420),FAIL)+jump('DOCW_RSP_VERIFIED')
    s+=label('DOCW_RSP_DIGEST')+f'@{OP}\nD=M-1\n@DOCW_RSP_KEEP_DIGEST\nD;JEQ\n'+''.join(branch_equal(a,b,FAIL) for a,b in zip(range(4404,4420),DIGEST))+jump('DOCW_RSP_VERIFIED')
    s+=label('DOCW_RSP_KEEP_DIGEST')+move(range(4404,4420),DIGEST)+label('DOCW_RSP_VERIFIED')
    return s

def transport():
    probe=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text()
    s=probe[probe.index('// Scrub any previous reply'):probe.index('@11\nM=1\n')]
    s=retag(s,'DOCW_TX_');a='@3\nD=A\n@26304\nM=D\n@26305';s=replace_once(s,a,response_checks()+a)
    # Bound waiting independently of transport reply; this is cold only.
    s=replace_once(s,'@1024\nD=A\n@4501\nM=D\n',clear(4501,4512))
    old='@4501\nMD=M-1\n@DOCW_TX_WAIT_REPLY\nD;JGT\n@'+FAIL+'\n0;JMP\n'
    s=replace_once(s,old,'@4501\nMD=M+1\n@DOCW_TX_WAIT_REPLY\nD;JNE\n@4512\nMD=M+1\n@256\nD=D-A\n@DOCW_TX_WAIT_REPLY\nD;JLT\n'+jump(FAIL))
    return label('DOCW_TRANSPORT_BEGIN')+s+label('DOCW_TRANSPORT_END')

def cleanup():
    return clear_span(4096,4378,'DOCW_CLEAN_REQ')+clear_span(4380,4442,'DOCW_CLEAN_RSP')+clear(*range(4500,4520))

def finish():
    s=cleanup()+f'@{OP}\nD=M-1\n@DOCW_BLOCK_DONE\nD;JEQ\n'+check_ne(OP,2,FAIL)+clear(*SCRATCH)+jump('DOCW_POST_SCRUB')
    s+=label('DOCW_BLOCK_DONE')+f'@{OFF}\nD=M\n@DOCW_FIRST_DONE\nD;JEQ\n'+check_ne(OFF,512,FAIL)+move([VLO,VHI,OWN],[ACKLO,ACKHI,ACKOWNER])+put(ACK,1)+jump('DOC_LEASE_ACK')
    s+=label('DOCW_FIRST_DONE')+put(OFF,512)+jump('DOCW_BUILD')
    s+=label('DOCW_RELEASE')+put(OP,2)+put(OFF,1024)+jump('DOCW_BUILD')
    s+=label(FAIL)+put(26304,4)+label(PREFAIL)+clear(*SCRATCH)+clear_span(4096,4378,'DOCW_FAIL_REQ')+clear_span(4380,4442,'DOCW_FAIL_RSP')+clear(*range(4500,4520))+jump('DOC_LEASE_FAIL')
    return s

def transform(h,p5):
    h=replace_once(h,label('DOC_LEASE_COLD_INIT'),label('DOC_LEASE_COLD_INIT')+clear_span(OP,3807,'DOCW_INIT_ZERO')+clear(4500))
    p5=replace_once(p5,label('DOC_LEASE_WAIT'),jump('DOCW_START')+label('DOC_LEASE_WAIT'))
    a=label('DOC_LEASE_SCRUBBED');p5=replace_once(p5,a,a+f'@{RESULT}\nD=M-1\n@DOCW_RELEASE\nD;JEQ\n'+clear(*SCRATCH)+label('DOCW_POST_SCRUB'))
    p5+=start()+builder()+transport()+finish()
    return h,p5
