"use strict";
// Actual pinned native host and CPU, including the complete mount / read /
// BASIC / INPUT / GUI path. No synthetic native grant or preloaded BASIC.
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [htmlPath,labelsPath,diskPath,out]=process.argv.slice(2),html=fs.readFileSync(htmlPath,'utf8'),l=JSON.parse(fs.readFileSync(labelsPath));
assert(l.BP_PHASE_ENTER&&l.BP_PHASE_RELEASE&&l.BP_PHASE_TRAP,'native phase isolation not implemented');
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]),bytes=new Uint8Array(fs.readFileSync(diskPath));
const pin=crypto.createHash('sha256').update(bytes).digest('hex');assert.equal(pin,'04d2f329404f77ab8ed86ec072ce8bcc1af92aeb529e283e91d2ca3c5df85653');
const hw=[3340,3546,3611],saved=[9927,9928,9929],phase=9926;
function make(){const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(bytes);let hook=null,enters=0,releases=0,sweep=0,high=null;
 const at=name=>c.pc===l[name][1]&&(l[name][0]===null||c.instructionPage===l[name][0]);
 const rd=c.read.bind(c),wr=c.write.bind(c);
 c.read=(a,count=true)=>{if(c.mem[phase]===1){assert.notEqual(a&32767,0x6480);if((a&32767)>=0x7000)assert.notEqual(c.bank,218,'no native record read during BASIC');}return rd(a,count);};
 c.write=(a,v)=>{a&=32767;v&=65535;
  if(c.mem[phase]===1){assert.notEqual(a,0x6480,'no HAL request during BASIC');if(a>=3200&&a<=3839&&at('BP_PHASE_CLEAR_STORE')){assert.equal(v,0);sweep++;}}
  if(a===phase&&v===1){assert.equal(c.mem[3521],0);assert.equal(c.mem[3522],0);assert.equal(c.mem[3254],0);high=hw.map(i=>c.mem[i]);assert.deepEqual(saved.map(i=>c.mem[i]),high);enters++;}
  if(a===phase&&v===0&&c.mem[phase]===1){assert.deepEqual(hw.map(i=>c.mem[i]),high);for(let i=3200;i<=3839;i++)assert.equal(c.mem[i],hw.includes(i)?high[hw.indexOf(i)]:0,'terminal clears exactly '+i);releases++;}
  return wr(a,v);};
 function until(p,max=35000000){for(let i=0;i<max;i++){if(hook)hook(c);if(c.mem[phase]===1&&['DOS1D_CALL_LOOKUP','DOS1D_CALL_QUERY','DOS1D_CALL_FILE','DOS_OWNER_REVOKE','GFX_REUSE_CALL_BEGIN','DOS1D_CHECK_BOUNDARY','DOS1D_LOOKUP_BOUNDARY'].some(at))throw Error('service entered during BASIC phase');if(p())return;c.step();}throw Error('budget '+c.pc+' state '+c.mem[155]);}
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&c.pc===l.KEY_POLL[1],ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old||at('BP_PHASE_TRAP'));c.keyboard=0;if(!at('BP_PHASE_TRAP'))until(()=>c.mem[23]===0||at('BP_PHASE_TRAP'));}
 function type(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function command(t,status){let n=c.mem[187];type(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
 function launch(t){type(t);until(ready);}
 function close(){press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);}
 function suspended(){return c.mem[155]===19&&c.mem[5866]===6&&!c.mem[146]&&!c.textPending&&!c.mem[13619];}
 async function arm(mode){if(mode==='unarmed')return null;const p=await c.verifyMediaPin(pin);assert(p);assert(mode==='stage'?c.armNextVerifiedMount(p):c.armNextNativeCheck(p));return p;}
 until(()=>idle()&&c.textValid);command('MOUNT',6);command('FONT ATLAS.FNT',70);return {c,at,until,command,launch,close,type,press,suspended,arm,idle,setHook:h=>hook=h,stats:()=>({enters,releases,sweep})};
}
async function main(){const ledger={schema:'atlas-dos1f4-basic-phase-v1',measurement:'functional guest instructions; no physical clock claim',cases:[],faults:[]};
 for(const mode of ['unarmed','stage','checked','rechecked']){
  const a=make();a.launch('RUNGUI COUNTER.ATX');a.close();a.c.mem[3340]=65534;a.c.mem[3546]=32769;const initial=hw.map(i=>a.c.mem[i]);
  const oldPin=await a.arm(mode);if(mode!=='unarmed')a.command('MOUNT',6);
  const oldMount=a.c.currentVerifiedMount(),oldStage=a.c.currentVerifiedNativeStage(),oldCheck=a.c.currentVerifiedNativeCheck();
  assert.equal(!!oldMount,mode!=='unarmed');assert.equal(!!oldStage,mode==='stage');assert.equal(!!oldCheck,mode==='checked'||mode==='rechecked');
  if(mode==='rechecked')assert(a.c.armNextNativeLookupRecheck(oldCheck));
  let oldLookup=null,entry=null,seen=0;
  a.setHook(c=>{
   if(a.at('DOS1D_LOOKUP_RETURN')&&mode==='rechecked'){assert(!c.currentVerifiedNativeLookupRecheck());}
   if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1&&mode==='rechecked'){oldLookup=c.currentVerifiedNativeLookupRecheck();assert(oldLookup);assert.equal(oldLookup.entryCount,88);}
   if(a.at('BP_PHASE_ENTER')){entry=[c.mem[3521],c.mem[3522],c.mem[3254]];assert.deepEqual(entry,mode==='rechecked'?[4,88,0]:[0,0,0]);if(mode!=='unarmed')assert(c.currentVerifiedMount());}
   if(c.mem[phase]===1){seen++;assert(!c.currentVerifiedMount());assert(!c.currentVerifiedNativeStage());assert(!c.currentVerifiedNativeCheck());assert(!c.currentVerifiedNativeLookupRecheck());}
  });
  const start=a.c.cycles;a.command('BASIC LONGIDX.BAS',73);const cycles=a.c.cycles-start;a.setHook(null);
  assert(entry&&seen&&a.stats().releases===1);assert.equal(!!oldLookup,mode==='rechecked');assert.deepEqual(hw.map(i=>a.c.mem[i]),initial);
  assert(!a.c.isVerifiedMountCurrent(oldMount));assert(!a.c.isVerifiedNativeCheckCurrent(oldCheck));assert(!a.c.isVerifiedNativeStageCurrent(oldStage));assert(!a.c.isVerifiedNativeLookupRecheckCurrent(oldLookup));assert(!a.c.isMediaReceiptCurrent(oldPin));
  await a.arm('checked');a.command('MOUNT',6);const check=a.c.currentVerifiedNativeCheck();assert(check&&(!oldCheck||check.generation>oldCheck.generation));assert(a.c.armNextNativeLookupRecheck(check));let fresh=null,owner=false;
  a.setHook(c=>{if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1)fresh=c.currentVerifiedNativeLookupRecheck();if(a.at('DOS_OWNER_ISSUE_DONE')){owner=true;assert(!c.currentVerifiedNativeLookupRecheck());}});
  a.launch('RUNGUI COUNTER.ATX');assert(fresh&&owner);assert.equal(a.c.mem[3610],initial[2]+1);a.setHook(null);a.close();assert.deepEqual(a.c.disk,bytes);assert.equal(a.c.unmodeledWrites,0);assert.equal(a.c.unmodeledReads,0);ledger.cases.push({mode,entry,cycles,seen,stats:a.stats(),oldGeneration:oldMount?.generation??0,freshGeneration:fresh.generation});console.log('PASS actual phase',mode,entry,cycles);
 }
 for(const cancel of [false,true]){
  const a=make(),p=await a.arm('checked');a.command('MOUNT',6);const checked=a.c.currentVerifiedNativeCheck();assert(a.c.armNextNativeLookupRecheck(checked));a.type(cancel?'BASIC LONGIF.BAS':'BASIC LONGIN.BAS');a.until(a.suspended);assert.equal(a.c.mem[phase],1);
  const snap=Array.from(a.c.mem.slice(3200,3840));assert(!a.c.currentVerifiedMount());assert(!a.c.currentVerifiedNativeCheck());assert(!a.c.armNextNativeLookupRecheck(checked));assert(!a.c.armNextVerifiedMount(p));assert(!await a.c.verifyMediaPin(pin));assert(!await a.c.armNextNativeCheck(p));assert(!a.c.isMediaReceiptCurrent(p));assert.deepEqual(Array.from(a.c.mem.slice(3200,3840)),snap,'host lifecycle APIs must not write active BASIC line index');assert.throws(()=>a.c.setDisk(bytes),/Reset/);
  if(cancel)a.press(140);else{a.press(55);a.press(128);}a.until(a.idle);assert.equal(a.c.mem[188],cancel?74:73);assert.equal(a.stats().releases,1);if(!cancel)assert.equal(a.c.mem[9991],7);assert(!a.c.currentVerifiedMount());assert(!a.c.isMediaReceiptCurrent(p));ledger.cases.push({mode:cancel?'input-cancel':'input-resume',stats:a.stats()});console.log('PASS suspended API isolation',cancel);
 }
 for(const mode of ['reset','retire']){
  const a=make();await a.arm('checked');a.command('MOUNT',6);const checked=a.c.currentVerifiedNativeCheck();assert(a.c.armNextNativeLookupRecheck(checked));a.type('BASIC LONGIF.BAS');a.until(a.suspended);assert.equal(a.c.mem[phase],1);
  const snap=Array.from(a.c.mem.slice(3200,3840));
  if(mode==='retire'){a.c.retireMedia();assert.deepEqual(Array.from(a.c.mem.slice(3200,3840)),snap,'retire must not write active BASIC line index');assert.throws(()=>a.c.step(),/Retired/);}
  else{a.c.reset();assert.equal(a.c.mem[phase],0);assert.deepEqual(Array.from(a.c.mem.slice(3200,3840)),Array(640).fill(0));a.until(()=>a.idle()&&a.c.textValid);await a.arm('checked');a.command('MOUNT',6);assert(a.c.currentVerifiedNativeCheck());assert(!a.c.isVerifiedNativeCheckCurrent(checked));}
  ledger.cases.push({mode:'input-'+mode});console.log('PASS suspended lifecycle',mode);
 }
 // Inject unreviewed state immediately at real acquisition boundary.
 // Host must not sanitize the unknown marker or live lease.
 for(const [name,changes] of [['marker',[[3254,4]]],['live-lease',[[3250,8]]],['unknown-state',[[3521,3]]],['bad-count',[[3521,4],[3522,87]]],['nonzero-empty-count',[[3522,88]]],['legacy-count-mismatch',[[3521,4],[3522,88],[47,87]]],['oversize',[[3521,4],[3522,257],[47,257],[245,257]]],['inert-busy',[[3521,4],[3522,88],[3525,10]]]]){
  const a=make();let hit=false;a.setHook(c=>{if(a.at('BP_PHASE_ENTER')&&!hit){hit=true;for(const [x,v] of changes)c.mem[x]=v;}});a.type('BASIC LONGIDX.BAS');a.until(()=>a.at('BP_PHASE_TRAP')||a.idle());assert(hit);assert(a.at('BP_PHASE_TRAP'),name+' must trap');for(const [x,v] of changes)assert.equal(a.c.mem[x],v,'unknown state preserved '+name);assert.equal(a.stats().enters,0);assert.equal(a.stats().sweep,0);ledger.faults.push(name);console.log('PASS denied drained fault',name);
 }
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else assert.deepEqual(ledger,JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../../Spec/atlas_dos1f4_basic_phase_cycles_v1.json'))).host);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
