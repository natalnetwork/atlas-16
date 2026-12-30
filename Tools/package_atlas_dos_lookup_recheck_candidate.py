"""DOS1f4b1: explicit native recheck after verified legacy LOOKUP, no grant."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_dos_native_check8_candidate import build as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as checked
BASE_HTML='700220fd28e684ae17f24e04e94e5756dcf9c56df53bd84214a42604b89aa197'
BASE_LABELS='015c2bd3dbcc0c014169a87b28f48e36e819e0fd7ff2b782d545d5979be5ef75'
PIN='cd65a4241d569de5370ab63202688c6f5eb03574a6369a35e5308b429c190d66'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('lookup recheck anchor drift '+a[:120])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed ROMBANK9h base')
    src=profile_source(font,True)
    old,_,ol,_,og=checked(src,profile=8)
    new,manifest,nl,rep,ng=checked(src,profile=8,lookup_recheck=True)
    if ol!=labels or sha(new)!=PIN:raise ValueError('unexpected recheck image')
    for name in ('SHELL_MOUNT','FS_HEADER_BEGIN','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','KEY_POLL','SHELL_OUTPUT_DONE','LOOKUP_BEGIN','LOOKUP_RESULT','LOOKUP_NOT_FOUND','CONSOLE_STEP','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','PUBLISH_READ','PUBLISH_COMMIT'):
        if ol[name]!=nl[name]:raise ValueError('host hook shift '+name)
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    for name in ('DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN'):
        once(f'if(pc==={ol[name][1]}&&',f'if(pc==={nl[name][1]}&&')
    once(' #nativeCheckProof=null;',' #nativeCheckProof=null;\n #nativeLookupArm=null;\n #nativeSuspended=null;\n #nativeLookupProof=null;')
    once('this.#nativeCheckArm=null;this.#nativeCheckProof=null;', 'this.#nativeCheckArm=null;this.#nativeCheckProof=null;this.#nativeLookupArm=null;this.#nativeSuspended=null;this.#nativeLookupProof=null;')
    once('else if(s.phase==="checked"){if(marker!==4)return false;}', '''else if(s.phase==="rechecking"){if(marker!==5&&marker!==4)return false;}
  else if(s.phase==="checked"||s.phase==="rechecked"){if(marker!==4)return false;}''')
    once('if(pc===2267){this.#nativeDrop();h.beginLookup(this.#mountObservation());return;}', 'if(pc===2267){this.#nativeSuspendLookup();return;}')
    once('if(pc===2616&&h.phase==="lookup-result"){h.observeLookupComplete(this.#mountObservation());return;}',f'if(pc==={nl["DOS1D_LOOKUP_BOUNDARY"][1]}){{this.#nativeLookupComplete();return;}}\n  if(pc==={nl["DOS1D_LOOKUP_RETURN"][1]}&&this.#nativeStage?.phase==="rechecking"){{this.#nativeFinishLookup();return;}}')
    once('if(this.#nativeStage&&(!h.hasEvidence||!this.#nativeLease(this.#nativeStage)))this.#nativeFail();', '''if(this.#nativeStage&&(!h.hasEvidence||!this.#nativeLease(this.#nativeStage)))this.#nativeFail();
  if(this.#nativeSuspended&&!h.hasEvidence)this.#nativeDrop();
  if(this.#nativeStage?.phase==="rechecked"&&(this.mem[155]!==5||this.mem[43]!==0||this.mem[44]!==9))this.#nativeDrop();''')
    once('if(pc===2339&&h.operation==="lookup"){h.observeLookupResult();return;}','if(pc===2339&&h.operation==="lookup"){if(!h.observeLookupResult())this.#nativeDrop();return;}')
    once('if(this.#nativeStage?.phase==="checking")this.#nativeCheckRetired(w,oldA,y,out,dest);','''if(this.#nativeStage?.phase==="checking"||this.#nativeStage?.phase==="rechecking")this.#nativeCheckRetired(w,oldA,y,out,dest);
   if(this.#nativeSuspended&&this.#media.phase==="lookup-result")this.#nativeLookupRetired(oldA,out,dest);''')
    for n,r,offset in (('PUBLISH_READ','RECHECK_READ',2),('PUBLISH_COMMIT','RECHECK_COMMIT',3),('PUBLISH_COMMIT','RECHECK_COMMIT',5)):
        once(f'this.pc!=={nl[n][1]+offset}||this.instructionPage!==4',f'this.pc!==(s.phase==="rechecking"?{nl[r][1]+offset}:{nl[n][1]+offset})||this.instructionPage!==4')
    code=r'''
 // An opt-in using the exact current checked MOUNT receipt, never a pin
 // or a native access grant. Suspended evidence is private and one-use.
 armNextNativeLookupRecheck(receipt){
  if(this.#nativeLookupArm||!receipt||receipt!==this.currentVerifiedNativeCheck()||this.mem[155]!==1||!this.#mountIdle())return null;
  const arm=Object.freeze({generation:receipt.generation});
  this.#nativeLookupArm={arm,receipt,completion:this.mem[187]};return arm;
 }
 #nativeSuspendLookup(){
  const h=this.#media,s=this.#nativeStage,p=this.#nativeCheckProof,arm=this.#nativeLookupArm;
  const keep=!!arm&&!!p&&p.receipt===arm.receipt&&arm.completion===this.mem[187]&&p.mount===h.currentMountReceipt()&&
    s?.phase==="checked"&&this.#nativeState(s,4,s.next)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);
  this.#nativeDrop(); // old check identity and live marker invalidated before any metadata read
  if(h.beginLookup(this.#mountObservation())&&keep){
   this.#nativeSuspended={s,mount:p.mount,resultWrites:0,statusWritten:false,bad:false};
  }
 }
 #nativeLookupRetired(a,out,dest){
  if(!(dest&1))return;
  const t=this.#nativeSuspended;
  if(a>=110&&a<=114){
   const i=t.resultWrites++;
   if(i>=5||a!==110+i||this.pc!==LOOKUP_RESULT+7+4*i)t.bad=true;
  }
  if(a===44){if(this.pc!==LOOKUP_RESULT+27||out!==9||t.resultWrites!==5||t.statusWritten)t.bad=true;t.statusWritten=true;}
 }
 #nativeLookupComplete(){
  const h=this.#media,t=this.#nativeSuspended,m=this.mem;
  this.#nativeSuspended=null;
  if(h.phase!=="lookup-result"||!h.observeLookupComplete(this.#mountObservation()))return this.#nativeDrop();
  if(!t||m[44]!==9)return this.#nativeDrop();
  const s=t.s,g=h.currentMountReceipt();
  if(t.bad||!t.statusWritten||t.resultWrites!==5||!g||g!==t.mount||s.token!==h.capture()||
    m[3254]!==0||!Array.from(m.slice(3250,3254)).every(x=>x===0)||m[3521]!==0||m[3522]!==0||m[3341]!==0||m[3342]!==0||m[3526]!==0||m[3277]!==0||
    m[245]!==s.next||m[47]!==s.next||!s.lease.every((v,i)=>m[3255+i]===v)||!s.header.every((v,i)=>m[45+i]===v&&m[3203+i]===v)||
    !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="rechecking";s.checkMount=g;s.checkSelector=this.#nativeSelector();
  s.checkReads=0;s.checkBad=false;s.checkMarker=false;s.checkState=false;
  s.lookupResult=Object.freeze(Array.from(m.slice(110,115)));s.lookupQuery=Object.freeze([m[123],...m.slice(115,123)]);
  this.#nativeStage=s;this.mem.set(s.lease,3250);this.mem[3254]=5;
 }
 #nativeLookupLive(s){
  const m=this.mem;
  return !!s&&m[155]===5&&m[43]===0&&m[44]===9&&m[92]===1&&m[245]===s.next&&m[47]===s.next&&
    s.lookupResult.every((v,i)=>m[110+i]===v)&&s.lookupQuery[0]===m[123]&&s.lookupQuery.slice(1).every((v,i)=>m[115+i]===v)&&
    this.#nativeState(s,4,s.next)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);
 }
 #nativeFinishLookup(){
  const s=this.#nativeStage,g=this.#media.currentMountReceipt();
  if(!s||s.phase!=="rechecking"||!g||g!==s.checkMount||g!==this.currentVerifiedMount()||
    s.checkBad||s.checkReads!==16*s.next||!s.checkMarker||!s.checkState||s.checkSelector!==this.#nativeSelector()||!this.#nativeLookupLive(s))return this.#nativeFail();
  s.phase="rechecked";
  const receipt=Object.freeze({generation:g.generation,sha256:g.sha256,entryCount:g.entryCount,recordWords:16*g.entryCount,kind:"lookup-recheck"});
  this.#nativeLookupProof={receipt,mount:g};return true;
 }
 currentVerifiedNativeLookupRecheck(){
  const s=this.#nativeStage,p=this.#nativeLookupProof;
  if(!p)return null;
  if(!s||s.phase!=="rechecked"||p.mount!==this.currentVerifiedMount()||!this.#nativeLookupLive(s)){this.#nativeDrop();return null;}
  return p.receipt;
 }
 isVerifiedNativeLookupRecheckCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeLookupRecheck();}
'''.replace('LOOKUP_RESULT',str(nl['LOOKUP_RESULT'][1]))
    once(' #observeMountHook(){',code+' #observeMountHook(){')
    once('ROMBANK9h explicit eight-bank native preflight (test only)','DOS1f4b1 explicit post-lookup native recheck (test only)')
    return html,nl,rep,new,manifest
def build(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit post-lookup candidate',PIN,rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
