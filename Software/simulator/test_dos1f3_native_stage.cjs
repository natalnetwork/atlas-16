"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),path=require("node:path");
const [base,candidate,vectorDir,out]=process.argv.slice(2);
const vectors=JSON.parse(fs.readFileSync(path.join(vectorDir,"vectors.json"))),oracle=JSON.parse(fs.readFileSync(path.join(vectorDir,"native-records.json")));
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const vector=name=>vectors.find(v=>v.file===name);
function machine(htmlPath,v,staged=false){
 const html=fs.readFileSync(htmlPath,"utf8"),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 const physical=JSON.parse(html.match(/bankedDesktop\((\[[0-9,]+\]),25760,9998,/)[1]),bytes=Buffer.alloc(physical.length*2);
 physical.forEach((v,i)=>bytes.writeUInt16LE(v,i*2));
 assert.equal(sha(bytes),staged?"1360f629e423bd072c05c8b24e4f55c980c9af55857070200944ac5c907a1ebf":"857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047");
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
  assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),disk=new Uint8Array(fs.readFileSync(path.join(vectorDir,v.file)));
 assert.equal(sha(disk),v.pin);c.load(rom);c.setDisk(disk);
 let checks=0,sectors=0,previous=false,trace=[],beforeStep=null,reads=0,writes=0,entries=0,pending=0;
 const wr=c.write.bind(c),rd=c.read.bind(c);
 c.write=(a,value)=>{
  if((a&32767)>=0x7000&&c.bank===218&&!c.protect){
   assert(staged&&c.mem[3521]===1,"native capture writes only inside staging body");
   assert.equal((a&4095)>>4,c.mem[245]-1,"exact native record index");
   writes++;
  }
  return wr(a,value);
 };
 c.read=(a,count=true)=>{
  if((a&32767)>=0x7000&&c.bank===218){assert(c.protect,"native bank readback is protected");reads++;}
  return rd(a,count);
 };
 function until(p,max=35000000){
  for(let i=0;i<max;i++){
   if(beforeStep)beforeStep(c);
   if(staged&&c.pc===2148&&c.mem[3521]===1){assert.equal(c.currentVerifiedNativeStage(),null);entries++;}
   if(staged&&c.pc===2213&&c.mem[3521]===3){assert.equal(c.currentVerifiedNativeStage(),null);pending++;}
   c.step();
   assert(c.mem[3254]===0||staged&&c.mem[3254]===2,"never native valid=1");
   assert.notEqual(c.mem[3521],2,"never native ready state");
   assert.equal(c.mem[3341],0,"native mount not granted");
   assert.equal(c.mem[3342],0,"native mounted count not granted");
   if(c.storageDone&&!previous){
    assert(c.storageValid&&!c.storageBad);
    let at=c.requestLBA*512;assert(at+512<=disk.length);
    for(let j=0;j<256;j++){assert.equal(c.storageLine[j],disk[at+2*j]|disk[at+2*j+1]<<8);checks++;}
    sectors++;
   }
   previous=c.storageDone;if(p())return;
  }throw Error("budget "+c.pc+" "+c.mem[155]+" "+c.mem[44]);
 }
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619];
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function mark(name){trace.push([name,c.cycles,sectors,c.mem[188],c.mem[189]]);}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);mark(t);}
 async function arm(){let pin=await c.verifyMediaPin(v.pin);assert(c.isMediaReceiptCurrent(pin));assert(c.armNextVerifiedMount(pin));return pin;}
 function proof(){
  const p=c.currentVerifiedNativeStage();assert(p,"expected stage proof");
  assert(c.isVerifiedNativeStageCurrent(p));assert(!c.isVerifiedNativeStageCurrent({...p}));
  assert.equal(p.entryCount,v.expect.records.length);assert.equal(p.recordWords,p.entryCount*16);
  assert.equal(c.mem[3521],3);assert.equal(c.mem[3254],2);
  assert.equal(c.mem[3522],p.entryCount);
  let gen=p.generation;assert(gen>=1&&gen<=16,"oracle fixture generation bound");
  const want=oracle[v.file][gen-1];
  assert.deepEqual(Array.from(c.page(218)?.slice(0,want.length)||[]),want,"independent Python words and CRC across true bank capture");
  return p;
 }
 function finish(){assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
  return {checks,sectors,trace:trace.map(x=>x.slice()),reads,writes,entries,pending};}
 until(()=>c.textValid&&idle());mark("boot");
 return {c,arm,proof,cmd,send,press,until,idle,finish,mark,setBeforeStep:f=>beforeStep=f};
}
async function run(){
 const pairs=[];
 for(const name of ["SDK32.img","empty.img","full.img","boundaries.img","alternate.img"]){
  const v=vector(name),a=machine(base,v),b=machine(candidate,v,true);
  // Unarmed candidate must preserve exact prior guest trace and no bank access.
  a.cmd("MOUNT",6);b.cmd("MOUNT",6);
  assert.deepEqual(a.finish(),b.finish(),name+" unarmed parity");
  assert.equal(b.c.currentVerifiedNativeStage(),null);
  const c=machine(candidate,v,true);let pin=await c.arm();c.cmd("MOUNT",6);
  const p=c.proof();assert(p.generation>pin.generation);assert(!c.c.isMediaReceiptCurrent(pin));
  const result=c.finish(),prior=a.finish();assert.equal(result.writes,p.recordWords);assert.equal(result.reads,p.recordWords);
  assert.equal(result.entries,p.entryCount);assert.equal(result.pending,1);
  assert.deepEqual(result.trace.map(x=>[x[0],...x.slice(2)]),prior.trace.map(x=>[x[0],...x.slice(2)]));
  // Normal lookup invalidates native stage, but host verified metadata can
  // be revalidated independently. Never convert pending state to ready.
  a.cmd("TYPE MISSING.TXT",9);b.cmd("TYPE MISSING.TXT",9);
  c.cmd("TYPE MISSING.TXT",9);assert(!c.c.isVerifiedNativeStageCurrent(p));assert.equal(c.c.mem[3254],0);assert.equal(c.c.mem[3521],0);
  assert(c.c.currentVerifiedMount());assert.equal(c.finish().writes,p.recordWords);
  const aLookup=a.finish(),bLookup=b.finish(),cLookup=c.finish();assert.deepEqual(aLookup,bLookup,"unarmed lookup parity");
  assert.deepEqual(cLookup.trace.at(-1).slice(2),aLookup.trace.at(-1).slice(2));
  pairs.push({file:name,gen:p.generation,entries:p.entryCount,baseline:prior,staged:result,
   extraMountCycles:result.trace.at(-1)[1]-prior.trace.at(-1)[1],
   lookupBaselineCycles:aLookup.trace.at(-1)[1]-prior.trace.at(-1)[1],
   lookupStagedCycles:cLookup.trace.at(-1)[1]-result.trace.at(-1)[1]});
  console.log("PASS",name,"actual native stage",p.entryCount,result.trace.at(-1)[1]-prior.trace.at(-1)[1],"extra MOUNT functional guest cycles");
 }
 // Real native MOUNT success does not imply protected proof.
 const v=vector("SDK32.img");let m,p,touched=false;
 m=machine(candidate,v,true);await m.arm();m.cmd("MOUNT",6);p=m.proof();m.c.page(218)[14]^=1;
 assert(!m.c.isVerifiedNativeStageCurrent(p));assert.equal(m.c.mem[3254],0);m.c.page(218)[14]^=1;
 assert.equal(m.c.currentVerifiedNativeStage(),null,"repair cannot resurrect revoked stage");
 // Tear during actual native capture (late independent readback failure).
 m=machine(candidate,v,true);await m.arm();m.setBeforeStep(c=>{if(!touched&&c.pc===25331&&c.read(25760,false)===3&&c.bank===218){c.page(218)[0]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched);assert.equal(m.c.currentVerifiedNativeStage(),null);assert.equal(m.c.mem[3254],0);assert.equal(m.c.mem[3521],0);
 // Transient corruption immediately after a native record has been
 // verified: independent host must revoke even if bytes are restored
 // before the next stage record or final verification.
 m=machine(candidate,v,true);await m.arm();touched=false;let restore=false;
 m.setBeforeStep(c=>{if(restore){c.page(218)[0]^=1;restore=false;}else if(!touched&&c.pc===2148&&c.mem[3521]===1){c.page(218)[0]^=1;touched=true;restore=true;}});
 m.cmd("MOUNT",6);assert(touched&&m.c.currentVerifiedNativeStage()===null);assert.equal(m.c.mem[3254],0);
 // Native bytes accepted then corrupt before host observes actual verify.
 m=machine(candidate,v,true);await m.arm();touched=false;
 m.setBeforeStep(c=>{if(!touched&&c.pc===2213&&c.mem[3521]===3){c.page(218)[15]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched&&m.c.currentVerifiedNativeStage()===null);assert.equal(m.c.mem[3254],0);
 // Lease generation change during actual active native capture.
 m=machine(candidate,v,true);await m.arm();touched=false;
 m.setBeforeStep(c=>{if(!touched&&c.pc===22834&&c.mem[245]===2){c.mem[3250]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched&&m.c.currentVerifiedNativeStage()===null);assert.equal(m.c.mem[3254],0);
 // Transient live lease corruption after proof must revoke even when
 // restored before any later proof accessor or native instruction uses it.
 m=machine(candidate,v,true);await m.arm();m.cmd("MOUNT",6);p=m.proof();
 const generationWord=m.c.mem[3250];m.c.mem[3250]^=1;m.c.step();
 m.c.mem[3250]=generationWord;assert.equal(m.c.currentVerifiedNativeStage(),null);
 assert(!m.c.isVerifiedNativeStageCurrent(p));assert.equal(m.c.mem[3254],0);
 // Malformed pin-authenticated metadata cannot arm native stage.
 m=machine(candidate,vector("invalid-0.img"),true);await m.arm();m.cmd("MOUNT",14);
 assert.equal(m.finish().writes,0);assert.equal(m.c.currentVerifiedNativeStage(),null);
 // Unarmed remount and new verified arm, no stale authority.
 m=machine(candidate,v,true);await m.arm();m.cmd("MOUNT",6);p=m.proof();m.cmd("MOUNT",6);assert.equal(m.c.currentVerifiedNativeStage(),null);
 await m.arm();m.cmd("MOUNT",6);const again=m.proof();assert(again.generation>p.generation);
 assert(!m.c.isVerifiedNativeStageCurrent(p));m.c.reset();assert.equal(m.c.currentVerifiedNativeStage(),null);assert.equal(m.c.mem[3254],0);
 // Forced header entry without actual shell request never gets a stage.
 m=machine(candidate,v,true);await m.arm();m.c.pc=1337;m.c.mem[155]=3;m.c.mem[43]=1;m.c.mem[189]=0;
 m.c.step();assert.equal(m.c.mem[3254],0);assert.equal(m.c.currentVerifiedNativeStage(),null);
 console.log("PASS faults: readback, retained bank, lease, malformed media, remount/reset, forced native header");
 const ledger={schema:"atlas-dos-native-stage-v1",measurement:"functional actual native guest retirements, distinct stage-only marker; no physical timing",pairs};
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+"\n");
 else assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_dos_native_stage_cycles_v1.json"))));
 console.log(JSON.stringify(ledger));console.log("PASS no native ready/lease grant, independent protected bank records");
}
run().catch(e=>{console.error(e);process.exitCode=1;});
