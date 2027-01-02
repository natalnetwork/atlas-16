"""Isolated native ADC1 v2 loop over real guest AFSB MMIO.
Uses OfficeRoundTripN1 freeze/sender and existing retired port/CRC routines.
Fixture-only local addresses, no production ROM/authority allocation.
"""
from pathlib import Path
from atlas_native_office_combined import source as office
from atlas_native_document_sender import retag
from atlas_dos_write_gate import request_crc,clear_span,required_nonzero
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import put,nonzero
ROOT=Path(__file__).resolve().parents[1]
CONT,STATUS,OP,OFF,FLAGS,TOTAL,VLO,VHI,SESSION,FREEZE,PROFILE,NEXT=range(3808,3820)
ECHO=range(3820,3826);DIGEST=range(3826,3842);RECEIPT=range(3842,3848)
KIND_LEN,FILE_LEN=3848,3849
FAIL='OFFW_FAIL'

def compare_many(pairs):return ''.join(branch_equal(a,b,FAIL) for a,b in pairs)
def ret(s,prefix):return retag(s,prefix).replace('DOCW_FAIL',FAIL)
def dispatch(stage,target):return put(CONT,stage)+jump(target)
def clean(tag):
    return clear_span(4096,4378,tag+'_REQ')+clear_span(4380,4442,tag+'_RSP')+clear(*range(4500,4520))
def twice(a,b):return f'@{a}\nD=M\nD=D+M\n@{b}\nM=D\n'
def flags():
    return '@2806\nD=M\nD=D+M\n@2806\nD=D+M\nD=D+M\n@2805\nD=D+M\n@'+str(FLAGS)+'\nM=D\n'

def entry():
    s=label('OFFW_ENTRY')+check_ne(CONT,0,FAIL)+clear(STATUS)+clear(*range(OP,3852))+dispatch(1,'OFFICE_FREEZE')
    s+=label('OFFW_RETURN')+f'@{CONT}\nD=M\n@RETURN\nD;JEQ\n@1\nD=D-A\n@OFFW_FROZEN\nD;JEQ\nD=D-1\n@OFFW_BEGUN\nD;JEQ\nD=D-1\n@OFFW_CHUNK\nD;JEQ\nD=D-1\n@OFFW_ACKED\nD;JEQ\nD=D-1\n@OFFW_THAWED\nD;JEQ\n'+jump(FAIL)
    s+=label('OFFW_FROZEN')+check_ne(3781,1,FAIL)+check_ne(3738,1,FAIL)+check_ne(3780,1,FAIL)+check_ne(3732,1,FAIL)
    s+=move([3733,3734,3774,3774,3782],[VLO,VHI,SESSION,FREEZE,PROFILE])+twice(3785,TOTAL)+flags()
    s+=label('OFFW_ECHO_BEGIN')+check_ne(26320,1,FAIL)+branch_equal(26321,3610,FAIL)+move(range(26322,26328),ECHO)
    s+=compare_many(zip(range(26322,26328),ECHO))+check_ne(26320,1,FAIL)+branch_equal(26321,3610,FAIL)+label('OFFW_ECHO_END')
    s+=required_nonzero(range(3820,3824),FAIL)+required_nonzero(range(3824,3826),FAIL)
    # Typed file kind/length determined only by the trusted shape ordinal.
    s+=f'@{PROFILE}\nD=M-1\n@OFFW_SHEET\nD;JEQ\nD=D-1\n@OFFW_DB1\nD;JEQ\nD=D-1\n@{FAIL}\nD;JNE\n'+put(KIND_LEN,515)+put(FILE_LEN,26)+jump('OFFW_PROFILE_OK')
    s+=label('OFFW_DB1')+put(KIND_LEN,514)+put(FILE_LEN,26)+jump('OFFW_PROFILE_OK')
    s+=label('OFFW_SHEET')+put(KIND_LEN,257)+put(FILE_LEN,62)+label('OFFW_PROFILE_OK')
    s+=put(3760,1)+move([SESSION],[3761])+dispatch(2,'OFFICE_SEND')
    s+=label('OFFW_BEGUN')+check_ne(3764,0,FAIL)+check_ne(3765,1,FAIL)+check_ne(3767,0,FAIL)+check_ne(3776,0,FAIL)+jump('OFFW_NEXT')
    s+=label('OFFW_NEXT')+put(3760,2)+dispatch(3,'OFFICE_SEND')
    s+=label('OFFW_CHUNK')+check_ne(3764,0,FAIL)+check_ne(3765,1,FAIL)+required_nonzero([3776],FAIL)
    s+=twice(3767,OFF)+f'@3776\nD=M\nD=D+M\n@{OFF}\nD=D+M\n@{NEXT}\nM=D\n'+put(OP,1)+jump('OFFW_BUILD')
    return s

