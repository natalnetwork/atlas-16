"""DOS1f4b2a: isolated actual application proof in the trusted host only."""
import argparse,hashlib,json
from pathlib import Path
from package_atlas_dos_lookup_phase_candidate import build as prior,ROM_PIN
ROOT=Path(__file__).resolve().parents[1]
BASE_HTML='e8a375318d0b14c2c55474bf5795e2208401cd43419b742b43d89b68183bd6a6'
BASE_LABELS='3b994f64da0effee0c319d6ce1090e6a7072bf4fd712d113491ed8469d9420df'
HTML_PIN='abbf1bb02c17689e701842786b946a31dd5fc466613cc7ea4ddc2cc8600f4135'
def sha(b):return hashlib.sha256(b).hexdigest()
def app_labels(labels):
    def pc(n,off=0):
        page,addr=labels[n];assert page is None and 0<=addr+off<24576,(n,page,addr)
        return addr+off
    l=dict(lookupCommand=pc('SHELL_TYPE_LOOKUP',25),lookupState=pc('SHELL_TYPE_LOOKUP',29),fileBegin=pc('FILE_READ_BEGIN'),fileSubmit=pc('FILE_SUBMIT',9),halRead=pc('SECTOR_CHECK_DEVICE',40),fileRead=pc('FILE_WORD',2),fileStore=pc('FILE_STORE_WORD',4),fileFinal=pc('FILE_FINAL'),fileSuccess=pc('FILE_SUCCESS'),runStart=pc('SHELL_RUN_START'),appBegin=pc('SHELL_APP_BEGIN'),atxLoad=pc('ATX3_LOAD'),atxValidated=pc('ATX3_VALIDATED'),validateOpcode=pc('ATX3_CHECK_NEXT',6),validateOperand=pc('ATX3_CHECK_NEXT',12),validateDone=pc('ATX3_CHECK_DONE',1),copyRead=pc('ATX3_COPY',6),copyStore=pc('ATX3_COPY',9),atxOK=pc('ATX3_OK'),appLoaded=pc('SHELL_APP_LOADED'),startMode=pc('SHELL_APP_START_MODE'),ownerDone=pc('DOS_OWNER_ISSUE_DONE'),renderOK=pc('SHELL_APP_RENDER_OK'),timer=pc('TIMER_ISR'),denied=[pc(k) for k in ('SHELL_APP_EXIT','SHELL_APP_RESTORE','SHELL_APP_ERROR','SHELL_APP_QUARANTINE','SHELL_FONT_REQUIRED','SHELL_RUN_LEGACY','FILE_INVALID','FILE_TOO_LARGE','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_MOUNT','LOOKUP_BEGIN','DOS_OWNER_STOP','DOS1D_TRAP')])
    return l
