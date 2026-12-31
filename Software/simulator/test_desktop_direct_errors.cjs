"use strict";
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [dir,missing,bad,corrupt,malformed,deep,out,oraclePath]=process.argv.slice(2),h=fs.readFileSync(dir+'/candidate.html','utf8'),l=JSON.parse(fs.readFileSync(dir+'/labels.json'));
const oracle=oraclePath?JSON.parse(fs.readFileSync(oraclePath)):null;
function run(diskPath,scenarios,fault=null){
 const disk=new Uint8Array(fs.readFileSync(diskPath)),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
 const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&at('KEY_POLL');
 const desktop=()=>idle()&&c.graphics&&c.mem[14084]===1&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay;
 const visible=()=>c.mem[14104]===2&&c.graphics&&at('DESKTOP_ALERT_POLL');
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;c.step();}throw Error(`budget pc=${c.pc} page=${c.instructionPage} shell=${c.mem[155]} status=${c.mem[188]} graphics=${c.graphics}`);}
 function ticks(n){for(let i=0;i<n;i++)c.step();}
 function press(k){let n=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==n);c.keyboard=0;until(()=>c.mem[23]===0);}
 function cmd(t,status){let n=c.mem[187];for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
 function point(x,y,b){c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq));}
 function click(x,y){point(x,y,0);point(x,y,1);c.setPointer(x,y,0,true);}
 const image=()=>{const a=Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i));return crypto.createHash('sha256').update(Buffer.from(a.buffer)).digest('hex')};
 until(()=>idle()&&c.textValid);cmd('DESKTOP',47);until(desktop);const old=image();if(oracle)assert.equal(old,oracle.desktop);let rows=[];
 for(const [x,y,app,reason,close] of scenarios){let textSwitch=0,steps=c.cycles,injected=0;const wr=c.write.bind(c),rd=c.read.bind(c);c.write=(a,v)=>{a&=32767;v&=65535;if(a===24708&&v===0)textSwitch++;const res=wr(a,v);if(a===0x6209&&!injected&&((fault==='overlay'&&c.instructionPage===7)||(fault==='restore'&&c.mem[14104]===3))){c.blitError=true;c.blitBusy=0;injected++;}return res;};c.read=(a,count=true)=>{if(fault==='present'&&c.mem[14104]===1&&a===0x6085&&c.pc===l.GFX_PRESENT_MODE_ACK[1]+1){injected++;return 0x8002;}return rd(a,count);};
  if(!fault&&app===4&&close==='key')c.keyboard=128;
  click(x,y);
  if(fault==='overlay'||fault==='present'){until(()=>at('DESKTOP_ALERT_STOP'));assert.equal(injected,1);assert.equal(c.mem[13747],1);assert.equal(textSwitch,0);if(fault==='overlay')assert.equal(image(),old);rows.push({fault,injected,quarantine:c.mem[13747]});break;}
  until(visible);assert(c.graphics&&textSwitch===0);assert.equal(c.mem[14105],app);assert.equal(c.mem[14106],reason);const modal=image();assert.notEqual(modal,old);if(oracle)assert.equal(modal,oracle[app+':'+reason]);const open=c.cycles-steps;
  if(!fault&&app===4&&close==='key'){ticks(1000);assert(c.mem[14104]===2);c.keyboard=0;until(()=>c.mem[14108]===1);}
  if(fault==='restore'){until(()=>c.mem[14108]===1);c.keyboard=128;until(()=>at('DESKTOP_ALERT_STOP'));assert.equal(injected,1);assert.equal(c.mem[13747],1);assert.equal(textSwitch,0);rows.push({fault,injected,quarantine:c.mem[13747]});break;}
  // The opening click must not be interpreted as OK; outside click ignored.
  point(70,170,0);point(70,170,1);point(70,170,0);ticks(1000);assert(c.mem[14104]===2&&c.graphics);
  // Drag across the OK button, or an unpublished skipped sample, must not close.
  point(427,276,0);point(427,276,1);point(600,280,1);point(427,276,0);ticks(1000);assert(c.mem[14104]===2);
  point(427,276,1);c.setPointer(427,276,0,true);c.setPointer(427,276,0,true);ticks(1500);assert(c.mem[14104]===2);
  const t=c.cycles;if(close==='key'||close==='esc'){c.keyboard=close==='esc'?140:128;until(desktop);c.keyboard=0;until(()=>c.mem[23]===0);}else{point(427,276,0);point(427,276,1);c.setPointer(427,276,0,true);until(desktop);}
  assert.equal(image(),old);assert.equal(textSwitch,0);assert.deepEqual(Array.from(c.mem.slice(14104,14110)),Array(6).fill(0));c.write=wr;c.read=rd;rows.push({app,reason,modal,open,closeCycles:c.cycles-t});
 }
 assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);return {old,rows};
}
const result={terminal:run(dir+'/APPS32.IMG',[[59,168,4,3,'key'],[280,12,4,3,'mouse'],[59,85,5,3,'key'],[150,12,5,3,'mouse']]),missing:run(missing,[[300,303,1,1,'key'],[410,303,2,1,'mouse'],[530,303,3,1,'esc'],[300,303,1,1,'mouse']]),storage:run(bad,[[300,303,1,2,'key']]),corrupt:run(corrupt,[[300,303,1,2,'key']]),malformed:run(malformed,[[410,303,2,1,'key'],[300,303,1,2,'mouse']]),deep:run(deep,[[300,303,1,2,'key'],[300,303,1,2,'mouse']]),faults:['overlay','present','restore'].map(f=>run(dir+'/APPS32.IMG',[[59,168,4,3,'key']],f))};console.log('PASS native desktop alerts; no TEXT switch; exact scene restored',JSON.stringify(result));if(out)fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n');
