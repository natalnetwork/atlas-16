"""One shared test-only frozen office sender for all three fixed profiles.

The profile is latched by the actual successful split loader; lengths are
selected from literals, not caller addresses or mutable current header
alone. Same limitations as OfficeFreezeN1: not a production allocation,
scheduler, IRQ/other-master/transport or physical qualification.
"""
from atlas_native_office_frozen_sender import source as fixed
from atlas_native_office_projection import put,zero,jump,check,equal,move
from atlas_native_office_identity import expected_image
import struct

SHAPES=tuple((i,len(raw)//2,64+struct.unpack_from('<H',raw,16)[0],
              struct.unpack_from('<H',raw,8)[0])
             for i,raw in enumerate(map(expected_image,('sheet','db','db2')),1))
# Profile 3782, private length words 3783..3785: test fixture only.

def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)

def classify(tag):
    s=zero([3782])
    for i,n,sz,instr in SHAPES:
        s+=f'@14760\nD=M\n@{sz-64}\nD=D-A\n@{tag}_{i}\nD;JEQ\n'
    s+=jump(tag+'_DONE')
    for i,n,sz,instr in SHAPES:
        s+=f'({tag}_{i})\n'+check(14756,instr,tag+'_DONE')+put(3782,i)+jump(tag+'_DONE')
    return s+f'({tag}_DONE)\n'

def bounded_shape():
    s=''
    for i,n,sz,instr in SHAPES:
        s+=f'@3782\nD=M\n@{i}\nD=D-A\n@SHAPE_{i}\nD;JEQ\n'
    s+=jump('FREEZE_BAD')
    for i,n,sz,instr in SHAPES:
        s+=f'(SHAPE_{i})\n'+check(14756,instr,'FREEZE_BAD')+check(14760,sz-64,'FREEZE_BAD')
        s+=put(3783,n)+put(3784,sz)+put(3785,n+sz)+jump('SHAPE_DONE')
    return s+'(SHAPE_DONE)\n'

def shape_guard(fail):
    # Reject signed negative/oversized instruction counts before doubling.
    return (f'@14756\nD=M\n@{fail}\nD;JLT\n@1018\nD=D-A\n@{fail}\nD;JGT\n'
            f'@14756\nD=M\nD=D+M\n@12\nD=D+A\n@3783\nD=D-M\n@{fail}\nD;JNE\n'
            f'@14760\nD=M\n@64\nD=D+A\n@3784\nD=D-M\n@{fail}\nD;JNE\n')

def source(mutation=None):
    s=fixed('sheet')
    # Invalidated only after the lock admission, selected from actually
    # copied header at successful loader completion. Unknown app remains
    # loadable, but no office stream profile is granted.
    s=once(s,'@2785\nM=0\n',zero([3782])+'@2785\nM=0\n')
    s=once(s,'(ATX3_OK)\n','(ATX3_OK)\n'+classify('LOAD_SHAPE'))
    current=check(2785,1,'FREEZE_BAD')+check(14756,1016,'FREEZE_BAD')+check(14760,66,'FREEZE_BAD')
    s=once(s,current,check(2785,1,'FREEZE_BAD')+
           (classify('BAD_RESELECT') if mutation=='drop-profile-latch' else '')+bounded_shape())
    s=once(s,put(3739,130),move(3784,3739))
    s=once(s,put(3746,60),'@3784\nD=M\n@70\nD=D-A\n@3746\nM=D\n')
    s=once(s,check(3739,130,'SEND_REJECT'),equal(3739,3784,'SEND_REJECT'))
    start=s.index('(OFFICE_SEND_INNER)\n')
    a,b=s[:start],s[start:]
    assert b.count('@2174\nD=D-A\n')==3
    b=b.replace('@2174\nD=D-A\n','@3785\nD=D-M\n')
    b=once(b,'@2044\nD=D-A\n','@3783\nD=D-M\n')
    if mutation!='drop-shape-runtime':
        a=once(a,'(OFFICE_SEND)\n'+check(3780,1,'SEND_REJECT'),
           '(OFFICE_SEND)\n'+check(3780,1,'SEND_REJECT')+shape_guard('SEND_REVOKE'))
        b=once(b,'(SLICE_DONE)\n','(SLICE_DONE)\n'+shape_guard('SEND_REVOKE'))
    return a+b
