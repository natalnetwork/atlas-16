"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),path=require("node:path");
const [prior,candidate,vectorDir,out]=process.argv.slice(2);
const vectors=JSON.parse(fs.readFileSync(path.join(vectorDir,"vectors.json"))),oracle=JSON.parse(fs.readFileSync(path.join(vectorDir,"native-records.json")));
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
function machine(htmlPath,v,checked=false,allowOwnerGrant=false){
 const html=fs.readFileSync(htmlPath,"utf8"),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),disk=new Uint8Array(fs.readFileSync(path.join(vectorDir,v.file)));
 assert.equal(sha(disk),v.pin);c.load(rom);c.setDisk(disk);
 const labels=JSON.parse(fs.readFileSync(path.join(path.dirname(htmlPath),"labels.json")));
 let reads=0,writes=0,checks=0,prev=false,sectors=0,stageReads=0,publishReads=0,nativeCheckedWrites=0,hook=null;const bankEvents=[];
 const rd=c.read.bind(c),wr=c.write.bind(c);
 c.read=(a,count=true)=>{if((a&32767)>=0x7000&&c.bank===218){assert(c.protect);reads++;if(c.mem[3525]===9)publishReads++;else if(c.mem[3525]!==10)stageReads++;}return rd(a,count);};
 c.write=(a,n)=>{if((a&32767)===25760&&(n>=4||c.instructionPage>=4))bankEvents.push([c.instructionPage,n,c.mem[3525],c.pc]);if((a&32767)===3521&&n===4){assert.equal(c.mem[3254],4);assert.equal(c.mem[3341],0);nativeCheckedWrites++;}if((a&32767)>=0x7000&&c.bank===218&&!c.protect){assert.equal(c.mem[3521],1);writes++;}return wr(a,n);};
 function until(p,max=35000000){
  for(let i=0;i<max;i++){
   if(hook)hook(c,labels);
   c.step();
   if(!allowOwnerGrant){assert.notEqual(c.mem[3254],1,"never native valid lease marker");
    assert.notEqual(c.mem[3254],6,"never native owner grant marker in this fixture");
    assert.notEqual(c.mem[3521],2,"never ready");
    assert.equal(c.mem[3341],0);assert.equal(c.mem[3342],0);
   }
   if(c.storageDone&&!prev){assert(c.storageValid&&!c.storageBad);let pos=c.requestLBA*512;assert(pos+512<=disk.length);for(let j=0;j<256;j++){assert.equal(c.storageLine[j],disk[pos+j*2]|disk[pos+j*2+1]<<8);checks++;}sectors++;}
   prev=c.storageDone;if(p())return;
  }throw Error("budget "+c.pc+" "+c.mem[155]+" "+c.mem[3521]);
 }
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&c.pc===labels.KEY_POLL[1];
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===((n+1)&65535));c.step();assert.equal(c.mem[188],status,t);}
 async function arm(native){let pin=await c.verifyMediaPin(v.pin);
  if(native){assert.equal(typeof c.armNextNativeCheck,"function","separate provider-authorized native check API missing");assert(!c.armNextNativeCheck({...pin})); // forged receipt cannot arm
   // failed arm revokes evidence, verify fresh before the real request
   pin=await c.verifyMediaPin(v.pin);assert(c.armNextNativeCheck(pin));}
  else assert(c.armNextVerifiedMount(pin));return pin;
 }
 function proof(){const r=c.currentVerifiedNativeCheck();assert(r,"native check receipt missing");assert(c.isVerifiedNativeCheckCurrent(r));assert(!c.isVerifiedNativeCheckCurrent({...r}));assert.equal(r.entryCount,v.expect.records.length);assert.equal(r.recordWords,16*r.entryCount);assert.equal(c.mem[3521],4);assert.equal(c.mem[3254],4);assert.deepEqual(Array.from(c.page(218)?.slice(0,r.recordWords)||[]),oracle[v.file][r.generation-1]);return r;}
 function finish(){assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);return {cycles:c.cycles,reads,writes,stageReads,publishReads,nativeCheckedWrites,sectors,checks,text:sha(Buffer.from(c.textFront.buffer,c.textFront.byteOffset,c.textFront.byteLength))};}
 until(()=>c.textValid&&idle());return {c,ctx,labels,bankEvents,until,arm,cmd,send,press,idle,proof,finish,setHook:f=>hook=f};
}
async function run(){
 const pairs=[];
 for(const name of ["empty.img","boundaries.img","SDK32.img","full.img"]){
  const v=vectors.find(x=>x.file===name);
  const a=machine(prior,v),b=machine(candidate,v,true);await a.arm(false);await b.arm(true);
  a.cmd("MOUNT",6);b.cmd("MOUNT",6);const p=b.proof(),aa=a.finish(),bb=b.finish();
  assert.equal(aa.stageReads,p.recordWords);assert.equal(bb.stageReads,p.recordWords);assert.equal(bb.publishReads,p.recordWords);assert.equal(bb.writes,p.recordWords);assert.equal(bb.nativeCheckedWrites,1);assert.equal(aa.nativeCheckedWrites,0);assert.equal(bb.sectors,aa.sectors);
  assert(!b.c.currentVerifiedNativeStage(),"different proof type");assert.equal(aa.text,bb.text,"identical visible result");
  a.cmd("TYPE MISSING.TXT",9);b.cmd("TYPE MISSING.TXT",9);
  assert.equal(b.c.mem[3254],0);assert.equal(b.c.mem[3521],0);assert(!b.c.isVerifiedNativeCheckCurrent(p));assert.equal(a.finish().text,b.finish().text);
  pairs.push({file:name,entries:p.entryCount,stage:aa,checked:bb,extraMountCycles:bb.cycles-aa.cycles,lookupBaselineCycles:a.finish().cycles-aa.cycles,lookupCheckedCycles:b.finish().cycles-bb.cycles});
  console.log("PASS",name,p.entryCount,bb.publishReads,"native check reads");
 }
 const v=vectors.find(x=>x.file==="boundaries.img");
 // No explicit arm: same native output, no bank I/O; measure cold
 // response-boundary overhead separately instead of hiding it.
 const x=machine(prior,v),y=machine(candidate,v,true);const bootDelta=y.finish().cycles-x.finish().cycles;
 x.cmd("MOUNT",6);y.cmd("MOUNT",6);assert.equal(x.finish().text,y.finish().text);assert.equal(y.finish().reads,0);assert.equal(y.finish().writes,0);
 const unarmedMountDelta=y.finish().cycles-x.finish().cycles;
 assert.equal(bootDelta,0);assert.equal(unarmedMountDelta,6);
 x.cmd("TYPE MISSING.TXT",9);y.cmd("TYPE MISSING.TXT",9);assert.equal(x.finish().text,y.finish().text);assert.equal(y.finish().cycles-x.finish().cycles,12);
 const unarmed={bootDelta,mountDelta:unarmedMountDelta,lookupDelta:y.finish().cycles-x.finish().cycles-unarmedMountDelta};
 // Ordinary stage-only arm remains distinct and does not execute the new gate.
 let m=machine(candidate,v,true);await m.arm(false);m.cmd("MOUNT",6);assert(m.c.currentVerifiedNativeStage());assert(!m.c.currentVerifiedNativeCheck());assert.equal(m.finish().publishReads,0);
 // Actual native readback corruption at the first protected check read.
 m=machine(candidate,v,true);await m.arm(true);let touched=false;m.setHook((c,l)=>{if(!touched&&c.pc===l.PUBLISH_READ[1]&&c.read(25760,false)===l.PUBLISH_READ[0]){c.page(218)[0]^=1;touched=true;}});
 m.cmd("MOUNT",6);assert(touched);assert.equal(m.finish().nativeCheckedWrites,0,"CRC failure must block native commit independent of host");assert(!m.c.currentVerifiedNativeCheck());assert.equal(m.c.mem[3254],0);
 // Retained checked metadata corruption revokes permanently.
 m=machine(candidate,v,true);await m.arm(true);m.cmd("MOUNT",6);let p=m.proof();m.c.page(218)[14]^=1;assert(!m.c.isVerifiedNativeCheckCurrent(p),"retained-bank corruption must revoke receipt");m.c.page(218)[14]^=1;assert(!m.c.currentVerifiedNativeCheck());
 m=machine(candidate,v,true);await m.arm(true);m.cmd("MOUNT",6);p=m.proof();m.c.reset();assert(!m.c.isVerifiedNativeCheckCurrent(p));
 // Unarmed remount and new arm, no replay.
 m=machine(candidate,v,true);await m.arm(true);m.cmd("MOUNT",6);p=m.proof();m.cmd("MOUNT",6);assert(!m.c.isVerifiedNativeCheckCurrent(p));await m.arm(true);m.cmd("MOUNT",6);assert(m.proof().generation>p.generation);
 // An ordinary stage cannot acquire a marker3 by editing guest RAM.
 m=machine(candidate,v,true);await m.arm(false);m.cmd("MOUNT",6);const st=m.c.currentVerifiedNativeStage();assert(st);m.c.mem[3254]=3;m.c.step();assert(!m.c.currentVerifiedNativeStage());assert.equal(m.c.mem[3254],0);assert.equal(m.finish().publishReads,0);
 // A CRC-valid but changed retained record after native read must fail the
 // whole-bank comparison at the real return hook.
 m=machine(candidate,v,true);await m.arm(true);touched=false;
 m.setHook((c,l)=>{if(!touched&&c.pc===l.PUBLISH_COMMIT[1]&&c.read(25760,false)===l.PUBLISH_COMMIT[0]){const page=c.page(218);page[0]^=1;let crc=0xffffffff;
  for(const w of [...page.slice(0,14),...c.mem.slice(3255,3259),0])for(let i=15;i>=0;i--){const bit=((crc>>>31)^((w>>>i)&1));crc=((crc<<1)^(bit?0x04c11db7:0))>>>0;}
  page[14]=crc>>>16;page[15]=crc&65535;touched=true;}});
 m.cmd("MOUNT",6);assert(touched);assert.equal(m.finish().nativeCheckedWrites,1,"native check already committed; host must independently reject");assert(!m.c.currentVerifiedNativeCheck());assert.equal(m.c.mem[3254],0);
 m=machine(candidate,v,true);await m.arm(true);m.cmd("MOUNT",6);p=m.proof();assert(!m.c.armNextNativeCheck(p),"check receipt is not a media pin");assert(!m.c.isVerifiedNativeCheckCurrent(p));
 // Wrong media or malformed metadata cannot create an authorized check.
 m=machine(candidate,vectors.find(x=>x.file==="invalid-0.img"),true);await m.arm(true);m.cmd("MOUNT",14);assert(!m.c.currentVerifiedNativeCheck());assert.equal(m.finish().publishReads,0);
 m=machine(candidate,v,true);await m.arm(true);m.cmd("MOUNT",6);p=m.proof();const bytes=new Uint8Array(fs.readFileSync(path.join(vectorDir,v.file)));assert.throws(()=>m.c.setDisk(bytes),/Reset/);assert(m.c.isVerifiedNativeCheckCurrent(p));m.c.reset();m.c.setDisk(bytes);assert(!m.c.isVerifiedNativeCheckCurrent(p));
 // A forced native return with plausible RAM cannot substitute for
 // actual protected check reads and status write retirements.
 m=machine(candidate,v,true);await m.arm(true);touched=false;
 m.setHook((c,l)=>{if(!touched&&c.pc===l.DOS1D_CHECK_BOUNDARY[1]+1&&c.mem[3254]===3){
  c.mem[3254]=4;c.mem[3521]=4;c.pc=l.DOS1D_CHECK_RETURN[1];touched=true;}});
 m.cmd("MOUNT",6);assert(touched);assert.equal(m.finish().publishReads,0);assert(!m.c.currentVerifiedNativeCheck(),"forced return without retired proof must be denied");
 const ledger={unarmed,schema:"atlas-dos-native-check-v1",measurement:"functional actual native guest retirements, pre-publication test only",pairs};
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+"\n");
 else {const expected=JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_dos_native_check_cycles_v1.json")));delete expected.secondary_native_regressions;assert.deepEqual(ledger,expected);}
 console.log("PASS native check, stage-only, corruption and revocation",JSON.stringify(ledger));
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
else module.exports={machine,vectors,run};
