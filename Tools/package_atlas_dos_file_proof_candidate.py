"""DOS1f4b2c exact opt-in host-only private-file payload proof."""
import argparse,hashlib,json,shutil,struct
from pathlib import Path
from package_atlas_cold_messages_candidate import create as prior,ROM_PIN,HTML_PIN as BASE_HTML
ROOT=Path(__file__).resolve().parents[1]
HTML_PIN="544e10abfe2db133b88084c58fa7c4134fa8f989e0c915ee48ffdc169bd378aa"
def sha(x):return hashlib.sha256(x).hexdigest()
def patch(html,labels,rom):
    if sha(html.encode())!=BASE_HTML or sha(rom)!=ROM_PIN:raise ValueError('unreviewed ROMBANK9i profile')
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('file proof anchor drift '+a[:120])
        html=html.replace(a,b,1)
    w=struct.unpack('<90112H',rom)
    def pc(n,off=0,page=None):
        p,a=labels[n];assert p==page,(n,p,page);return a+off
    def instruction(n,off,word,page=None):
        a=pc(n,off,page);assert w[a+(page or 0)*8192]==word,(n,off);return a
    l=dict(entry=pc('DOS1D_CALL_FILE'),query=pc('DOS1D_CALL_QUERY'),after=pc('DOS1D_AFTER_FILE'),returnJump=instruction('DOS1D_RESUME_FILE',10,60039),
      match=pc('FILE_MATCH_DONE',page=3),recordRead=instruction('SNAP_READ_RECORD',2,64528,3),success=pc('DATA_SUCCESS',page=3),
      submit=instruction('DATA_SUBMIT',261,58120,3),strobe=instruction('SECTOR_CHECK_DEVICE',40,58120),index=instruction('SECTOR_INDEX',11,58120),
      halRead=instruction('SECTOR_FETCH',15,64528),halStore=instruction('SECTOR_FETCH',18,58120),
      dataRead=instruction('DATA_WORD',2,64528,3),dataStore=instruction('DATA_STORE_WORD',4,58120,3),
      backLocal=instruction('DATA_READBACK',2,64528,3),backRead=instruction('DATA_READBACK',5,62672,3),
      fetch=pc('DATA_FETCH',page=3),fetchRead=instruction('DATA_FETCH',317,64528,3),fetchDone=pc('DATA_FETCH_DONE',page=3))
    # Pin every status/handle store location against the exact ROM.
    for n,ofs in [('DATA_SUCCESS',251),('DATA_SUCCESS',253),('DATA_SUCCESS',257),('DATA_SUCCESS',261),('DATA_SUCCESS',265),('DATA_SUCCESS',519),('DATA_FETCH',585),('DATA_FETCH',589),('DATA_FETCH',593),('DATA_FETCH',597),('DATA_FETCH',615),('DATA_FETCH_DONE',253)]:
        instruction(n,ofs,64984 if ofs==251 else 58120,3)
    helper=(ROOT/'Software/simulator/atlas_native_file_proof.js').read_text()
    once('class AtlasPlusCPU{',helper+'\nconst ATLAS_FILE_PROOF_LABELS=Object.freeze('+json.dumps(l,separators=(',',':'))+');\nclass AtlasPlusCPU{')
    once(' #nativeOwnerProof=null;',' #nativeOwnerProof=null;\n #nativeFileTrace=null;')
    once('this.#nativeOwnerProof=null;}','this.#nativeOwnerProof=null;this.#nativeFileTrace=null;}')
    code=r'''
 // Explicit private witness, not a new native grant or public file call.
 armNextNativeFileProof(receipt,filename){
  const o=this.#nativeOwnerProof,m=this.mem;
  if(this.#nativeFileTrace||!o||!receipt||receipt!==o.receipt||receipt!==this.currentVerifiedNativeOwnerGrant()||m[3545]||m[3548]||m[3546]===65535)return null;
  const e=AtlasNativeFileProofAPI.expectation(o.s.records,o.s.header,this.#media.snapshot(),filename);
  if(!e||!m[3575])return null;
  const id=Object.freeze({grant:o.receipt,token:o.s.token,owner:o.app.owner,mode:o.app.mode,generation:o.app.generation,sha256:o.app.sha256,high:m[3546],ticket:m[3575]});
  const t=new AtlasNativeFileProofAPI.AtlasNativeFileTrace(e,ATLAS_FILE_PROOF_LABELS,id);
  if(!t.ticketMatches(this))return null;
  this.#nativeFileTrace=t;return Object.freeze({kind:'native-file-proof-arm',filename,generation:id.generation,owner:id.owner});
 }
 #nativeFileLive(){
  const o=this.#nativeOwnerProof,t=this.#nativeFileTrace;
  return !!o&&!!t&&t.id.grant===o.receipt&&t.id.token===o.s.token&&t.id.owner===o.app.owner&&t.id.mode===o.app.mode&&this.#nativeOwnerLive(o);
 }
 #nativeFileBefore(){
  if(!this.#nativeFileTrace.before(this,this.#nativeFileLive(),this.#mountIdle()))this.#nativeDrop();
 }
 #nativeFileRetired(w,a,y,out,dest){
  const t=this.#nativeFileTrace;
  if(!t.retired(this,w,a,y,out,dest,this.#mountIdle()))this.#nativeDrop();
  else if(t.closed)this.#nativeFileTrace=null;
  else if(this.pc===ATLAS_FILE_PROOF_LABELS.returnJump&&t.receipt&&!t.inCall&&!this.#nativeOwnerMetadata(this.#nativeOwnerProof))this.#nativeDrop();
 }
 currentVerifiedNativeFileProof(){
  const t=this.#nativeFileTrace,m=this.mem;if(!t?.receipt||t.inCall||m[3525]||m[3526]||m[3277]||m[155]!==14||m[43])return null;
  if(!this.#nativeFileLive()||!this.#nativeOwnerMetadata(this.#nativeOwnerProof)||!this.#mountIdle()||!t.stageMatches(this)){this.#nativeDrop();return null;}
  return t.receipt;
 }
 isVerifiedNativeFileProofCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedNativeFileProof();}
'''
    once(' #observeMountHook(){',code+' #observeMountHook(){')
    anchor='  if(!this.#nativeOwnerPending&&!this.#nativeOwnerProof&&(pc===23313||pc===22547||pc===22559)&&(this.mem[3254]===6||this.mem[3254]===1))this.#nativeDrop();'
    once(anchor,anchor+'\n  if(this.#nativeFileTrace)this.#nativeFileBefore();')
    once('   if(this.#nativeOwnerProof)this.#nativeOwnerRecordRead(w,oldA,y);','   if(this.#nativeOwnerProof)this.#nativeOwnerRecordRead(w,oldA,y);\n   if(this.#nativeFileTrace)this.#nativeFileRetired(w,oldA,y,out,dest);')
    once('   if(this.#nativeAppTrace&&!this.#nativeAppTrace.line(this,token,this.#requestLBA,line))this.#nativeAppDrop();','   if(this.#nativeAppTrace&&!this.#nativeAppTrace.line(this,token,this.#requestLBA,line))this.#nativeAppDrop();\n   if(this.#nativeFileTrace&&!this.#nativeFileTrace.line(this,token,this.#requestLBA,line))this.#nativeDrop();')
    once('ROMBANK9i cold shell message overlay (test only)','DOS1f4b2c exact private file payload proof (test only)')
    if sha(html.encode())!=HTML_PIN:raise ValueError('file proof host drift '+sha(html.encode()))
    return html
def from_prior(source,out):
    out.mkdir(parents=True,exist_ok=True)
    for n in ('labels.json','manifest.json','partition.json','instruction_store.rom16le','APPS32.IMG','ALT.IMG'):
        shutil.copyfile(source/n,out/n)
    data=patch((source/'candidate.html').read_text(),json.loads((source/'labels.json').read_text()),(source/'instruction_store.rom16le').read_bytes())
    (out/'candidate.html').write_text(data)
    print('PASS explicit host-only private file proof candidate',sha(data.encode()),'unchanged ROM',ROM_PIN)
def create(sdk,font,out):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        src=Path(d);prior(sdk,font,src);from_prior(src,out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.sdk,a.font,a.out)
