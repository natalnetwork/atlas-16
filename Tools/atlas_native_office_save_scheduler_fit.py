"""Exact fixed-token SAVE/OPEN branch fit probe; no scheduling authority.

No new ROM release, physical address or actual file operation. The
future controller/actor and UI remain to be designed and qualified.
"""
import argparse,hashlib,struct
from pathlib import Path
from atlas_native_office_open_actor_link import build as parent,PIN as PARENT
from atlas_native_office_link import common,TRAP
from atlas_modal_alert_link import require_range
from atlas_dos_snapshot_integration import SAVE_PAGE
from build_atlas_os_overlay_candidate import SELECTOR
import atlas_dos_native_check as n
PIN='54e51590e7a22415c9ed33247a0c3ee65501f0b7d75b513b126d832b6f4693ce'
BASE=26345
def build(font):
    original=n.partition;captured=[]
    def cap(h,**kw):
        z=original(h,**kw)
        if hashlib.sha256(z[0]).hexdigest()==PARENT:captured.append((h,kw,z))
        return z
    n.partition=cap
    try:_,base=parent(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0]
    h,o,_=captured[0];o=dict(o)
    old='(KEY_POLL)\n@26345\n(AOL_READ)\nD=M\n@OPEN_LINK_ENTRY\nD;JNE\n@KBD\nD=M\n'
    # Zero has the original four-instruction fast path. Fixed JEQ
    # targets inspect ALU D-1 and D+1 directly, without writing D or
    # accepting any external branch address.
    new='(KEY_POLL)\n@26345\n(ASV_READ)\nD=M\n@ASV_KEY\nD;JEQ\n@OPEN_LINK_ENTRY\nD-1;JEQ\n@OFFICE_GATE_ENTRY\nD+1;JEQ\n(ASV_KEY)\n@KBD\nD=M\n'
    assert h.count(old)==1
    h=h.replace(old,new,1)
    c=common();cc=c
    for addr in (SELECTOR,SAVE_PAGE):
        old_range=require_range(addr,7,TRAP)
        assert cc.count(old_range)==1
        cc=cc.replace(old_range,f'@7\nD=!A\n@{addr}\nD=D&M\n@{TRAP}\nD;JNE\n',1)
    assert o['extra_common'].count(c)==1
    o['extra_common']=o['extra_common'].replace(c,cc,1)
    z=original(h,**o);assert hashlib.sha256(z[0]).hexdigest()==PIN
    report=z[3];assert report['common_linked_words']==24575 and report['page0_words']==8191
    assert report['gate_count']==base[3]['gate_count']==67
    for i in range(8):assert report[f'page{i}_words']==base[3][f'page{i}_words']
    words=struct.unpack('<90112H',z[0]);pc=z[2]['KEY_POLL'][1]
    assert words[pc:pc+10]==(BASE,0xfc10,z[2]['ASV_KEY'][1],0xe302,z[2]['OPEN_LINK_ENTRY'][1],0xe382,z[2]['OFFICE_GATE_ENTRY'][1],0xe7c2,0x6000,0xfc10)
    return base,z
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);a=p.parse_args()
    _,z=build(a.font);print('SOURCE FIT PROBE ONLY',PIN,z[3])