def builder():
    s=label('OFFW_BUILD')+clear_span(4096,4378,'OFFW_ZERO_REQ')+put(4096,17473)+put(4097,12611)
    s+=f'@{OP}\nD=M-1\n@OFFW_BLOCK\nD;JEQ\n'+check_ne(OP,2,FAIL)+put(4098,514)+jump('OFFW_HEADER')
    s+=label('OFFW_BLOCK')+put(4098,258)+label('OFFW_HEADER')
    s+=move([FLAGS,*ECHO,3610,TOTAL,VLO,VHI,OFF],range(4099,4111))
    s+=move([SESSION,FREEZE,PROFILE],[4112,4113,4114])
    s+=f'@{OP}\nD=M-1\n@OFFW_COPY_SETUP\nD;JEQ\n'+branch_equal(OFF,TOTAL,FAIL)+jump('OFFW_CRC')
    s+=label('OFFW_COPY_SETUP')+check_ne(3780,1,FAIL)+check_ne(3732,1,FAIL)+required_nonzero([3776],FAIL)+put(4517,6012)+put(4518,4120)
    s+=label('OFFW_COPY')+'@4517\nA=M\nD=M\n@4518\nA=M\nM=D\n@4517\nM=M+1\n@4518\nMD=M+1\n@4376\nD=D-A\n@OFFW_COPY\nD;JLT\n'
    return s+label('OFFW_CRC')+ret(request_crc(),'OFFW_REQ_')

def response_checks(mutation):
    receipt=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text();crc=receipt[receipt.index('(CRC_INIT)'):]
    s=ret(crc,'OFFW_RSP_')+check_ne(4380,17473,FAIL)+check_ne(4381,12626,FAIL)+branch_equal(4382,4098,FAIL)+check_ne(4383,0,FAIL)
    s+=compare_many(zip(range(4384,4391),range(4100,4107)))
    s+=compare_many(((4392,VLO),(4393,VHI),(4396,TOTAL),(4420,SESSION),(4421,FREEZE)))+check_ne(4395,0,FAIL)+check_ne(4397,0,FAIL)+nonzero(range(4424,4440),FAIL)
    if mutation!='drop-offset':s+=branch_equal(4394,NEXT,FAIL)
    s+=f'@{OP}\nD=M-1\n@OFFW_RSP_BLOCK\nD;JEQ\n'+check_ne(OP,2,FAIL)+put(4500,3)+jump('OFFW_PHASE')
    s+=label('OFFW_RSP_BLOCK')+f'@{NEXT}\nD=M\n@{TOTAL}\nD=D-M\n@OFFW_RSP_LAST\nD;JEQ\n@{FAIL}\nD;JGT\n'+put(4500,1)+jump('OFFW_PHASE')+label('OFFW_RSP_LAST')+put(4500,2)
    s+=label('OFFW_PHASE')+f'@{FLAGS}\nD=M\n@4501\nM=D\n'+'@4501\nMD=D+M\n'*8+'@4500\nD=D+M\n@4391\nD=D-M\n@'+FAIL+'\nD;JNE\n'
    s+=f'@{OFF}\nD=M\n@OFFW_RECEIPT_FIRST\nD;JEQ\n'+compare_many(zip(range(4398,4404),RECEIPT))+jump('OFFW_RSP_CONTENT')
    s+=label('OFFW_RECEIPT_FIRST')+check_ne(4403,0,FAIL)+f'@4402\nD=M\n@{FAIL}\nD;JLT\n@2\nD=D-A\n@{FAIL}\nD;JLT\n'+move(range(4398,4404),RECEIPT)
    s+=label('OFFW_RSP_CONTENT')+'@4500\nD=M-1\n@OFFW_RSP_PARTIAL\nD;JEQ\n'+branch_equal(4422,KIND_LEN,FAIL)+branch_equal(4423,FILE_LEN,FAIL)
    s+=f'@{OP}\nD=M-1\n@OFFW_RSP_SEAL\nD;JEQ\n'
    if mutation!='drop-release-digest':s+=compare_many(zip(range(4404,4420),DIGEST))
    s+=jump('OFFW_RSP_VERIFIED')+label('OFFW_RSP_SEAL')+required_nonzero(range(4404,4420),FAIL)+move(range(4404,4420),DIGEST)+jump('OFFW_RSP_VERIFIED')
    s+=label('OFFW_RSP_PARTIAL')+branch_equal(4422,PROFILE,FAIL)+check_ne(4423,0,FAIL)+nonzero(range(4404,4420),FAIL)+label('OFFW_RSP_VERIFIED')
    return s

