"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),path=require("node:path");
const [baseline,candidate,labelsFile,diskFile,report]=process.argv.slice(2);
const labels=JSON.parse(fs.readFileSync(labelsFile)),disk=new Uint8Array(fs.readFileSync(diskFile)),sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const source=JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_error_mapped_cycles_v1.json")));
const commands=['HELP','VERSION','ZZZZ','', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ','TYPE LETTER.TXT','RUNGUI COUNTER.ATX',
 'MOUNT','TYPE','TYPE MISSING.TXT','DIR A/B','DIR ZZZZZZ.*','DIR *.BAS','MORE','RUN','RUN BAD.TXT','RUN LOOPDEMO.ATX',
 'FONT','FONT BAD.TXT','FONT ATLAS.FNT','RUNGUI','RUNGUI BAD.TXT','BASIC','BASIC BAD.BAS','BASIC DIVZERO.BAS','BASIC VALERR.BAS','BASIC FORZERO.BAS','BASIC SLERR.BAS','BASIC HELLO.BAS','MONITOR','ASM','MODE GRAPHICS','MODE TEXT','BASIC ARITH.BAS','SETUP','SETUP BAD.TXT','BASIC DIVDEMO.BAS'];
const pc=(n)=>labels[n][1];
function machine(file){
 const h=fs.readFileSync(file,"utf8"),ctx=vm.createContext({Array,Uint16Array,Uint8Array,Uint32Array,Map,Math,Number});
 const physical=JSON.parse(h.match(/bankedDesktop\((\[[0-9,]+\]),25760,9998,/)[1]),bytes=Buffer.alloc(physical.length*2);
 physical.forEach((v,i)=>bytes.writeUInt16LE(v,i*2));
 assert.equal(sha(bytes),"84a26a5f3e74311fe486938018dc7a90de147d9802b945a9b9b7906a2ec02ad3");
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const s=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(x=>x.includes(marker));assert.equal(s.length,1);vm.runInContext(s[0],ctx);
 }
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),rom=JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]);
 c.load(rom);c.setDisk(disk);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.modeDelay&&!c.vgaDelay;
 let hook=null;
 function until(p,max=35000000){for(let i=0;i<max;i++){const prev=c.pc;if(hook)hook(c,"before",prev);c.step();if(hook)hook(c,"after",prev);if(p())return;}throw Error("budget "+c.pc+" "+c.mem[155]);}
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0&&!c.mem[146]&&!c.textPending);}
 function send(t){for(const x of t)press(x.charCodeAt(0));press(128);}
 function command(t){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===((n+1)&65535)&&c.pc===pc("KEY_POLL"));}
 function boot(){until(()=>c.textValid&&idle()&&c.pc===pc("KEY_POLL"));}
 function snapshot(){let b=Buffer.alloc(c.textFront.length*2);c.textFront.forEach((v,i)=>b.writeUInt16LE(v,i*2));return {cycles:c.cycles,raw:c.mem[188],count:c.mem[187],screen:sha(b),unmodeled:[c.unmodeledReads,c.unmodeledWrites]};}
 return {c,until,press,command,send,boot,snapshot,hook:f=>hook=f};
}
function receipt(c,code,terminal="response"){
 const r=c.currentDiagnosticReceipt();assert(r,"missing receipt "+code);
 assert.equal(r.code,code);assert.equal(r.terminal,terminal);assert(Object.isFrozen(r));assert(c.isDiagnosticReceiptCurrent(r));
 assert(!c.isDiagnosticReceiptCurrent({...r}));assert(!c.isDiagnosticReceiptCurrent(null));
 assert.deepEqual(Object.keys(r).sort(),["code","kind","certainty","problem","recovery","data","terminal","domain","raw","page","pc","line"].sort());
 return r;
}
const a=machine(baseline),b=machine(candidate);
assert.equal(typeof b.c.currentDiagnosticReceipt,"function","ERR2a lifecycle observer missing");
a.boot();b.boot();assert.equal(b.c.currentDiagnosticReceipt(),null);assert.deepEqual(a.snapshot(),b.snapshot());
let prior=null;const rows=[];
for(let i=0;i<commands.length;i++){
 const old=a.c.cycles;let dispatched=false;
 b.hook((c,when,p)=>{if(when==="after"&&p===pc("SHELL_DISPATCH")){dispatched=true;assert.equal(c.currentDiagnosticReceipt(),null,"no stale receipt once actual dispatch executes");if(prior)assert(!c.isDiagnosticReceiptCurrent(prior));}
  if(when==="after"&&p===pc("SHELL_OUTPUT_DONE"))assert.equal(c.currentDiagnosticReceipt(),null,"not yet returned to idle");});
 a.command(commands[i]);b.command(commands[i]);
 // KEY_POLL must itself execute after the response counter and state commit.
 a.until(()=>true);b.until(()=>true);assert(dispatched);
 const expected=source.rows[i];const r=receipt(b.c,expected.code);
 assert.equal(r.kind,expected.kind);assert.equal(r.line,expected.line??null);assert.deepEqual(a.snapshot(),b.snapshot());
 rows.push({case:i,code:r.code,kind:r.kind,line:r.line,cycles:a.c.cycles-old,screen:a.snapshot().screen});
 prior=r;
}
assert.deepEqual(a.c.disk,disk);assert.deepEqual(b.c.disk,disk);b.hook(null);
const negatives=[],lifecycles={};
function fresh(){const m=machine(candidate);m.boot();m.command("MOUNT");m.until(()=>true);receipt(m.c,"SH-006");return m;}
let m=fresh();let old=m.c.currentDiagnosticReceipt();
m.c.reset();assert.equal(m.c.currentDiagnosticReceipt(),null);assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("reset");
m=fresh();old=m.c.currentDiagnosticReceipt();m.c.setDisk(disk);assert.equal(m.c.currentDiagnosticReceipt(),null);assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("media replacement");
m=fresh();old=m.c.currentDiagnosticReceipt();m.c.retireDiagnosticSession();assert.equal(m.c.currentDiagnosticReceipt(),null);m.command("HELP");m.until(()=>true);assert.equal(m.c.currentDiagnosticReceipt(),null);negatives.push("retire");
m=fresh();m.c.write(188,m.c.mem[188]);assert.equal(m.c.currentDiagnosticReceipt(),null);negatives.push("outside write");
m=fresh();m.c.mem[188]^=1;assert.equal(m.c.currentDiagnosticReceipt(),null);m.c.mem[188]^=1;assert.equal(m.c.currentDiagnosticReceipt(),null);negatives.push("changed status cannot resurrect");
m=fresh();old=m.c.currentDiagnosticReceipt();const savedRaw=m.c.mem[188];m.c.mem[188]^=1;m.c.step();m.c.mem[188]=savedRaw;
assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("transient changed status at retirement");
m=fresh();old=m.c.currentDiagnosticReceipt();m.c.mem[155]=15;assert(!m.c.isDiagnosticReceiptCurrent(old));m.until(()=>m.c.pc===pc("KEY_POLL"));m.until(()=>true);
assert.equal(m.c.currentDiagnosticReceipt(),null);negatives.push("fabricated quarantine state alone");
m=fresh();old=m.c.currentDiagnosticReceipt();let drained=false;m.hook((c,when,p)=>{
 if(when==="after"&&p===pc("KEY_POLL")&&c.mem[187]===2&&c.mem[13619]){drained=true;assert.equal(c.currentDiagnosticReceipt(),null);}});
