"""ROMBANK9i exact explicit host candidate, never a released SDK."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from package_atlas_dos_owner_publish_candidate import create as prior,ROM_PIN as BASE_ROM,HTML_PIN as BASE_HTML
from package_atlas_dos_app_proof_candidate import app_labels
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as native

ROM_PIN="c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40"
HTML_PIN="b7423a6006526d8a40c447a249515dee0c48ea0b3ae7441061ba33140e051e70"
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    if sha(html.encode())!=BASE_HTML:raise ValueError('unreviewed b2b host')
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('cold message host anchor drift: '+a[:120])
        html=html.replace(a,b,1)
    src=profile_source(font,True)
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True)
    old,_,ol,_,og=native(src,**opts)
    new,manifest,nl,rep,ng=native(src,**opts,cold_messages=True)
    if ol!=labels or sha(old)!=BASE_ROM:raise ValueError('b2b ROM/label pin drift')
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')+('COLD_RETURN_WRITE',) if n in l])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    names=('FS_HEADER_BEGIN','SHELL_MOUNT','LOOKUP_BEGIN','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','SHELL_OUTPUT_DONE','LOOKUP_RESULT','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_LOOKUP_BOUNDARY','DOS1D_LOOKUP_RETURN','BP_PHASE_ENTER','DOS1D_CALL_QUERY','DOS1D_CALL_FILE','DOS1D_APP_BOUNDARY')
    remap={ol[k][1]:nl[k][1] for k in names}
    remap[ol['BP_PHASE_RELEASE_STORE'][1]+1]=nl['BP_PHASE_RELEASE_STORE'][1]+1
    remap[ol['SHELL_APP_RENDER_OK'][1]+4]=nl['SHELL_APP_RENDER_OK'][1]+4
    start=html.index(' #observeMountHook(){');end=html.index('\n retireMedia(){',start);body=html[start:end];seen=set()
    def pc(m):
        n=int(m[1]);seen.add(n);return 'pc==='+str(remap[n])
    mapped=re.sub(r'pc===(\d+)',pc,body)
    if seen!=set(remap):raise ValueError(('complete mount/owner observer inventory drift',seen-set(remap),set(remap)-seen))
    once(body,mapped)
    for offs in (2,3,5):
        k='READ' if offs==2 else 'COMMIT'
        q=lambda l:f'this.pc!==(s.phase==="rechecking"?{l["RECHECK_"+k][1]+offs}:{l["PUBLISH_"+k][1]+offs})||this.instructionPage!==4'
        once(q(ol),q(nl))
    for tail in ('+7+4*i','+27'):once(f'this.pc!=={ol["LOOKUP_RESULT"][1]}{tail}',f'this.pc!=={nl["LOOKUP_RESULT"][1]}{tail}')
    once(f'this.pc!=={ol["APP_READ"][1]+2}||this.instructionPage!==4',f'this.pc!=={nl["APP_READ"][1]+2}||this.instructionPage!==4')
    once(f'this.pc!=={ol["APP_COMMIT"][1]}+expected[0]',f'this.pc!=={nl["APP_COMMIT"][1]}+expected[0]')
    once(f'this.instructionPage===3&&pc==={ol["SNAP_READ_RECORD"][1]+2}',f'this.instructionPage===3&&pc==={nl["SNAP_READ_RECORD"][1]+2}')
    basic=lambda l:json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    q=lambda l:'const ATLAS_APP_PROOF_LABELS=Object.freeze('+json.dumps(app_labels(l),separators=(',',':'))+');'
    once(q(ol),q(nl))
    once('DOS1f4b2b owner-bound private publication (test only)','ROMBANK9i cold shell message overlay (test only)')
    if sha(new)!=ROM_PIN or sha(html.encode())!=HTML_PIN:raise ValueError("cold candidate image drift")
    return html,nl,rep,new,manifest

def create(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit cold diagnostic candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
