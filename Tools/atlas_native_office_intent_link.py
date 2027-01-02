"""Opt-in F6/F7 ordinary app intent markers, no authority or file access.

The existing keyboard projection and HID range already admit F6=146
and F7=147. An exact-ROM retired observer may use these marker PCs as
a request to select a file, never as permission to open or save it.
No RAM allocation, application opcode, host MMIO or cold gate entry.
"""
import hashlib
from atlas_native_office_open_link import build as prior_build
from atlas_native_office_shared_sender import SHAPES
from atlas_dos_metadata import label,jump,check_ne,branch_equal
from atlas_modal_alert_link import nonzero,require_range

BASE='07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a'
DENY='OFFICE_INTENT_IGNORED'
KEY_OPEN,KEY_SAVE=146,147
def common():
    # Reached only from the existing unsupported (>126) key branch.
    # D is key-126; ordinary printable events retain identical cycles.
    s=label('OFFICE_INTENT_KEY')+'@20\nD=D-A\n@OFFICE_INTENT_CHECK\nD;JEQ\nD=D-1\n@'+DENY+'\nD;JNE\n'
    s+=label('OFFICE_INTENT_CHECK')+check_ne(20,2,DENY)+check_ne(155,14,DENY)+branch_equal(24,156,DENY)
    s+=nonzero([3523,3524,3525,3526],DENY)+'@3610\nD=M\n@'+DENY+'\nD;JEQ\n'+branch_equal(3610,3611,DENY)
    s+='@2805\nD=M\n@1\nD=D-A\n@OFFICE_INTENT_MODE_OK\nD;JEQ\nD=D-1\n@'+DENY+'\nD;JNE\n'+label('OFFICE_INTENT_MODE_OK')+require_range(2806,1,DENY)
    for profile,_,size,insn in SHAPES:
        s+=f'@14760\nD=M\n@{size-64}\nD=D-A\n@OFFICE_INTENT_SHAPE_{profile}\nD;JEQ\n'
    s+=jump(DENY)
    for profile,_,_,insn in SHAPES:
        s+=label(f'OFFICE_INTENT_SHAPE_{profile}')+check_ne(14756,insn,DENY)
        s+=f'@25\nD=M\n@{KEY_OPEN}\nD=D-A\n@OFFICE_INTENT_OPEN_{profile}\nD;JEQ\nD=D-1\n@'+DENY+'\nD;JNE\n'
        s+=label(f'OFFICE_INTENT_SAVE_{profile}')+jump('KEY_POLL')
        s+=label(f'OFFICE_INTENT_OPEN_{profile}')+jump('KEY_POLL')
    s+=label(DENY)+jump('KEY_POLL')
    return s

def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        result=original(h,**o)
        if 'OPEN_LINK_ENTRY' in o.get('extra_common',''):captured.append((h,o,result))
        return result
    n.partition=cap
    try:_,base=prior_build(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0]
    assert hashlib.sha256(base[0]).hexdigest()==BASE
    h,o,_=captured[0];o=o.copy()
    # Only the branch on unsupported high keys changes. Anchor in the exact
    # app key path to avoid modifying shell/BASIC/Editor handlers.
    before='(APP_KEY_NEXT_8)\n@25\nD=M\n@32\nD=D-A\n@KEY_POLL\nD;JLT\n@25\nD=M\n@126\nD=D-A\n@KEY_POLL\nD;JGT\n'
    assert h.count(before)==1
    h=h.replace(before,before.replace('@KEY_POLL\nD;JGT','@OFFICE_INTENT_KEY\nD;JGT'),1)
    o['extra_common']+=common()
    return base,original(h,**o)
