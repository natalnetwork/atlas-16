"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const fixed=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_writer_dirty_receipt_cycles_v1.json'))).lifetime;
const [htmlPath,labelsPath,diskPath,baselinePath,baselineLabels]=process.argv.slice(2),html=fs.readFileSync(htmlPath,'utf8'),l=JSON.parse(fs.readFileSync(labelsPath));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]),bytes=new Uint8Array(fs.readFileSync(diskPath));
const slots=[3776,3792],pending=3808,serial=3809;
function make(){const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(bytes);let hook=null,reads=0,commits=0,basicOverlap=0,unexpected=0;
 const rd=c.read.bind(c),wr=c.write.bind(c);
 c.read=(a,count=true)=>{if((a&32767)>=0x7000&&c.instructionPage===4){assert(c.protect&&c.mem[13721]!==c.mem[13722]);reads++;}return rd(a,count);};
 c.write=(a,v)=>{a&=32767;if(c.instructionPage===4)assert(a<0x7000);if(slots.includes(a)&&v===1&&c.mem[155]===13){assert.equal(c.pc,l['DC_PUBLISH_'+slots.indexOf(a)][1]);assert.equal(c.mem[3811],0);commits++;}
  if(a>=3616&&a<=3839&&c.instructionPage!==4){if(c.instructionPage===1&&c.rom[c.pc-1]!==a)basicOverlap++;else if(c.rom[c.pc-1]!==a)unexpected++;}return wr(a,v);};
 function until(p,max=35000000){for(let i=0;i<max;i++){if(hook)hook(c);c.step();if(p())return;}throw Error('budget '+c.pc+' state '+c.mem[155]);}
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619],ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old||c.mem[155]===15||at('DOS1D_TRAP'));c.keyboard=0;if(c.mem[155]!==15&&!at('DOS1D_TRAP'))until(()=>c.mem[23]===0||c.mem[155]===15||at('DOS1D_TRAP'));}
 function type(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function command(t,status){const old=c.mem[187];type(t);until(()=>idle()&&c.mem[187]===old+1);assert.equal(c.mem[188],status,t);}
 function launch(t){type(t);until(ready);}
 function key(k){let b=c.mem[2806];press(k);until(()=>ready()&&c.mem[2806]!==b||c.mem[155]===15||c.mem[155]===1);}
 function close(){press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);}
 function revoked(){assert.equal(c.mem[slots[0]],0);assert.equal(c.mem[slots[1]],0);assert.equal(c.mem[pending],0);}
 function at(name){return c.pc===l[name][1]&&(l[name][0]===null||c.instructionPage===l[name][0]);}
 until(()=>idle()&&c.textValid);command('MOUNT',6);command('FONT ATLAS.FNT',70);return {c,until,command,launch,key,close,revoked,at,type,setHook:h=>hook=h,stats:()=>({reads,commits,basicOverlap,unexpected})};}
