/* DOS1f4b2a: trusted, test-only host proof of one actual ATX3 load.
 * Nothing in this helper writes a guest word, raises a native grant,
 * accepts a raw memory pointer, or replaces the actual native loader.
 */
(function(root){
"use strict";
const same=(a,b)=>a?.length===b?.length&&b.every((v,i)=>a[i]===v);
function packedName(name){
 if(typeof name!=="string"||name.length<1||name.length>16||!/^[A-Z0-9]/.test(name)||/[^A-Z0-9._-]/.test(name))return null;
 const words=Array(8).fill(0);for(let i=0;i<name.length;i++)words[i>>1]|=name.charCodeAt(i)<<(8*(i&1));
 return [name.length,...words];
}
function validATX3(w,bytes,mode){
 if(bytes<28||bytes>4096||bytes%4||w[0]!==21569||w[1]!==13144||w[2]!==3||w[3]!==24)return false;
 const n=w[4],flags=w[5];if(n<1||n>1018||24+4*n!==bytes||flags<1||flags>3||!(flags&mode)||w[8]<1||w[8]>2048||w[9]<1||w[9]>32767||w[10]||w[11])return false;
 if((flags&1?w[6]>=n:w[6]!==65535)||(flags&2?w[7]>=n:w[7]!==65535))return false;
 for(let i=0;i<n;i++){
  const op=w[12+2*i],arg=w[13+2*i];
  if(op<1||op===17||op>21)return false;
  if(op===1)continue;
  if(op===18){if(arg<32||arg>41)return false;}
  else if(op===13||op===14){if(arg>=n)return false;}
  else if(op===15||op===16){if(arg>=64)return false;}
  else if(arg!==0)return false;
 }
 return true;
}
// meta comes from the independently pinned provider; bytes is its copy,
// never guest RAM. The exact canonical name and five result words must
// select the same record; only that file's bounded extent is inspected.
function expectation(meta,bytes,name,mode,query,result){
 const q=packedName(name),wanted=mode==='TEXT'?1:mode==='GUI'?2:0;
 if(!q||!wanted||!same(query,q)||!(bytes instanceof Uint8Array)||!meta||!Array.isArray(meta.records)||meta.records.length>256)return null;
 const i=meta.records.findIndex(r=>same(r.slice(1,10),q));if(i<0)return null;
 const r=meta.records[i];if(!same(result,r.slice(10,15)))return null;
 const [lba,sectors,size,hi,checksum]=r.slice(10,15);
 if(hi||size<28||size>4096||sectors!==Math.ceil(size/512)||lba<meta.header[3]||lba+sectors>meta.header[0]||(lba+sectors)*512>bytes.length)return null;
 const w=[];let sum=0;for(let j=0;j<sectors*256;j++){
  const a=lba*512+2*j,x=bytes[a],y=bytes[a+1];if((2*j>=size&&x)||(2*j+1>=size&&y))return null;
  const v=x|(y<<8);w.push(v);sum=(sum+v)&65535;
 }
 if(sum!==checksum||!validATX3(w,size,wanted))return null;
 return Object.freeze({filename:name,mode,wanted,lba,sectors,size,checksum,recordIndex:i,words:Object.freeze(w),imageWords:size/2});
}
class AtlasNativeAppTrace{
 constructor(e,labels,identity){
  this.e=e;this.l=labels;this.id=identity;this.stage='lookup';this.detached=false;this.requests=0;this.strobes=0;this.lines=0;this.reads=0;this.stores=0;this.validationReads=0;this.validationDone=0;this.copyReads=0;this.copyStores=0;this.receipt=null;
  this.fileStarted=false;this.sizeCleared=false;this.final=false;this.finalChecks=0;this.sizeWritten=false;this.loaded=false;this.launch=false;this.consumed=false;this.high=false;this.owner=false;this.render=false;
  this.path=0;this.bad=false;
 }
 fail(){this.bad=true;this.receipt=null;return false;}
 // Only the specific command=4 retirement can trigger the ordinary
 // recheck revocation without also relinquishing this pending trace.
 canDetach(c){const m=c.mem;return !this.bad&&!this.detached&&this.stage==='selected'&&m[155]===5&&m[43]===4&&m[44]===9;}
 detach(){this.detached=true;}
 live(c,token){const m=c.mem,e=this.e,i=this.id;
  return !this.bad&&token===i.token&&m[9926]===0&&m[20]===2&&m[189]===1&&m[187]===i.completion&&m[9664]===(e.wanted===2?3:1)&&!c.storageBad&&!c.storageReject&&m[3521]===4&&m[3522]===i.count&&m[3341]===0&&m[3342]===0&&m[3277]===0&&m[3526]===0&&
   (!this.detached||(m[3254]===0&&m[3250]===0&&m[3251]===0&&m[3252]===0&&m[3253]===0));
 }
 fileMatches(c){const m=c.mem,w=this.e.words;return w.every((v,i)=>m[4096+i]===v);}
 imageAddress(i){return i<1632?14752+i:2368+i-1632;}
 imageMatches(c){const m=c.mem,e=this.e;for(let i=0;i<e.imageWords;i++)if(m[this.imageAddress(i)]!==e.words[i])return false;return true;}
 ownerMatches(c){const m=c.mem,i=this.id;return i.ownerHigh<65535&&m[3610]===i.ownerHigh+1&&m[3611]===i.ownerHigh+1&&m[3615]===0&&m[3614]===0&&m[2785]===1&&m[2802]===this.e.wanted;}
 boundaryMatches(c,idle){const m=c.mem;return this.ownerMatches(c)&&m[155]===14&&m[43]===0&&m[44]===12&&m[2805]===this.e.wanted&&m[131]===this.e.size&&m[3545]===0&&m[3548]===0&&idle;}
 // Actual PC entry hooks are supplementary. Ordered decoded read/write
 // events below are required too; plausible RAM or forced PCs alone
 // cannot create evidence.
 before(c,token,idle,metadata){
  if(!this.live(c,token))return this.fail();
  const m=c.mem,p=c.pc,l=this.l,e=this.e;
  if(this.receipt){if(!this.boundaryMatches(c,idle))return this.fail();return true;}
  if(l.denied.includes(p)&&p<24576)return this.fail();
  if(this.stage==='lookup'||this.stage==='selected'){
   if(m[155]!==5||m[44]!==9)return this.fail();
  }else if(this.stage!=='owner'&&this.stage!=='rendered'){
   if(m[155]!==6||![9,11,12].includes(m[44]))return this.fail();
  }else if(![6,13,14].includes(m[155])||m[44]!==12||(this.stage==='owner'&&m[155]===14))return this.fail();
  if(p===l.fileBegin){if(this.stage!=='loading'||this.fileStarted||!this.detached||m[43]!==4||m[44]!==9||!idle||!same(m.slice(110,115),[e.lba,e.sectors,e.size,0,e.checksum]))return this.fail();this.fileStarted=true;}
  if(p===l.fileFinal){if(this.stage!=='loading'||this.final||this.requests!==e.sectors||this.strobes!==e.sectors||this.lines!==e.sectors||this.reads!==e.words.length||this.stores!==e.words.length||m[133]!==0||m[134]!==0||m[135]!==e.checksum||m[136]!==e.checksum||m[137]!==4096+e.words.length||!this.fileMatches(c))return this.fail();this.final=true;}
  if(p===l.runStart){if(this.stage!=='verified'||this.path!==0||!this.fileMatches(c))return this.fail();this.path=1;}
  if(p===l.appBegin){if(this.path!==1||!this.fileMatches(c))return this.fail();this.path=2;}
  if(p===l.atxLoad){if(this.path!==2||!this.fileMatches(c)||m[131]!==e.size||m[44]!==12)return this.fail();this.path=3;}
  if(p===l.atxValidated){const n=(e.size-24)/4;if(this.path!==3||!this.fileMatches(c)||m[2786]!==n||m[2788]!==0||m[2787]!==4108+2*n||this.validationReads!==2*n||this.validationDone!==n)return this.fail();this.path=4;}
  if(p===l.atxOK){if(this.path!==4||this.copyReads!==e.imageWords||this.copyStores!==e.imageWords||!this.imageMatches(c)||!this.fileMatches(c))return this.fail();this.path=5;}
  if(p===l.appLoaded){if(this.path!==5||!this.loaded||m[2785]!==1||!this.imageMatches(c))return this.fail();this.path=6;}
  if(p===l.startMode){if(this.path!==6||!this.launch||m[3615]!==1||m[3610]!==0||m[3611]!==this.id.ownerHigh||m[2802]!==e.wanted||!this.imageMatches(c))return this.fail();this.path=7;}
  if(p===l.ownerDone){if(this.path!==7||!this.consumed||!this.high||!this.owner||!this.ownerMatches(c)||!this.imageMatches(c))return this.fail();this.stage='owner';this.path=8;}
  if(p===l.renderOK){if(this.stage!=='owner'||this.path!==8||m[155]!==13||!this.ownerMatches(c)||m[2805]!==e.wanted)return this.fail();this.render=true;}
  if(this.stage==='rendered'){
   if(p!==l.renderOK+4){if(c.saved?.pc===l.renderOK+4&&c.irqSource===2&&c.vectors[2]===l.timer)return true;return this.fail();}
   if(!this.boundaryMatches(c,idle)||!this.imageMatches(c)||!metadata())return this.fail();
   this.receipt=Object.freeze({kind:'app-payload-proof',generation:this.id.generation,sha256:this.id.sha256,entryCount:this.id.count,filename:e.filename,mode:e.mode,byteLength:e.size,owner:this.id.ownerHigh+1,fileRequests:this.requests,halReadStrobes:this.strobes,fileSectorReads:this.lines,fileWordStores:this.stores,nativeValidationReads:this.validationReads,nativeValidatedInstructions:this.validationDone,imageWordStores:this.copyStores});
  }
  return true;
 }
 line(c,token,lba,line){const e=this.e,i=this.lines;
  if(this.stage!=='loading'||!this.fileStarted||!this.sizeCleared||token!==this.id.token||i>=e.sectors||this.requests!==i+1||this.strobes!==i+1||lba!==e.lba+i||this.stores!==i*256||!(line instanceof Uint16Array)||line.length!==256)return this.fail();
  for(let j=0;j<256;j++)if(line[j]!==e.words[i*256+j])return this.fail();this.lines++;return true;
 }
 retired(c,w,a,y,out,dest){
  if(this.bad||this.receipt)return !this.bad;
  const m=c.mem,p=c.pc,l=this.l,e=this.e,store=!!(dest&1),read=!!(w&0x1000);
  if(p>=24576)return true;
  if(store&&p===l.lookupCommand){if(this.stage!=='lookup'||a!==43||out!==4)return this.fail();this.stage='selected';}
  if(store&&p===l.lookupState){if(this.stage!=='selected'||!this.detached||a!==155||out!==6)return this.fail();this.stage='loading';}
  if(store&&p===l.fileBegin+3){if(!this.fileStarted||this.sizeCleared||a!==131||out!==0)return this.fail();this.sizeCleared=true;}
  if(store&&p===l.fileSubmit){const i=this.requests;if(this.stage!=='loading'||!this.fileStarted||!this.sizeCleared||i>=e.sectors||i!==this.lines||i!==this.strobes||this.stores!==i*256||a!==27||out!==1||m[132]!==e.lba+i||m[28]!==e.lba+i||m[29]!==0||m[30]!==0)return this.fail();this.requests++;}
  if(store&&a===25728&&out===2){const i=this.strobes;if(p!==l.halRead||this.stage!=='loading'||i>=e.sectors||this.requests!==i+1||this.lines!==i||c.requestLBA!==e.lba+i||!c.storageBusy)return this.fail();this.strobes++;}
  if(p===l.fileRead){if(!read||!this.fileStarted||this.reads!==this.stores||this.reads>=this.lines*256||a!==3840+(this.reads&255)||y!==e.words[this.reads])return this.fail();this.reads++;}
  if(store&&p===l.fileStore){if(this.stage!=='loading'||this.stores+1!==this.reads||a!==4096+this.stores||out!==e.words[this.stores])return this.fail();this.stores++;}
  else if(store&&this.stage==='loading'&&a>=4096&&a<4096+e.words.length)return this.fail();
  if(p===l.fileFinal+1||p===l.fileFinal+5||p===l.fileFinal+7){const i=this.finalChecks;if(!this.final||!read||i>=3||p!==l.fileFinal+[1,5,7][i]||a!==[134,136,135][i]||y!==[0,e.checksum,e.checksum][i]||out!==[0,e.checksum,0][i])return this.fail();this.finalChecks++;}
  if(store&&p===l.fileSuccess+3){if(!this.final||this.finalChecks!==3||this.sizeWritten||a!==131||out!==e.size)return this.fail();this.sizeWritten=true;}
  if(store&&p===l.fileSuccess+7){if(!this.sizeWritten||this.stage!=='loading'||a!==44||out!==12||!this.fileMatches(c))return this.fail();this.stage='verified';}
  if(p===l.validateOpcode||p===l.validateOperand){const i=this.validationReads;if(this.path!==3||!read||i>=e.imageWords-12||i!==2*this.validationDone+(p===l.validateOperand?1:0)||a!==4108+i||y!==e.words[12+i])return this.fail();this.validationReads++;}
  if(store&&p===l.validateDone){const i=this.validationDone,n=(e.size-24)/4;if(this.path!==3||i>=n||this.validationReads!==2*(i+1)||a!==2788||out!==n-i-1)return this.fail();this.validationDone++;}
  if(p===l.copyRead){if(this.path!==4||!read||this.copyReads!==this.copyStores||this.copyReads>=e.imageWords||a!==4096+this.copyReads||y!==e.words[this.copyReads])return this.fail();this.copyReads++;}
  if(store&&p===l.copyStore){if(this.path!==4||this.copyStores+1!==this.copyReads||a!==this.imageAddress(this.copyStores)||out!==e.words[this.copyStores])return this.fail();this.copyStores++;}
  if(store&&p===l.atxOK+1){if(this.path!==5||this.loaded||a!==2785||out!==1)return this.fail();this.loaded=true;}
  if(store&&p===l.appLoaded+8){if(this.path!==6||this.launch||a!==3615||out!==1)return this.fail();this.launch=true;}
  if(store&&p===l.startMode+7){if(this.path!==7||!this.launch||this.consumed||a!==3615||out!==0)return this.fail();this.consumed=true;}
  if(store&&p===l.ownerDone-3){if(this.path!==7||!this.consumed||this.high||a!==3611||out!==this.id.ownerHigh+1||out===0)return this.fail();this.high=true;}
  if(store&&p===l.ownerDone-1){if(this.path!==7||!this.high||this.owner||a!==3610||out!==this.id.ownerHigh+1||out===0)return this.fail();this.owner=true;}
  if(store&&p===l.renderOK+3){if(this.stage!=='owner'||!this.render||a!==155||out!==14)return this.fail();this.stage='rendered';}
  return true;
 }
 current(c,token,idle,metadata){return this.receipt&&this.live(c,token)&&this.boundaryMatches(c,idle)&&this.imageMatches(c)&&metadata()?this.receipt:null;}
}
const api={packedName,expectation,AtlasNativeAppTrace};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasNativeAppProofAPI=api;
})(typeof globalThis!=="undefined"?globalThis:this);
