/* Actual guest with monitor in optional third instruction page. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8"),disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
function newCPU(){let c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(disk);return c}
let cpu=newCPU();
function until(p,max=35000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" bank="+cpu.instructionPage+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function idle(){return cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function typed(t){for(const c of t){press(c.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending);}}
function send(t){typed(t);press(128)}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t)}
function line(){return String.fromCharCode(...cpu.mem.slice(160,160+cpu.mem[157]))}
function scroll(k){press(k);until(idle)}
function rows(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd())}

until(()=>cpu.textValid&&idle());
function expect(t,status,msg,words,labels){
 command(t,status);assert(rows().some(s=>s.includes(msg)),[t,msg,rows()]);
 assert.equal(cpu.mem[14140],words,t);assert.equal(cpu.mem[14143],labels,t);
}
expect("MONITOR",55,"ASM/DISASM PUT/LIST LABEL CLR",0,0);
for(const [n,v] of [["SP",0],["LCL",1],["ARG",2],["THIS",3],["THAT",4],["SCREEN",16384],["KBD",24576],...Array.from({length:16},(_,i)=>["R"+i,i])]){
 expect("ASM @"+n,52,"0x"+v.toString(16).toUpperCase().padStart(4,"0"),0,0);
 expect("LABEL "+n,54,"MONITOR SYNTAX",0,0);
}
expect("PUT @EXIT",62,"FORWARD LABEL",1,1);
expect("LIST 0",65,"UNRESOLVED LABEL",1,1);
expect("PUT 0;JMP",56,"0xEA87",2,1);
expect("LABEL EXIT",63,"LABEL DEFINED",2,1);
expect("LIST 0",57,"@2",2,1);
assert.deepEqual(Array.from(cpu.mem.slice(14200,14202)),[2,0xea87]);
expect("LABEL EXIT",66,"DUPLICATE LABEL",2,1);
command("MOUNT",6);command("BASIC COUNT.BAS",73);
assert.equal(cpu.mem[9991],42);
command("FONT ATLAS.FNT",70);
send("NEW TEST.BAS");until(()=>cpu.mem[155]===14&&!cpu.textPending);press(140);until(idle);
expect("LIST 1",57,"0;JMP",2,1);
expect("CLR",58,"MONITOR CLEARED",0,0);
for(let i=0;i<128;i++)expect("PUT @LAST",62,"FORWARD LABEL",i+1,1);
expect("PUT @LAST",60,"MONITOR FULL",128,1);
expect("LABEL LAST",63,"LABEL DEFINED",128,1);
assert.deepEqual(Array.from(cpu.mem.slice(14200,14328)),Array(128).fill(128));
assert.deepEqual(Array.from(cpu.mem.slice(14624,14752)),Array(128).fill(0));
expect("LIST 127",57,"@128",128,1);
expect("CLR",58,"MONITOR CLEARED",0,0);
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
assert.equal(cpu.instructionBanks.length,3);assert(cpu.overlayChanges>3);
console.log("PASS actual 3-bank monitor symbols, 128 fixups, cross-bank editor/BASIC, unchanged disk, bank changes="+cpu.overlayChanges);
