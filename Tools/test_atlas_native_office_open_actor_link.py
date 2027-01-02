"""Source-only exact actor ROM context checks, independent ISA model.
No file transport or physical operation in this pre-entry test.
"""
import argparse,copy
from pathlib import Path
from atlas_native_office_open_actor_link import build,PIN,ACTOR
from atlas_graphics_font import import_font
from atlas_native_office_identity import expected_image
from test_atlas_native_office_link import gui_cpu
from test_atlas_protected_direct_launch import Native
def main():
    p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);a=p.parse_args()
    _,new=build(a.font)
    old=Native.read
    Native.read=lambda self,ad:0 if (ad&32767)==26345 else old(self,ad)
    try:m,_=gui_cpu(expected_image('db'),new[0],new[2],import_font(a.font,size=14,codepoints=range(32,127)),2)
    finally:Native.read=old
    for i in (3521,3527,3528,3529,3254,3341):m.ram[i]=0
    for label,actor,change,expect in [
        ('dedicated actor alone',1,{},'OPN_ENTRY'),
        ('inert metadata state',1,{3521:4},'OPN_ENTRY'),
        ('no actor',0,{},'OPEN_LINK_TRAP'),
        ('old grant marker',1,{3254:1},'OPEN_LINK_TRAP'),
        ('old grant owner',1,{3527:8},'OPEN_LINK_TRAP'),
        ('old request owner',1,{3528:8},'OPEN_LINK_TRAP'),
        ('old grant mode',1,{3529:2},'OPEN_LINK_TRAP'),
        ('old mount marker',1,{3341:1},'OPEN_LINK_TRAP'),
        ('old metadata active',1,{3521:2},'OPEN_LINK_TRAP'),
        ('wrong owner highwater',1,{3611:9},'OPEN_LINK_TRAP'),
        ('not GUI',1,{2805:1},'OPEN_LINK_TRAP'),
        ('malformed actor word',2,{},'OPEN_LINK_TRAP')]:
        t=copy.deepcopy(m)
        for k,v in change.items():t.ram[k]=v
        original=t.ram[:];rawread=t.read
        t.read=lambda ad:actor if (ad&32767)==ACTOR else rawread(ad)
        result=t.advance('OPEN_LINK_ENTRY',('OPN_ENTRY','OPEN_LINK_TRAP'))
        assert result==expect,(label,result,expect)
        for ad in (3521,3527,3528,3529,3254,3341):assert t.ram[ad]==original[ad],(label,ad)
        # Nothing in staged payload or app bank may have changed before
        # actual typed receiver entry, even on refusal.
        assert t.ram[5500:5649]==original[5500:5649] and t.banks==m.banks
        print('PASS actor context',label,result)
    print('PASS 12 exact instruction actor pre-entry contexts',PIN)
if __name__=='__main__':main()
