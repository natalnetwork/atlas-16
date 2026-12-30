"""DOS1f3 test-only ROM + host staging lease, never native data authority."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_dos_mount_candidate import build as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_revoke_compact import build as prior_rom
from atlas_dos_native_stage import build as stage_rom
ROOT=Path(__file__).resolve().parents[1]
BASE_HTML='1e3e8b4d60589f2b6de753ef3c60b242542f1383af17254d63920ffdcfe6f8a5'
BASE_LABELS='d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608'
ROM_PIN='1360f629e423bd072c05c8b24e4f55c980c9af55857070200944ac5c907a1ebf'
def sha(x):return hashlib.sha256(x).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError(f'native stage anchor drift {a[:80]}')
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:
        raise ValueError('unexpected DOS1f2 pinned host')
    src=profile_source(font,True)
    old,_,ol,_,og=prior_rom(src)
    candidate,_,nl,rep,ng=stage_rom(src)
    a=struct.unpack('<57344H',old);b=struct.unpack('<57344H',candidate)
    if (sha(candidate)!=ROM_PIN or og!=ng or ol!=labels or a[24576:49152]!=b[24576:49152]
        or [(i,x,b[i]) for i,x in enumerate(a[:24576]) if x!=b[i]]!=[(23786,31552,31546)]):
        raise ValueError('unexpected native stage ROM scope')
    for name in ('SHELL_MOUNT','FS_HEADER_BEGIN','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY',
        'SHELL_MOUNT_OK','KEY_POLL','SHELL_OUTPUT_DONE','LOOKUP_BEGIN','LOOKUP_RESULT','CONSOLE_STEP','DIR_FAIL','FAIL',
        'SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE'):
        if ol[name]!=nl[name]:raise ValueError('common hook shifted '+name)
    pack=lambda words:json.dumps(list(words),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    once('bankedDesktop('+pack(a)+',25760,9998,','bankedDesktop('+pack(b)+',25760,9998,')
    observer=(ROOT/'Software/simulator/atlas_verified_mount.js').read_text()
    helper=(ROOT/'Software/simulator/atlas_native_stage.js').read_text()
    once(observer,observer+'\n'+helper)
    once('#media=new AtlasVerifiedMountAPI.AtlasVerifiedMountMedia();','#media=new AtlasVerifiedMountAPI.AtlasVerifiedMountMedia();\n #nativeStage=null;\n #nativeProof=null;')
    once('this.#media.rotate();this.#requestToken=null;','this.#nativeDrop();this.#media.rotate();this.#requestToken=null;')
    once('  this.#media.replace(bytes);','  this.#nativeDrop();this.#media.replace(bytes);')
    once('verifyMediaPin(pin,subtle=globalThis.crypto?.subtle){return this.#media.verifyPinned(pin,subtle);}','verifyMediaPin(pin,subtle=globalThis.crypto?.subtle){this.#nativeDrop();return this.#media.verifyPinned(pin,subtle);}')
    once('this.#media.retire();this.#retired=true;','this.#nativeDrop();this.#media.retire();this.#retired=true;')
    once(' armNextVerifiedMount(receipt){',' armNextVerifiedMount(receipt){\n  this.#nativeDrop();')
    old=' #observeMountHook(){'
    new=r''' // This host-only candidate deliberately has no native publish gate.
 // Only the five designated lease words are written by the host; native
 // assembly owns all staging state, record writes, and readback.
 #nativeDrop(){
  this.#nativeStage=null;this.#nativeProof=null;
  this.mem[3254]=0;this.mem.fill(0,3250,3254);
 }
 #nativeFail(){this.#nativeDrop();return this.#media.revokeEvidence();}
 #nativeLease(s){
  if(!s||s.token!==this.#media.capture()||this.mem[3254]!==2)return false;
  return s.lease.every((v,i)=>this.mem[3250+i]===v);
 }
 #nativeState(s,state,count){
  const m=this.mem;
  return this.#nativeLease(s)&&m[20]===2&&m[3521]===state&&m[3522]===count&&
   m[3341]===0&&m[3342]===0&&m[3526]===0&&m[3277]===0&&
   s.lease.every((v,i)=>m[3255+i]===v)&&s.header.every((v,i)=>m[45+i]===v&&m[3203+i]===v);
 }
 #nativeStart(){
  const token=this.#media.capture();
  if(!token||this.#media.phase!=="reading"||this.#media.operation!=="mount")return this.#nativeFail();
  const meta=AtlasVerifiedMountAPI.parseAtlasFSMetadata(this.#media.snapshot());
  const lease=AtlasNativeStageAPI.stageLease(token.generation);
  this.#nativeStage={token,lease,header:Object.freeze(meta.header),records:AtlasNativeStageAPI.stageRecords(meta.records,lease),next:0,phase:"reading",selector:null,inFlight:null};
  this.mem.set(lease,3250);this.mem[3254]=2; // publish STAGING marker last, never marker 1
 }
 #nativeSelector(){return this.bank|(this.protect?16384:0);}
 #nativeBeforeEntry(){
  const s=this.#nativeStage;
  if(!s||s.phase!=="reading"||s.inFlight!==null||s.next>=s.records.length||!this.#nativeState(s,1,s.next)||this.mem[245]!==s.next+1)return this.#nativeFail();
  s.inFlight=s.next;s.selector=this.#nativeSelector();
 }
 #nativeAfterEntry(){
  const s=this.#nativeStage;
  if(!s||s.inFlight!==s.next||!this.#nativeState(s,1,s.next+1)||s.selector!==this.#nativeSelector()||
   !AtlasNativeStageAPI.checkStageRecord(this.page(218),s.records[s.next],s.next))return this.#nativeFail();
  s.next++;s.inFlight=null;
 }
 #nativeBeforeVerify(){
  const s=this.#nativeStage;
  if(!s||s.phase!=="reading"||s.inFlight!==null||s.next!==s.records.length||
   !this.#nativeState(s,1,s.next)||!AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="verifying";s.selector=this.#nativeSelector();
 }
 #nativeAfterVerify(){
  const s=this.#nativeStage;
  if(!s||s.phase!=="verifying"||!this.#nativeState(s,3,s.next)||s.selector!==this.#nativeSelector()||
   !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="pending";
 }
 #nativeFinalize(){
  const s=this.#nativeStage,g=this.#media.currentMountReceipt();
  if(!s||s.phase!=="pending"||!g||!this.#nativeState(s,3,s.next)||
   !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="proven";const receipt=Object.freeze({generation:g.generation,sha256:g.sha256,entryCount:g.entryCount,recordWords:16*g.entryCount});
  this.#nativeProof={receipt,mount:g};return true;
 }
 currentVerifiedNativeStage(){
  const s=this.#nativeStage,p=this.#nativeProof;
  if(!p)return null;
  if(!s||s.phase!=="proven"||p.mount!==this.currentVerifiedMount()||!this.#nativeState(s,3,s.next)||
   !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)){this.#nativeFail();return null;}
  return p.receipt;
 }
 isVerifiedNativeStageCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeStage();}
 #observeMountHook(){'''
    once(old,new)
    once('''  if(this.storageBad||this.storageReject)h.revokeEvidence();''','''  if(this.#nativeStage&&(!h.hasEvidence||!this.#nativeLease(this.#nativeStage)))this.#nativeFail();
  if(this.storageBad||this.storageReject){this.#nativeDrop();h.revokeEvidence();}''')
    once('''   h.beginMount(this.#mountObservation());return;''','''   this.#nativeDrop();
   if(h.beginMount(this.#mountObservation()))this.#nativeStart();return;''')
    once('if(pc===6163){h.observeMountRequest(this.#mountObservation());return;}','if(pc===6163){this.#nativeDrop();h.observeMountRequest(this.#mountObservation());return;}')
    once('if(pc===2267){h.beginLookup(this.#mountObservation());return;}','if(pc===2267){this.#nativeDrop();h.beginLookup(this.#mountObservation());return;}')
    once('if(pc===2237||pc===903||pc===6246||pc===20935){h.revokeEvidence();return;}','if(pc===2237||pc===903||pc===6246||pc===20935){this.#nativeDrop();h.revokeEvidence();return;}')
    once('h.observeEntry({index:i,pointer,words:pointer>=3840&&pointer<=4080?Array.from(this.mem.slice(pointer,pointer+16)):[]});return;',
         'if(h.observeEntry({index:i,pointer,words:pointer>=3840&&pointer<=4080?Array.from(this.mem.slice(pointer,pointer+16)):[]})){if(this.#nativeStage)this.#nativeBeforeEntry();}else this.#nativeDrop();return;')
    once('if(pc===22846&&h.phase==="reading"){h.observeDirectory(this.#mountObservation());return;}',
         'if(pc===2148&&this.#nativeStage?.inFlight!==null&&this.#nativeStage){this.#nativeAfterEntry();return;}\n  if(pc===22846&&h.phase==="reading"){if(h.observeDirectory(this.#mountObservation())){if(this.#nativeStage)this.#nativeBeforeVerify();}else this.#nativeDrop();return;}\n  if(pc===2213&&this.#nativeStage?.phase==="verifying"){this.#nativeAfterVerify();return;}')
    once('if(pc===969&&h.phase==="output-done"){h.observeIdle(this.#mountObservation());return;}',
         'if(pc===969&&h.phase==="output-done"){if(h.observeIdle(this.#mountObservation())){if(this.#nativeStage)this.#nativeFinalize();}else this.#nativeDrop();return;}')
    once('this.#media.revokeEvidence();return;','this.#nativeDrop();this.#media.revokeEvidence();return;')
    once('DOS1f2 verified mount evidence candidate (test only)','DOS1f3 staged native directory candidate (test only)')
    return html,nl,rep
def build(sdk,font,out):
    prior(sdk,font,out)
    labels=out/'labels.json';html=out/'candidate.html'
    candidate,l,rep=patch(html.read_text(),json.loads(labels.read_text()),font)
    html.write_text(candidate);labels.write_text(json.dumps(l))
    print('PASS native staging candidate',ROM_PIN,rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
