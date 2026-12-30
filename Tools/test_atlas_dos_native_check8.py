"""Explicit eight-bank AtlasOS cold preflight profile, source/image invariants."""
import argparse,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from atlas_instruction_image import sha,verify_image
OLD='12a5a8a7abf1ebc3211256ecd8cd349a77cb3a0a007b866f5e5a97957ce6aab1'
WIDE='a32518870394d7cd08211d8c13692f9f2829fcf13bf8e784166fbd82d94c1192'
def main(font):
    src=profile_source(font,True)
    base,bm,bl,br,bg=build(src)
    assert sha(base)==OLD
    for invalid in (True,False,3,7,9,8.0,'8',None):
        try:build(src,profile=invalid)
        except ValueError:pass
        else:raise AssertionError(('accepted wrong explicit profile',invalid))
    raw,m,l,r,g=build(src,profile=8)
    assert sha(raw)==WIDE and len(raw)==180224 and m['format']=='ATLAS-IR2' and m['published_pages']==8
    verify_image(raw,m,sha(raw),profile=8)
    try:verify_image(raw,m,sha(raw))
    except ValueError:pass
    else:raise AssertionError('IR2 accepted by default IR1 path')
    assert l['PUBLISH_READ'][0]==l['PUBLISH_COMMIT'][0]==4
    assert l['WIDE_CHECK_CRC'][0]==4 and l['SNAP_CRC'][0]==3
    assert l['DOS1D_FROM_WIDE_CHECK'][0]==3
    assert r['page3_words']<br['page3_words'] and r['common_linked_words']<=24576
    # All previously existing common source labels, and ordinary bank
    # labels before the removed cold preflight, retain their addresses.
    for name,addr in bl.items():
        if name.startswith('OVERLAY_GATE_') or addr[1]>=bl['DOS1D_PUBLISH_CHECK'][1] and addr[0]==3:continue
        assert l[name]==addr,(name,addr,l[name])
    a=struct.unpack('<57344H',base);b=struct.unpack('<90112H',raw)
    reloc={addr[1]:l[k][1] for k,addr in bl.items() if k.startswith('OVERLAY_GATE_')}
    for i in [*range(br['common_original_words']+2),*range(24576,49152)]:
        assert b[i]==reloc.get(a[i],a[i]) or b[i]==a[i],(i,a[i],b[i])
    start=3*8192+24576;end=3*8192+bl['DOS1D_PUBLISH_CHECK'][1]
    direct=[i for i in range(start,end) if a[i]!=b[i] and a[i]==bl['DOS1D_PUBLISH_CHECK'][1] and b[i]==l['OVERLAY_GATE_DOS1D_PUBLISH_CHECK'][1]]
    assert len(direct)==1,direct
    assert all(i in direct or b[i]==a[i] or (a[i] in reloc and b[i]==reloc[a[i]]) for i in range(start,end))
    assert all(b[x]==9998 and b[x+2]<=4 for x in g)
    assert [x for x in g if b[x+2]==4]==[l['OVERLAY_GATE_DOS1D_PUBLISH_CHECK'][1]]
    for page in (5,6,7):
        start=24576+8192*page
        assert b[start:start+4]==(l['FAIL'][1],60039,l['FAIL'][1],60039)
        assert not any(b[start+4:start+8192])
        assert l[f'IR2_RESERVED_{page}']==[page,24576]
    for profile,flag in ((4,True),(8,1),(8,'true'),(8,None)):
        try:build(src,profile=profile,lookup_recheck=flag)
        except ValueError:pass
        else:raise AssertionError(('accepted wrong recheck opt-in',profile,flag))
    new,nm,nl,nr,ng=build(src,profile=8,lookup_recheck=True)
    assert sha(new)=='cd65a4241d569de5370ab63202688c6f5eb03574a6369a35e5308b429c190d66'
    verify_image(new,nm,sha(new),profile=8)
    c=struct.unpack('<90112H',new)
    assert nl['RECHECK_READ'][0]==nl['RECHECK_COMMIT'][0]==4
    assert nl['DOS1D_LOOKUP_BOUNDARY'][0] is None
    assert nr['common_linked_words']==24402 and nr['page3_words']==7536 and nr['page4_words']==1086
    assert all(c[x]==9998 and c[x+2]<=4 for x in ng)
    assert [x for x in ng if c[x+2]==4]==[nl['OVERLAY_GATE_DOS1D_PUBLISH_CHECK'][1],nl['OVERLAY_GATE_DOS1D_RECHECK_CHECK'][1]]
    assert new[2*(24576+5*8192):]==raw[2*(24576+5*8192):]
    print('PASS explicit eight-page native cold check image; default IR1 pin unchanged',sha(raw),r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);a=p.parse_args();main(a.font)
