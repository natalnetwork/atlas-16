"""Isolated fixed private witness-slice ROM size experiment, not a guest API.

Source coherence, profile, capture staging and offset are trusted fixture
inputs. This does NOT implement an authenticated sender, freeze or ACK gate.
"""
import struct
from atlas_native_office_identity import expected_image
from atlas_native_office_projection import put,zero,jump,check,move

def source(profile):
    raw=expected_image(profile);n=len(raw)//2
    state=64+struct.unpack_from('<H',raw,16)[0];total=n+state
    s='(OFFICE_SLICE)\n@3738\nD=M\n@SLICE_DONE\nD;JNE\n'
    s+=zero([3740,3742,3743,3744,3745,3746])+put(3741,6012)
    s+='(SLICE_SCRUB)\n@3741\nA=M\nM=0\n@3741\nMD=M+1\n@6268\nD=D-A\n@SLICE_SCRUB\nD;JLT\n'
    s+=check(2785,1,'SLICE_END')+'@3739\nD=M\n@SLICE_END\nD;JLT\n'
    s+=f'@{total}\nD=D-A\n@SLICE_END\nD;JGE\n'
    s+=move(3739,3742)+put(3741,6012)
    s+='(SLICE_NEXT)\n@3740\nD=M\n@256\nD=D-A\n@SLICE_READY\nD;JEQ\n'
    s+=f'@3742\nD=M\n@{total}\nD=D-A\n@SLICE_READY\nD;JEQ\n'
    s+=f'@3742\nD=M\n@{n}\nD=D-A\n@SLICE_STATE\nD;JGE\n'
    s+='@3742\nD=M\n@1632\nD=D-A\n@SLICE_TAIL\nD;JGE\n@3742\nD=M\n@14752\nA=D+A\nD=M\n'+jump('SLICE_WRITE')
    s+='(SLICE_TAIL)\n@3742\nD=M\n@736\nA=D+A\nD=M\n'+jump('SLICE_WRITE')
    s+='(SLICE_STATE)\n@70\nD=D-A\n@SLICE_ZERO\nD;JLT\n@5570\nA=D+A\nD=M\n'+jump('SLICE_WRITE')
    s+='(SLICE_ZERO)\nD=0\n(SLICE_WRITE)\n@3741\nA=M\nM=D\n@3741\nM=M+1\n@3742\nM=M+1\n@3740\nM=M+1\n'+jump('SLICE_NEXT')
    s+='(SLICE_READY)\n'+put(3738,1)+'(SLICE_END)\n'+zero(range(3741,3747))+jump('SLICE_DONE')
    return s
