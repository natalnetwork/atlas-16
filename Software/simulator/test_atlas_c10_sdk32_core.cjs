/* Exercise the exact extracted SDK32 runtime CPU and filesystem without a browser.
 * Not a DOM/focus/rendering test. Actual native console, editor and ATX2 code. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const [htmlPath,originalPath,ownPath,expectedPath]=process.argv.slice(2);
const html=fs.readFileSync(htmlPath,'utf8'),expected=JSON.parse(fs.readFileSync(expectedPath,'utf8'));
const disk=new Uint8Array(fs.readFileSync(originalPath)),own=new Uint8Array(fs.readFileSync(ownPath));
assert.deepEqual(Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64"),Buffer.from(disk));
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
function make(media){
 const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(media);
 const idle=()=>cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay;
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;cpu.step();}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
 function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
 function send(t){for(const k of t){press(k.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending);}press(128);}
 function command(t,status){let old=cpu.mem[187];send(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t);}
 function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd());}
 function program(name,v,out){command("RUN "+name+".ATX",19);assert.equal(cpu.mem[9218],v,name);assert.deepEqual(Array.from(cpu.mem.slice(9408,9408+cpu.mem[9219])),out,name);for(const line of Buffer.from(out).toString().trimEnd().split("\n"))if(line)assert(screen().includes(line),[name,line,screen()]);}
 function checkMedia(){assert.deepEqual(cpu.disk,media);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);}
 until(()=>cpu.textValid&&idle());command("MOUNT",6);command("FONT ATLAS.FNT",70);assert.equal(cpu.mem[189],1);assert.equal(cpu.mem[3000],1);
 return {cpu,until,press,send,command,program,screen,checkMedia,idle};
}
const a=make(disk);
for(const [name,v,out] of expected.examples)a.program(name,v,out);
a.send("OPEN CFAST.C");a.until(()=>a.cpu.mem[155]===14&&!a.cpu.textPending&&!a.cpu.blitBusy&&!a.cpu.modeDelay&&!a.cpu.vgaDelay);
const page=a.cpu.page(208+a.cpu.mem[2806]);assert.equal(String.fromCharCode(...page.slice(64,64+page[0])),expected.source);
a.press(140);a.until(()=>a.idle()&&!a.cpu.graphics);assert.equal(a.cpu.mem[188],69);a.checkMedia();
const b=make(own);b.program("OWN",30,Array.from(Buffer.from("Own C program!\n")));
b.command("RUN ZERO.ATX",21);assert.deepEqual(Array.from(b.cpu.mem.slice(9217,9221)),[3,0,0,0]);assert(b.screen().includes("ATX STACK"));assert(!b.screen().some(line=>line.includes("HIDDEN-ZERO")));
b.program("CDIV",expected.examples.find(e=>e[0]==="CDIV")[1],expected.examples.find(e=>e[0]==="CDIV")[2]);b.checkMedia();
const c=make(disk);c.program("CFAST",42,expected.examples.find(e=>e[0]==="CFAST")[2]);c.checkMedia();
console.log("PASS exact C10 SDK32 native runtime core: "+expected.examples.length+" packaged C programs, CFAST source editor, CLI OWN and transaction fault/recovery, fresh explicit native mount; no disk or unmodeled access. No DOM/browser test. cycles="+(a.cpu.cycles+b.cpu.cycles+c.cpu.cycles));
