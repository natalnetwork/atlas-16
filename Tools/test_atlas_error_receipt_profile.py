"""Exact profile / host packaging verification; no dynamic configuration."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from package_atlas_error_receipt_candidate import patch,profile,PIN
def image(h):
    return json.loads(re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',h)[1])
def check(base,candidate):
    h=(base/'candidate.html').read_text();labels=json.loads((base/'labels.json').read_text())
    c=(candidate/'candidate.html').read_text()
    assert c==patch(h,labels)
    assert image(c)==image(h)
    assert hashlib.sha256(struct.pack('<57344H',*image(c))).hexdigest()==PIN
    assert (base/'APPS32.IMG').read_bytes()==(candidate/'APPS32.IMG').read_bytes()
    p=profile(h,labels);assert p['detailPCs']==[24829,24833,24837,24841]
    assert len(p['sites'])==72 and len(p['basic'])==10
    assert p['terminal']['unknown']['code']=='SYS-000'
    mutations=[(h+'\n',labels),(h.replace('bankedDesktop([16,','bankedDesktop([17,',1),labels)]
    for name in ('SHELL_DISPATCH','SHELL_OUTPUT_DONE','SB_EXEC_RETURN','DOS_OWNER_STOP'):
        bad=dict(labels);v=bad[name];bad[name]=[v[0],v[1]+1];mutations.append((h,bad))
    for src,l in mutations:
        try:profile(src,l)
        except ValueError:pass
        else:raise AssertionError('profile mutation accepted')
    print('PASS 72 exact sites, four BASIC writers, six host/label mutations, ROM and disk byte-identical')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args();check(a.base,a.candidate)
