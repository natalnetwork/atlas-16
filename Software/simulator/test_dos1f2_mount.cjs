"use strict";
/* Actual native DOS1f0 ROM + DOS1f2 observer; independent Python metadata
 * oracle and no guest lease. Deliberate faults modify only local fixture CPU.
 */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),path=require("node:path");
const [base,candidate,vectorDir,out]=process.argv.slice(2);
const vectors=JSON.parse(fs.readFileSync(path.join(vectorDir,"vectors.json"))),
      sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const {parseAtlasFSMetadata}=require("./atlas_verified_mount.js");
let metadataChecks=0;
for(const vector of vectors){
 const raw=new Uint8Array(fs.readFileSync(path.join(vectorDir,vector.file)));assert.equal(sha(raw),vector.pin);
 if(vector.expect){assert.deepEqual(parseAtlasFSMetadata(raw),vector.expect);metadataChecks+=vector.expect.records.length*16+vector.expect.cache.length+5;}
 else assert.throws(()=>parseAtlasFSMetadata(raw));
 metadataChecks++;
}
const sdk=vectors.find(v=>v.file==="SDK32.img"),alternate=vectors.find(v=>v.file==="alternate.img");
const source=new Uint8Array(fs.readFileSync(path.join(vectorDir,sdk.file)));
const toJSON=x=>JSON.parse(JSON.stringify(x));
function machine(htmlPath,vector=sdk,inspect=false){
 const html=fs.readFileSync(htmlPath,"utf8"),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 const physical=JSON.parse(html.match(/bankedDesktop\((\[[0-9,]+\]),25760,9998,/)[1]),bytes=Buffer.alloc(physical.length*2);
 physical.forEach((v,i)=>bytes.writeUInt16LE(v,i*2));
 assert.equal(sha(bytes),"857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047");
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
  assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),disk=new Uint8Array(fs.readFileSync(path.join(vectorDir,vector.file)));
 c.load(rom);c.setDisk(disk);
 const observed=[];let checks=0,sectors=0,previous=false,trace=[],beforeStep=null;
 if(inspect){
  const prototype=ctx.AtlasVerifiedMountAPI.AtlasVerifiedMountMedia.prototype;
  for(const name of ["beginMount","beginLookup","observeEntry","observeDirectory","observeMountOK","observeOutputDone","observeIdle","observeLookupResult","observeLookupComplete"]){
   const f=prototype[name];
   prototype[name]=function(...args){const result=f.apply(this,args);observed.push({name,result,phase:this.phase,...(name==="observeLookupComplete"&&!result?{details:{...args[0],cache:undefined}}:{})});return result;};
  }
 }
 function until(p,max=35000000){
  for(let i=0;i<max;i++){
   if(beforeStep)beforeStep(c);
   c.step();
   assert.equal(c.mem[3254],0,"native lease remains disarmed");
   assert.equal(c.mem[3521],0,"native snapshot remains disarmed");
   if(c.storageDone&&!previous){
    assert(c.storageValid&&!c.storageBad);
    let at=c.requestLBA*512;assert(at+512<=disk.length);
    for(let j=0;j<256;j++){assert.equal(c.storageLine[j],disk[at+2*j]|disk[at+2*j+1]<<8);checks++;}
    sectors++;
   }
   previous=c.storageDone;
   if(p())return;
  }throw Error("budget "+c.pc+" "+c.mem[155]+" "+c.mem[44]);
 }
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619];
 const ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function mark(name){trace.push([name,c.cycles,sectors,c.mem[188],c.mem[189],c.mem[3610],c.mem[3611]]);}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);mark(t);}
 function launch(t){send(t);until(ready);mark("launch");}
 function close(){press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);mark("close");}
 async function arm(){let pin=await c.verifyMediaPin(vector.pin);assert(c.isMediaReceiptCurrent(pin));assert(c.armNextVerifiedMount(pin));return pin;}
 function proof(p){assert(c.isVerifiedMountCurrent(p),JSON.stringify(observed.slice(-6)));assert.deepEqual(toJSON(c.verifiedMountMetadata(p)),vector.expect);}
 function finish(){assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
  assert(!c.page(218)||Array.from(c.page(218)).every(x=>x===0),"no protected native metadata granted");
  return {checks,sectors,trace};}
 until(()=>c.textValid&&idle());mark("boot");
 return {c,arm,proof,cmd,launch,close,until,ready,idle,mark,send,press,finish,observed,setBeforeStep:f=>beforeStep=f};
}
async function normal(file,authorized){
 const m=machine(file,sdk,authorized);
 let old,proof;
 if(authorized){old=await m.arm();assert.equal(m.c.currentVerifiedMount(),null);}
 m.cmd("MOUNT",6);
 if(authorized){
  proof=m.c.currentVerifiedMount();assert(proof,JSON.stringify(m.observed.slice(-8)));m.proof(proof);
  assert(!m.c.isMediaReceiptCurrent(old));assert(proof.generation>old.generation);
  assert.equal(proof.entryCount,sdk.expect.records.length);
  assert(!m.c.isVerifiedMountCurrent({...proof}));m.c.verifiedMountMetadata(proof).records[0][1]=999;m.proof(proof);
 }
 let sawSuspension=0;
 if(authorized)m.setBeforeStep(c=>{if(c.pc===22834&&c.mem[92]===1){assert.equal(c.currentVerifiedMount(),null);sawSuspension++;}});
 m.cmd("FONT ATLAS.FNT",70);if(authorized)m.proof(proof);
 m.cmd("DIR *.BAS",16);if(authorized)m.proof(proof);
 m.launch("RUNGUI COUNTER.ATX");if(authorized)m.proof(proof);
 m.close();if(authorized)m.proof(proof);
 m.cmd("RUNGUI MISSING.ATX",9);if(authorized)m.proof(proof);
 if(authorized)assert(sawSuspension>sdk.expect.records.length,"lookup actually suspended receipt");
 m.setBeforeStep(null);m.cmd("MOUNT",6);
 if(authorized){assert.equal(m.c.currentVerifiedMount(),null);assert(!m.c.isVerifiedMountCurrent(proof));}
 return {paired:m.finish(),evidence:authorized?{records:m.observed.filter(x=>x.name==="observeEntry"&&x.result).length,
  mounts:m.observed.filter(x=>x.name==="observeIdle"&&x.result).length,
  lookups:m.observed.filter(x=>x.name==="observeLookupComplete"&&x.result).length}:null};
}
async function boundaries(){
 const records=[];
 for(const file of ["empty.img","full.img","boundaries.img"]){
  const vector=vectors.find(v=>v.file===file);
  const a=machine(base,vector),b=machine(candidate,vector,true);
  await b.arm();a.cmd("MOUNT",6);b.cmd("MOUNT",6);
  const proof=b.c.currentVerifiedMount();b.proof(proof);
  assert.equal(proof.entryCount,vector.expect.records.length);
  if(file==="empty.img"){a.cmd("DIR",18);b.cmd("DIR",18);b.proof(proof);}
  a.cmd("TYPE MISSING.TXT",9);b.cmd("TYPE MISSING.TXT",9);b.proof(proof);
  const baseline=a.finish(),modern=b.finish();assert.deepEqual(baseline,modern);
  records.push({file,entries:proof.entryCount,directorySectors:proof.directorySectors,verifiedRecords:b.observed.filter(x=>x.name==="observeEntry"&&x.result).length,paired:modern});
 }
 // Correct independent content pin authenticates bytes, not file semantics:
 // the malformed file's metadata is valid but the native reader rejects
 // its nonzero padding and withdraws the mount evidence.
 const corrupt=vectors.find(v=>v.file==="file-data-corrupt.img");
 const a=machine(base,corrupt),b=machine(candidate,corrupt,true);
 await b.arm();a.cmd("MOUNT",6);b.cmd("MOUNT",6);const p=b.c.currentVerifiedMount();b.proof(p);
 a.cmd("TYPE B.TXT",13);b.cmd("TYPE B.TXT",13);assert(!b.c.isVerifiedMountCurrent(p));
 const prior=a.finish(),actual=b.finish();assert.deepEqual(prior,actual);
 records.push({file:corrupt.file,paddingError:13,verifiedRecords:b.observed.filter(x=>x.name==="observeEntry"&&x.result).length,paired:actual});
 console.log("PASS actual empty/full/mixed/damaged-file boundary mounts and lookup, exact guest traces");
 return records;
}
async function faults(){
 // Unarmed remount never creates new authority; explicit repeat arm
 // creates a fresh receipt, then retired CPU cannot issue another.
 let m=machine(candidate,sdk,true);await m.arm();m.cmd("MOUNT",6);let p=m.c.currentVerifiedMount();m.proof(p);
 await m.arm();assert(!m.c.isVerifiedMountCurrent(p));m.cmd("MOUNT",6);let p2=m.c.currentVerifiedMount();m.proof(p2);
 assert(p2.generation>p.generation&&!m.c.isVerifiedMountCurrent(p));
 m.c.retireMedia();assert(!m.c.currentVerifiedMount());assert.throws(()=>m.c.step(),/Retired/);
 // Independent idle retained metadata corruption must revoke an old proof
 // immediately, even before a new lookup.
 m=machine(candidate,sdk,true);await m.arm();m.cmd("MOUNT",6);p=m.c.currentVerifiedMount();m.proof(p);
 m.c.mem[47]++;assert(!m.c.isVerifiedMountCurrent(p));m.c.mem[47]--;assert.equal(m.c.currentVerifiedMount(),null);m.finish();
 // Actual alternate image with an independent pin; no previous data alias.
 m=machine(candidate,alternate,true);await m.arm();m.cmd("MOUNT",6);m.proof(m.c.currentVerifiedMount());m.finish();
 // Corrupt a native directory record after validation but before actual
 // snapshot hook. Legacy MOUNT may still succeed; host proof must not.
 m=machine(candidate,sdk,true);await m.arm();let touched=false;
 m.setBeforeStep(c=>{if(!touched&&c.pc===22834){c.mem[c.mem[86]+14]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched&&!m.c.currentVerifiedMount());m.finish();
 // Mutate the committed native name cache at actual successful response.
 m=machine(candidate,sdk,true);await m.arm();touched=false;
 m.setBeforeStep(c=>{if(!touched&&c.pc===6730){c.mem[6913]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched&&!m.c.currentVerifiedMount());m.finish();
 // Real revalidation of a missing executable, then corrupt the native
 // published result. No app is loaded and no file read is accepted.
 m=machine(candidate,sdk,true);await m.arm();m.cmd("MOUNT",6);p=m.c.currentVerifiedMount();m.proof(p);touched=false;
 m.setBeforeStep(c=>{if(!touched&&c.pc===2616&&c.mem[44]===10&&c.mem[155]===5){c.mem[110]=1;touched=true;}});
 m.cmd("RUNGUI MISSING.ATX",9);assert(touched&&!m.c.isVerifiedMountCurrent(p));m.finish();
 // A correctly digest-pinned but malformed image is still not authorized.
 const bad=vectors.find(v=>v.file==="invalid-0.img");m=machine(candidate,bad,true);await m.arm();m.cmd("MOUNT",14);
 assert.equal(m.c.currentVerifiedMount(),null);
 // Busy read prevents mount and consumes explicit arm. Direct fixture
 // does not change board; reset after pending transfer, no grant.
 m=machine(candidate,sdk,true);let r=await m.arm();m.c.write(0x6482,0);m.c.write(0x6480,2);
 const pc=m.c.pc;m.c.pc=1337;assert.throws(()=>m.c.step(),/Pending sector/);m.c.pc=pc;assert(m.c.isMediaReceiptCurrent(r));
 m.c.reset();assert(!m.c.currentVerifiedMount()&&!m.c.isMediaReceiptCurrent(r));
 // A forced native header entry without preceding actual shell mount
 // cannot consume a caller's fresh explicit arm as evidence.
 m=machine(candidate,sdk,true);await m.arm();m.c.pc=1337;m.c.mem[155]=3;m.c.mem[43]=1;m.c.mem[189]=0;
 m.c.step();assert(!m.c.currentVerifiedMount());assert(m.observed.some(x=>x.name==="beginMount"&&!x.result));assert.equal(m.c.mem[3254],0);
 console.log("PASS actual mount evidence withdrawal: alternate image, record/cache/result corruption, invalid image, pending boundary, reset, forced entry");
}
(async()=>{
 const baseline=await normal(base,false),modern=await normal(candidate,true);
 assert.deepEqual(baseline.paired,modern.paired,"guest trace identical even with verified host evidence");
 const boundary=await boundaries();await faults();
 const ledger={schema:"atlas-dos-verified-mount-v1",measurement:"functional actual native guest cycles; observer is read-only host code, no physical timing",disk_pin:sdk.pin,metadata_vectors:vectors.length,metadata_word_checks:metadataChecks,baseline_and_candidate:modern.paired,verified_native_observations:modern.evidence,boundaries:boundary};
 const fixed=JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_dos_verified_mount_cycles_v1.json")));
 assert.deepEqual(ledger,fixed,"fixed actual mount/lookup cycle and evidence ledger drift");
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+"\n");
 console.log(JSON.stringify(ledger));console.log("PASS actual native verified mount, lookup/launch/close/no-match, zero native lease and identical guest instructions");
})().catch(e=>{console.error(e);process.exitCode=1;});
