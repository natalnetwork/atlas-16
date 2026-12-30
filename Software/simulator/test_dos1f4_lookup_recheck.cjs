"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out,profile]=process.argv.slice(2);
const phase=profile==='--phase';
function same(a,b){if(phase)assert.deepEqual({...a,cycles:b.cycles},b);else assert.deepEqual(a,b);}
const v=vectors.find(x=>x.file==='boundaries.img');
async function mounted(html=candidate,vec=v){const m=machine(html,vec,true);if(vec.file==='SDK32.img'){m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);}await m.arm(true);m.cmd('MOUNT',6);return m;}
function execute(m,command,status){
 if(command==='RUNGUI COUNTER.ATX'){
  m.send(command);try{m.until(()=>m.c.mem[155]===14&&!m.c.mem[146]&&!m.c.textPending&&!m.c.mem[13619]&&!m.c.blitBusy&&!m.c.vgaDelay&&!m.c.modeDelay);}catch(e){console.error("launch state",m.c.mem[155],m.c.mem[188],m.c.mem[44],m.c.mem[2802],m.c.mem[2785],m.c.mem[3610],m.c.mem[189]);throw e;}
  m.press(140);m.until(()=>m.c.mem[155]===1&&!m.c.mem[146]&&!m.c.textPending&&!m.c.mem[13619]&&!m.c.graphics&&m.c.mem[188]===69);
 }else m.cmd(command,status);
}
async function run(){
 const ledger={schema:"atlas-dos-native-lookup-recheck-v1",measurement:"actual functional guest retirements, not physical clocks",pairs:[],ordinary:[],faults:[]};
 const m=await mounted();const p=m.proof();
 assert.equal(typeof m.c.armNextNativeLookupRecheck,'function','missing explicit post-lookup opt-in');
 assert(!m.c.armNextNativeLookupRecheck({...p}));
 assert(m.c.armNextNativeLookupRecheck(p));
 let boundary=0,receipt=null,reads=0;
 m.setHook((c,l)=>{
  if(c.pc===l.DOS1D_AFTER_LOOKUP[1]){assert(!c.currentVerifiedNativeCheck());assert.equal(c.mem[3254],0);assert.equal(c.mem[3521],0);}
  if(c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]){boundary++;assert.equal(c.mem[3521],0);assert.equal(c.mem[3522],0);assert.equal(c.mem[3254],0);}
  if(c.pc===l.RECHECK_READ[1]+2&&c.instructionPage===4)reads++;
  if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1){receipt=c.currentVerifiedNativeLookupRecheck();assert(receipt);assert.notEqual(receipt,p);assert.equal(c.mem[3521],4);assert.equal(c.mem[3254],4);assert(!c.currentVerifiedNativeCheck());assert(!c.isVerifiedNativeLookupRecheckCurrent({...receipt}));}
 });
 m.cmd('TYPE B.TXT',7);assert.equal(boundary,1);assert.equal(reads,80);assert(receipt);assert(!m.c.isVerifiedNativeLookupRecheckCurrent(receipt));assert(!m.c.isVerifiedNativeCheckCurrent(p));
 const a=await mounted(base);a.cmd('TYPE B.TXT',7);const aa=a.finish(),bb=m.finish();assert.equal(aa.text,bb.text);assert.equal(aa.sectors,bb.sectors);assert.equal(aa.writes,bb.writes);
 console.log('PASS actual successful lookup distinct recheck',reads,bb.cycles-aa.cycles);
 ledger.pairs.push({file:v.file,command:'TYPE B.TXT',baseline:aa,recheck:bb,extra:bb.cycles-aa.cycles,protectedRecheckReads:reads});
 for(const [file,command,status] of [['SDK32.img','RUNGUI COUNTER.ATX',69],['full.img','TYPE F000.BIN',7]]){
  const vec=vectors.find(x=>x.file===file),a=await mounted(base,vec),b=await mounted(candidate,vec);const old=b.proof();assert(b.c.armNextNativeLookupRecheck(old));assert(!b.c.armNextNativeLookupRecheck(old));
  let r=null,n=0,owned=false;
  b.setHook((c,l)=>{
   if(c.pc===l.RECHECK_READ[1]+2&&c.instructionPage===4)n++;
   if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1){r=c.currentVerifiedNativeLookupRecheck();assert(r);assert.equal(r.entryCount,vec.expect.records.length);}
   if(c.pc===l.DOS_OWNER_ISSUE_DONE[1]){owned=true;assert(!c.currentVerifiedNativeLookupRecheck());assert.equal(c.mem[3341],0);}
  });
  execute(a,command,status);execute(b,command,status);assert(r);assert.equal(n,16*r.entryCount);assert(!b.c.isVerifiedNativeLookupRecheckCurrent(r));
  if(file==='SDK32.img')assert(owned,'actual RUN owner issuance must happen after revoked recheck');
  const x=a.finish(),y=b.finish();assert.equal(x.text,y.text);assert.equal(x.sectors,y.sectors);assert.equal(x.writes,y.writes);assert.equal(x.stageReads,y.stageReads);assert.equal(y.reads-x.reads,n);
  assert.deepEqual(b.bankEvents.map(r=>r.slice(0,3)),[[3,4,9],[4,3,9],[3,4,10],[4,3,10]]);
  ledger.pairs.push({file,command,baseline:x,recheck:y,extra:y.cycles-x.cycles,protectedRecheckReads:n,actualOwner:owned});
  console.log('PASS',file,command,n,y.cycles-x.cycles);
 }
 for(const [file,command,status] of [['empty.img','TYPE MISSING.TXT',9],['boundaries.img','TYPE B.TXT',7],['SDK32.img','RUNGUI COUNTER.ATX',69]]){
  const vec=vectors.find(x=>x.file===file),a=machine(base,vec,true),b=machine(candidate,vec,true);same(a.finish(),b.finish());
  {
   a.cmd('MOUNT',6);b.cmd('MOUNT',6);same(a.finish(),b.finish());if(file==='SDK32.img'){a.cmd('FONT ATLAS.FNT',70);b.cmd('FONT ATLAS.FNT',70);}execute(a,command,status);execute(b,command,status);
   const x=a.finish(),y=b.finish();assert.deepEqual({...x,cycles:y.cycles},y);if(phase){console.log("phase ordinary delta",file,x.cycles,y.cycles,y.cycles-x.cycles,y.sectors);assert(y.cycles-x.cycles<=Math.ceil(x.cycles*0.007)+100);}else if(file==='SDK32.img')assert(Math.abs(y.cycles-x.cycles)<=64);else assert.equal(y.cycles-x.cycles,6);
   ledger.ordinary.push({file,command,stageOnly:false,lookupDelta:y.cycles-x.cycles,...(phase?{baselineCycles:x.cycles,candidateCycles:y.cycles}:{})});
  }
  const c=machine(base,vec,true),d=machine(candidate,vec,true);await c.arm(false);await d.arm(false);c.cmd('MOUNT',6);d.cmd('MOUNT',6);same(c.finish(),d.finish());if(file==='SDK32.img'){c.cmd('FONT ATLAS.FNT',70);d.cmd('FONT ATLAS.FNT',70);}execute(c,command,status);execute(d,command,status);const x=c.finish(),y=d.finish();assert.deepEqual({...x,cycles:y.cycles},y);if(phase){console.log("phase ordinary delta",file,x.cycles,y.cycles,y.cycles-x.cycles,y.sectors);assert(y.cycles-x.cycles<=Math.ceil(x.cycles*0.007)+100);}else if(file==='SDK32.img')assert(Math.abs(y.cycles-x.cycles)<=64);else assert.equal(y.cycles-x.cycles,6);ledger.ordinary.push({file,command,stageOnly:true,lookupDelta:y.cycles-x.cycles,...(phase?{baselineCycles:x.cycles,candidateCycles:y.cycles}:{})});
 }
 // No request, unsuccessful lookup, corrupt retained bank, replay, reset.
 for(const mode of ['unarmed','missing','before','during','forced','reset','fake-marker','postcommit','other-command','result-tamper','stale-gen','forged-result']){
  const z=await mounted();const old=z.proof();if(mode!=='unarmed'&&mode!=='fake-marker')assert(z.c.armNextNativeLookupRecheck(old));
  if(mode==='other-command')z.cmd('VERSION',2);
  let touched=false,newProof=false;z.setHook((c,l)=>{
   if(mode==='forged-result'&&c.pc===l.LOOKUP_RESULT[1]+1&&!touched){c.mem.set(c.mem.slice(103,108),110);c.mem[44]=9;c.pc=l.DOS1D_LOOKUP_BOUNDARY[1];touched=true;}
   if(mode==='fake-marker'&&c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]&&!touched){c.mem[3254]=5;c.mem.set(c.mem.slice(3255,3259),3250);touched=true;}
   if(mode==='stale-gen'&&c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]&&!touched){c.mem[3255]^=1;touched=true;}
   if(mode==='result-tamper'&&c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]&&!touched){c.mem[114]^=1;touched=true;}
   if(mode==='postcommit'&&c.pc===l.RECHECK_COMMIT[1]&&c.instructionPage===4&&!touched){const p=c.page(218);p[0]^=1;let crc=0xffffffff;for(const w of [...p.slice(0,14),...c.mem.slice(3255,3259),0])for(let i=15;i>=0;i--){const bit=((crc>>>31)^((w>>>i)&1));crc=((crc<<1)^(bit?0x04c11db7:0))>>>0;}p[14]=crc>>>16;p[15]=crc&65535;touched=true;}
   if(mode==='before'&&c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]&&!touched){c.page(218)[0]^=1;touched=true;}
   if(mode==='during'&&c.pc===l.RECHECK_READ[1]&&c.instructionPage===4&&!touched){c.page(218)[0]^=1;touched=true;}
   if(mode==='forced'&&c.pc===l.DOS1D_LOOKUP_BOUNDARY[1]+1&&c.mem[3254]===5&&!touched){c.mem[3254]=4;c.mem[3521]=4;c.mem[3522]=5;c.pc=l.DOS1D_LOOKUP_RETURN[1];touched=true;}
   if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1&&c.currentVerifiedNativeLookupRecheck())newProof=true;
  });
  if(mode==='reset'){z.c.reset();assert(!z.c.isVerifiedNativeCheckCurrent(old));assert(!z.c.armNextNativeLookupRecheck(old));ledger.faults.push(mode);continue;}
  z.cmd(mode==='missing'?'TYPE MISSING.TXT':'TYPE B.TXT',mode==='missing'?9:mode==='result-tamper'?13:7);assert(!newProof,mode+' must reject recheck receipt');assert.equal(z.finish().nativeCheckedWrites,mode==='postcommit'?2:1,mode+' native status-last commit count');assert(!z.c.isVerifiedNativeCheckCurrent(old),mode);assert(!z.c.armNextNativeLookupRecheck(old),mode);
  if(['before','during','forced','fake-marker','postcommit','result-tamper','stale-gen','forged-result'].includes(mode))assert(touched,mode);ledger.faults.push(mode);
 }
 if(out&&out!=='-')fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else if(phase)assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_dos1f4_basic_phase_cycles_v1.json'))).recheck);else {const expected=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_dos_native_lookup_recheck_cycles_v1.json')));delete expected.rtl;delete expected.secondary_native_regressions;assert.deepEqual(ledger,expected);}
 console.log('PASS unarmed, missing, retained mutation, native corruption, forged return, reset and replay');
}
run().catch(e=>{console.error(e);process.exitCode=1;});
