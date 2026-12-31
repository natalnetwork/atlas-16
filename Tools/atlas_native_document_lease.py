"""Opt-in cold native snapshot lease, no guest entry or physical ACK path.
The real authenticated HPS provider is still an explicit fixture.
"""
from pathlib import Path
from atlas_native_document_cold import source as cold_source
from atlas_native_writer_gate import token,context,RESULT,OWN,MODE,BANK,TRAP,PAGE
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,put
from atlas_dos_owner import ACTIVE,HIGH
from build_atlas_os_overlay_candidate import SELECTOR
ROOT=Path(__file__).resolve().parents[1]
BASE='c33598c1555e573907bc5626c81a7e6ec7259619f2bf05526d6cb17c23cd2873'
VLO,VHI,VOWNER,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI=range(3764,3773)
FREEZE,LOW,HIGHWORD,MARK=3732,3733,3734,3738
PAGE5=5;FAIL='DOC_LEASE_FAIL'

def page_token():return token().replace(check_ne(SELECTOR,PAGE,TRAP),check_ne(SELECTOR,PAGE5,TRAP))
def phase(tag):return context(tag)+branch_equal(ACTIVE,OWN,TRAP)+branch_equal(2805,MODE,TRAP)+branch_equal(2806,BANK,TRAP)

def transform(h,c,p5,p6):
    # Extend only this opt-in identity profile. At cold boot and normal
    # owner revoke retire old counter; the existing owner HIGH cannot
    # reuse a prior owner before an entirely new authenticated boot.
    boot=clear(FREEZE,LOW,HIGHWORD,*range(MARK,3756),VLO,VHI,VOWNER,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI)
    h=replace_once(h,label('DOS1D_COLD_DONE'),label('DOC_LEASE_COLD_INIT')+boot+label('DOS1D_COLD_DONE'))
    revoke=label('DOS_OWNER_REVOKE')
    c=replace_once(c,revoke,revoke+nonzero([FREEZE,MARK,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI],'DOC_LEASE_REVOKE_BLOCK')+clear(VLO,VHI,VOWNER))
    c+=label('DOC_LEASE_REVOKE_BLOCK')+clear(MARK,ACTIVE)+jump(TRAP)
    # Successful exact code proof enters the second checked cold overlay.
    tail=branch_equal(2806,BANK,TRAP)+jump('WRITER_GATE_RETURN')
    p6=replace_once(p6,tail,branch_equal(2806,BANK,TRAP)+f'@{RESULT}\nD=M\n@WRITER_GATE_RETURN\nD;JEQ\n'+jump('DOC_LEASE_ENTRY'))
    p6+=label('DOC_LEASE_RESUME')+token()+context('LEASE_RESUME')+jump('WRITER_GATE_RETURN')
    p5+=label('DOC_LEASE_ENTRY')+page_token()+phase('LEASE_START')
    p5+=nonzero([FREEZE,LOW,HIGHWORD,MARK,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI],TRAP)
    p5+=f'@{VOWNER}\nD=M\n@DOC_LEASE_OLD_OWNER\nD;JNE\n'+nonzero([VLO,VHI],TRAP)+move([ACTIVE],[VOWNER])+jump('DOC_LEASE_INCREMENT')
    p5+=label('DOC_LEASE_OLD_OWNER')+branch_equal(VOWNER,ACTIVE,TRAP)+label('DOC_LEASE_INCREMENT')
    # Never wrap; retain all ones on exhaustion. No caller-supplied version.
    p5+=f'@{VLO}\nD=M+1\n@DOC_LEASE_LOW_INC\nD;JNE\n@{VHI}\nD=M+1\n@{TRAP}\nD;JEQ\n@{VHI}\nM=M+1\n'+label('DOC_LEASE_LOW_INC')+f'@{VLO}\nM=M+1\n'+move([VLO,VHI],[LOW,HIGHWORD])+put(FREEZE,1)+jump('DOC_SNAPSHOT')
    p5+=cold_source((ROOT/'Software/os/native_document_snapshot_candidate.asm').read_text()).replace('@DONE\n','@DOC_LEASE_CAPTURE_RETURN\n')
    p5+=label('DOC_LEASE_CAPTURE_RETURN')+f'@{MARK}\nD=M-1\n@DOC_LEASE_CAPTURE_BAD\nD;JNE\n'+page_token().replace('@'+TRAP+'\n','@'+FAIL+'\n')+phase('LEASE_READY').replace('@'+TRAP+'\n','@'+FAIL+'\n')
    # The source marker stays valid only while this exclusive gate owns
    # the scheduler. No return to KEY_POLL or ordinary VM while waiting.
    p5+=label('DOC_LEASE_WAIT')+f'@{ACK}\nD=M\n@DOC_LEASE_ACK\nD;JNE\n@{POLLO}\nMD=M+1\n@DOC_LEASE_WAIT\nD;JNE\n@{POLHI}\nMD=M+1\n@256\nD=D-A\n@DOC_LEASE_WAIT\nD;JLT\n'+jump(FAIL)
    p5+=label('DOC_LEASE_ACK')+check_ne(ACK,1,FAIL)+check_ne(MARK,1,FAIL)+check_ne(FREEZE,1,FAIL)
    p5+=page_token().replace('@'+TRAP+'\n','@'+FAIL+'\n')+phase('LEASE_ACK').replace('@'+TRAP+'\n','@'+FAIL+'\n')
    for a,b in ((ACKLO,LOW),(ACKHI,HIGHWORD),(ACKOWNER,OWN),(VLO,LOW),(VHI,HIGHWORD),(3740,OWN),(3741,LOW),(3742,HIGHWORD),(3743,MODE),(3744,BANK)):
        p5+=branch_equal(a,b,FAIL)
    p5+=put(RESULT,1)+jump('DOC_LEASE_SCRUB')
    p5+=label(FAIL)+put(RESULT,2)+jump('DOC_LEASE_SCRUB')
    p5+=label('DOC_LEASE_CAPTURE_BAD')+clear(RESULT)+jump('DOC_LEASE_SCRUB')
    # Withdraw ready before touching bytes. No live snapshot crosses back
    # into modal/LOAD/BASIC staging. A timeout/release mismatch fail-stops.
    p5+=label('DOC_LEASE_SCRUB')+clear(MARK)+put(3751,5500)+label('DOC_LEASE_ZERO')+'@3751\nA=M\nM=0\n@3751\nMD=M+1\n@6012\nD=D-A\n@DOC_LEASE_ZERO\nD;JLT\n'
    p5+=put(3751,5500)+label('DOC_LEASE_VERIFY_ZERO')+'@3751\nA=M\nD=M\n@'+TRAP+'\nD;JNE\n@3751\nMD=M+1\n@6012\nD=D-A\n@DOC_LEASE_VERIFY_ZERO\nD;JLT\n'
    p5+=clear(FREEZE,LOW,HIGHWORD,*range(MARK,3756),ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI)+label('DOC_LEASE_SCRUBBED')
    p5+=f'@{RESULT}\nD=M\n@1\nD=D-A\n@{TRAP}\nD;JGT\n'+jump('DOC_LEASE_RESUME')
    return h,c,p5,p6
