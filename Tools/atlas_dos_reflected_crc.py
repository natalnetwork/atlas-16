"""DOS2l optional native reflected-CRC driver for the DOS2k private gate.

The prior software-only path remains exactly present. Candidate-only
aperture 0x66c8..0x66cf, no production allocation. Fixed call paths;
software fallback is allowed only after a successful explicit drain.
"""
from atlas_dos_metadata import label,jump,move,check_ne,branch_equal,replace_once
from atlas_modal_alert_link import put
from atlas_dos_write_gate import TRAP as FILE_TRAP,FAIL as FILE_FAIL

BASE='36085093ce8c2d82c814d37d6644e599ccfa1dd01d8787c1e789f3c92f1b0ccf'
CAP,CTRL,STATUS,WORD,LOW,HIGH=range(26312,26318)
# Reuse CRC scratch already scrubbed on every DOS2k phase exit. 4514/15
# (checked CHUNK end) remain untouched.
PTR,LEFT,EXPECTED,POLL,BUSY,OBS,OUTLO,OUTHI,MODE=range(4500,4509)
SOFT_REQ='DOS2L_REQUEST_SOFT';SOFT_REPLY='DOS2L_REPLY_SOFT'
DRIVER='DOS2L_CRC_DRIVER';RECOVER='DOS2L_CRC_RECOVER';TRAP='DOS2L_CRC_TRAP'

def is_cap(fail):
    # 0xc3f2 is a full 16-bit value, not a Hack A-literal.
    return f'@15373\nD=!A\n@{CAP}\nD=D-M\n@{fail}\nD;JNE\n'

def driver():
    s=label(DRIVER)+f'@{MODE}\nD=M-1\n@DOS2L_CRC_REQ_SETUP\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'
    s+=put(PTR,4380)+put(LEFT,60)+put(EXPECTED,33)+jump('DOS2L_CRC_CAP')
    s+=label('DOS2L_CRC_REQ_SETUP')+put(PTR,4096)+put(LEFT,280)+put(EXPECTED,17)
    # Missing or different capability: no accelerator writes at all.
    s+=label('DOS2L_CRC_CAP')+is_cap('DOS2L_CRC_FALLBACK')
    # For recognized capability, prove a clean session before starting.
    s+=put(CTRL,0)+check_ne(STATUS,0,TRAP)+is_cap(TRAP)+move([MODE],[CTRL])+branch_equal(STATUS,EXPECTED,RECOVER)
    s+=label('DOS2L_CRC_NEXT')+branch_equal(STATUS,EXPECTED,RECOVER)
    s+=f'@{PTR}\nA=M\nD=M\n@{WORD}\nM=D\n'+label('DOS2L_CRC_PUSHED')
    # Exactly one word accepted; next expected packed count increases
    # by 128 even when bit15 is set. Compare equality, never signed range.
    s+=f'@{EXPECTED}\nD=M\n@128\nD=D+A\n@{EXPECTED}\nM=D\nD=D+1\n@{BUSY}\nM=D\n@{LEFT}\nMD=M-1\n@DOS2L_CRC_POLL_INIT\nD;JGT\n@{EXPECTED}\nM=M+1\nM=M+1\nM=M+1\n'
    s+=label('DOS2L_CRC_POLL_INIT')+put(POLL,64)+label('DOS2L_CRC_POLL')+move([STATUS],[OBS])
    s+=f'@{OBS}\nD=M\n@{EXPECTED}\nD=D-M\n@DOS2L_CRC_READY\nD;JEQ\n'+branch_equal(OBS,BUSY,RECOVER)
    s+=f'@{POLL}\nMD=M-1\n@DOS2L_CRC_POLL\nD;JGT\n'+jump(RECOVER)
    s+=label('DOS2L_CRC_READY')+f'@{LEFT}\nD=M\n@DOS2L_CRC_DONE\nD;JEQ\n@{PTR}\nM=M+1\n'+jump('DOS2L_CRC_NEXT')
    s+=label('DOS2L_CRC_DONE')+move([LOW,HIGH],[OUTLO,OUTHI])+branch_equal(STATUS,EXPECTED,RECOVER)+put(CTRL,0)+check_ne(STATUS,0,TRAP)+is_cap(TRAP)
    # No hardware session remains owned while a file request is made or
    # reply ACKed. Request CRC is emitted; host independently verifies.
    s+=f'@{MODE}\nD=M-1\n@DOS2L_CRC_REQUEST_RESULT\nD;JEQ\nD=D-1\n@{TRAP}\nD;JNE\n'
    # Reply hardware mismatch may be a corrupted reply or faulty engine.
    # Recompute in independent software; only exact verified data ACKs.
    s+=branch_equal(OUTLO,4440,'DOS2L_CRC_FALLBACK')+branch_equal(OUTHI,4441,'DOS2L_CRC_FALLBACK')+jump('DOS2K_RESPONSE_SEMANTIC')
    s+=label('DOS2L_CRC_REQUEST_RESULT')+move([OUTLO,OUTHI],[4376,4377])+jump('DOS2K_TRANSPORT')
    s+=label(RECOVER)+put(CTRL,0)+check_ne(STATUS,0,TRAP)+is_cap(TRAP)+jump('DOS2L_CRC_FALLBACK')
    s+=label('DOS2L_CRC_FALLBACK')+f'@{MODE}\nD=M-1\n@{SOFT_REQ}\nD;JEQ\nD=D-1\n@{SOFT_REPLY}\nD;JEQ\n'+jump(TRAP)
    # Cannot prove CRC session idle: fail-stop and keep private phase.
    # In reply path cancel claimed endpoint first. No exposed status1
    # or automatic retry; real supervisor must drain/reconcile.
    s+=label(TRAP)+f'@{MODE}\nD=M\n@2\nD=D-A\n@{FILE_TRAP}\nD;JNE\n'+put(26304,4)+jump(FILE_TRAP)
    return s+label('DOS2L_CRC_END')+jump(FILE_TRAP)

def transform(page):
    # Labels and all software bit operations retained. Normal cold owner
    # ROM is bit-identical when this optional profile is not selected.
    page=replace_once(page,label('DOS2K_REQUEST_CRC'),label('DOS2K_REQUEST_CRC')+put(MODE,1)+jump(DRIVER)+label(SOFT_REQ))
    page=replace_once(page,label('DOS2K_CRC_INIT'),label('DOS2K_CRC_INIT')+put(MODE,2)+jump(DRIVER)+label(SOFT_REPLY))
    return page+driver()
