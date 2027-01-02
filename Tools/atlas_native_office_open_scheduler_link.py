"""Opt-in exact ordinary OPEN scheduler instruction fitting probe (AOL1).
The only new guest operation is a candidate relative read, gated by a
separate trusted controller. No canonical MMIO, production grant, or board
image authorization. The existing cold receiver authority is unchanged.
"""
import hashlib,struct
from pathlib import Path
from atlas_native_office_dialog_hot_link import build as prior
from atlas_native_office_open_link import common,addr,TRAP
from atlas_modal_alert_link import require_range
BASE=26345 # isolated fixture only, not a canonical address
PARENT='8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02'
PIN='197eceb1003b8452b6b2e5448e1307e031898e050aa6039a44c617448ea17a4b'
def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        r=original(h,**o)
        if o.get('extra_pages') and 'ADPH_ENTRY' in o['extra_pages'][1]:captured.append((h,o,r))
        return r
    n.partition=cap
    try:_,base=prior(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0] and hashlib.sha256(base[0]).hexdigest()==PARENT
    h,o,_=captured[0];o=dict(o)
    h=replace_once(h,'(KEY_POLL)\n@KBD\nD=M\n',
      f'(KEY_POLL)\n@{BASE}\n(AOL_READ)\nD=M\n@OPEN_LINK_ENTRY\nD;JNE\n@KBD\nD=M\n')
    c=common();cc=c
    # Exact 16-bit range tests: AND of complemented 7 checks all
    # thirteen high bits including the sign bit. OR 1 minus 1 is
    # zero precisely for values 0 and 1. Five words are saved,
    # offsetting the four-instruction scheduler hook with one spare word.
    a=addr(3809)
    cc=replace_once(cc,require_range(a,1,TRAP),f'@{a}\nD=M\n@1\nD=D|A\nD=D-1\n@{TRAP}\nD;JNE\n')
    for a in (25760,3524):
        cc=replace_once(cc,require_range(a,7,TRAP),f'@7\nD=!A\n@{a}\nD=D&M\n@{TRAP}\nD;JNE\n')
    assert len(c.splitlines())-len(cc.splitlines())==5
    o['extra_common']=replace_once(o['extra_common'],c,cc)
    new=original(h,**o);assert hashlib.sha256(new[0]).hexdigest()==PIN
    words=struct.unpack('<90112H',new[0]);labels=new[2]
    read=labels['AOL_READ'];entry=labels['OPEN_LINK_ENTRY'];poll=labels['KEY_POLL'];assert read[0]==entry[0]==poll[0]==None and read[1]==poll[1]+1
    # Exact A-instruction, pure D=M, exact immediate jump, D;JNE.
    assert words[poll[1]:poll[1]+4]==(BASE,0xfc10,entry[1],0xe305)
    assert new[3]['common_linked_words']==24575 and new[3]['page0_words']==8191 and new[3]['gate_count']==base[3]['gate_count']
    return base,new
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--font',type=Path,required=True);a=ap.parse_args()
    _,new=build(a.font);print('AOL1 source-only',PIN,new[3],new[2]['AOL_READ'],new[2]['OPEN_LINK_ENTRY'])
