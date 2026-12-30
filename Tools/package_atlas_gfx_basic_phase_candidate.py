"""Explicit combined GFX2c capture-only plus BASIC1PHASE, no reader/repair grant."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_writer_dirty_receipt_candidate import create as prior
from package_atlas_dir_glob import profile_source
from atlas_writer_dirty_receipt import build
BASE_HTML='fd418dd87a0d45db14ddb3e15c4e1a2ef0ac201e4de65d04025a6a0f520f7ce0'
BASE_LABELS='ffdb2f5017948c522bc67db9df2e3d37683aa6e3bb6670fde83b5e9dbfbe61b1'
ROM_PIN='850986c4c28849dd476b8951abaa3636e9cbd6c5efad99baf97b63f393e3b782'
HTML_PIN='5c088eb89798ae12720c299df7a2bca27b321077ffaa134c1f83788def033748'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('combined phase anchor drift '+a[:120])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed GFX2c base')
    src=profile_source(font,True)
    old,_,ol,_,og=build(src);new,manifest,nl,rep,ng=build(src,phase_isolation=True)
    if ol!=labels or sha(new)!=ROM_PIN:raise ValueError('combined labels/ROM drift')
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    names=('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE','DC_RETURN_WRITE')
    returns=lambda l:json.dumps([l[k][1] for k in names])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    def basic(l):return json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    once('GFX2c native capture-only candidate (test only)','GFX2c BASIC1PHASE combined candidate (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('reproducible combined HTML drift')
    return html,nl,rep,new,manifest
def create(sdk,font,out):
    prior(sdk,font,out);h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit combined candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