def transport(mutation):
    p=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text()
    s=ret(p[p.index('// Scrub any previous reply'):p.index('@11\nM=1\n')],'OFFW_TX_')
    a='@3\nD=A\n@26304\nM=D\n@26305'
    s=replace_once(s,a,response_checks(mutation)+a)
    s=replace_once(s,'@1024\nD=A\n@4501\nM=D\n',clear(4501,4512))
    old='@4501\nMD=M-1\n@OFFW_TX_WAIT_REPLY\nD;JGT\n@'+FAIL+'\n0;JMP\n'
    s=replace_once(s,old,'@4501\nMD=M+1\n@OFFW_TX_WAIT_REPLY\nD;JNE\n@4512\nMD=M+1\n@256\nD=D-A\n@OFFW_TX_WAIT_REPLY\nD;JLT\n'+jump(FAIL))
    return label('OFFW_TX_BEGIN')+s+label('OFFW_TX_END')

def finish(mutation=None):
    s=clean('OFFW_CLEAN')+f'@{OP}\nD=M-1\n@OFFW_ACK\nD;JEQ\n'+check_ne(OP,2,FAIL)+clear(*range(OP,3852))+clear(CONT)+put(STATUS,1)+jump('OFFW_SUCCESS')
    s+=label('OFFW_ACK')+move([3767,3776],[3762,3763])+put(3760,3)+dispatch(4,'OFFICE_SEND')
    s+=label('OFFW_ACKED')+check_ne(3776,0,FAIL)+f'@3764\nD=M\n@OFFW_NEXT\nD;JEQ\n'+check_ne(3764,3,FAIL)+check_ne(3765,2,FAIL)+branch_equal(3767,3785,FAIL)+dispatch(5,'OFFICE_THAW')
    s+=label('OFFW_THAWED')+check_ne(3781,1,FAIL)+check_ne(3780,0,FAIL)+check_ne(3732,0,FAIL)+check_ne(3776,0,FAIL)
    s+=label('OFFW_SCRUB_BEGIN')
    if mutation!='drop-scrub-readback':
        s+=put(3850,5500)+label('OFFW_SCRUB_NEXT')+'@3850\nA=M\n'+label('OFFW_SCRUB_READ')+f'D=M\n@{FAIL}\nD;JNE\n@3850\nMD=M+1\n@6268\nD=D-A\n@OFFW_SCRUB_NEXT\nD;JLT\n'
    else:s+='@3850\nD=A\n'+label('OFFW_SCRUB_READ')+'D=0\n'
    s+=label('OFFW_SCRUB_END')+clear(3850)+put(OP,2)+move([TOTAL,TOTAL],[OFF,NEXT])+jump('OFFW_BUILD')
    s+=label(FAIL)+put(26304,4)+clear(3776,3738)+clear_span(5500,6268,'OFFW_FAIL_SOURCE')+clean('OFFW_FAIL_CLEAN')+clear(*range(OP,3852))+put(STATUS,2)+jump('OFFW_STOP')
    return s+label('OFFW_STOP')+jump('OFFW_STOP')+label('OFFW_SUCCESS')+jump('OFFW_SUCCESS')

def source(mutation=None,compact=False):
    # Explicit continuation only for the isolated synchronous wrapper.
    base=office().replace('@RETURN\n0;JMP\n','@OFFW_RETURN\n0;JMP\n')
    result=base+entry()+builder()+transport(mutation)+finish(mutation)
    if compact:
        # Max stored model: 149 words. Keep one guard word and place the
        # 256-word chunk in the remaining part of the original cold stage.
        # Do not change the captured projection or import/scrub boundaries.
        for first,last,n in [('OFFICE_SLICE','SLICE_DONE',2),('SEND_SCRUB','SEND_DONE',1),('OFFW_COPY_SETUP','OFFW_CRC',1)]:
            a=result.index('('+first+')');b=result.index('('+last+')',a)
            piece=result[a:b];assert piece.count('@6012\n')==n
            result=result[:a]+piece.replace('@6012\n','@5650\n').replace('@6268\n','@5906\n')+result[b:]
        a=result.index('(OFFW_SCRUB_BEGIN)');result=result[:a]+result[a:].replace('@6268\n','@6012\n')
    return result
