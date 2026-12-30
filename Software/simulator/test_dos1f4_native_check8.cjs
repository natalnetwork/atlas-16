"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const {machine,vectors}=require("./test_dos1f4_native_check.cjs");
const [base,wide,vectorDir,out]=process.argv.slice(2);
const digest=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
assert.equal(digest(base),"6663457e7a810129672bd02ee4fcb8e17f503f367725b2bbbd35d2ff781c15cd");
assert.equal(digest(wide),"700220fd28e684ae17f24e04e94e5756dcf9c56df53bd84214a42604b89aa197");
const vectorsByName=n=>vectors.find(v=>v.file===n);
async function run(){
 const pairs=[];
 for(const n of ["empty.img","boundaries.img","SDK32.img","full.img"]){
  const v=vectorsByName(n),a=machine(base,v,true),b=machine(wide,v,true);
  assert.equal(a.c.instructionBanks.length,4);assert.equal(b.c.instructionBanks.length,8);
  assert.deepEqual(a.finish(),b.finish(),"ordinary boot exactly the same");
  await a.arm(true);await b.arm(true);a.cmd("MOUNT",6);b.cmd("MOUNT",6);
  const x=a.proof(),y=b.proof(),aa=a.finish(),bb=b.finish();
  assert.equal(x.entryCount,y.entryCount);assert.equal(x.recordWords,y.recordWords);
  const delta=bb.cycles-aa.cycles;
  assert.deepEqual({...aa,cycles:bb.cycles},bb,"actual check words/result exactly the same");
  assert.deepEqual(b.bankEvents.map(r=>r.slice(0,3)),[[3,4,9],[4,3,9]],"exact two cold cross-bank transitions");
  assert.equal(a.bankEvents.length,0);assert.equal(b.c.instructionPage,0);
  assert.equal(b.c.mem[9998],0,"far gate scratch cleared");
  a.cmd("TYPE MISSING.TXT",9);b.cmd("TYPE MISSING.TXT",9);
  assert(!b.c.isVerifiedNativeCheckCurrent(y));assert(!a.c.isVerifiedNativeCheckCurrent(x));
  assert.deepEqual({...a.finish(),cycles:b.finish().cycles},b.finish());
  const lookupDelta=(b.finish().cycles-bb.cycles)-(a.finish().cycles-aa.cycles);
  assert.equal(lookupDelta,0);
  pairs.push({file:n,entries:y.entryCount,baseline:aa,wide:bb,extraColdCheckCycles:delta,lookupDelta,crossings:b.bankEvents.map(r=>r.slice(0,3))});
  console.log("PASS IR2",n,"extra cold retires",delta,"ordinary lookup delta",lookupDelta);
 }
 const v=vectorsByName("boundaries.img");
 // Unarmed and plain stage-only paths are exact, even with 8 pages loaded.
 const ordinary=[];
 for(const arm of [false,true]){
  const a=machine(base,v,true),b=machine(wide,v,true);
  if(arm){await a.arm(false);await b.arm(false);}
  a.cmd("MOUNT",6);b.cmd("MOUNT",6);assert.deepEqual(a.finish(),b.finish(),"ordinary mount parity");
  assert.equal(b.bankEvents.length,0);
  if(arm){assert(a.c.currentVerifiedNativeStage());assert(b.c.currentVerifiedNativeStage());}
  a.cmd("TYPE MISSING.TXT",9);b.cmd("TYPE MISSING.TXT",9);assert.deepEqual(a.finish(),b.finish(),"ordinary lookup parity");
  ordinary.push({stageOnly:arm,trace:b.finish()});
 }
 // Explicit profile: never infer wide geometry. Even a write at an
 // otherwise approved selector site cannot select reserved pages.
 const z=machine(wide,v,true),html=fs.readFileSync(wide,"utf8");
 const words=JSON.parse(html.match(/bankedDesktop\((\[[0-9,]+\]),25760,9998,/)[1]);
 const gate=JSON.parse(html.match(/bankedDesktop\(\[[0-9,]+\],25760,9998,(\[[0-9, ]+\])/)[1]);
 const ret=[z.labels.DOS1D_RETURN_WRITE[1],z.labels.GFX_REUSE_RETURN_WRITE[1],z.labels.CURSOR_OVERLAY_RETURN_WRITE[1]];
 const adapter=z.ctx.AtlasInstructionOverlay.bankedDesktop;
 for(const p of [undefined,4,3,9,"8",true])assert.throws(()=>adapter(words,25760,9998,gate,ret,p),/Invalid/);
 assert.throws(()=>adapter(words.slice(0,57344),25760,9998,gate,ret,8),/geometry/);
 let old=z.c.pc;z.c.pc=gate[0];for(const p of [5,6,7,8])assert.throws(()=>z.c.write(25760,p),/Rejected/);z.c.pc=old;
 assert.equal(z.c.instructionPage,0);
 // Actual protected read failure must unwind from page4 through page3
 // without publishing a native result or granting any file authority.
 const f=machine(wide,v,true);await f.arm(true);let touched=false;
 f.setHook((c,l)=>{if(!touched&&c.pc===l.PUBLISH_READ[1]&&c.instructionPage===4){c.page(218)[0]^=1;touched=true;}});
 f.cmd("MOUNT",6);assert(touched);assert.equal(f.finish().nativeCheckedWrites,0);assert(!f.c.currentVerifiedNativeCheck());
 assert.deepEqual(f.bankEvents.map(r=>r.slice(0,3)),[[3,4,9],[4,3,9]]);
 assert.equal(f.c.instructionPage,0);assert.equal(f.c.mem[9998],0);assert.equal(f.c.mem[3277],0);
 const ledger={schema:"atlas-dos-native-check8-v1",measurement:"functional actual native guest retirements, explicit eight-bank cold relocation only",pairs,ordinary};
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+"\n");
 else {const expected=JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_dos_native_check8_cycles_v1.json")));delete expected.secondary_native_regressions;delete expected.rtl;assert.deepEqual(ledger,expected);}
 console.log("PASS explicit IR2 no implicit widening, reserved banks refused, actual native failure unwind");
}
run().catch(e=>{console.error(e);process.exitCode=1;});
