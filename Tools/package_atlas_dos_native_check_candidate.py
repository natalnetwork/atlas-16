"""DOS1f4a separate pinned functional candidate, no native reader authority."""
import argparse,hashlib,json,struct
from pathlib import Path
from package_atlas_dos_native_stage_candidate import build as prior
from package_atlas_dir_glob import profile_source
from atlas_dos_native_stage import build as stage
from atlas_dos_native_check import build as checked
BASE_HTML='22d53b683910cc2fd528c9fa7f7d02a3cbdda6eafcde35cb92f4a1e78e6bf475'
BASE_LABELS='2d114407a1079136b770af4815c6dd588f24a44133b9e4d7b4f2d4f18b321cc9'
PIN='12a5a8a7abf1ebc3211256ecd8cd349a77cb3a0a007b866f5e5a97957ce6aab1'
def sha(x):return hashlib.sha256(x).hexdigest()
def patch(html,labels,font):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('native check anchor drift '+a[:100])
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed DOS1f3 profile')
    src=profile_source(font,True)
    old,_,ol,_,og=stage(src);new,_,nl,rep,ng=checked(src)
    if sha(new)!=PIN or ol!=labels:raise ValueError('checked ROM pin mismatch')
    a=struct.unpack('<57344H',old);b=struct.unpack('<57344H',new)
    if [(i,a[i],b[i]) for i in range(24576,49152) if a[i]!=b[i]]!=[(29189,23692,23727),(32962,23644,23679)] or ng!=[x+35 for x in og]:raise ValueError('unrelated bank drift')
    for name in ('SHELL_MOUNT','FS_HEADER_BEGIN','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','KEY_POLL','SHELL_OUTPUT_DONE','LOOKUP_BEGIN','LOOKUP_RESULT','CONSOLE_STEP','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE'):
        if ol[name]!=nl[name]:raise ValueError('existing host hook shifted '+name)
    packed=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+packed(a[:32768])+';','const ROM='+packed(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')])
    once('bankedDesktop('+packed(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+');','bankedDesktop('+packed(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+');')
    once(' #nativeProof=null;',' #nativeProof=null;\n #nativeCheckArm=null;\n #nativeCheckProof=null;')
    once('this.#nativeStage=null;this.#nativeProof=null;','this.#nativeStage=null;this.#nativeProof=null;this.#nativeCheckArm=null;this.#nativeCheckProof=null;')
    once('if(!s||s.token!==this.#media.capture()||this.mem[3254]!==2)return false;',
         '''if(!s||s.token!==this.#media.capture())return false;
  const marker=this.mem[3254];
  if(s.phase==="checking"){if(marker!==3&&marker!==4)return false;}
  else if(s.phase==="checked"){if(marker!==4)return false;}
  else if(marker!==2)return false;''')
    once('this.mem.set(lease,3250);this.mem[3254]=2;', '''this.#nativeStage.checkArm=this.#nativeCheckArm;this.#nativeCheckArm=null;
  this.mem.set(lease,3250);this.mem[3254]=2;''')
    once('this.#nativeDrop();\n   if(h.beginMount(this.#mountObservation()))this.#nativeStart();return;',
         '''const arm=this.#nativeCheckArm;this.#nativeDrop();
   if(h.beginMount(this.#mountObservation())){this.#nativeCheckArm=arm;this.#nativeStart();}return;''')
    once('if(pc===6163){this.#nativeDrop();h.observeMountRequest(this.#mountObservation());return;}',
         'if(pc===6163){const arm=this.#nativeCheckArm;this.#nativeDrop();if(h.observeMountRequest(this.#mountObservation()))this.#nativeCheckArm=arm;return;}')
    once(' #observeMountHook(){',r'''
 // A different host-only opt-in. The returned object is not a guest
 // permission or replayable pin; the internal one-use arm is consumed
 // only by the actual completed native MOUNT response.
 armNextNativeCheck(pin){
  if(!this.armNextVerifiedMount(pin))return null;
  const ticket=Object.freeze({generation:pin.generation,sha256:pin.sha256});
  this.#nativeCheckArm={ticket,pin};return ticket;
 }
 #nativeBeginCheck(){
  const s=this.#nativeStage,p=this.#nativeProof,g=this.#media.currentMountReceipt();
  if(!s?.checkArm)return;
  const arm=s.checkArm;s.checkArm=null;
  if(!p||!g||p.mount!==g||p.receipt!==this.currentVerifiedNativeStage()||
     arm.pin.generation>=g.generation||arm.ticket.sha256!==g.sha256||arm.pin.sha256!==g.sha256||
     !this.#nativeState(s,3,s.next)||!AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="checking";s.checkMount=g;s.checkSelector=this.#nativeSelector();
  s.checkReads=0;s.checkBad=false;s.checkMarker=false;s.checkState=false;
  this.#nativeProof=null;this.mem[3254]=3;
 }
 #nativeFinishCheck(){
  const s=this.#nativeStage,g=this.#media.currentMountReceipt();
  if(!s||s.phase!=="checking"||!g||g!==s.checkMount||g!==this.currentVerifiedMount()||
     this.mem[3254]!==4||s.checkBad||s.checkReads!==16*s.next||!s.checkMarker||!s.checkState||!this.#nativeState(s,4,s.next)||s.checkSelector!==this.#nativeSelector()||
     !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records))return this.#nativeFail();
  s.phase="checked";
  const receipt=Object.freeze({generation:g.generation,sha256:g.sha256,entryCount:g.entryCount,recordWords:16*g.entryCount});
  this.#nativeCheckProof={receipt,mount:g};return true;
 }
 currentVerifiedNativeCheck(){
  const s=this.#nativeStage,p=this.#nativeCheckProof;
  if(!p)return null;
  if(!s||s.phase!=="checked"||p.mount!==this.currentVerifiedMount()||!this.#nativeState(s,4,s.next)||
     !AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)){this.#nativeFail();return null;}
  return p.receipt;
 }
 isVerifiedNativeCheckCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeCheck();}
 #observeMountHook(){''')
    # Observe the actual decoded C-instruction after its effective memory
    # read/write. A forced return PC plus plausible RAM is not proof.
    once('   if(dest&1)this.write(oldA,out);if(dest&2)this.d=out;if(dest&4)this.a=out;',
         '   if(dest&1)this.write(oldA,out);if(dest&2)this.d=out;if(dest&4)this.a=out;\n'
         '   if(this.#nativeStage?.phase==="checking")this.#nativeCheckRetired(w,oldA,y,out,dest);')
    once(' #nativeFinishCheck(){',f''' #nativeCheckRetired(w,a,y,out,dest){{
  const s=this.#nativeStage;
  if((w&0x1000)&&a>=0x7000){{
   const i=s.checkReads++;
   if(this.pc!=={nl["PUBLISH_READ"][1]+2}||this.instructionPage!==3||
      this.bank!==218||!this.protect||i>=16*s.next||(a&4095)!==i||
      y!==s.records[i>>4]?.[i&15])s.checkBad=true;
  }}
  if((dest&1)&&a===3254){{
   if(this.pc!=={nl["PUBLISH_COMMIT"][1]+3}||this.instructionPage!==3||
      out!==4||s.checkMarker||s.checkState||s.checkReads!==16*s.next)s.checkBad=true;
   s.checkMarker=true;
  }}
  if((dest&1)&&a===3521&&out===4){{
   if(this.pc!=={nl["PUBLISH_COMMIT"][1]+5}||this.instructionPage!==3||!s.checkMarker||s.checkState)s.checkBad=true;
   s.checkState=true;
  }}
 }}
 #nativeFinishCheck(){{''')
    once('if(pc===969&&h.phase==="output-done"){if(h.observeIdle(this.#mountObservation())){if(this.#nativeStage)this.#nativeFinalize();}else this.#nativeDrop();return;}',
         f'if(pc==={nl["DOS1D_CHECK_BOUNDARY"][1]}&&h.phase==="output-done"){{if(h.observeIdle(this.#mountObservation())){{if(this.#nativeStage&&this.#nativeFinalize())this.#nativeBeginCheck();}}else this.#nativeDrop();return;}}\n'
         f'  if(pc==={nl["DOS1D_CHECK_RETURN"][1]}&&this.#nativeStage?.phase==="checking"){{this.#nativeFinishCheck();return;}}')
    once('DOS1f3 staged native directory candidate (test only)','DOS1f4a native publication preflight (test only)')
    return html,nl,rep
def build(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    candidate,labels,rep=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(candidate);l.write_text(json.dumps(labels))
    print('PASS native check candidate',PIN,rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
