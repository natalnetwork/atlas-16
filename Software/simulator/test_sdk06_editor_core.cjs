/* Exact packaged HTML ROM/device model and built-in APPS06 image. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);assert.equal(rom.length,process.argv[5]?Number(process.argv[5]):process.argv[4]==="sdk08"?32623:process.argv[4]==="sdk07"?32723:32626);
const embedded=Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64");
assert.deepEqual(embedded,fs.readFileSync(process.argv[3]));
const disk=new Uint8Array(embedded),cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name,profile){send("NEW "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);assert.equal(cpu.mem[9915],profile);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function view(){const f=cpu.page(210+cpu.mem[2806]);for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===37)return [String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])),f[pos+5]];}throw Error("missing text view");}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("BASIC COUNT.BAS",73);command("FONT ATLAS.FNT",70);
const atlasFont=[3000,3001,3034,3035].map(a=>cpu.mem[a]),cache=Array.from(cpu.mem.slice(6912,9216));
start("TEST.BAS",1);for(const ch of "IF A=1 THEN")key(ch.charCodeAt(0));key(128);
assert.deepEqual(view(),["IF A=1 THEN\n  ",14]);
const text=Array.from(cpu.textFront);assert.notEqual(text[2*106]>>8,text[2*106+2]>>8,"keyword distinct from space");
key(141);assert(cpu.graphics);assert.deepEqual(view(),["IF A=1 THEN\n  ",14]);
key(141);assert(!cpu.graphics);assert.deepEqual(Array.from(cpu.textFront),text);close();
start("new.py",2);for(const ch of "if n:")key(ch.charCodeAt(0));key(128);assert.deepEqual(view(),["if n:\n    ",10]);close();
assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),atlasFont);assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
command("BASIC COUNT.BAS",73);send("RUNGUI COUNTER.ATX");until(()=>cpu.mem[155]===14&&cpu.graphics);close();
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS "+(process.argv[4]==="sdk08"?"SDK0.8":process.argv[4]==="sdk07"?"SDK0.7":"SDK0.6")+" exact embedded ROM/disk, NEW automatic BASIC+Python, syntax, TEXT/GUI roundtrip, BASIC/font/directory and counter preservation, cycles="+cpu.cycles);
