"use strict";
// Exact guest launcher, actual native mode MMIO trace for each hit region.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [dir,out]=process.argv.slice(2),h=fs.readFileSync(dir+'/candidate.html','utf8'),l=JSON.parse(fs.readFileSync(dir+'/labels.json')),disk=new Uint8Array(fs.readFileSync(dir+'/APPS32.IMG'));
const cases=[['Editor button',300,303,1],['Writer button',410,303,2],['Calc button',530,303,0],['Files menu',150,12,'files'],['Calc menu',210,12,0],['Terminal menu',280,12,'terminal'],['Files icon',59,85,'files'],['Terminal icon',59,168,'terminal'],['Editor icon',59,260,1],['Desktop X',607,97,'stay'],['Desktop Escape',0,0,'stay'],['Text mode menu',383,12,'text']];
function run([name,x,y,target],mounted){
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
 const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&at('KEY_POLL');
 const desktop=()=>idle()&&c.graphics&&c.mem[14084]===1&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay;
 const app=()=>c.mem[155]===14&&c.graphics&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay&&at('KEY_POLL');
 const modal=()=>c.mem[14104]===2&&c.graphics&&at('DESKTOP_ALERT_POLL');
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;c.step();}throw Error(`budget ${name} pc=${c.pc} page=${c.instructionPage} shell=${c.mem[155]} status=${c.mem[188]} graphics=${c.graphics}`);}
 function press(k){let n=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==n);c.keyboard=0;until(()=>c.mem[23]===0);}
 function cmd(t,status){let n=c.mem[187];for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
 function point(x,y,b){c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq));}
 function click(){point(x,y,0);point(x,y,1);c.setPointer(x,y,0,true);}
 const image=()=>{const a=Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i));return crypto.createHash('sha256').update(Buffer.from(a.buffer)).digest('hex')};
 until(()=>idle()&&c.textValid);if(mounted){cmd('MOUNT',6);cmd('FONT ATLAS.FNT',70);}cmd('DESKTOP',47);until(desktop);const old=image();let modes=[],seenText=false,retired=c.cycles;const wr=c.write.bind(c),step=c.step.bind(c);c.write=(a,v)=>{if((a&32767)===0x6084)modes.push(v&65535);return wr(a,v);};c.step=()=>{step();if(!c.graphics)seenText=true;};
 if(name==='Desktop Escape'){press(140);}else click();if(target==='stay'){for(let i=0;i<5000;i++)c.step();if(c.graphics)until(desktop);else until(()=>idle()&&!c.graphics);}else until(()=>app()||modal()||(idle()&&!c.graphics));
 let result=app()?'app':modal()?'alert':c.graphics?'stay':'text',launch=c.cycles-retired,launchModes=modes.slice();
 if(typeof target==='number'&&result==='app'){assert.equal(c.mem[9905],target,name);press(140);until(desktop);assert.equal(image(),old);}
 else if(result==='alert'){until(()=>c.mem[14108]===1);c.keyboard=128;until(desktop);c.keyboard=0;until(()=>c.mem[23]===0);assert.equal(image(),old);}
 assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 return {name,mounted,result,launch,launchModes,modes,seenText,expected:typeof target==='number'?'app':(target==='stay'||target==='text'?target:'alert')};
}
const rows=[];for(const mount of [false,true])for(const entry of cases)rows.push(run(entry,mount));console.log(JSON.stringify(rows,null,2));if(out)fs.writeFileSync(out,JSON.stringify(rows,null,2)+'\n');for(const r of rows){assert.equal(r.result,r.expected,r.name);if(r.expected==='text')assert(r.seenText&&r.modes.includes(0),r.name+' failed deliberate TEXT');else assert(!r.seenText&&!r.modes.includes(0),r.name+' switched to TEXT');}console.log('PASS all twelve native desktop actions with and without preloaded resources, no transient TEXT');
