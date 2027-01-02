/* Actual SDK32 native guest, both frontends and pointer events; no DOM claim. */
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
function values(){return labels().slice(-18).filter((_,i)=>i%2);}
function key(k){let prior=cpu.mem[2806];press(typeof k==='string'?k.charCodeAt(0):k);until(()=>app()&&cpu.mem[2806]!==prior);}
function keys(s){for(const c of s)key(c);}
function point(x,y,b){cpu.setPointer(x,y,b,true);const seq=cpu.mouseSeq;until(()=>((cpu.mem[14067]&0x3fff)===seq));}
function click(x,y){const prior=cpu.mem[2806];point(x,y,0);point(x,y,1);point(x,y,0);until(()=>app()&&cpu.mem[2806]!==prior);}
until(()=>cpu.textValid&&idle());command("MOUNT",6);command("FONT ATLAS.FNT",70);
send("RUN SHEET.ATX");until(app);assert.equal(cpu.graphics,false);assert.deepEqual(values(),Array(9).fill("0"));
keys("E12");key(10);keys("NE7");key(10);keys("N=A+B");key(10);assert.deepEqual(values().slice(0,3),["12","7","19"]);
console.log("PASS native text worksheet, 12+7=19");
key(141);assert.equal(cpu.graphics,true);assert.deepEqual(values().slice(0,3),["12","7","19"]);
click(100,120);assert.equal(labels()[1],"1");keys("E20");key(10);assert.deepEqual(values().slice(0,3),["20","7","27"]);
// Actual native render draws button backgrounds after LABEL records;
// values must be visible in the unobscured row beneath each button.
function dark(x0,y0,w,h){
 let n=0;for(let y=y0;y<y0+h;y++)for(let x=x0;x<x0+w;x++){const word=cpu.word(cpu.frontBase+y*427+(x>>1));if(((x&1)?word&255:word>>>8)===0)n++;}
 return n;
}
assert(dark(192,129,30,18)>0&&dark(422,129,30,18)>0&&dark(652,129,30,18)>0,'native cell value glyphs visible');
console.log("PASS native GUI click and shared data, 20+7=27; visible cell glyphs");
if(capturePath){
 const pixels=Buffer.alloc(854*480);
 for(let y=0;y<480;y++)for(let x=0;x<854;x++){
  const w=cpu.word(cpu.frontBase+y*427+(x>>1));
  pixels[y*854+x]=(x&1)?w&255:w>>>8;
 }
 fs.writeFileSync(capturePath,pixels,{flag:"wx"});
}
click(100,215);keys("=C-B");key(10);assert.deepEqual(values().slice(0,4),["20","7","27","20"]);
click(100,120);keys("=D+B");key(10);assert.deepEqual(values().slice(0,4),["ERROR","7","ERROR","ERROR"]);
keys("E-3");key(10);assert.deepEqual(values().slice(0,4),["-3","7","4","-3"]);
key(141);assert.equal(cpu.graphics,false);assert.deepEqual(values().slice(0,4),["-3","7","4","-3"]);
press(140);until(idle);assert.equal(cpu.graphics,false);
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS cycle recovery, F1 persistent TEXT/GUI, close, disk unchanged; native runtime CPU steps "+cpu.cycles);
