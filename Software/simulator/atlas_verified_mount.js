/* DOS1f2: emulator-only verified mount evidence on the DOS1f1 provider.
 * The embedding JS host, exact pinned ROM and hooks are trusted.
 * This is not a guest privilege boundary, native lease or physical driver.
 */
(function(root){
"use strict";
const Media=(typeof module!=="undefined"&&module.exports?
 require("./atlas_immutable_media.js"):root.AtlasImmutableMediaAPI).AtlasImmutableMedia;
function equal(a,b){
 if(!Array.isArray(a)||!Array.isArray(b)||a.length!==b.length)return false;
 for(let i=0;i<a.length;i++)if(!Object.hasOwn(a,i)||a[i]!==b[i])return false;
 return true;
}
const word=n=>Number.isSafeInteger(n)&&n>=0&&n<=65535;
const fail=()=>{throw Error("Noncanonical AtlasFS metadata");};
function canonicalName(words,length){
 if(!word(length)||length<1||length>16||!Array.isArray(words)||words.length!==8)return null;
 for(let i=0;i<8;i++)if(!Object.hasOwn(words,i)||!word(words[i]))return null;
 const chars=[];for(let i=0;i<16;i++)chars.push((words[i>>1]>>(8*(i&1)))&255);
 if(chars.slice(length).some(x=>x!==0))return null;
 const name=String.fromCharCode(...chars.slice(0,length));
 return /^[A-Z0-9][A-Z0-9._-]{0,15}$/.test(name)?name:null;
}

// Independent metadata-only validator. A content pin authenticates the
// exact private byte copy; file checksums/padding still need per-file
// validation. No file data is read, returned or executed here.
function parseAtlasFSMetadata(bytes){
 if(!(bytes instanceof Uint8Array)||bytes.length<1024||bytes.length%512||bytes.length>32767*512)fail();
 const w=i=>bytes[2*i]|bytes[2*i+1]<<8;
 let sum=0;for(let i=0;i<256;i++){sum=(sum+w(i))&65535;if(i>=11&&w(i)!==0)fail();}
 if(sum||w(0)!==0x5441||w(1)!==0x5346||w(2)!==1||w(3)!==1)fail();
 const total=w(4),dir=w(6),count=w(7),data=w(8),checksum=w(9);
 if(total!==bytes.length/512||w(5)!==1||count>256||dir!==Math.max(1,Math.ceil(count/16))||data!==1+dir||data>total)fail();
 sum=0;for(let i=256;i<data*256;i++){sum=(sum+w(i))&65535;if(i>=256+16*count&&w(i)!==0)fail();}
 if(sum!==checksum)fail();
 const header=[total,dir,count,data,checksum],records=[],cache=[];
 let next=data,previous="";
 for(let i=0;i<count;i++){
  const r=Array.from({length:16},(_,j)=>w(256+16*i+j));
  if(r[0]!==1||r[15]!==0||r[1]<1||r[1]>16)fail();
  const name=canonicalName(r.slice(2,10),r[1]);
  if(name===null||name<=previous)fail();
  previous=name;
  const [base,sectors,lo,hi,fileSum]=r.slice(10,15),size=lo+65536*hi;
  if(sectors!==Math.ceil(size/512))fail();
  if(!sectors){if(base||size||fileSum)fail();}
  else{if(base!==next||base+sectors>total)fail();next+=sectors;}
  records.push(r);cache.push(...r.slice(1,10));
 }
 if(next!==total)fail();
 return {header,records,cache};
}

const frozenMeta=m=>Object.freeze({header:Object.freeze(m.header),records:Object.freeze(m.records.map(Object.freeze)),cache:Object.freeze(m.cache)});
class AtlasVerifiedMountMedia{
 #media=new Media();#arm=null;#request=null;#stage=null;#grant=null;
 #drop(){this.#arm=null;this.#request=null;this.#stage=null;this.#grant=null;return false;}
 #live(){return !!this.#stage&&this.#stage.token===this.#media.capture();}
 #same(o,s=this.#stage){
  return !!s&&o?.profile===2&&o.idle===true&&o.command===0&&
   o.count===s.meta.records.length&&o.cachePointer===6912+9*o.count&&
   equal(o.header,s.meta.header)&&equal(o.cache,s.meta.cache);
 }
 #currentGrant(){return this.#grant&&this.#grant.token===this.#media.capture()?this.#grant:null;}
 replace(bytes){this.#drop();this.#media.replace(bytes);}
 rotate(){this.#drop();this.#media.rotate();}
 retire(){this.#drop();this.#media.retire();}
 capture(){return this.#media.capture();}
 snapshot(){return this.#media.snapshot();}
 verifyPinned(pin,subtle){this.#drop();return this.#media.verifyPinned(pin,subtle);}
 isVerified(receipt){return this.#media.isVerified(receipt);}
 revokeEvidence(){return this.#drop();}
 armNextMount(receipt){
  // Fresh provider verification receipt, object identity, one arm only.
  if(this.#arm||!this.#media.isVerified(receipt))return this.#drop();
  this.#grant=null;this.#stage=null;this.#request=null;this.#arm=receipt;return true;
 }
 observeMountRequest(o){
  // A real shell request must precede the native header entry. Invalidate
  // any prior directory grant immediately, even if MOUNT is refused.
  this.#grant=null;this.#stage=null;
  if(!this.#arm||this.#request||o?.profile!==2||o.state!==1||o.command!==0||
     o.idle!==true||![0,2,3,4,5,6,8,9,10,12,13].includes(o.status)||!word(o.completion))return this.#drop();
  this.#request={completion:o.completion};return true;
 }
 beginMount(o){
  const arm=this.#arm,request=this.#request,authorized=!!request&&!!arm&&this.#media.isVerified(arm);
  this.#drop();
  // Mount rotates the ordinary receipt even if no arm, malformed media
  // or nonqualifying state. The private byte copy is unchanged by rotate.
  let meta=null;
  if(authorized&&o?.profile===2&&o.state===3&&o.command===1&&o.mounted===0&&o.idle===true&&o.completion===request.completion){
   try{meta=frozenMeta(parseAtlasFSMetadata(this.#media.snapshot()));}catch{}
  }
  this.#media.rotate();
  if(meta)this.#stage={kind:"mount",token:this.#media.capture(),sha256:arm.sha256,
      meta,nextLBA:0,nextEntry:0,phase:"reading",completion:request.completion};
  return !!this.#stage;
 }
 readWords(token,lba){
  const line=this.#media.readWords(token,lba);
  if(!line){this.#drop();return null;}
  if(this.#stage){
   const s=this.#stage;
   if(!this.#live()||token!==s.token||s.phase!=="reading"||lba!==s.nextLBA||lba>s.meta.header[1])this.#drop();
   else s.nextLBA++;
  }
  return line;
 }
 observeEntry(o){
  const s=this.#stage;if(!this.#live()||s.phase!=="reading")return this.#drop();
  const i=s.nextEntry,sector=1+Math.floor(i/16);
  if(i>=s.meta.records.length||o?.index!==i+1||o.pointer!==3840+16*(i%16)||s.nextLBA!==sector+1||
     !equal(o.words,s.meta.records[i]))return this.#drop();
  s.nextEntry++;return true;
 }
 observeDirectory(o){
  const s=this.#stage;
  if(!this.#live()||s.phase!=="reading"||!this.#same(o)||
     o.status!==7||o.operation!==(s.kind==="mount"?0:1)||o.mounted!==(s.kind==="mount"?0:1)||
     s.nextLBA!==1+s.meta.header[1]||s.nextEntry!==s.meta.records.length)return this.#drop();
  s.phase="verified";return true;
 }
 observeMountOK(o){
  const s=this.#stage;
  if(!this.#live()||s.kind!=="mount"||s.phase!=="verified"||!this.#same(o)||
     o.state!==4||o.status!==8||o.mounted!==1||o.completion!==s.completion)return this.#drop();
  s.phase="mount-ok";return true;
 }
 observeOutputDone(o){
  const s=this.#stage;
  if(!this.#live()||s.kind!=="mount"||s.phase!=="mount-ok"||!this.#same(o)||
     o.state!==2||o.raw!==6||o.status!==8||o.mounted!==1||o.completion!==s.completion)return this.#drop();
  s.phase="output-done";return true;
 }
 observeIdle(o){
  const s=this.#stage;
  if(!this.#live()||s.kind!=="mount"||s.phase!=="output-done"||!this.#same(o)||
     o.state!==1||o.status!==8||o.raw!==6||o.mounted!==1||o.completion!==((s.completion+1)&65535))return this.#drop();
  const receipt=Object.freeze({generation:s.token.generation,sha256:s.sha256,entryCount:s.meta.records.length,directorySectors:s.meta.header[1]});
  this.#grant={token:s.token,meta:s.meta,receipt};this.#stage=null;return true;
 }
 beginLookup(o){
  const prior=this.#currentGrant();
  if(!prior||this.#stage||o?.profile!==2||o.state!==5||o.command!==3||o.mounted!==1||o.idle!==true||!word(o.completion)||![8,9,10,12,13].includes(o.status)||
     o.count!==prior.meta.records.length||o.cachePointer!==6912+9*o.count||
     !equal(o.header,prior.meta.header)||!equal(o.cache,prior.meta.cache))return this.#drop();
  this.#grant=null;
  this.#stage={kind:"lookup",token:prior.token,meta:prior.meta,prior,nextLBA:1,nextEntry:0,phase:"reading",completion:o.completion};
  return true;
 }
 observeLookupResult(){
  const s=this.#stage;
  if(!this.#live()||s.kind!=="lookup"||s.phase!=="verified")return this.#drop();
  s.phase="lookup-result";return true;
 }
 observeLookupComplete(o){
  const s=this.#stage;
  if(!this.#live()||s.kind!=="lookup"||s.phase!=="lookup-result"||!this.#same(o)||
     o.state!==5||o.mounted!==1||o.operation!==1||o.completion!==s.completion||!Array.isArray(o.query)||o.query.length!==9||
     canonicalName(o.query.slice(1),o.query[0])===null)return this.#drop();
  const r=s.meta.records.find(r=>equal(r.slice(1,10),o.query));
  if(o.status!==(r?9:10)||!equal(o.result,r?r.slice(10,15):[0,0,0,0,0]))return this.#drop();
  this.#grant=s.prior;this.#stage=null;return true;
 }
 validateCurrent(o){
  const g=this.#currentGrant();if(!g)return false;
  // Validate the retained live metadata when exposed by the host;
  // pending reads are not a fresh result, so the caller checks idle.
  if(!this.#same(o,g)||o.mounted!==1||![8,9,10,12,13].includes(o.status))return this.#drop();
  return true;
 }
 currentMountReceipt(){return this.#currentGrant()?.receipt??null;}
 isMountReceiptCurrent(receipt){return !!receipt&&receipt===this.currentMountReceipt();}
 metadataSnapshot(receipt){
  if(!this.isMountReceiptCurrent(receipt))return null;
  const m=this.#grant.meta;return {header:m.header.slice(),records:m.records.map(r=>r.slice()),cache:m.cache.slice()};
 }
 // Only the pinned hooks query this state. No guest-visible lease.
 get phase(){return this.#stage?.phase??null;}
 get operation(){return this.#stage?.kind??null;}
 get hasEvidence(){return !!(this.#arm||this.#stage||this.#grant);}
}
const api={AtlasVerifiedMountMedia,parseAtlasFSMetadata};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
else root.AtlasVerifiedMountAPI=api;
})(typeof globalThis!=="undefined"?globalThis:this);
