"""Pinned isolated BASIC1PHASE over exact DOS1f0, not a released SDK."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_gui_reuse_candidate import write as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_revoke_compact import build as old_build
from atlas_basic_dos_phase import build
BASE_HTML='fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c'
BASE_LABELS='d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608'
ROM_PIN='a45792bc5e9e6683eba81025a19f8f33d4e0b43c627fbdb9f58e1f3fd6403b82'
HTML_PIN='b4156317feb387081eecf3e9623d4c875a4eeea27f88a8c923e9441eec8f1661'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('phase candidate anchor drift '+a[:120])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed DOS1f0 base')
    src=profile_source(font,True)
    old,_,ol,_,og=old_build(src);new,manifest,nl,rep,ng=build(src)
    if ol!=labels or sha(new)!=ROM_PIN:raise ValueError('base labels or candidate ROM drift')
    a=struct.unpack('<57344H',old);b=struct.unpack('<57344H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    names=('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')
    returns=lambda l:json.dumps([l[k][1] for k in names])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+');','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+');')
    def basic(l):return json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    once('DOS1f0 candidate (test only)','BASIC1PHASE exclusive BASIC candidate (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('reproducible phase HTML drift '+sha(html.encode()))
    return html,nl,rep,new,manifest
def create(sdk,font,out):
    prior(sdk,font,out,dos_cleanup=True);h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS isolated phase candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
