/* Exact linked real guest BASIC FOR/STEP, literal PRINT, zero error,
 * no partial output, preserved editor/GUI/font/directory and source. */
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
command("BASIC FORDEMO.BAS",73);result(1,5,5,0);
transcript("Atlas BASIC",["Atlas BASIC","1","3","5","DONE","BASIC OK 5"]);
command("BASIC FORZERO.BAS",74);result(9,0,0,2);
assert(screen().includes("BASIC ERROR 9 LINE 2"));assert(!screen().includes("NEVER"));
command("BASIC LITERAL.BAS",73);result(1,0,4,0);
transcript('aBc "Hello" !',['aBc "Hello" !',"","-32768","Finished","BASIC OK 0"]);
command("BASIC STRBAD.BAS",74);result(2,0,0,2);assert(screen().includes("BASIC ERROR 2 LINE 2"));assert(!screen().includes("NEVER"));
command("BASIC LASTEMPTY.BAS",73);result(1,0,1,0);
const lines=screen();const idx=lines.findIndex(x=>x==="ATLAS> BASIC LASTEMPTY.BAS");
assert(idx>=0,JSON.stringify(lines));assert.deepEqual(lines.slice(idx,idx+3),["ATLAS> BASIC LASTEMPTY.BAS","","BASIC OK 0"]);
assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),atlasFont);
// Actual editor chooses BASIC profile, indents FOR and outdents NEXT.
send("NEW TEST.BAS");until(()=>cpu.mem[155]===14&&!cpu.textPending);assert.equal(cpu.mem[9915],1);
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
for(const c of "FOR A=1 TO 3")key(c.charCodeAt(0));key(128);
function source(){const s=cpu.page(208+cpu.mem[2806]);return String.fromCharCode(...s.slice(64,64+s[0]));}
assert.equal(source(),"FOR A=1 TO 3\n  ");
for(const c of "PRINT A")key(c.charCodeAt(0));key(128);
for(const c of "NEXT A")key(c.charCodeAt(0));key(128);
assert.equal(source(),"FOR A=1 TO 3\n  PRINT A\nNEXT A\n");
key(141);assert(cpu.graphics);assert.equal(source(),"FOR A=1 TO 3\n  PRINT A\nNEXT A\n");
press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
if(cpu.overlaySelectWrites!==undefined){assert(cpu.overlayChanges>=2&&cpu.overlaySelectWrites>=cpu.overlayChanges);console.log("PASS overlay selection",cpu.overlayChanges,"actual bank changes and",cpu.overlaySelectWrites,"gate writes");}
console.log("PASS SDK0.10 actual native FOR/literal transcript, atomic errors, editor FOR/NEXT TEXT/GUI, cache/font preserved, cycles="+cpu.cycles);
