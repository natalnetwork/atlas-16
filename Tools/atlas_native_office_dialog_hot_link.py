"""Opt-in ordinary GUI intent dispatcher; all older ROM pins unchanged."""
import hashlib
from pathlib import Path
from atlas_native_office_dialog_capture_link import build as prior
from atlas_native_office_intent_link import common as intent_common,DENY
from atlas_dos_metadata import check_ne,branch_equal,label,jump
from atlas_modal_alert_link import require_range
ROOT=Path(__file__).resolve().parents[1]
BASE='887d70afbd652fa51c363da0d0e43f80e9388a3bd39dff85f89c8474347d1ffd'
def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
def compact_intent():
    s=intent_common()
    s=replace_once(s,check_ne(20,2,DENY),f'@20\nD=M-1\nD=D-1\n@{DENY}\nD;JNE\n')
    s=replace_once(s,f'@3610\nD=M\n@{DENY}\nD;JEQ\n'+branch_equal(3610,3611,DENY),
       f'@3610\nD=M\n@{DENY}\nD;JEQ\n@3611\nD=D-M\n@{DENY}\nD;JNE\n')
    s=replace_once(s,'@2805\nD=M\n@1\nD=D-A\n','@2805\nD=M-1\n')
    s=replace_once(s,require_range(2806,1,DENY),f'@2806\nD=M\n@1\nD=D|A\nD=D-1\n@{DENY}\nD;JNE\n')
    s=replace_once(s,'@14760\nD=M\n@79\nD=D-A\n','@13\nD=D-A\n')
    s=replace_once(s,'@14760\nD=M\n@85\nD=D-A\n','@6\nD=D-A\n')
    for pr in (1,2,3):
        for op in ('OPEN','SAVE'):
            s=replace_once(s,label(f'OFFICE_INTENT_{op}_{pr}')+jump('KEY_POLL'),label(f'OFFICE_INTENT_{op}_{pr}')+jump('ADPH_DISPATCH'))
    # Same previous selector unless it was page0. The page5 routine
    # returns directly to this common two-word selector reset on refusal.
    s=replace_once(s,label(DENY)+jump('KEY_POLL'),label('ADPH_DISPATCH')+'@25760\nD=M\n@KEY_POLL\nD;JNE\n'+jump('ADPH_ENTRY')+
        label('ADPH_RETURN')+'@25760\nM=0\n'+label(DENY)+jump('KEY_POLL'))
    return s
def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        result=original(h,**o)
        if o.get('extra_pages') and 'ADPC_ENTRY' in o['extra_pages'][1]:captured.append((h,o,result))
        return result
    n.partition=cap
    try:_,base=prior(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0] and hashlib.sha256(base[0]).hexdigest()==BASE
    h,o,_=captured[0];o=dict(o);o['extra_pages']=list(o['extra_pages'])
    o['extra_common']=replace_once(o['extra_common'],intent_common(),compact_intent())
    o['extra_pages'][1]+='\n'+(ROOT/'Software/os/atlas_office_dialog_hot.asm').read_text()+'\n'
    return base,original(h,**o)
