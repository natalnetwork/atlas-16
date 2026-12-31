/* DOS2f trusted functional-host reference, NOT a public guest API or a
 * physical HPS authority. Dependencies must come from the trusted owner
 * witness, verified mount broker, durable store and revocation controller.
 * No object/receipt supplied in a guest packet is a dependency or grant.
 */
"use strict";
const MAX=(1n<<64n)-1n,object=x=>x!==null&&typeof x==="object";
const valid64=x=>typeof x==="bigint"&&x>0n&&x<=MAX;
const uint32=x=>Number.isInteger(x)&&x>0&&x<=0xffffffff;
const uint16=x=>Number.isInteger(x)&&x>0&&x<=0xffff;
const hex=/^[0-9a-f]{64}$/;
function exactReceipt(r){
 if(!object(r)||typeof r.generation!=="string"||!/^(0|[1-9][0-9]{0,19})$/.test(r.generation)||
    (!Number.isInteger(r.sectors)||r.sectors<2||r.sectors>32767)||typeof r.sha256!=="string"||!hex.test(r.sha256)||typeof r.image_name!=="string")return null;
 const n=BigInt(r.generation);if(n<0n||n>MAX)return null;
 const m=/^GEN-([0-9A-F]{16})-[0-9a-f]{32}\.IMG$/.exec(r.image_name);
 if(!m||BigInt("0x"+m[1])!==n)return null;
 return Object.freeze({generation:r.generation,image_name:r.image_name,sectors:r.sectors,sha256:r.sha256});
}
function same(a,b){
 return !!a&&!!b&&a.generation===b.generation&&a.image_name===b.image_name&&a.sectors===b.sectors&&a.sha256===b.sha256;
}
class AtlasWriteAdmission{
 #boot;#high;#deps;#slot=null;#usedOwner=new WeakSet();#usedRecovery=new WeakSet();
 constructor({boot,leaseHigh=0n,owner,mount,observe,recovery,revocation}){
  if(!valid64(boot)||typeof leaseHigh!=="bigint"||leaseHigh<0n||leaseHigh>MAX||
     ![owner,mount,observe,recovery,revocation].every(f=>typeof f==="function"))throw TypeError("trusted admission configuration");
  this.#boot=boot;this.#high=leaseHigh;this.#deps=Object.freeze({owner,mount,observe,recovery,revocation});
 }
 get phase(){return this.#slot?.phase||"IDLE";}
 #live(s){
  const m=this.#deps.mount();
  return this.#deps.owner()===s.owner&&m===s.mount&&
    m.nativeGeneration===s.owner.generation&&same(exactReceipt(m.receipt),s.ticket.receipt);
 }
 prepare(grant,recoveryProof){
  if(this.#slot||this.#high===MAX||!object(grant)||!object(recoveryProof)||
     this.#usedOwner.has(grant)||this.#usedRecovery.has(recoveryProof))return null;
  try{
   if(this.#deps.owner()!==grant||grant.kind!=="native-owner-grant-fixture"||
      !uint16(grant.owner)||!uint32(grant.generation)||!hex.test(grant.sha256)||
      !["TEXT","GUI"].includes(grant.mode)||!Number.isInteger(grant.entryCount)||
      grant.entryCount<1||grant.entryCount>256||grant.recordWords!==16*grant.entryCount)return null;
   const mount=this.#deps.mount(),r=exactReceipt(mount?.receipt),observed=exactReceipt(this.#deps.observe());
   if(!r||!same(r,observed)||mount.nativeGeneration!==grant.generation||r.sha256!==grant.sha256||
      this.#deps.recovery()!==recoveryProof)return null;
   // Spend BEFORE external bind. The same owner or recovery object
   // cannot be retried after lost or ambiguous confirmation.
   this.#usedOwner.add(grant);this.#usedRecovery.add(recoveryProof);
   const ticket=Object.freeze({boot:this.#boot,lease:++this.#high,owner:grant.owner,receipt:r});
   this.#slot={phase:"PENDING",ticket,owner:grant,mount,active:null};
   return ticket;
  }catch{return null;}
 }
 confirm(ticket,epoch){
  const s=this.#slot;if(!s||s.ticket!==ticket||s.phase!=="PENDING")return null;
  try{
   if(!uint32(epoch)||!this.#live(s)||!same(s.ticket.receipt,exactReceipt(this.#deps.observe()))){
    s.phase="REVOKE_REQUIRED";return null;
   }
   s.active=Object.freeze({boot:ticket.boot,lease:ticket.lease,owner:ticket.owner,epoch});
   s.phase="ACTIVE";return s.active;
  }catch{s.phase="REVOKE_REQUIRED";return null;}
 }
 poll(ticket){
  const s=this.#slot;if(!s||s.ticket!==ticket||s.phase!=="ACTIVE")return null;
  try{if(this.#live(s))return s.active;}catch{}
  s.phase="REVOKE_REQUIRED";return null;
 }
 // Explicit trusted withdrawal, even for an ambiguous external bind.
 // This does not pretend the two endpoints have actually drained.
 retire(ticket){
  const s=this.#slot;if(!s||s.ticket!==ticket)return false;
  s.phase="REVOKE_REQUIRED";return true;
 }
 finish(ticket,proof){
  const s=this.#slot;
  if(!s||s.ticket!==ticket||s.phase!=="REVOKE_REQUIRED"||!object(proof)||proof.ticket!==ticket)return false;
  try{if(this.#deps.revocation()!==proof)return false;}catch{return false;}
  this.#slot=null;return true;
 }
}
module.exports=Object.freeze({AtlasWriteAdmission});
