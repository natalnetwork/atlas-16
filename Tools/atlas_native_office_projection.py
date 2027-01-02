"""Isolated cold, typed-profile state projection for native CPU tests.

One exact immutable executable profile per build. Trusted external
caller/authority context and no production gate/ROM/transport are
explicit fixture assumptions. No raw arbitrary-address capture.
"""
import struct
from atlas_native_office_identity import expected_image,source as identity

def put(a,v):return f'@{v}\nD=A\n@{a}\nM=D\n'
def move(a,b):return f'@{a}\nD=M\n@{b}\nM=D\n'
def zero(addrs):return ''.join(f'@{a}\nM=0\n' for a in addrs)
def jump(label):return f'@{label}\n0;JMP\n'
def check(a,v,deny='OFFICE_BAD'):
    return f'@{a}\nD=M\n'+(f'@{v}\nD=D-A\n' if v else '')+f'@{deny}\nD;JNE\n'
def equal(a,b,deny='OFFICE_BAD'):return f'@{a}\nD=M\n@{b}\nD=D-M\n@{deny}\nD;JNE\n'

def context(tag):
    s=''.join(check(a,v) for a,v in ((3732,1),(2785,1),(2804,1),(155,14)))
    s+='@3733\nD=M\n@3734\nD=D|M\n@OFFICE_BAD\nD;JEQ\n'
    s+='@3610\nD=M\n@OFFICE_BAD\nD;JEQ\n'
    s+=equal(3610,3611)+equal(3610,3527)+equal(2805,3529)
    s+=f'@2805\nD=M-1\n@OFFICE_MODE_{tag}\nD;JEQ\nD=D-1\n@OFFICE_BAD\nD;JNE\n(OFFICE_MODE_{tag})\n'
    s+=f'@2806\nD=M\n@OFFICE_BANK_{tag}\nD;JEQ\nD=D-1\n@OFFICE_BAD\nD;JNE\n(OFFICE_BANK_{tag})\n'
    return s

def source(profile,mutation=None):
    image=expected_image(profile);mem=struct.unpack_from('<H',image,16)[0]
    if mem not in (66,79,85):raise ValueError('unknown projection shape')
    s='(OFFICE_CAPTURE)\n@3738\nD=M\n@OFFICE_BUSY\nD;JNE\n'
    s+=zero(range(3738,3756))+jump('OFFICE_ZERO')
    s+='(OFFICE_BAD)\n'+zero(range(3738,3752))+put(3752,1)
    s+='(OFFICE_ZERO)\n'+put(3751,5500)+'(OFFICE_ZERO_NEXT)\n@3751\nA=M\nM=0\n@3751\nMD=M+1\n@6012\nD=D-A\n@OFFICE_ZERO_NEXT\nD;JLT\n'
    s+=zero([3751])+'@3752\nD=M\n@OFFICE_FAIL_CLEAN\nD;JNE\n'
    s+=context('PRE')+put(3739,64+mem)+''.join(move(a,b) for a,b in ((3610,3740),(3733,3741),(3734,3742),(2805,3743),(2806,3744)))
    s+=jump('OFFICE_ID')
    proof,_,_=identity(profile)
    s+=proof+'(OFFICE_ID_DONE)\n@OFFICE_BAD\nD;JEQ\n@3750\nD=M\n@OFFICE_POST\nD;JNE\n'+put(3750,1)
    # Fixed read-only committed-state bank, never caller-supplied address.
    s+=move('BANK_CTRL',3753)+'@2806\nD=M\n@208\nD=D+A\n'
    if mutation!='drop-wp':s+='@16384\nD=D+A\n'
    s+='@3754\nM=D\n'+put(3755,1)+move(3754,'BANK_CTRL')+equal('BANK_CTRL',3754)
    start=69 if mutation=='copy-scratch' else 70
    s+=put(3745,28672+start)+put(3746,mem-6)+put(3747,5500+start)
    s+='(OFFICE_COPY)\n@3746\nD=M\n@OFFICE_COPIED\nD;JEQ\n@3745\nA=M\nD=M\n@3747\nA=M\nM=D\n@3745\nM=M+1\n@3747\nM=M+1\n@3746\nM=M-1\n'+jump('OFFICE_COPY')
    s+='(OFFICE_COPIED)\n'+jump('OFFICE_POST' if mutation=='skip-post-proof' else 'OFFICE_ID')
    s+='(OFFICE_POST)\n'+context('POST')
    for a,b in ((3733,3741),(3734,3742),(3610,3740),(2805,3743),(2806,3744),('BANK_CTRL',3754)):
        if mutation=='drop-owner-recheck' and a==3610 or mutation=='drop-bank-recheck' and a==2806 or mutation=='drop-version-recheck' and a==3733:continue
        s+=equal(a,b)
    if mutation!='skip-restore':s+=move(3753,'BANK_CTRL')+equal('BANK_CTRL',3753)
    s+=zero(range(3745,3756))+put(3738,1)+jump('DONE')
    s+='(OFFICE_FAIL_CLEAN)\n@3755\nD=M\n@OFFICE_CLEAR\nD;JEQ\n'+move(3753,'BANK_CTRL')+equal('BANK_CTRL',3753,'OFFICE_STOP')
    s+='(OFFICE_CLEAR)\n'+zero(range(3752,3756))+jump('DONE')
    s+='(OFFICE_BUSY)\n'+put(3752,2)+jump('DONE')+'(OFFICE_STOP)\n'+jump('OFFICE_STOP')
    return s
