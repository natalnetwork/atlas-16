"""Isolated native private sender sequence experiment.

A trusted fixture provides frozen source staging and an independently
monotonic freeze epoch; this code does not establish the actual freeze,
source immutability, boot authority, HPS receipt or production transport.
"""
import struct
from atlas_native_office_identity import expected_image
from atlas_native_office_projection import put,zero,jump,check,equal,move,context
from atlas_native_office_slice import source as slice_source

# Fixture-only words: 3760..3763 op/session/ACK offset/count; 3764 status;
# 3765 phase; 3766 last session; 3767 cursor; 3768 epoch; 3769 owner;
# 3770/71 version; 3772 mode; 3773 state bank; 3774 live freeze epoch;
# 3776 externally visible private ready length. 3738 internal slice marker.
BIND=((3774,3768),(3610,3769),(3733,3770),(3734,3771),(2805,3772),(2806,3773))

def live(tag,mutation):
    s=context(tag).replace('OFFICE_BAD','SEND_REVOKE')
    for a,b in BIND:
        if mutation=='drop-owner' and a==3610:continue
        s+=equal(a,b,'SEND_REVOKE')
    return s

def source(profile,mutation=None):
    raw=expected_image(profile);total=len(raw)//2+64+struct.unpack_from('<H',raw,16)[0]
    s='(OFFICE_SEND)\n@3765\nD=M-1\n@SEND_NOT_ACTIVE\nD;JNE\n'
    s+=live('SEND_PRE',mutation)
    s+='@3760\nD=M-1\n@SEND_BUSY\nD;JEQ\n'
    s+=equal(3761,3766,'SEND_REJECT')
    s+='@3760\nD=M\n@2\nD=D-A\n@SEND_NEXT\nD;JEQ\nD=D-1\n@SEND_ACK\nD;JEQ\nD=D-1\n@SEND_REVOKE\nD;JEQ\n'+jump('SEND_REJECT')
    s+='(SEND_NOT_ACTIVE)\n@3760\nD=M-1\n@SEND_OPEN\nD;JEQ\n@3765\nD=M-1\nD=D-1\n@SEND_COMPLETE\nD;JEQ\nD=D-1\n@SEND_REVOKED\nD;JEQ\n'+jump('SEND_REJECT')
    s+='(SEND_OPEN)\n'+context('SEND_OPEN').replace('OFFICE_BAD','SEND_REJECT')
    for a,b in ((3761,3766),(3774,3768)):
        s+=f'@{a}\nD=M\n@SEND_REJECT\nD;JLE\n'
        if mutation!='drop-epoch' or a!=3774:s+=f'@{b}\nD=D-M\n@SEND_REJECT\nD;JLE\n'
    s+=move(3761,3766)+''.join(move(a,b) for a,b in BIND)+zero([3767])+put(3765,1)+zero([3764])+jump('SEND_SCRUB')
    s+='(SEND_NEXT)\n@3776\nD=M\n@SEND_BUSY\nD;JNE\n'+move(3767,3739)+jump('OFFICE_SLICE')
    s+=slice_source(profile)+'(SLICE_DONE)\n'
    if mutation!='drop-post':s+=live('SEND_POST',mutation)
    s+=check(3738,1,'SEND_REVOKE')+zero([3764])+move(3740,3776)+jump('SEND_DONE')
    s+='(SEND_ACK)\n@3776\nD=M\n@SEND_REJECT\nD;JEQ\n'
    if mutation!='drop-ack-offset':s+=equal(3762,3767,'SEND_REJECT')
    s+=equal(3763,3776,'SEND_REJECT')+'@3776\nD=M\n@3767\nMD=D+M\n@'+str(total)+'\nD=D-A\n@SEND_ACK_LAST\nD;JEQ\n@SEND_REVOKE\nD;JGT\n'+zero([3764])+jump('SEND_SCRUB')
    s+='(SEND_ACK_LAST)\n'+put(3765,2)+put(3764,3)+jump('SEND_SCRUB')
    s+='(SEND_REVOKE)\n'+put(3765,3)+put(3764,4)+jump('SEND_SCRUB')
    s+='(SEND_SCRUB)\n'+zero([3776,3738,3739,3740])+put(3741,6012)
    s+='(SEND_SCRUB_NEXT)\n@3741\nA=M\nM=0\n@3741\nMD=M+1\n@6268\nD=D-A\n@SEND_SCRUB_NEXT\nD;JLT\n'+zero([3741])+jump('SEND_DONE')
    for name,status in (('REJECT',1),('BUSY',2),('COMPLETE',3),('REVOKED',4)):
        s+=f'(SEND_{name})\n'+put(3764,status)+jump('SEND_DONE')
    return s
