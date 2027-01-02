/* Native AtlasDB guest from exact SDK kit, no DOM claim. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const [htmlPath,diskPath,capturePath]=process.argv.slice(2),html=fs.readFileSync(htmlPath,'utf8'),disk=new Uint8Array(fs.readFileSync(diskPath));
assert.deepEqual(Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64"),Buffer.from(disk));
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){const a=scripts.filter(s=>s.includes(marker));assert.equal(a.length,1);vm.runInContext(a[0],ctx);}
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]));cpu.setDisk(disk);
const idle=()=>cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay;
const app=()=>cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay&&!cpu.mem[13619];
function until(p,max=50000000){for(let i=0;i<max;i++){if(p())return;cpu.step();}throw Error("budget pc="+cpu.pc+" shell="+cpu.mem[155]+" status="+cpu.mem[188]+" graphics="+cpu.graphics);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t){press(k.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending);}press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t);}
function labels(){const f=cpu.page(210+cpu.mem[2806]),out=[];for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===36)out.push(String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])));}return out;}
function data(){
 const p=cpu.page(208+cpu.mem[2806]);return Array.from(p.slice(70,79));
}
function key(k){let prior=cpu.mem[2806],front=cpu.frontBase;press(typeof k==='string'?k.charCodeAt(0):k);until(()=>app()&&cpu.mem[2806]!==prior&&(!cpu.graphics||cpu.frontBase!==front));}
function keys(s){for(const c of s)key(c);}
function point(x,y,b){cpu.setPointer(x,y,b,true);const seq=cpu.mouseSeq;until(()=>((cpu.mem[14067]&0x3fff)===seq));}
function click(x,y){const prior=cpu.mem[2806],front=cpu.frontBase;point(x,y,0);point(x,y,1);point(x,y,0);until(()=>app()&&cpu.mem[2806]!==prior&&cpu.frontBase!==front);}
until(()=>cpu.textValid&&idle());command("MOUNT",6);command("FONT ATLAS.FNT",70);
send("RUN DB2.ATX");until(app);assert.equal(cpu.graphics,false);assert.deepEqual(data(),Array(9).fill(0));
key("J");assert(labels().includes("NO MATCH"));
keys("E11");key(10);keys("NE22");key(10);keys("TR1");key(10);keys("E7");key(10);keys("NR2");key(10);keys("E8");key(10);keys("NR1");key(10);keys("E9");key(10);
key("T");key("J");assert.deepEqual(labels().slice(-3),["7","1","11"]);
key("J");assert.deepEqual(labels().slice(-3),["9","1","11"]);
key("J");assert(labels().includes("NO MATCH"));assert.deepEqual(labels().slice(-3),["9","1","11"]);
keys("TNJ");assert.deepEqual(labels().slice(-3),["8","2","22"]);
key(141);assert(cpu.graphics);key("J");assert(labels().includes("NO MATCH"));
function dark(x0,y0,w,h){let n=0;for(let y=y0;y<y0+h;y++)for(let x=x0;x<x0+w;x++){const word=cpu.word(cpu.frontBase+y*427+(x>>1));if(((x&1)?word&255:word>>>8)===0)n++;}return n;}
assert(dark(20,90,35,18)>0&&dark(85,180,18,18)>0&&dark(170,180,18,18)>0&&dark(255,180,30,18)>0);
if(capturePath){const pixels=Buffer.alloc(854*480);for(let y=0;y<480;y++)for(let x=0;x<854;x++){const w=cpu.word(cpu.frontBase+y*427+(x>>1));pixels[y*854+x]=(x&1)?w&255:w>>>8;}fs.writeFileSync(capturePath,pixels,{flag:"wx"});}
assert.deepEqual(data(),[1011,1022,0,7,8,9,1,2,1]);key(141);assert(!cpu.graphics);
press(140);until(idle);assert(!cpu.graphics);assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS DB2 native FK query, skips unrelated row, NO MATCH, F1, actual joined value pixels; immutable disk; CPU steps "+cpu.cycles);
