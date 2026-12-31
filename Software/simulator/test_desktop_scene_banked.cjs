"use strict";
// Real linked shell DESKTOP command and icon launch/return, paired with AES1b.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const [oldDir,newDir,out]=process.argv.slice(2);
const hash=a=>crypto.createHash('sha256').update(Buffer.from(a.buffer,a.byteOffset,a.byteLength)).digest('hex');
function run(dir,qualified){
 const l=JSON.parse(fs.readFileSync(dir+'/labels.json')),h=fs.readFileSync(dir+'/candidate.html','utf8'),disk=new Uint8Array(fs.readFileSync(dir+'/APPS32.IMG'));
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
 const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&at('KEY_POLL');
 const desktop=()=>idle()&&c.graphics&&c.mem[14084]===1&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay;
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;c.step();}throw Error(`budget pc=${c.pc} page=${c.instructionPage} shell=${c.mem[155]} status=${c.mem[188]}`);}
 function press(k){let n=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==n);c.keyboard=0;until(()=>c.mem[23]===0);}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
 function point(x,y,b){c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq)||c.mem[155]!==1);}
 function click(x,y){point(x,y,0);point(x,y,1);c.setPointer(x,y,0,true);}
 let stats=[],active=null;const wr=c.write.bind(c),step=c.step.bind(c);
 c.step=()=>{if(at('GFX_DEMO_DRAW')&&!active)active={start:c.cycles,selector:c.instructionPage,stage:[],switches:[],guard:[27,33,43,146,3254,3277,3523,3524,3525,3526,3527,3562,3598,3610,3832,9905,9926,13744,13747,14460,14461,14462].map(a=>[a,c.mem[a]])};
  if(at('GFX_RUN_NEXT')&&active){let a=active;active=null;a.elapsed=c.cycles-a.start;delete a.start;a.stageHash=hash(Uint16Array.from(a.stage.flat()));a.stageWrites=a.stage.length;delete a.stage;delete a.guard;assert.equal(c.instructionPage,a.selector);assert.equal(a.stageWrites,2483);if(qualified)assert.deepEqual(a.switches,[6,a.selector]);else assert.deepEqual(a.switches,[]);stats.push(a);}
  step();};
 c.write=(a,v)=>{a&=32767;v&=65535;if(active){if(a>=4096&&a<6144)active.stage.push([a,v]);if(a===25760)active.switches.push(v);}return wr(a,v);};
 until(()=>idle()&&c.textValid);const timings={boot:c.cycles};
 const mark=(n,fn)=>{const a=c.cycles;fn();timings[n]=c.cycles-a;};
 mark('version',()=>cmd('VERSION',2));mark('desktop',()=>cmd('DESKTOP',47));until(desktop);
 const image=()=>hash(Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i)));
 const first=image();
 for(const [x,name,id] of [[300,'Editor',1],[410,'Writer',2],[530,'Calc',0]]){
  mark(name,()=>{click(x,303);until(()=>c.mem[155]===14&&c.graphics&&!c.textPending&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay&&at('KEY_POLL'));assert.equal(c.mem[9905],id);});
  mark(name+' close',()=>{let n=c.mem[187];press(140);until(()=>desktop()&&c.mem[187]===n+1);assert.equal(c.mem[188],47);});
 }
 assert.equal(stats.length,4);let final=image();assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 return {stats,timings,first,final};
}
const old=run(oldDir,false),next=run(newDir,true);assert.equal(old.first,next.first);assert.equal(old.final,next.final);assert.deepEqual(old.stats.map(x=>x.stageHash),next.stats.map(x=>x.stageHash));
const result={old,next,delta:Object.fromEntries(Object.keys(old.timings).map(k=>[k,next.timings[k]-old.timings[k]]))};console.log('PASS paired actual desktop staging, pixels, three icon launches/returns',JSON.stringify(result));if(out)fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n');
