/* Actual native BASIC division with SDK0.6 editor candidate ROM. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),rom=fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16));
cpu.load(rom);const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255))).join("\n");}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
const cache=Array.from(cpu.mem.slice(6912,9216)),font=[3000,3001,3034,3035].map(a=>cpu.mem[a]);
command("BASIC DIV.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,42,5,0]);
const lines=screen().split("\n").map(x=>x.trimEnd());const i=lines.findIndex(x=>x==="4");
assert.deepEqual(lines.slice(i,i+6),["4","-4","-4","-32768","9","BASIC OK 42"]);
command("BASIC DIV0.BAS",74);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[8,0,0,2]);assert(screen().includes("BASIC ERROR 8 LINE 2"));assert(!screen().split("\n").some(l=>l.trim()==="99"));
command("BASIC COND0.BAS",74);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[8,0,0,1]);assert(screen().includes("BASIC ERROR 8 LINE 1"));
assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),font);
send("NEW TEST.BAS");until(()=>cpu.mem[155]===14&&!cpu.textPending);press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS actual native BASIC divide signed quotient/precedence/condition/zero error/no partial output + native editor; cycles="+cpu.cycles);
