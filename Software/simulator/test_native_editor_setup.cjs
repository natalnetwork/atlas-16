/* Verified AtlasFS file -> resident ASP1 setup through actual guest shell. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true);
cpu.load(fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16)));
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
function until(pred,max=4000000){for(let i=0;i<max;i++){cpu.step();if(pred())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function command(s,status){let old=cpu.mem[187];for(const k of s)press(k.charCodeAt(0));press(128);
 until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,s);}
until(()=>cpu.textValid&&cpu.mem[155]===1);
command("MOUNT",6);command("SETUP BASIC.ASP",76);
assert.equal(cpu.mem[9668],1);assert.deepEqual(Array.from(cpu.mem.slice(9669,9672)),[1,1,+process.argv[4]]);
const bankBefore=cpu.bank;const raw=Array.from(cpu.page(215));const metadata=Array.from(cpu.mem.slice(9668,9675));const cache=Array.from(cpu.mem.slice(6912,9216));
command("SETUP BAD.ASP",77);assert.deepEqual(Array.from(cpu.mem.slice(9668,9675)),metadata);
assert.deepEqual(Array.from(cpu.page(215)),raw);assert.equal(cpu.bank,bankBefore);
command("SETUP PYTHON.ASP",76);assert.equal(cpu.mem[9668],2);assert.deepEqual(Array.from(cpu.mem.slice(9672,9675)),[2,2,+process.argv[5]]);
assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);assert.equal(cpu.bank,bankBefore);
command("DIR",16);assert.equal(cpu.mem[245],4);
const current=Array.from(cpu.mem.slice(9668,9675));const raw2=Array.from(cpu.page(216));
command("SETUP BADSUM.ASP",13);
assert.deepEqual(Array.from(cpu.mem.slice(9668,9675)),current);
assert.deepEqual(Array.from(cpu.page(216)),raw2);assert.equal(cpu.bank,bankBefore);
assert.equal(cpu.mem[9698],0);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));
console.log("PASS actual resident guest SETUP via verified AtlasFS, two valid profiles, corrupt header/checksum rejection and metadata rollback, DIR cache, read-only disk, cycles="+cpu.cycles);
