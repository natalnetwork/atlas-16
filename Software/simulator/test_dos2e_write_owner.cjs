"use strict";
// Test-only trusted process protocol. Actual pinned SDK app launch must
// establish the same existing opaque owner proof, not a synthetic RAM marker.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),readline=require("node:readline");
const {AtlasWriteAdmission}=require("./atlas_write_admission.js");
const {machine,vectors}=require("./test_dos1f4_native_check.cjs");
const [,candidate,vectorDir,bootHex,priorJson]=process.argv.slice(2);
const emit=o=>process.stdout.write(JSON.stringify(o,(k,v)=>typeof v==="bigint"?v.toString():v)+"\n");
const v=vectors.find(x=>x.file==="SDK32.img");
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
async function main(){
 const before=JSON.parse(priorJson);
 assert.equal(before.sha256,v.pin);assert.equal(before.sectors,fs.statSync(path.join(vectorDir,v.file)).size/512);
 const m=machine(candidate,v,true,true),c=m.c;
 m.cmd("MOUNT",6);m.cmd("FONT ATLAS.FNT",70);await m.arm(true);m.cmd("MOUNT",6);
 const proof=m.proof();assert.equal(proof.sha256,before.sha256);
 let mount=Object.freeze({nativeGeneration:proof.generation,receipt:Object.freeze({...before})});
 assert(c.armNextNativeOwnerPublication(proof,"COUNTER.ATX","GUI"));
 m.send("RUNGUI COUNTER.ATX");
 m.until(()=>ready(c)&&c.pc===m.labels.KEY_POLL[1]&&!c.saved&&!!c.currentVerifiedNativeOwnerGrant());
 const g=c.currentVerifiedNativeOwnerGrant();assert(g&&g.sha256===before.sha256);
 let retiredMedia=false,observation=before,recovery=Object.freeze({kind:"test-recovered"}),revokeProof=null,ticket=null;
 const api=new AtlasWriteAdmission({boot:BigInt(bootHex),owner:()=>c.currentVerifiedNativeOwnerGrant(),
    mount:()=>mount,observe:()=>observation,recovery:()=>recovery,revocation:()=>revokeProof});
 // Candidate must deny copied native objects, changed durable generation/
 // name/hash/extent, copied recovery ticket, and incorrect mount identity.
 let denials=0;function no(x){assert.equal(x,null);denials++;}
 no(api.prepare({...g},recovery));no(api.prepare(null,recovery));no(api.prepare(g,{...recovery}));
 for(const replacement of [{...before,sha256:"f".repeat(64)},{...before,sectors:before.sectors+1},
   {...before,generation:String(BigInt(before.generation)+1n)},{...before,image_name:before.image_name.replace(/.$/,"X")} ]){
   observation=replacement;no(api.prepare(g,recovery));
 }
 observation=before;let orig=mount;
 mount=Object.freeze({...mount,nativeGeneration:mount.nativeGeneration+1});no(api.prepare(g,recovery));mount=orig;
 assert.equal(api.phase,"IDLE");
 const beforeCycles=c.cycles;emit({event:"ready",owner:g.owner,generation:g.generation,sha:g.sha256,records:g.entryCount,recordWords:g.recordWords,retired:beforeCycles,denials});
 const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of rl){
  const q=JSON.parse(line);
  if(q.op==="prepare"){
   observation=q.observed;ticket=api.prepare(g,recovery);
   assert(ticket);no(api.prepare(g,recovery));no(api.confirm({...ticket},1));no(api.poll(ticket));
   emit({ticket,phase:api.phase});
  }else if(q.op==="confirm"){
   observation=q.observed;const live=api.confirm(ticket,q.epoch);
   assert(live);assert.equal(api.phase,"ACTIVE");no(api.poll({...ticket}));
   emit({live,phase:api.phase});
  }else if(q.op==="poll"){
   // Current store can differ after a valid commit; the old native image
   // remains pinned until explicit remount, so terminal receipt is readable.
   observation=q.observed;emit({live:api.poll(ticket),phase:api.phase});
  }else if(q.op==="same-mode"){
   const old=c.mem[2806];m.press(88);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===m.labels.KEY_POLL[1]);
   assert(c.isVerifiedNativeOwnerGrantCurrent(g));emit({live:api.poll(ticket),phase:api.phase});
  }else if(q.op==="retire"){
   m.finish();c.retireMedia();retiredMedia=true;assert(!c.isVerifiedNativeOwnerGrantCurrent(g));no(api.poll(ticket));assert.equal(api.phase,"REVOKE_REQUIRED");
   no(api.prepare(g,recovery));assert.equal(api.finish(ticket,null),false);emit({live:null,phase:api.phase});
  }else if(q.op==="mode"){
   const old=c.mem[2806];m.press(141);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===m.labels.KEY_POLL[1]);
   assert(!c.isVerifiedNativeOwnerGrantCurrent(g));no(api.poll(ticket));assert.equal(api.phase,"REVOKE_REQUIRED");
   no(api.prepare(g,recovery));assert.equal(api.finish(ticket,null),false);
   emit({live:null,phase:api.phase});
  }else if(q.op==="finish"){
   revokeProof=Object.freeze({ticket});assert.equal(api.finish(ticket,{...revokeProof}),false);
   assert(api.finish(ticket,revokeProof));assert.equal(api.phase,"IDLE");
   // Even fresh recovery cannot reuse the spent native owner grant.
   recovery=Object.freeze({kind:"new"});no(api.prepare(g,recovery));
   emit({phase:api.phase,denials,retired:c.cycles,retiredDelta:c.cycles-beforeCycles});
  }else if(q.op==="quit"){if(!retiredMedia)m.finish();break;}
  else throw Error("unrecognized test op");
 }
}
main().catch(e=>{console.error(e);process.exit(1);});
