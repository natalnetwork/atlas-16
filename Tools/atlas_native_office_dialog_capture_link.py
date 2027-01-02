"""Opt-in cold page5 transfer only. Does not repin released images."""
import hashlib
from pathlib import Path
from atlas_native_office_dialog_link import build as prior
ROOT=Path(__file__).resolve().parents[1]
BASE='5d9c06950d2925f4e0c60cf64686fc40ec0476f1d55893aa08455a0d1a2dea3d'
def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        result=original(h,**o)
        if 'ADP_GUI_ENTRY' in h:captured.append((h,o,result))
        return result
    n.partition=cap
    try:_,base=prior(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0] and hashlib.sha256(base[0]).hexdigest()==BASE
    h,o,_=captured[0]
    o=dict(o);o['extra_pages']=list(o['extra_pages'])
    o['extra_pages'][1]+='\n'+(ROOT/'Software/os/atlas_office_dialog_capture.asm').read_text()+'\n'
    candidate=original(h,**o)
    assert candidate[2]['ADPC_ENTRY'][0]==5 and candidate[2]['ADP_GUI_ENTRY'][0]==0
    return base,candidate