const a=make();a.launch('RUNGUI WRITER.ATX');a.key(65);assert.equal(a.stats().commits,1);a.key(66);assert.equal(a.stats().commits,2);a.key(141);assert.equal(a.c.graphics,false);a.revoked();a.key(141);assert.equal(a.c.graphics,true);a.revoked();a.key(67);assert.equal(a.stats().commits,3);a.close();a.revoked();
a.command('FONT MONO.FNT',70);a.revoked();a.command('BASIC FORDEMO.BAS',73);assert.equal(a.c.mem[155],1);
a.launch('RUNGUI COUNTER.ATX');a.revoked();assert.equal(a.stats().commits,3);a.close();a.revoked();a.launch('RUNGUI WRITER.ATX');a.revoked();a.key(65);assert.equal(a.stats().commits,4);a.close();a.revoked();assert.equal(a.stats().unexpected,0);assert.deepEqual(a.c.disk,bytes);assert.equal(a.c.unmodeledReads,0);assert.equal(a.c.unmodeledWrites,0);
assert.deepEqual(a.stats(),fixed.normal);console.log('PASS real GUI/TEXT, font, normal BASIC, other app, close/relaunch:',JSON.stringify(a.stats()));
// The previous DOS1f0 overlay has scratch in the same large BASIC index.
// Reproduce actual fail-stop in both old and new profile; do not pretend
// phase-local capture fixes pre-existing DOS gate corruption.
const long=make();long.launch('RUNGUI WRITER.ATX');long.key(65);long.close();long.revoked();long.command('BASIC LONGIDX.BAS',73);assert(long.stats().basicOverlap>0,'actual long BASIC index overwrites proposed phase-local region');let old=long.stats().commits;const oldBusy=long.c.mem[3526],oldOwner=long.c.mem[3614],collision=[3277,3521,3526,3545,3562,3598,3601,3610,3611,3614].map(a=>[a,long.c.mem[a]]);let lastPC=[];long.setHook(c=>{lastPC.push([c.instructionPage,c.pc,c.d]);if(lastPC.length>18)lastPC.shift();if(long.at('DOS1D_FATAL'))console.log('actual fatal entry trace',JSON.stringify(lastPC));});long.type('RUNGUI COUNTER.ATX');long.until(()=>long.at('DOS1D_TRAP'));assert.equal(long.stats().commits,old);
const bh=fs.readFileSync(baselinePath,'utf8'),bl=JSON.parse(fs.readFileSync(baselineLabels)),bc=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...bh.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));vm.runInContext(f[0],bc);}const btc=new bc.AtlasDesktopRuntime.AtlasDesktopCPU(true);btc.load(JSON.parse(bh.match(/const ROM=(\[[\d,]+\]);/)[1]));btc.setDisk(bytes);function bu(p){for(let i=0;i<35000000;i++){btc.step();if(p())return;}throw Error('baseline budget '+btc.pc);}function bp(k){let old=btc.mem[24];btc.keyboard=k;bu(()=>btc.mem[156]!==old||btc.pc===bl.DOS1D_TRAP[1]);btc.keyboard=0;if(btc.pc!==bl.DOS1D_TRAP[1])bu(()=>btc.mem[23]===0||btc.pc===bl.DOS1D_TRAP[1]);}function bt(s){for(const x of s){bp(x.charCodeAt(0));bu(()=>!btc.mem[146]&&!btc.textPending);}bp(128);}function bcmd(s,status){let n=btc.mem[187];bt(s);bu(()=>btc.mem[155]===1&&!btc.textPending&&!btc.mem[13619]&&btc.mem[187]===n+1);assert.equal(btc.mem[188],status);}bu(()=>btc.textValid&&btc.mem[155]===1);bcmd('MOUNT',6);bcmd('FONT ATLAS.FNT',70);bcmd('BASIC LONGIDX.BAS',73);assert.equal(btc.mem[3526],oldBusy);assert.equal(btc.mem[3614],oldOwner);for(const [addr,value] of collision)assert.equal(btc.mem[addr],value);bt('RUNGUI COUNTER.ATX');bu(()=>btc.pc===bl.DOS1D_TRAP[1]);
assert.deepEqual({...long.stats(),collision,oldAndNewTrap:true},fixed.longBASIC);console.log('PASS reproduced pre-existing long BASIC → DOS1D_TRAP in both profiles; no new receipt',JSON.stringify({...long.stats(),overwrittenDosGateBusy:oldBusy,overwrittenOwnerBusy:oldOwner,collision}));
const faults=[];
for(const mode of ['owner','geometry','pending','serial','vga-reject','selector','return-selector','capture-context']){
 const m=make();m.launch('RUNGUI WRITER.ATX');m.key(65);let before=m.stats(),hit=false,restore=null;
 m.setHook(c=>{
  if(hit)return;
  if(mode==='serial'&&m.at('DC_CAPTURE')){c.mem[serial]=65535;hit=true;}
  if(mode==='capture-context'&&m.at('DC_CAPTURE')){const old=c.mem[9909];c.mem[9909]=1;restore=()=>{c.mem[9909]=old;};hit=true;}
  if(m.at('DC_COMMIT')){const s=slots[c.mem[13721]];if(mode==='owner'){const old=c.mem[3611];c.mem[3611]^=1;restore=()=>{c.mem[3611]=old;};hit=true;}if(mode==='geometry'){c.mem[s+6]^=1;hit=true;}if(mode==='pending'){c.mem[pending]=2-c.mem[13721];hit=true;}}
  if(mode==='vga-reject'&&m.at('GFX_PRESENT_VGA_ACK')){const old=c.read.bind(c);let once=true;c.read=(addr,...args)=>{if(once&&(addr&32767)===0x6007){once=false;return 2;}return old(addr,...args);};hit=true;}
  if(mode==='return-selector'&&m.at('DC_RETURN_WRITE')&&c.mem[3812]===2){const old=c.write.bind(c);let once=true;c.write=(addr,v)=>{if(once&&(addr&32767)===25760){once=false;return old(addr,v^1);}return old(addr,v);};hit=true;}
  if(mode==='selector'&&m.at('DS_LOOP')){const old=c.write.bind(c);let once=true;c.write=(addr,v)=>{if(once&&(addr&32767)===0x6430){once=false;return old(addr,v^1);}return old(addr,v);};hit=true;}
 });
 if(mode==='vga-reject'){m.key(66);if(m.c.mem[155]!==15)m.until(()=>m.c.mem[155]===1||m.c.mem[155]===15);}else m.key(66);
 if(restore)restore();assert(hit,mode);assert.equal(m.stats().commits,before.commits,mode+' no new receipt');m.revoked();
 if(['serial','capture-context','selector'].includes(mode))assert.equal(m.stats().reads,before.reads,mode+' must skip reads');
 if(mode==='serial'){m.setHook(null);m.key(67);m.revoked();assert.equal(m.stats().commits,before.commits);}
 if(mode==='selector'||mode==='return-selector')assert.equal(m.c.mem[155],15,'selector fault quarantines');
 faults.push(mode);console.log('PASS fault',mode,m.stats());
}

assert.deepEqual(faults,fixed.faults);
