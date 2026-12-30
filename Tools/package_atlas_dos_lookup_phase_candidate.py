"""Explicit DOS1f4b1 + BASIC phase isolation; never a native grant."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from package_atlas_dos_lookup_recheck_candidate import build as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as checked
BASE_HTML='09b80d188d68aae952e12c52d565985037e020d8d68e463a7c6b313d25557c77'
BASE_LABELS='83abcaf4fdd8ca856279b94b6a17139cf47af23574b2f23b9500f26939992696'
ROM_PIN='f6e76086742f64822763d40c78453e34891d0e61bd0fa7edb32bafea37466a39'
HTML_PIN='e8a375318d0b14c2c55474bf5795e2208401cd43419b742b43d89b68183bd6a6'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('phase anchor drift '+a[:120])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed DOS1f4b1 base')
    src=profile_source(font,True)
    old,_,ol,_,og=checked(src,profile=8,lookup_recheck=True)
    new,manifest,nl,rep,ng=checked(src,profile=8,lookup_recheck=True,phase_isolation=True)
    if ol!=labels or sha(new)!=ROM_PIN:raise ValueError('phase image drift')
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    # Audit all exact observation PCs, including effective store/read PC
    # offsets. Replace only the explicitly enumerated observer method body.
    names=('FS_HEADER_BEGIN','SHELL_MOUNT','LOOKUP_BEGIN','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','SHELL_OUTPUT_DONE','LOOKUP_RESULT','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_LOOKUP_BOUNDARY','DOS1D_LOOKUP_RETURN')
    remap={ol[k][1]:nl[k][1] for k in names}
    assert len(remap)==len(names) and all(ol[k][1]<24576 and nl[k][1]<24576 for k in names)
    start=html.index(' #observeMountHook(){');end=html.index('\n retireMedia(){',start)
    body=html[start:end];seen=set()
    def pc(m):
        n=int(m[1]);seen.add(n);return 'pc==='+str(remap[n])
    mapped=re.sub(r'pc===(\d+)',pc,body)
    if seen!=set(remap):raise ValueError('observer hook inventory mismatch')
    once(body,mapped)
    for offs in (2,3,5):
        k='READ' if offs==2 else 'COMMIT'
        q=lambda l:f'this.pc!==(s.phase==="rechecking"?{l["RECHECK_"+k][1]+offs}:{l["PUBLISH_"+k][1]+offs})||this.instructionPage!==4'
        once(q(ol),q(nl))
    for tail in ('+7+4*i','+27'):
        once(f'this.pc!=={ol["LOOKUP_RESULT"][1]}{tail}',f'this.pc!=={nl["LOOKUP_RESULT"][1]}{tail}')
    basic=lambda l:json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    once(' #nativeLookupProof=null;',' #nativeLookupProof=null;\n #nativeBasicPhase=false;')
    once('this.#nativeDrop();this.#media.rotate();this.#requestToken=null;', 'this.#nativeDrop();this.#nativeBasicPhase=false;this.#media.rotate();this.#requestToken=null;')
    once('  this.mem[3254]=0;this.mem.fill(0,3250,3254);','  if(!this.#nativeBasicPhase&&this.mem[9926]===0){this.mem[3254]=0;this.mem.fill(0,3250,3254);}')
    once('verifyMediaPin(pin,subtle=globalThis.crypto?.subtle){this.#nativeDrop();', 'verifyMediaPin(pin,subtle=globalThis.crypto?.subtle){if(this.#nativeBasicPhase||this.mem[9926]!==0)return Promise.resolve(null);this.#nativeDrop();')
    once('isMediaReceiptCurrent(receipt){return this.#media.isVerified(receipt);}', 'isMediaReceiptCurrent(receipt){return !this.#nativeBasicPhase&&this.mem[9926]===0&&this.#media.isVerified(receipt);}')
    once(' armNextVerifiedMount(receipt){\n  this.#nativeDrop();',' armNextVerifiedMount(receipt){\n  if(this.#nativeBasicPhase||this.mem[9926]!==0)return null;\n  this.#nativeDrop();')
    once(' currentVerifiedMount(){',' currentVerifiedMount(){\n  if(this.#nativeBasicPhase||this.mem[9926]!==0)return null;')
    guard="""  const h=this.#media,pc=this.pc;
  // Before the native guard reads any lease words, withdraw JS evidence
  // without writing the shared guest index. Rotate the media token so
  // pre-phase pins cannot be reused. No sector is pending here.
  if(this.instructionPage===1&&pc===ENTRY_PC){
   if(!this.#nativeBasicPhase){this.#nativeBasicPhase=true;this.#nativeDrop();h.rotate();}
   return;
  }
  if(this.#nativeBasicPhase){
   if(this.instructionPage===1&&pc===RELEASE_NEXT&&this.mem[9926]===0){this.#nativeBasicPhase=false;}else return;
  }
  if(this.mem[9926]!==0){this.#nativeDrop();h.revokeEvidence();return;}"""
    guard=guard.replace('ENTRY_PC',str(nl['BP_PHASE_ENTER'][1])).replace('RELEASE_NEXT',str(nl['BP_PHASE_RELEASE_STORE'][1]+1))
    once('  const h=this.#media,pc=this.pc;',guard)
    once('DOS1f4b1 explicit post-lookup native recheck (test only)','DOS1f4b1 BASIC phase isolation (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('phase host image drift ' + sha(html.encode()))
    return html,nl,rep,new,manifest
def build(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit host BASIC phase candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
