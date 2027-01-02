/* Exact offline runtime CPU and filesystem; no DOM/browser claim. */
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
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;cpu.step();}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
 function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
 function send(t){for(const k of t){press(k.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending);}press(128);}
 function cmd(t,status){let old=cpu.mem[187];send(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t);}
 function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd());}
 function prog(name,v,out){
  if(v===null){cmd("RUN "+name+".ATX",21);assert.deepEqual(Array.from(cpu.mem.slice(9217,9221)),[3,0,0,0],name);assert(screen().includes("ATX STACK"));}
  else{
   cmd("RUN "+name+".ATX",19);assert.equal(cpu.mem[9217],1);assert.equal(cpu.mem[9218],v,name);
   assert.deepEqual(Array.from(cpu.mem.slice(9408,9408+cpu.mem[9219])),out,name);
   for(const line of Buffer.from(out).toString().trimEnd().split("\n"))if(line)assert(screen().includes(line),[name,line,screen()]);
  }
  console.log("PASS",name,Array.from(cpu.mem.slice(9217,9221)).join(","));
 }
 function check(){assert.deepEqual(cpu.disk,media);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);}
 until(()=>cpu.textValid&&idle());cmd("MOUNT",6);cmd("FONT ATLAS.FNT",70);assert.equal(cpu.mem[189],1);assert.equal(cpu.mem[3000],1);
 return {cpu,prog,check};
}
const a=make(disk);
for(const [name,v,out] of expected.examples)a.prog(name,v,out);
a.prog("BCARRAY",expected.examples.find(e=>e[0]==="BCARRAY")[1],expected.examples.find(e=>e[0]==="BCARRAY")[2]);a.check();
const b=make(own);b.prog("WELT",42,Array.from(Buffer.from("10\n30\n50\n")));b.prog("BCARRERR",null,null);b.prog("WELT",42,Array.from(Buffer.from("10\n30\n50\n")));b.check();
console.log("PASS exact SDK32 native runtime core: 9 packaged BASIC programs, fresh CLI array, fault recovery, immutable disks; CPU steps "+(a.cpu.cycles+b.cpu.cycles)+". No DOM/browser claim.");
