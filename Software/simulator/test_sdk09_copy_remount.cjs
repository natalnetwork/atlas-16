/* Exact packaged guest loads a newly downloaded image with no native writes. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);assert.equal(rom.length,32623);
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);
const name=process.argv[4];
if(name==="missing")command("OPEN NEW.BAS",9);
else{
 command("BASIC "+name,73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,0,1,0]);
 const screen=Array.from(cpu.textFront,w=>String.fromCharCode(w&255)).join("");assert(screen.includes("42"));
 command("FONT ATLAS.FNT",70);send("OPEN "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);
 const state=cpu.page(208+cpu.mem[2806]);assert.equal(String.fromCharCode(...state.slice(64,64+state[0])),"PRINT 42\n");
}
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS SDK0.9 actual guest copy remount "+name+", no disk writes, cycles="+cpu.cycles);
