/* Exact linked native BASIC numeric arrays: real OS file-to-output path. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);assert.equal(rom.length,process.argv[4]?Number(process.argv[4]):32572);
const embedded=Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64");
assert.deepEqual(embedded,fs.readFileSync(process.argv[3]));
const disk=new Uint8Array(embedded),cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd());}
function transcript(first,expected){
 const lines=screen();const i=lines.findIndex(x=>x===first);
 assert(i>=0,JSON.stringify(lines));assert.deepEqual(lines.slice(i,i+expected.length),expected);
}
function result(st,res,count,line){assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[st,res,count,line]);}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
const atlasFont=[3000,3001,3034,3035].map(a=>cpu.mem[a]),cache=Array.from(cpu.mem.slice(6912,9216));

command("BASIC ARRAY.BAS",73);result(1,55,9,0);
transcript("Squares:",["Squares:","0","1","4","9","16","25","Sum:","55","BASIC OK 55"]);
command("BASIC ARRERR.BAS",74);result(10,0,0,3);
const lines=screen();const pos=lines.lastIndexOf("ATLAS> BASIC ARRERR.BAS");
assert.deepEqual(lines.slice(pos,pos+2),["ATLAS> BASIC ARRERR.BAS","BASIC ERROR 10 LINE 3"]);
assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),atlasFont);
// Re-run with identical outputs, independent of previous error/array data.
command("BASIC ARRAY.BAS",73);result(1,55,9,0);
// Open example in actual editor; exact source, syntax profile, switch modes.
send("OPEN ARRAY.BAS");until(()=>cpu.mem[155]===14&&!cpu.textPending);
assert.equal(cpu.mem[9915],1);const data=cpu.page(208+cpu.mem[2806]);
assert(String.fromCharCode(...data.slice(64,64+data[0])).includes("DIM A(6)"));
press(141);until(()=>cpu.graphics&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);
press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);
if(process.argv[5]==="strings"){
 command("BASIC STRINGS.BAS",73);result(1,7,4,0);
 transcript("Hello World",["Hello World","Atlas16","11","42","BASIC OK 7"]);
 command("BASIC STRERR.BAS",74);result(4,0,0,3);
 const lines=screen();const pos=lines.lastIndexOf("ATLAS> BASIC STRERR.BAS");
 assert.deepEqual(lines.slice(pos,pos+2),["ATLAS> BASIC STRERR.BAS","BASIC ERROR 4 LINE 3"]);
 command("BASIC STRINGS.BAS",73);result(1,7,4,0);
 assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),atlasFont);
 assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
 console.log("PASS actual native string assignment/copy/LEN and undefined-variable no partial output");
}
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS actual native ARRAY.BAS loop, bounds error atomic output, reopen editor, immutable disk, font/cache preserved");
