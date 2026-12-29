/* Execute the exact ROM and functional CPU/device scripts embedded in SDK0.5.1.
 * This is a Node core integration test, not a DOM/UI or hardware acceptance test. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const editor=process.argv[4]==="editor",sdk07=process.argv[4]==="sdk07",sdk08=process.argv[4]==="sdk08";assert.equal(rom.length,sdk08?32623:sdk07?32723:editor?32626:28282);
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);
cpu.load(rom);const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
function until(pred,max=18000000){for(let i=0;i<max;i++){cpu.step();if(pred())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(s){for(const k of s)press(k.charCodeAt(0));press(128);}
function command(s,outcome){let old=cpu.mem[187];send(s);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],outcome,s);}
function text(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255))).join("\n");}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);assert.equal(cpu.mem[245],128);
command("FONT ATLAS.FNT",70);const font=[3000,3001,3034,3035].map(a=>cpu.mem[a]);
command("DIR",16);assert.equal(cpu.mem[246],112);assert(text().includes("ATLAS.FNT")&&text().includes("F000"));
const cache=Array.from(cpu.mem.slice(6912,9216));
command("BASIC MEIN.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,7,3,0]);
assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
assert.equal(cpu.mem[246],112);assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),font);
command("MORE",16);assert.equal(cpu.mem[246],128);assert(text().includes("MEIN.BAS")&&text().includes("MEINPROG.ATX"));
command("ASM D=M+1;JGT",52);assert(text().includes("0xFDD1"));command("DISASM FDD1",53);assert(text().includes("D=M+1;JGT"));
send("RUNGUI MEINPROG.ATX");until(()=>cpu.mem[155]===14&&cpu.graphics);
press(141);until(()=>cpu.mem[155]===14&&!cpu.graphics&&!cpu.textPending);
assert.equal(String.fromCharCode(...cpu.textFront.slice(0,13).map(w=>w&255)),"Hallo Atlas16");
press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);
// Test the ROM-owned static text-run scene through native graphics drivers.
command("DESKTOP",47);assert(cpu.graphics);
const pixels=Buffer.alloc(409920);for(let i=0;i<204960;i++)pixels.writeUInt16BE(cpu.word(cpu.frontBase+i),2*i);
assert.equal(crypto.createHash("sha256").update(pixels).digest("hex"),"fecf1a97ad40c36e8f337136ea868a2c713ccd1b55e09a381be3acb121c527f6");
press(140);until(()=>cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);
assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);assert.deepEqual(Array.from(cpu.disk),Array.from(disk));
console.log("PASS "+(sdk08?"SDK0.8 candidate":sdk07?"SDK0.7 candidate":editor?"SDK0.6 candidate":"SDK0.5.1")+" exact embedded core, 128-entry directory + MORE after 206-line BASIC, loaded font preserved, ASM/DISASM, own BOTH app GUI/F1/ESC, full static native raster, read-only disk, cycles="+cpu.cycles);
