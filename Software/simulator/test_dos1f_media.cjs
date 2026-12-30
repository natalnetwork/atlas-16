/* Paired actual SDK CPU path: private provider is the sector source;
 * no guest DOS lease or public SYS is granted. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto");
const base=process.argv[2],modern=process.argv[3],source=Uint8Array.from(fs.readFileSync(process.argv[4]));
const pin=crypto.createHash("sha256").update(source).digest("hex");
function cpu(path){
 const html=fs.readFileSync(path,"utf8"),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
  assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 let c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(source);return {c,rom};
}
async function run(path,wide){
 const {c}=cpu(path);let checks=0,sectors=0,steps=[],previous=false;
 function until(p,max=35000000){
  for(let i=0;i<max;i++){
   c.step();
   if(c.storageDone&&!previous){
    assert(c.storageValid&&!c.storageBad);
    let at=c.requestLBA*512;assert(at+512<=source.length);
    for(let j=0;j<256;j++){assert.equal(c.storageLine[j],source[at+2*j]|source[at+2*j+1]<<8);checks++;}
    sectors++;
   }
   previous=c.storageDone;
   if(p())return;
  }throw Error("budget "+c.pc+" "+c.mem[155]);
 }
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619];
 const ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0)}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending)}press(128)}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);remember(t);}
 function remember(t){steps.push([t,c.cycles,sectors,c.mem[188],c.mem[189],c.mem[3610],c.mem[3611]]);assert.equal(c.mem[3254],0);}
 until(()=>c.textValid&&idle());remember("boot");
 let old;
 if(wide){old=await c.verifyMediaPin(pin);assert(c.isMediaReceiptCurrent(old));assert.throws(()=>c.setDisk(source));assert(c.isMediaReceiptCurrent(old));const exported=c.disk;exported.fill(0);assert.deepEqual(c.disk,source);}
 cmd("MOUNT",6);
 if(wide){assert(!c.isMediaReceiptCurrent(old));old=await c.verifyMediaPin(pin);assert(c.isMediaReceiptCurrent(old));}
 cmd("FONT ATLAS.FNT",70);cmd("DIR *.BAS",16);
 send("RUNGUI COUNTER.ATX");until(ready);remember("launch");
 if(wide)assert(c.isMediaReceiptCurrent(old),"ordinary executable lookup must not change provider identity");
 press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);remember("close");
 cmd("RUNGUI MISSING.ATX",9);
 if(wide)assert(c.isMediaReceiptCurrent(old));
 cmd("MOUNT",6);
 if(wide){assert(!c.isMediaReceiptCurrent(old));assert.equal(c.mediaReads,sectors);}
 assert.deepEqual(c.disk,source);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 return {steps,checks,sectors};
}
async function direct(){
 const {c,rom}=cpu(modern);const a=0x6480;
 let pin1=await c.verifyMediaPin(pin),g1=c.mediaGeneration;
 c.write(a+2,1);c.write(a,2);assert(c.storageBusy);
 let savedPC=c.pc;c.pc=1337;assert.throws(()=>c.step(),/Pending sector/);c.pc=savedPC;assert(c.storageBusy);
 assert.throws(()=>c.setDisk(source));assert(c.isMediaReceiptCurrent(pin1));
 assert.throws(()=>{c.requestLBA=0;});c.write(a+2,0);assert.equal(c.requestLBA,1);assert(c.storageReject);
 c.disk.fill(0);for(let n=0;n<16;n++)c.advanceDevices();
 assert(c.storageValid);for(let j=0;j<256;j++)assert.equal(c.storageLine[j],source[512+j*2]|source[513+j*2]<<8);
 assert.throws(()=>c.setDisk(source));c.write(a,0);
 c.write(a+2,0);c.write(a,2);c.write(a,4);for(let n=0;n<32;n++)c.advanceDevices();
 assert.equal(c.storageError,5);assert(!c.storageValid);assert.equal(c.mediaReads,1);
 c.write(a,0);c.write(a,2);c.reset();assert(!c.isMediaReceiptCurrent(pin1));assert(c.mediaGeneration>g1);
 for(let n=0;n<32;n++)c.advanceDevices();assert(!c.storageDone&&!c.storageValid&&c.mediaReads===0);
 const replacement=source.slice();replacement[0]^=255;c.setDisk(replacement);
 let expected=replacement[0]|replacement[1]<<8;replacement.fill(0);
 await assert.rejects(c.verifyMediaPin(pin));c.write(a,2);
 for(let n=0;n<16;n++)c.advanceDevices();assert.equal(c.storageLine[0],expected);
 c.write(a,0);c.write(a+2,65535);c.write(a+3,65535);c.write(a,2);
 for(let n=0;n<16;n++)c.advanceDevices();assert.equal(c.storageError,0x0103);assert(!c.storageValid);
 c.retireMedia();assert(!c.armed&&!c.storageBusy&&!c.storageDone&&c.disk===null);assert.throws(()=>c.setDisk(source));
 assert.throws(()=>c.load(rom));assert.throws(()=>c.step(),/Retired/);
}
(async()=>{await direct();let a=await run(base,false),b=await run(modern,true);assert.deepEqual(a,b);const ledger=JSON.parse(fs.readFileSync(require("node:path").join(__dirname,"../../Spec/atlas_dos_media_cycles_v1.json")));assert.equal(pin,ledger.disk_sha256);assert.deepEqual(a,ledger.baseline_and_candidate);console.log(JSON.stringify(a));console.log("PASS actual SDK paired instruction/sector trace, all sector words and guest results unchanged; replacement/reset/cancel/pin faults tested");})().catch(e=>{console.error(e);process.exitCode=1});
