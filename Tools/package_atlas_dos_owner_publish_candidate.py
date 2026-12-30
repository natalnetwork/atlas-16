"""DOS1f4b2b explicit owner publication fixture; never a released SDK."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from package_atlas_dos_app_proof_candidate import build as prior,app_labels,HTML_PIN as BASE_HTML
from atlas_dos_native_check import build as native
from atlas_dos_native_owner_publish import build,REQUEST_OWNER,AUTH_OWNER,AUTH_MODE
from package_atlas_dir_glob import profile_source
BASE_LABELS='3b994f64da0effee0c319d6ce1090e6a7072bf4fd712d113491ed8469d9420df'
ROM_PIN='04faf6f5f847426dd36f07a4f3f72a4b9db03a5cc916d7db2b990645d3a2da32'
HTML_PIN='865f0508e7bea562e077e4353b8512769ea510f8eb2d64e6fc8ff93814f9e2cb'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels,font):
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed b2a candidate')
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('owner publish anchor drift '+a[:120])
        html=html.replace(a,b,1)
    src=profile_source(font,True)
    old,_,ol,_,og=native(src,profile=8,lookup_recheck=True,phase_isolation=True)
    new,manifest,nl,rep,ng=build(src)
    if ol!=labels or sha(new)!=ROM_PIN:raise ValueError('owner publish image drift')
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE')])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    # Remap the complete previous observer inventory, including the two
    # page1 phase-boundary PCs, only within the exact method body.
    names=('FS_HEADER_BEGIN','SHELL_MOUNT','LOOKUP_BEGIN','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','SHELL_OUTPUT_DONE','LOOKUP_RESULT','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_LOOKUP_BOUNDARY','DOS1D_LOOKUP_RETURN','BP_PHASE_ENTER')
    remap={ol[k][1]:nl[k][1] for k in names};remap[ol['BP_PHASE_RELEASE_STORE'][1]+1]=nl['BP_PHASE_RELEASE_STORE'][1]+1
    start=html.index(' #observeMountHook(){');end=html.index('\n retireMedia(){',start);body=html[start:end];seen=set()
    def pc(m):
        n=int(m[1]);seen.add(n);return 'pc==='+str(remap[n])
    mapped=re.sub(r'pc===(\d+)',pc,body)
    if seen!=set(remap):raise ValueError('previous observer inventory drift')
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
    q=lambda l:'const ATLAS_APP_PROOF_LABELS=Object.freeze('+json.dumps(app_labels(l),separators=(',',':'))+');'
    once(q(ol),q(nl))
    once(' #nativeAppStage=null;',' #nativeAppStage=null;\n #nativeOwnerPending=null;\n #nativeOwnerProof=null;')
    once('  if(!keepApp)this.#nativeAppDrop();','  if(!keepApp){this.#nativeAppDrop();this.#nativeOwnerPending=null;this.#nativeOwnerProof=null;}')
    once('count:s.next,cache:Object.freeze(meta.cache.slice())};','count:s.next,cache:Object.freeze(meta.cache.slice()),publish:!!a.publish};')
    once('  if(this.#nativeAppTrace&&!this.#nativeAppTrace.before(this,h.capture(),this.#mountIdle(),()=>this.#nativeAppMetadata()))this.#nativeAppDrop();',
         '  if(this.#nativeAppTrace&&!this.#nativeAppTrace.before(this,h.capture(),this.#mountIdle(),()=>this.#nativeAppMetadata()))this.#nativeAppDrop();\n  if(this.#nativeAppStage?.publish&&this.#nativeAppTrace?.receipt&&pc===RENDER_NEXT)this.#nativeOwnerBegin();'.replace('RENDER_NEXT',str(nl['SHELL_APP_RENDER_OK'][1]+4)))
    # The existing BASIC entry/active-phase observer must execute first.
    # Unknown lease words there are guest data and must never be sanitized.
    anchor='  if(this.mem[9926]!==0){this.#nativeDrop();h.revokeEvidence();return;}'
    owner_guard="""
  if(this.#nativeOwnerProof&&(!this.#nativeOwnerLive(this.#nativeOwnerProof)||((pc===QUERY_ENTRY||pc===FILE_ENTRY)&&!this.#nativeOwnerMetadata(this.#nativeOwnerProof))))this.#nativeDrop();
  if(!this.#nativeOwnerPending&&!this.#nativeOwnerProof&&(pc===APP_BOUNDARY||pc===QUERY_ENTRY||pc===FILE_ENTRY)&&(this.mem[3254]===6||this.mem[3254]===1))this.#nativeDrop();
  if(this.#nativeOwnerPending){
   const o=this.#nativeOwnerPending;
   if(o.s.token!==h.capture()||this.mem[155]!==14||this.mem[3610]!==o.app.owner||this.mem[3611]!==o.app.owner||this.mem[2805]!==o.mode||this.storageBad||this.storageReject)o.bad=true;
   if(pc===OWNER_RETURN){this.#nativeOwnerFinish();return;}
  }"""
    for tag,n in [('APP_BOUNDARY','DOS1D_APP_BOUNDARY'),('QUERY_ENTRY','DOS1D_CALL_QUERY'),('FILE_ENTRY','DOS1D_CALL_FILE'),('OWNER_RETURN','DOS1D_CHECK_RETURN')]:owner_guard=owner_guard.replace(tag,str(nl[n][1]))
    once(anchor,anchor+owner_guard)
    once('   if(this.#nativeAppTrace&&!this.#nativeAppTrace.retired(this,w,oldA,y,out,dest))this.#nativeAppDrop();','''   if(this.#nativeAppTrace&&!this.#nativeAppTrace.retired(this,w,oldA,y,out,dest))this.#nativeAppDrop();
   if(this.#nativeOwnerPending)this.#nativeOwnerRetired(w,oldA,y,out,dest);
   if(this.#nativeOwnerProof)this.#nativeOwnerRecordRead(w,oldA,y);''')
    code=r'''
 // A second explicit one-use arm opts into native owner publication.
 // Ordinary app proof opt-in remains read-only, even on this profile.
 armNextNativeOwnerPublication(receipt,filename,mode){
  const arm=this.armNextNativeApplicationProof(receipt,filename,mode);if(!arm)return null;
  this.#nativeAppArm.publish=true;return Object.freeze({generation:arm.generation,filename,mode,kind:'owner-publication-arm'});
 }
 #nativeOwnerBegin(){
  const app=this.currentVerifiedNativeApplicationProof(),s=this.#nativeAppStage,m=this.mem;
  if(!app||!s?.publish||this.#nativeOwnerPending||this.#nativeOwnerProof||m[3527]||m[3528]||m[3529]||m[3254]||m[3526]||!this.#mountIdle())return this.#nativeDrop();
  const mode=app.mode==='GUI'?2:1,selector=this.#nativeSelector();
  if(m[155]!==14||m[3610]!==app.owner||m[3611]!==app.owner||m[2802]!==mode||m[2805]!==mode||!this.#nativeAppMetadata())return this.#nativeDrop();
  this.#nativeOwnerPending={app,s,mode,selector,reads:0,stores:0,bad:false};
  this.#nativeAppDrop(); // consumed; new proof is a distinct transaction
  this.mem.set(s.lease,3250);this.mem[3528]=app.owner;this.mem[3254]=6; // marker last
 }
 #nativeOwnerRetired(w,a,y,out,dest){
  const o=this.#nativeOwnerPending,s=o.s;
  if((w&0x1000)&&a>=0x7000){
   const i=o.reads++;
   if(this.pc!==APP_READ_PC||this.instructionPage!==4||this.bank!==218||!this.protect||i>=16*s.count||(a&4095)!==i||y!==s.records[i>>4]?.[i&15])o.bad=true;
  }
  if((dest&1)&&[3527,3529,3342,3528,3341,3254,3521].includes(a)){
   const expected=[[3,3527,o.app.owner],[7,3529,o.mode],[11,3342,s.count],[13,3528,0],[15,3341,1],[17,3254,1],[21,3521,2]][o.stores++];
   if(!expected||this.instructionPage!==4||this.pc!==APP_COMMIT_PC+expected[0]||a!==expected[1]||out!==expected[2]||o.reads!==16*s.count)o.bad=true;
  }
 }
 #nativeOwnerRecordRead(w,a,y){
  const o=this.#nativeOwnerProof,s=o.s,pc=this.pc;
  const at=this.instructionPage===3&&pc===OWNER_RECORD_READ_PC;
  if(at||((w&0x1000)&&a>=0x7000&&this.bank===218)){
   const i=a&4095;
   if(!at||!(w&0x1000)||a<0x7000||this.bank!==218||!this.protect||i>=16*s.count||(i>>4)!==this.mem[3329]||y!==s.records[i>>4]?.[i&15])this.#nativeDrop();
  }
 }
 #nativeOwnerLive(o){
  const s=o.s,m=this.mem;
  return s.token===this.#media.capture()&&m[9926]===0&&m[20]===2&&m[189]===1&&m[3521]===2&&m[3522]===s.count&&m[3341]===1&&m[3342]===s.count&&m[3254]===1&&m[3527]===o.app.owner&&m[3528]===0&&m[3529]===o.mode&&m[3610]===o.app.owner&&m[3611]===o.app.owner&&m[3615]===0&&m[2785]===1&&m[2805]===o.mode&&[13,14].includes(m[155])&&s.lease.every((v,i)=>m[3250+i]===v&&m[3255+i]===v)&&!this.storageBad&&!this.storageReject;
 }
 #nativeOwnerMetadata(o){
  const s=o.s,m=this.mem;return m[245]===s.count&&m[47]===s.count&&m[244]===6912+9*s.count&&s.header.every((v,i)=>m[45+i]===v&&m[3203+i]===v)&&s.cache.every((v,i)=>m[6912+i]===v)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);
 }
 #nativeOwnerFinish(){
  const o=this.#nativeOwnerPending,m=this.mem;
  if(!o||o.bad||o.reads!==16*o.s.count||o.stores!==7||o.selector!==this.#nativeSelector()||m[3526]||m[3525]||m[3277]||!this.#mountIdle()||m[155]!==14||m[43]!==0||!this.#nativeOwnerLive(o)||!this.#nativeOwnerMetadata(o))return this.#nativeDrop();
  this.#nativeOwnerPending=null;
  const receipt=Object.freeze({kind:'native-owner-grant-fixture',generation:o.app.generation,sha256:o.app.sha256,filename:o.app.filename,mode:o.app.mode,owner:o.app.owner,entryCount:o.s.count,recordWords:o.reads});
  this.#nativeOwnerProof={...o,receipt};return true;
 }
 currentVerifiedNativeOwnerGrant(){
  const o=this.#nativeOwnerProof,m=this.mem;if(!o)return null;
  if(!this.#nativeOwnerLive(o)||!this.#nativeOwnerMetadata(o)){this.#nativeDrop();return null;}
  if(m[155]!==14||m[3526]!==0||m[43]!==0||!this.#mountIdle()||m[3545]===1)return null;
  return o.receipt;
 }
 isVerifiedNativeOwnerGrantCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeOwnerGrant();}
'''.replace('APP_READ_PC',str(nl['APP_READ'][1]+2)).replace('APP_COMMIT_PC',str(nl['APP_COMMIT'][1])).replace('OWNER_RECORD_READ_PC',str(nl['SNAP_READ_RECORD'][1]+2))
    once(' #observeMountHook(){',code+' #observeMountHook(){')
    once('DOS1f4b2a exact application payload proof (test only)','DOS1f4b2b owner-bound private publication (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('owner host candidate drift ' + sha(html.encode()))
    return html,nl,rep,new,manifest
def create(sdk,font,out):
    prior(sdk,font,out)
    h=out/'candidate.html';l=out/'labels.json'
    data,labels,rep,rom,manifest=patch(h.read_text(),json.loads(l.read_text()),font)
    h.write_text(data);l.write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit owner publication candidate',sha(rom),sha(data.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
