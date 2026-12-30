"use strict";
const assert=require("node:assert/strict"),crypto=require("node:crypto");
const {AtlasImmutableMedia}=require("./atlas_immutable_media.js");
const hash=b=>crypto.createHash("sha256").update(b).digest("hex");
async function main(){
 let checks=0;const ck=(actual,expected)=>{assert.deepEqual(actual,expected);checks++};
 let bytes=Uint8Array.from({length:1024},(_,i)=>(i*31+(i>>>8))&255),pin=hash(bytes),expected=bytes.slice();
 const media=new AtlasImmutableMedia(),other=new AtlasImmutableMedia();
 ck(media.capture(),null);ck(media.readWords(null,0),null);
 media.replace(bytes);let token=media.capture();ck(Object.isFrozen(token),true);
 bytes.fill(0);media.snapshot().fill(42);ck(media.snapshot(),expected);
 for(let i=0;i<2;i++){
  const w=media.readWords(token,i);
  for(let j=0;j<256;j++)ck(w[j],expected[i*512+j*2]|expected[i*512+j*2+1]<<8);
  w.fill(1234);ck(media.readWords(token,i)[0],expected[i*512]|expected[i*512+1]<<8);
 }
 for(const i of [-1,2,65536,0.5,NaN,Infinity,"0",true,null])ck(media.readWords(token,i),null);
 ck(media.readWords({...token},0),null);other.replace(expected);ck(other.readWords(token,0),null);
 let v=await media.verifyPinned(pin,crypto.webcrypto.subtle);ck(media.isVerified(v),true);
 ck(v.sha256,pin);ck(media.isVerified({...v}),false);
 await assert.rejects(media.verifyPinned("0".repeat(64),crypto.webcrypto.subtle));checks++;
 ck(media.isVerified(v),false);v=await media.verifyPinned(pin,crypto.webcrypto.subtle);
 await assert.rejects(media.verifyPinned(pin.toUpperCase(),crypto.webcrypto.subtle));checks++;
 ck(media.isVerified(v),false);
 v=await media.verifyPinned(pin,crypto.webcrypto.subtle);
 let generation=token.generation;
 media.rotate();ck(media.capture().generation>generation,true);ck(media.readWords(token,0),null);ck(media.isVerified(v),false);
 token=media.capture();v=await media.verifyPinned(pin,crypto.webcrypto.subtle);
 let resolve;const delayed={digest:()=>new Promise(r=>resolve=r)};
 const pending=media.verifyPinned(pin,delayed);
 media.replace(expected);resolve(crypto.createHash("sha256").update(expected).digest().buffer.slice(0,32));
 await assert.rejects(pending,/changed/);checks++;ck(media.readWords(token,0),null);ck(media.isVerified(v),false);
 token=media.capture();
 // Older digest completion cannot supersede a newer verification.
 const p=media.verifyPinned(pin,delayed);let first=resolve;
 const q=media.verifyPinned(pin,delayed);let second=resolve;
 const digest=Uint8Array.from(Buffer.from(pin,"hex")).buffer;
 second(digest);v=await q;first(digest);await assert.rejects(p,/changed/);checks++;ck(media.isVerified(v),true);
 for(const b of [new Uint8Array(0),new Uint8Array(513),new Uint8Array(32768*512),[],new Uint16Array(512),new Uint8Array(new SharedArrayBuffer(512))]){
  assert.throws(()=>media.replace(b));checks++;ck(media.capture(),token);
 }
 media.replace(null);ck(media.capture(),null);ck(media.readWords(token,0),null);ck(media.isVerified(v),false);
 media.replace(expected);token=media.capture();media.retire();ck(media.capture(),null);ck(media.readWords(token,0),null);assert.throws(()=>media.replace(expected));checks++;
 console.log("PASS immutable media:",checks,"checks");
}
main().catch(e=>{console.error(e);process.exitCode=1});
