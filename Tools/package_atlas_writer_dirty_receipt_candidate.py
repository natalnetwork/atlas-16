"""GFX2c explicit eight-bank capture-only candidate over exact DOS1f0."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_gui_reuse_candidate import write as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_revoke_compact import build as old_build
from atlas_writer_dirty_receipt import build
BASE_HTML='fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c'
BASE_LABELS='d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608'
ROM_PIN='13e3c7ae31d4c6e9b36811a05436d0883bb08f7061a85c79219bb038eafaa098'
HTML_PIN='fd418dd87a0d45db14ddb3e15c4e1a2ef0ac201e4de65d04025a6a0f520f7ce0'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('capture candidate anchor drift '+a[:120])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed DOS1f0 base')
    src=profile_source(font,True)
    old,_,ol,_,og=old_build(src);new,manifest,nl,rep,ng=build(src)
    if ol!=labels or sha(new)!=ROM_PIN:raise ValueError('base labels or candidate ROM drift')
    a=struct.unpack('<57344H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    names=('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')
    returns=lambda l,n:json.dumps([l[k][1] for k in n])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol,names)+');','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl,names+('DC_RETURN_WRITE',))+',8);')
    once('function bankedDesktop(physical,selector,scratch,gates,returnSites=[]){','function bankedDesktop(physical,selector,scratch,gates,returnSites=[],profile=4){\n if(profile!==4&&profile!==8)throw Error("Invalid explicit instruction profile");')
    once('if(physical.length<32768||physical.length>57344||(physical.length-24576)%8192)throw Error("Invalid candidate storage geometry");','if(profile===8 ? physical.length!==90112 : (physical.length<32768||physical.length>57344||(physical.length-24576)%8192))throw Error("Invalid candidate storage geometry");')
    once('v>=this.instructionBanks.length||','v>=this.instructionBanks.length||(profile===8&&v>4)||')
    def basic(l):return json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    once('DOS1f0 candidate (test only)','GFX2c native capture-only candidate (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('reproducible candidate HTML drift '+sha(html.encode()))
    return html,nl,rep,new,manifest
def create(sdk,font,out):
    prior(sdk,font,out,dos_cleanup=True);h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit IR2 capture-only candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
