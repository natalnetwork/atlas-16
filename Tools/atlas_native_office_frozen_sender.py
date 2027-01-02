"""Isolated actual loader/event exclusion + cold projection + private sender.

Not production scheduler/IRQ/MMIO authority. The linked test fixture uses
private RAM fields which overlap other integrated ROM candidates. This
experiment does not reserve those addresses or publish a guest ABI.
"""
from atlas_atx3_banked import source as banked_source
from atlas_native_office_projection import source as projected,put,zero,jump,check,equal
from atlas_native_office_sender import source as sender
from atlas_native_office_identity import expected_image
import struct

def compact_projection(profile):
    # Preserve the actual committed-bank WP projection and context checks.
    # Remove the oversized literal-code verifier. All code words instead
    # travel under the exclusive loader/event lock to the private HPS hash.
    s=projected(profile)
    start=s.index('@OFFICE_ID\n0;JMP\n')
    tail=s.index('@BANK_CTRL\nD=M\n@3753\nM=D\n',start)
    s=s[:start]+s[tail:]
    assert s.count('@OFFICE_ID\n0;JMP\n')==1
    return s.replace('@OFFICE_ID\n0;JMP\n','@OFFICE_POST\n0;JMP\n').replace('@DONE\n0;JMP\n','@FREEZE_PROJECTED\n0;JMP\n')

def source(profile,mutation=None):
    s=banked_source()
    for label,guard in (('ATX3_LOAD','FROZEN_LOAD'),('ATX3_EVENT','FROZEN_EVENT')):
        tag=f'({label})\n';assert s.count(tag)==1
        if mutation!=('drop-load' if label=='ATX3_LOAD' else 'drop-event'):
            s=s.replace(tag,tag+f'@3780\nD=M\n@{guard}\nD;JNE\n',1)
    s+='(FROZEN_LOAD)\n'+put(3781,2)+'@2784\nA=M\n0;JMP\n'
    s+='(FROZEN_EVENT)\n'+put(3781,2)+'@2800\nA=M\n0;JMP\n'
    s+='(INIT_BANK)\n@17767\nD=A\n@BANK_CTRL\nM=D\n'+jump('RETURN')
    s+='(OFFICE_FREEZE)\n@3780\nD=M\n@FREEZE_BUSY\nD;JNE\n'
    if mutation!='drop-stale':
        s+=check(3738,0,'FREEZE_BUSY')+check(3776,0,'FREEZE_BUSY')
        s+='@3765\nD=M-1\n@FREEZE_BUSY\nD;JEQ\n'

    raw=expected_image(profile);words=struct.unpack_from('<12H',raw)
    if mutation!='drop-shape':
        s+=check(2785,1,'FREEZE_BAD')+check(14756,words[4],'FREEZE_BAD')+check(14760,words[8],'FREEZE_BAD')
    s+='@3774\nD=M\n@FREEZE_BAD\nD;JLT\n@32767\nD=D-A\n@FREEZE_BAD\nD;JEQ\n@3774\nM=M+1\n'
    s+=put(3780,1)+put(3732,1)+zero([3781])+jump('OFFICE_CAPTURE')
    s+=compact_projection(profile)
    s+='(FREEZE_PROJECTED)\n'+check(3738,1,'FREEZE_BAD')+put(3781,1)+jump('RETURN')
    s+='(FREEZE_BAD)\n'+zero([3732,3780,3781])+jump('RETURN')
    s+='(FREEZE_BUSY)\n'+put(3781,2)+jump('RETURN')
    state=64+struct.unpack_from('<H',expected_image(profile),16)[0]
    s+='(OFFICE_SEND)\n'+check(3780,1,'SEND_REJECT')
    s+='@3760\nD=M-1\n@OFFICE_SEND_INNER\nD;JNE\n@3765\nD=M-1\n@OFFICE_SEND_INNER\nD;JEQ\n'
    if mutation!='drop-handoff':
        s+=check(3738,1,'SEND_REJECT')+check(3739,state,'SEND_REJECT')
        for a,b in ((3740,3610),(3741,3733),(3742,3734),(3743,2805),(3744,2806)):
            s+=equal(a,b,'SEND_REJECT')
    s+=sender(profile).replace('(OFFICE_SEND)\n','(OFFICE_SEND_INNER)\n',1)+'(SEND_DONE)\n'+jump('RETURN')
    s+='(OFFICE_THAW)\n'+check(3780,1,'FREEZE_BUSY')
    if mutation!='drop-thaw':s+='@3765\nD=M-1\n@FREEZE_BUSY\nD;JEQ\n@3776\nD=M\n@FREEZE_BUSY\nD;JNE\n'
    s+=put(3741,5500)+'(THAW_SCRUB)\n@3741\nA=M\nM=0\n@3741\nMD=M+1\n@6012\nD=D-A\n@THAW_SCRUB\nD;JLT\n'
    s+=zero(list(range(3738,3756))+[3732,3780])+put(3781,1)+jump('RETURN')
    return s
