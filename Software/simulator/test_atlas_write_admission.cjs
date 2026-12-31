"use strict";
const assert=require("node:assert/strict");
const {AtlasWriteAdmission}=require(process.env.ATLAS_WRITE_ADMISSION_SOURCE||"./atlas_write_admission.js");
const MAX=(1n<<64n)-1n,sha="a".repeat(64);
const receipt=(generation=1,hash=sha,sectors=2)=>Object.freeze({generation:String(generation),image_name:"GEN-"+BigInt(generation).toString(16).toUpperCase().padStart(16,"0")+"-"+"b".repeat(32)+".IMG",sectors,sha256:hash});
const owner=(n=1,g=7,hash=sha)=>Object.freeze({kind:"native-owner-grant-fixture",generation:g,sha256:hash,mode:"GUI",owner:n,entryCount:2,recordWords:32});
function fixture(high=0n){
 const x={o:owner(),r:receipt(),m:null,recovery:Object.freeze({tag:1}),revocation:null,throwOwner:false,throwObserve:false};
 x.m=Object.freeze({nativeGeneration:7,receipt:x.r});x.observed=x.r;
 x.api=new AtlasWriteAdmission({boot:1n,leaseHigh:high,owner:()=>{if(x.throwOwner)throw Error();return x.o},mount:()=>x.m,
  observe:()=>{if(x.throwObserve)throw Error();return x.observed},recovery:()=>x.recovery,revocation:()=>x.revocation});
 x.prepare=()=>x.api.prepare(x.o,x.recovery);x.confirm=t=>x.api.confirm(t,1);
 x.finish=t=>{x.revocation=Object.freeze({ticket:t});return x.api.finish(t,x.revocation)};
 return x;
}
const tests={
 "opaque owner, recovery and grant identity"(){
  const x=fixture();assert.equal(x.api.prepare({...x.o},x.recovery),null);
  assert.equal(x.api.prepare(x.o,{...x.recovery}),null);
  const t=x.prepare();assert(t&&t.boot===1n&&t.lease===1n&&t.owner===1);
  assert(Object.isFrozen(t)&&Object.isFrozen(t.receipt));assert.equal(x.api.phase,"PENDING");
  assert.equal(x.prepare(),null);assert.equal(x.api.confirm({...t},1),null);
  assert.equal(x.api.poll(t),null);const active=x.confirm(t);assert(active&&active.epoch===1);
  assert.equal(x.api.poll({...t}),null);assert.equal(x.api.poll(t),active);
 },
 "exact observed generation, filename, sectors, digest"(){
  const x=fixture();
  for(const other of [receipt(2),receipt(1,"c".repeat(64)),receipt(1,sha,3),{...x.r,image_name:x.r.image_name.replace("bbb","ccc")},null]){
   x.observed=other;assert.equal(x.prepare(),null);
  }
  x.observed=x.r;x.m={nativeGeneration:8,receipt:x.r};assert.equal(x.prepare(),null);
  x.m={nativeGeneration:7,receipt:receipt(1,"f".repeat(64))};x.observed=x.m.receipt;assert.equal(x.prepare(),null);
 },
 "pending C bind can never activate after current receipt changes"(){
  const x=fixture();const t=x.prepare();x.observed=receipt(2);
  assert.equal(x.confirm(t),null);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  assert.equal(x.api.poll(t),null);assert.equal(x.prepare(),null);
  assert.equal(x.api.finish(t,{ticket:t}),false);assert(x.finish(t));
  x.observed=x.r;assert.equal(x.prepare(),null);
 },
 "invalid bind epoch is fenced without reusing owner"(){
  for(const e of [0,-1,0x100000000,1.5,null]){
   const x=fixture();const t=x.prepare();assert.equal(x.api.confirm(t,e),null);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  }
 },
 "active old pinned generation can receive terminal after commit"(){
  const x=fixture();const t=x.prepare(),a=x.confirm(t);x.observed=receipt(2);
  assert.equal(x.api.poll(t),a);
  x.m=Object.freeze({...x.m});assert.equal(x.api.poll(t),null);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  x.m=Object.freeze({nativeGeneration:7,receipt:x.r});assert.equal(x.api.poll(t),null);
 },
 "equal owner clone is not live, no revival"(){
  const x=fixture(),t=x.prepare();x.confirm(t);const original=x.o;x.o={...x.o};
  assert.equal(x.api.poll(t),null);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  x.o=original;assert.equal(x.api.poll(t),null);assert(x.finish(t));assert.equal(x.prepare(),null);
 },
 "spent native grant cannot rearm even with fresh recovery"(){
  const x=fixture(),t=x.prepare();x.confirm(t);assert(x.api.retire(t));assert(x.finish(t));
  x.recovery=Object.freeze({tag:2});assert.equal(x.prepare(),null);
 },
 "new owner requires independent recovery and exact remount"(){
  const x=fixture(),t=x.prepare();x.confirm(t);assert(x.api.retire(t));assert(x.finish(t));
  x.o=owner(2,8);x.m=Object.freeze({nativeGeneration:8,receipt:x.r});assert.equal(x.prepare(),null);
  x.recovery=Object.freeze({tag:2});const t2=x.prepare();assert(t2&&t2.lease===2n&&t2.owner===2);
  assert(x.confirm(t2));assert.equal(x.api.poll(t),null);
  assert.equal(x.api.finish(t,{ticket:t}),false);
 },
 "fresh nonwrapping boot and last lease"(){
  const x=fixture(MAX-1n),t=x.prepare();assert.equal(t.lease,MAX);assert(x.api.retire(t));assert(x.finish(t));
  x.o=owner(2);x.recovery={tag:2};assert.equal(x.prepare(),null);
  assert.throws(()=>new AtlasWriteAdmission({boot:0n}),TypeError);
 },
 "trusted callback exception is fail closed"(){
  const x=fixture();x.throwObserve=true;assert.equal(x.prepare(),null);x.throwObserve=false;
  const t=x.prepare();x.throwOwner=true;assert.equal(x.confirm(t),null);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  const y=fixture(),t2=y.prepare();y.confirm(t2);y.throwOwner=true;
  assert.equal(y.api.poll(t2),null);assert.equal(y.api.phase,"REVOKE_REQUIRED");
 },
 "revocation requires exact separate completion proof"(){
  const x=fixture(),t=x.prepare();x.confirm(t);
  x.revocation=Object.freeze({ticket:t});assert.equal(x.api.finish(t,x.revocation),false);assert(x.api.retire(t));
  assert.equal(x.api.finish(t,{...x.revocation}),false);assert.equal(x.api.phase,"REVOKE_REQUIRED");
  assert(x.api.finish(t,x.revocation));assert.equal(x.api.phase,"IDLE");
 },
 "initial generation zero is a legitimate exact mount"(){
  const x=fixture();x.r=receipt(0);x.observed=x.r;x.m=Object.freeze({nativeGeneration:7,receipt:x.r});assert(x.prepare());
  for(const a of [1,32768,4294967295]){const y=fixture();y.r=receipt(0,sha,a);y.observed=y.r;y.m=Object.freeze({nativeGeneration:7,receipt:y.r});assert.equal(y.prepare(),null);}
 },
 "metadata shape and bounds fail closed"(){
  for(const opts of [{kind:"copied"},{owner:0},{owner:65536},{generation:0},{recordWords:31},{entryCount:257},{mode:"?"}]){
   const x=fixture();x.o={...x.o,...opts};assert.equal(x.prepare(),null);
  }
 },
};
for(const [name,test] of Object.entries(tests)){test();console.log("PASS",name);}
console.log("PASS",Object.keys(tests).length,"trusted reference groups");