def patch(html,labels):
    if sha(html.encode())!=BASE_HTML or sha(json.dumps(labels).encode())!=BASE_LABELS:raise ValueError('unreviewed phase candidate')
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('app proof anchor drift '+a[:120])
        html=html.replace(a,b,1)
    l=app_labels(labels)
    helper=(ROOT/'Software/simulator/atlas_native_app_proof.js').read_text()
    once('class AtlasPlusCPU{',helper+'\nconst ATLAS_APP_PROOF_LABELS=Object.freeze('+json.dumps(l,separators=(',',':'))+');\nclass AtlasPlusCPU{')
    once(' #nativeBasicPhase=false;',' #nativeBasicPhase=false;\n #nativeAppArm=null;\n #nativeAppTrace=null;\n #nativeAppStage=null;')
    once(' #nativeDrop(){',' #nativeDrop(keepApp=false){\n  if(!keepApp)this.#nativeAppDrop();')
    once('  const h=this.#media,s=this.#nativeStage,p=this.#nativeCheckProof,arm=this.#nativeLookupArm;', '  const h=this.#media,s=this.#nativeStage,p=this.#nativeCheckProof,arm=this.#nativeLookupArm,appArm=this.#nativeAppArm;')
    once('s?.phase==="checked"&&this.#nativeState(s,4,s.next)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);',
         's?.phase==="checked"&&this.#nativeState(s,4,s.next)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)&&\n    (!appArm||(appArm.lookupArm===arm.arm&&appArm.mode===(this.mem[9664]===3?"GUI":this.mem[9664]===1?"TEXT":null)&&AtlasNativeAppProofAPI.packedName(appArm.filename).every((v,i)=>v===this.mem[93+i])));')
    once('this.#nativeSuspended={s,mount:p.mount,resultWrites:0,statusWritten:false,bad:false};','this.#nativeSuspended={s,mount:p.mount,resultWrites:0,statusWritten:false,bad:false,appArm:appArm?.lookupArm===arm?.arm?appArm:null};')
    once('s.lookupResult=Object.freeze(Array.from(m.slice(110,115)));s.lookupQuery=Object.freeze([m[123],...m.slice(115,123)]);','s.lookupResult=Object.freeze(Array.from(m.slice(110,115)));s.lookupQuery=Object.freeze([m[123],...m.slice(115,123)]);s.appArm=t.appArm;')
    once('this.#nativeLookupProof={receipt,mount:g};return true;','this.#nativeLookupProof={receipt,mount:g};if(s.appArm)this.#nativeAppBegin(s,g);return true;')
    once('  if(this.#nativeStage?.phase==="rechecked"&&(this.mem[155]!==5||this.mem[43]!==0||this.mem[44]!==9))this.#nativeDrop();', '''  if(this.#nativeStage?.phase==="rechecked"&&(this.mem[155]!==5||this.mem[43]!==0||this.mem[44]!==9)){
   const transfer=!!this.#nativeAppTrace?.canDetach(this);
   this.#nativeDrop(transfer);if(transfer)this.#nativeAppTrace.detach();
  }''')
    once('  const h=this.#media,pc=this.pc;\n  // Before the native guard', '''  const h=this.#media,pc=this.pc;
  if(this.#nativeAppArm&&this.mem[187]!==this.#nativeAppArm.completion)this.#nativeAppDrop();
  if(this.#nativeAppTrace&&!this.#nativeAppTrace.before(this,h.capture(),this.#mountIdle(),()=>this.#nativeAppMetadata()))this.#nativeAppDrop();
  // Before the native guard''')
    once('   const line=this.#media.readWords(token,this.#requestLBA);','''   const line=this.#media.readWords(token,this.#requestLBA);
   if(this.#nativeAppTrace&&!this.#nativeAppTrace.line(this,token,this.#requestLBA,line))this.#nativeAppDrop();''')
    once('   if(this.#nativeSuspended&&this.#media.phase==="lookup-result")this.#nativeLookupRetired(oldA,out,dest);','''   if(this.#nativeSuspended&&this.#media.phase==="lookup-result")this.#nativeLookupRetired(oldA,out,dest);
   if(this.#nativeAppTrace&&!this.#nativeAppTrace.retired(this,w,oldA,y,out,dest))this.#nativeAppDrop();''')
    code=r'''
 // One opt-in names the exact application and requested mode. No guest
 // lease or executable privilege is created by the arm or by the proof.
 armNextNativeApplicationProof(receipt,filename,mode){
  if(this.#nativeAppArm||this.#nativeAppTrace||!AtlasNativeAppProofAPI.packedName(filename)||(mode!=="TEXT"&&mode!=="GUI"))return null;
  const lookupArm=this.armNextNativeLookupRecheck(receipt);if(!lookupArm)return null;
  const arm=Object.freeze({generation:receipt.generation,filename,mode});
  this.#nativeAppArm={arm,lookupArm,completion:this.mem[187],filename,mode};return arm;
 }
 #nativeAppDrop(){if(this.#nativeAppArm?.lookupArm===this.#nativeLookupArm?.arm)this.#nativeLookupArm=null;this.#nativeAppArm=null;this.#nativeAppTrace=null;this.#nativeAppStage=null;}
 #nativeAppBegin(s,g){
  const a=s.appArm,m=this.mem;s.appArm=null;
  if(!a||m[187]!==a.completion||m[9664]!==(a.mode==="GUI"?3:1)||m[3610]!==0||m[3611]===65535||m[3615]!==0||m[9926]!==0)return;
  const meta=this.#media.metadataSnapshot(g),bytes=this.#media.snapshot();
  const e=AtlasNativeAppProofAPI.expectation(meta,bytes,a.filename,a.mode,s.lookupQuery,s.lookupResult);
  if(!e)return;
  this.#nativeAppStage={token:s.token,header:s.header,lease:s.lease,records:s.records,count:s.next,cache:Object.freeze(meta.cache.slice())};
  this.#nativeAppTrace=new AtlasNativeAppProofAPI.AtlasNativeAppTrace(e,ATLAS_APP_PROOF_LABELS,{token:s.token,generation:g.generation,sha256:g.sha256,count:s.next,ownerHigh:m[3611],completion:m[187]});
 }
 #nativeAppMetadata(){
  const s=this.#nativeAppStage,m=this.mem;
  return !!s&&s.token===this.#media.capture()&&m[245]===s.count&&m[47]===s.count&&m[3521]===4&&m[3522]===s.count&&
    s.lease.every((v,i)=>m[3255+i]===v)&&s.header.every((v,i)=>m[45+i]===v&&m[3203+i]===v)&&m[244]===6912+9*s.count&&s.cache.every((v,i)=>m[6912+i]===v)&&AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records);
 }
 currentVerifiedNativeApplicationProof(){
  const t=this.#nativeAppTrace;if(!t?.receipt)return null;
  const r=t.current(this,this.#media.capture(),this.#mountIdle(),()=>this.#nativeAppMetadata());
  if(!r)this.#nativeAppDrop();return r;
 }
 isVerifiedNativeApplicationProofCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeApplicationProof();}
'''
    once(' #observeMountHook(){',code+' #observeMountHook(){')
    once('DOS1f4b1 BASIC phase isolation (test only)','DOS1f4b2a exact application payload proof (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('app proof host candidate drift ' + sha(html.encode()))
    return html

def build(sdk,font,out):
    prior(sdk,font,out)
    p=out/'candidate.html';l=out/'labels.json'
    if sha((out/'instruction_store.rom16le').read_bytes())!=ROM_PIN:raise ValueError('instruction store must remain unchanged')
    data=patch(p.read_text(),json.loads(l.read_text()));p.write_text(data)
    print('PASS host-only application proof candidate',sha(data.encode()),'unchanged ROM',ROM_PIN)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
