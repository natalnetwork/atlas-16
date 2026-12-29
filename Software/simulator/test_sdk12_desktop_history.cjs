/* Actual guest ROM: command history and desktop click -> verified launcher.
 * No host emulation of command dispatch or app opening. */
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
command("VERSION",2);command("HELP",1);command("MOUNT",6);
assert.equal(cpu.mem[14170],3,"native history must record submitted commands");
scroll(131);assert.equal(line(),"MOUNT");assert(rows().some(s=>s.endsWith("ATLAS> MOUNT")));
scroll(131);assert.equal(line(),"HELP");scroll(133);assert.equal(line(),"MOUNT");scroll(133);assert.equal(line(),"");
typed("VER");scroll(131);assert.equal(line(),"MOUNT");scroll(133);assert.equal(line(),"VER","restore unsent draft");
typed("SION");let old=cpu.mem[187];press(128);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],2);
for(let i=0;i<10;i++)command(i%2?"HELP":"VERSION",i%2?1:2);
assert.equal(cpu.mem[14170],8);
for(let i=0;i<8;i++){scroll(131);assert.equal(line(),i%2?"VERSION":"HELP");}
scroll(131);assert.equal(line(),"VERSION","oldest bound");
for(let i=0;i<8;i++)scroll(133);assert.equal(line(),"");
let count=cpu.mem[14170],head=cpu.mem[14171];old=cpu.mem[187];press(128);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],5);assert.equal(cpu.mem[14170],count);assert.equal(cpu.mem[14171],head);
assert.deepEqual(cpu.disk,disk);console.log("PASS actual native 8-command history, up/down, draft, edit, wrap, displayed prompt, empty not stored");

cpu=newCPU();until(()=>cpu.textValid&&idle());
command("DESKTOP",47);assert(cpu.graphics&&cpu.mem[14084]===1);assert.equal(cpu.mem[189],0);assert.equal(cpu.mem[3000],0);
function mouse(x,y,buttons){
 cpu.setPointer(x,y,buttons,true);
 const seq=cpu.mouseSeq;
 until(()=>((cpu.mem[14067]&0x3fff)===seq)||cpu.mem[155]!==1,10000000);
}
function click(x,y){
 mouse(x,y,0);mouse(x,y,1);
 cpu.setPointer(x,y,0,true);
}
function app(name,id){
 until(()=>cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);
 assert.equal(cpu.mem[9905],id,name);assert.equal(cpu.mem[189],1);assert.equal(cpu.mem[3000],1);assert.equal(cpu.mem[14084],0);
}
function closeDesktop(){
 let old=cpu.mem[187];press(140);until(()=>idle()&&cpu.graphics&&cpu.mem[14084]===1&&cpu.mem[187]===old+1);
 assert.equal(cpu.mem[188],47);assert.equal(cpu.mem[14461],0);assert.equal(cpu.mem[14462],0);
}
click(300,303);app("Editor",1);closeDesktop();
click(410,303);app("Writer",2);closeDesktop();
click(530,303);app("Calculator",0);closeDesktop();
click(59,168);until(()=>idle()&&!cpu.graphics&&cpu.mem[14084]===0);assert.equal(cpu.mem[188],40);assert.deepEqual(cpu.disk,disk);
assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS actual native desktop click editor/writer/calculator, auto mount/font, return to desktop, terminal, immutable disk");