m.command("HELP");m.until(()=>true);receipt(m.c,"SH-001");assert(drained);negatives.push("completion waits for pending frame");
// Real BASIC completion with a missing, duplicated or changed detail store
// must not borrow a previous program's source line/reason.
for(const fault of ["drop-detail","duplicate-detail","changed-detail","transient-detail","wrong-status","drop-status","duplicate-status","changed-counter"]){
 m=fresh();m.command("BASIC DIVZERO.BAS");m.until(()=>true);receipt(m.c,"BAS-008");
 let hit=false;const w=m.c.write.bind(m.c);
 m.c.write=(addr,v)=>{
  if(!hit&&(addr&32767)===9991&&m.c.instructionPage===1&&m.c.pc===24833&&["drop-detail","duplicate-detail"].includes(fault)){hit=true;if(fault==="drop-detail")return;w(addr,v);return w(addr,v);}
  if(!hit&&(addr&32767)===188&&m.c.instructionPage===1&&m.c.pc===25009&&["wrong-status","drop-status","duplicate-status"].includes(fault)){hit=true;if(fault==="wrong-status")return w(addr,v^1);if(fault==="drop-status")return;w(addr,v);return w(addr,v);}
  return w(addr,v);
 };
 let transient=false;m.hook((c,when,p)=>{
  if(fault==="transient-detail"&&when==="before"&&p===24841&&c.instructionPage===1&&!hit){c.mem[9993]^=1;hit=true;transient=true;}
  else if(transient&&when==="after"){c.mem[9993]^=1;transient=false;}
  if(!hit&&when==="before"&&p===25009&&c.instructionPage===1&&fault==="changed-detail"){c.mem[9993]=99;hit=true;}
  if(!hit&&when==="before"&&p===pc("SHELL_OUTPUT_DONE")&&fault==="changed-counter"){c.mem[187]^=1;hit=true;}});
 if(fault==="changed-counter"){
  m.send("BASIC VALERR.BAS");m.until(()=>m.c.pc===pc("KEY_POLL")&&m.c.mem[155]===1);m.until(()=>true);assert.equal(m.c.currentDiagnosticReceipt(),null);
 }else{
  m.command("BASIC VALERR.BAS");m.until(()=>true);
  receipt(m.c,["wrong-status","drop-status","duplicate-status"].includes(fault)?"SYS-000":"SH-074");
 }
 assert(hit,fault);negatives.push(fault);
}
// Actual counter wrap is a fresh event, not equality with an older receipt.
m=fresh();old=m.c.currentDiagnosticReceipt();m.c.mem[187]=65535;m.command("HELP");m.until(()=>true);assert.equal(m.c.mem[187],0);receipt(m.c,"SH-001");assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("counter wrap");
// Faults below change only a test-fixture device observation or protected
// gate scratch. Actual native ROM, not a forced PC, enters terminal paths.
m=machine(candidate);let hit=false;const rd=m.c.read.bind(m.c);m.c.read=(addr,...rest)=>{
 if(!hit&&(addr&32767)===28672&&m.c.pc===pc("CLEAR_NEXT")+3){hit=true;return 1;}return rd(addr,...rest);
};
m.until(()=>m.c.pc===pc("IDLE")&&m.c.mem[16]===5887);m.until(()=>m.c.pc===pc("IDLE"));assert(hit);receipt(m.c,"SYS-001","fail-stop");negatives.push("actual boot fail");
m=fresh();m.command("BASIC DIVZERO.BAS");m.until(()=>true);old=receipt(m.c,"BAS-008");
m.hook((c,when,p)=>{if(when==="before"&&p===pc("SHELL_APP_BEGIN"))c.mem[3614]=1;});
for(const x of "RUNGUI COUNTER.ATX")m.press(x.charCodeAt(0));m.c.keyboard=128;m.until(()=>m.c.pc===pc("DOS_OWNER_STOP"));m.until(()=>m.c.pc===pc("DOS_OWNER_STOP"));receipt(m.c,"SYS-004","fail-stop");assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("actual owner trap");
m=fresh();m.command("FONT ATLAS.FNT");m.until(()=>true);receipt(m.c,"SH-070");hit=false;let rread=m.c.read.bind(m.c);
m.c.read=(addr,...rest)=>{if(!hit&&m.c.pc===pc("SHELL_APP_BACKUP_RETURN")+4&&(addr&32767)===0x6430){hit=true;return rread(addr,...rest)^1;}return rread(addr,...rest);};
for(const x of "RUNGUI COUNTER.ATX")m.press(x.charCodeAt(0));m.c.keyboard=128;m.until(()=>m.c.pc===pc("KEY_POLL")&&m.c.mem[155]===15);m.until(()=>true);
assert(hit);receipt(m.c,"SYS-002","quarantine");negatives.push("actual app quarantine");
// Native gate guard, injected after the real mount-owner hook.
m=fresh();old=m.c.currentDiagnosticReceipt();
m.hook((c,when,p)=>{if(when==="before"&&p===pc("DOS1D_CALL_HEADER"))c.mem[3526]=1;});
for(const x of "MOUNT")m.press(x.charCodeAt(0));m.c.keyboard=128;
m.until(()=>m.c.pc===pc("DOS1D_TRAP"));m.until(()=>m.c.pc===pc("DOS1D_TRAP"));
receipt(m.c,"SYS-003","fail-stop");assert(!m.c.isDiagnosticReceiptCurrent(old));negatives.push("actual private DOS gate trap");
// Valid application lifecycle, with real GUI launch, key event and close.
const appA=machine(baseline),appB=fresh();appA.boot();appA.command("MOUNT");appA.until(()=>true);
for(const x of [appA,appB]){x.command("FONT ATLAS.FNT");x.until(()=>true);}
const priorApp=receipt(appB.c,"SH-070");
for(const x of [appA,appB]){x.send("RUNGUI COUNTER.ATX");x.until(()=>x.c.mem[155]===14&&x.c.graphics&&!x.c.mem[13619]&&!x.c.blitBusy&&!x.c.modeDelay&&!x.c.vgaDelay);}
assert(!appB.c.isDiagnosticReceiptCurrent(priorApp));assert.equal(appB.c.currentDiagnosticReceipt(),null);
for(const x of [appA,appB]){const n=x.c.mem[2806];x.press(88);x.until(()=>x.c.mem[155]===14&&x.c.mem[2806]!==n&&!x.c.mem[13619]&&!x.c.blitBusy&&!x.c.vgaDelay);}
assert.equal(appB.c.currentDiagnosticReceipt(),null);
for(const x of [appA,appB]){x.press(140);x.until(()=>(x.c.mem[155]===1&&!x.c.graphics&&!x.c.mem[146]&&!x.c.textPending&&!x.c.mem[13619]&&x.c.pc===pc("KEY_POLL")));x.until(()=>true);}
receipt(appB.c,"SH-069");assert.deepEqual(appA.snapshot(),appB.snapshot());lifecycles.gui=appA.snapshot();negatives.push("actual GUI launch-event-close freshness");
// Interactive BASIC is pending until INPUT is cancelled and actual shell
// publishes a fresh terminal record; never reinterpret an old failure.
const basicA=machine(baseline),basicB=fresh();basicA.boot();basicA.command("MOUNT");basicA.until(()=>true);
for(const x of [basicA,basicB]){x.send("BASIC DIVZERO.BAS");x.until(()=>x.c.mem[155]===1&&!x.c.mem[146]&&!x.c.textPending&&!x.c.mem[13619]&&x.c.pc===pc("KEY_POLL"));x.until(()=>true);}
const priorBasic=receipt(basicB.c,"BAS-008");
for(const x of [basicA,basicB]){x.send("BASIC INPUT.BAS");x.until(()=>x.c.mem[155]===19&&x.c.mem[5866]===6&&!x.c.mem[146]&&!x.c.textPending&&!x.c.mem[13619]);}
assert(!basicB.c.isDiagnosticReceiptCurrent(priorBasic));assert.equal(basicB.c.currentDiagnosticReceipt(),null);
for(const x of [basicA,basicB]){x.press(140);x.until(()=>x.c.mem[155]===1&&!x.c.mem[146]&&!x.c.textPending&&!x.c.mem[13619]&&x.c.pc===pc("KEY_POLL"));x.until(()=>true);}
const cancel=receipt(basicB.c,"BAS-011");assert.equal(cancel.kind,"cancelled");assert.deepEqual(basicA.snapshot(),basicB.snapshot());lifecycles.basicCancel=basicA.snapshot();negatives.push("actual BASIC pending and cancel");
const result={schema:"atlas-err2a-receipts-v1",measurement:"functional actual native guest retirements, paired exact unmodified ROM",rows,lifecycles,negatives};
if(report)fs.writeFileSync(report,JSON.stringify(result,null,2)+"\n");
else assert.deepEqual(result,JSON.parse(fs.readFileSync(path.join(__dirname,"../../Spec/atlas_error_receipt_cycles_v1.json"))));
console.log("PASS",rows.length,"paired actual shell responses,",negatives.length,"lifetime/terminal cases,",rows.reduce((n,r)=>n+r.cycles,0),"paired guest retires");
