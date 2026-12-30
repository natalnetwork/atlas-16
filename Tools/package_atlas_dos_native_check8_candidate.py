"""Separate explicitly selected eight-bank functional AtlasOS preflight."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_dos_native_check_candidate import build as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as checked
BASE_HTML='6663457e7a810129672bd02ee4fcb8e17f503f367725b2bbbd35d2ff781c15cd'
BASE_LABELS='cb880f65d20318ba1050c1661bfcf54264ae0b74f6de232cb719639fe23f6404'
PIN='a32518870394d7cd08211d8c13692f9f2829fcf13bf8e784166fbd82d94c1192'
def sha(x):return hashlib.sha256(x).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('eight-bank native check anchor drift '+a[:100])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed DOS1f4a profile')
    src=profile_source(font,True)
    old,_,ol,_,og=checked(src);new,manifest,nl,rep,ng=checked(src,profile=8)
    if sha(new)!=PIN or ol!=labels:raise ValueError('eight-bank ROM pin mismatch')
    a=struct.unpack('<57344H',old);b=struct.unpack('<90112H',new)
    for name in ('SHELL_MOUNT','FS_HEADER_BEGIN','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','KEY_POLL','SHELL_OUTPUT_DONE','LOOKUP_BEGIN','LOOKUP_RESULT','CONSOLE_STEP','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE'):
        if ol[name]!=nl[name]:raise ValueError('existing host hook shifted '+name)
    packed=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+packed(a[:32768])+';','const ROM='+packed(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')])
    once('bankedDesktop('+packed(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+');','bankedDesktop('+packed(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    # Only this derived HTML's adapter allows an explicit wide profile;
    # all previously pinned IR1 HTML and their original source remain exact.
    once('function bankedDesktop(physical,selector,scratch,gates,returnSites=[]){',
         '''function bankedDesktop(physical,selector,scratch,gates,returnSites=[],profile=4){
 if(profile!==4&&profile!==8)throw Error("Invalid explicit instruction profile");''')
    once('if(physical.length<32768||physical.length>57344||(physical.length-24576)%8192)throw Error("Invalid candidate storage geometry");',
         'if(profile===8 ? physical.length!==90112 : (physical.length<32768||physical.length>57344||(physical.length-24576)%8192))throw Error("Invalid candidate storage geometry");')
    once('v>=this.instructionBanks.length||','v>=this.instructionBanks.length||(profile===8&&v>4)||')
    for n,off in (('PUBLISH_READ',2),('PUBLISH_COMMIT',3),('PUBLISH_COMMIT',5)):
        assert ol[n][0]==3 and nl[n][0]==4
        once(f'this.pc!=={ol[n][1]+off}||this.instructionPage!==3',f'this.pc!=={nl[n][1]+off}||this.instructionPage!==4')
    once('DOS1f4a native publication preflight (test only)','ROMBANK9h explicit eight-bank native preflight (test only)')
    return html,nl,rep,new,manifest
def build(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    candidate,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(candidate);l.write_text(json.dumps(labels))
    (out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit eight-bank native check candidate',PIN,rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
