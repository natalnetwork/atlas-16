"use strict";
// Independent small AtlasFS image; checks actual wrapper lifecycle, not
// production authorization. No native RAM lease or physical device.
const assert=require("node:assert/strict"),crypto=require("node:crypto");
const {AtlasVerifiedMountMedia,parseAtlasFSMetadata}=require("./atlas_verified_mount.js");
const hash=b=>crypto.createHash("sha256").update(b).digest("hex");
function fixture(){
 const b=new Uint8Array(1536),v=new DataView(b.buffer),set=(n,w)=>v.setUint16(n*2,w,true);
 // Two sorted entries: A (empty), B.TXT (three bytes in LBA2).
 const one=[1,1,65,0,0,0,0,0,0,0,0,0,0,0,0,0];
 const two=[1,5,0x2e42,0x5854,0x54,0,0,0,0,0,2,1,3,0,0x4241+67,0];
 for(const [i,w] of [...one,...two].entries())set(256+i,w);
 b.set([65,66,67],1024);
 const sum=(start,count)=>{let n=0;for(let i=start;i<start+count;i++)n=(n+v.getUint16(i*2,true))&65535;return n};
 const h=[0x5441,0x5346,1,1,3,1,1,2,2,sum(256,256),0];
 h[10]=(-h.reduce((a,x)=>a+x,0))&65535;h.forEach((w,i)=>set(i,w));
 return {b,header:[3,1,2,2,h[9]],records:[one,two],cache:[...one.slice(1,10),...two.slice(1,10)]};
}
const pre=(lookup=false)=>({profile:2,state:lookup?5:3,command:lookup?3:1,mounted:lookup?1:0,idle:true,status:8,completion:12});
function meta(f,lookup=false){return {profile:2,status:7,command:0,mounted:lookup?1:0,idle:true,operation:lookup?1:0,header:f.header.slice(),count:2,cachePointer:6912+18,cache:f.cache.slice()};}
function commit(f,lookup=false){return {...meta(f,lookup),state:lookup?5:4,status:lookup?9:8,mounted:1,completion:12};}
function begin(media,o=pre()){media.observeMountRequest({profile:2,state:1,command:0,status:8,idle:true,completion:12});return media.beginMount(o);}
function drive(media,f,lookup=false){
 const token=media.capture();
 if(!lookup)assert(media.readWords(token,0));
 assert(media.readWords(token,1));
 for(let i=0;i<2;i++)media.observeEntry({index:i+1,pointer:3840+i*16,words:f.records[i].slice()});
 assert(media.observeDirectory(meta(f,lookup)));
}
async function main(){
 let checks=0;const ck=(a,b)=>{assert.deepEqual(a,b);checks++};
 const f=fixture(),pin=hash(f.b),m=new AtlasVerifiedMountMedia(),other=new AtlasVerifiedMountMedia();
 ck(parseAtlasFSMetadata(f.b),{header:f.header,records:f.records,cache:f.cache});
 // Independently mutate header, checksum, extent, order and padding.
 for(const offset of [0,4,10,20,22,510,512,514,516,532,542,544,546,548,564,574,576,1022]){
  const corrupt=f.b.slice();corrupt[offset]^=1;assert.throws(()=>parseAtlasFSMetadata(corrupt));checks++;
 }
 m.replace(f.b);other.replace(f.b);
 let v=await m.verifyPinned(pin,crypto.webcrypto.subtle);
 ck(m.armNextMount({...v}),false);ck(other.armNextMount(v),false);ck(m.armNextMount(v),true);
 ck(m.currentMountReceipt(),null);
 const old=m.capture();begin(m);ck(m.capture()===old,false);ck(m.isVerified(v),false);
 ck(m.currentMountReceipt(),null);drive(m,f);
 ck(m.currentMountReceipt(),null);ck(m.observeMountOK(commit(f)),true);ck(m.currentMountReceipt(),null);
 let done={...commit(f),state:2,status:8,raw:6,completion:12};ck(m.observeOutputDone(done),true);
 ck(m.currentMountReceipt(),null);
 ck(m.observeIdle({...done,state:1,completion:13}),true);
 let proof=m.currentMountReceipt();ck(!!proof,true);ck(proof.generation,m.capture().generation);
 ck(proof.sha256,pin);ck(proof.entryCount,2);ck(m.isMountReceiptCurrent({...proof}),false);
 ck(m.metadataSnapshot(proof),{header:f.header,records:f.records,cache:f.cache});
 const copied=m.metadataSnapshot(proof);copied.records[1][10]=123;ck(m.metadataSnapshot(proof).records[1][10],2);
 ck(m.beginLookup({...pre(true),header:f.header,count:2,cachePointer:6912+18,cache:f.cache}),true);
 ck(m.isMountReceiptCurrent(proof),false);drive(m,f,true);
 ck(m.observeLookupResult(),true);
 ck(m.observeLookupComplete({...commit(f,true),query:[5,0x2e42,0x5854,0x54,0,0,0,0,0],result:[2,1,3,0,0x4241+67]}),true);
 ck(m.currentMountReceipt(),proof);
 ck(m.beginLookup({...pre(true),header:f.header,count:2,cachePointer:6912+18,cache:f.cache}),true);
 drive(m,f,true);ck(m.observeLookupResult(),true);
 ck(m.observeLookupComplete({...commit(f,true),status:10,query:[1,90,0,0,0,0,0,0,0],result:[0,0,0,0,0]}),true);
 ck(m.currentMountReceipt(),proof);
 ck(m.validateCurrent({...commit(f,true),status:9}),true);
 const wrong={...commit(f,true),status:9,cache:f.cache.slice()};wrong.cache[1]^=1;
 ck(m.validateCurrent(wrong),false);ck(m.currentMountReceipt(),null);
 // Construct a fresh fully verified mount for the failed revalidation test.
 m.replace(f.b);v=await m.verifyPinned(pin,crypto.webcrypto.subtle);m.armNextMount(v);
 begin(m);drive(m,f);m.observeMountOK(commit(f));m.observeOutputDone(done);m.observeIdle({...done,state:1,completion:13});
 proof=m.currentMountReceipt();ck(!!proof,true);
 // Failed lookup revalidation permanently withdraws the proof.
 m.beginLookup({...pre(true),header:f.header,count:2,cachePointer:6912+18,cache:f.cache});m.readWords(m.capture(),1);
 m.observeEntry({index:1,pointer:3840,words:f.records[1]});ck(m.currentMountReceipt(),null);
 ck(m.observeDirectory(meta(f,true)),false);
 ck(m.metadataSnapshot(proof),null);
 // Plain remount not armed, stale receipt cannot start another stage.
 begin(m);ck(m.armNextMount(v),false);ck(m.currentMountReceipt(),null);
 // Explicit fresh verification, one-shot arm, stale/wrong order/read rejection.
 async function armed(){m.replace(f.b);const r=await m.verifyPinned(pin,crypto.webcrypto.subtle);ck(m.armNextMount(r),true);return r;}
 let r=await armed();ck(m.armNextMount(r),false);begin(m);ck(m.observeDirectory(meta(f)),false);
 r=await armed();ck(m.beginMount(pre()),false);ck(m.observeDirectory(meta(f)),false);
 r=await armed();const stale=m.capture();begin(m);ck(m.readWords(stale,0),null);ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m);m.readWords(m.capture(),1);ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m);m.readWords(m.capture(),0);m.readWords(m.capture(),0);ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m);m.readWords(m.capture(),1);m.readWords(m.capture(),0);
 for(let i=0;i<2;i++)m.observeEntry({index:i+1,pointer:3840+i*16,words:f.records[i]});
 ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m,{...pre(),idle:false});ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m,{...pre(),completion:13});ck(m.observeDirectory(meta(f)),false);
 r=await armed();m.observeMountRequest({profile:2,state:1,command:0,status:7,idle:true,completion:12});m.beginMount(pre());ck(m.observeDirectory(meta(f)),false);
 r=await armed();m.rotate();begin(m);ck(m.observeDirectory(meta(f)),false);
 r=await armed();m.replace(f.b);begin(m);ck(m.observeDirectory(meta(f)),false);
 r=await armed();await assert.rejects(m.verifyPinned("0".repeat(64),crypto.webcrypto.subtle));checks++;begin(m);ck(m.observeDirectory(meta(f)),false);
 r=await armed();begin(m);drive(m,f);ck(m.observeMountOK({...commit(f),header:[3,1,2,2,0]}),false);
 r=await armed();begin(m);drive(m,f);ck(m.observeMountOK({...commit(f),header:new Array(5)}),false);
 r=await armed();begin(m);m.readWords(m.capture(),0);m.readWords(m.capture(),1);
 ck(m.observeEntry({index:1,pointer:3840,words:new Array(16)}),false);
 r=await armed();begin(m);drive(m,f);m.observeMountOK(commit(f));m.observeOutputDone(done);ck(m.observeIdle({...done,state:1,completion:14}),false);
 r=await armed();begin(m);drive(m,f);m.revokeEvidence();ck(m.observeMountOK(commit(f)),false);
 r=await armed();let resolve;const pending=m.verifyPinned(pin,{digest:()=>new Promise(r=>resolve=r)});
 begin(m);resolve(Uint8Array.from(Buffer.from(pin,"hex")).buffer);await assert.rejects(pending,/changed/);checks++;
 ck(m.currentMountReceipt(),null);
 r=await armed();begin(m);drive(m,f);m.observeMountOK(commit(f));m.observeOutputDone(done);m.observeIdle({...done,state:1,completion:13});
 m.beginLookup({...pre(true),header:f.header,count:2,cachePointer:6912+18,cache:f.cache});drive(m,f,true);m.observeLookupResult();
 ck(m.observeLookupComplete({...commit(f,true),status:10,query:[1,97,0,0,0,0,0,0,0],result:[0,0,0,0,0]}),false);
 m.replace(f.b);v=await m.verifyPinned(pin,crypto.webcrypto.subtle);m.armNextMount(v);m.retire();ck(m.currentMountReceipt(),null);ck(m.armNextMount(v),false);
 console.log("PASS explicit mount/lookup authority:",checks,"checks");
}
main().catch(e=>{console.error(e);process.exitCode=1});
