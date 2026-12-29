/* Exact packaged guest executes new sample and the user-edited exported files. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);const sdk08=process.argv[5]==="sdk08";assert.equal(rom.length,process.argv[6]?Number(process.argv[6]):sdk08?32623:32723);
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.load(rom);cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name){send("RUN "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255))).join("\n");}
function labels(){const f=cpu.page(210+cpu.mem[2806]),out=[];for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===36)out.push(String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])));}return out;}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);
if(process.argv[4]==="custom"){
 command("BASIC MINE.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,0,1,0]);assert(screen().includes("42"));
 start("MYAPP.ATX");assert.deepEqual(labels(),["42"]);close();
}else{
 command("BASIC DIVDEMO.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,42,3,0]);
 command("BASIC DIVZERO.BAS",74);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[8,0,0,3]);
 command("FONT ATLAS.FNT",70);start("CALC.ATX");assert.deepEqual(labels(),["9 / N (+/-)","3","3"]);
 key(43);assert.deepEqual(labels(),["9 / N (+/-)","4","2"]);
 key(141);assert(cpu.graphics);assert.deepEqual(labels(),["9 / N","4","2"]);
 key(45);assert.deepEqual(labels(),["9 / N","3","3"]);close();
 if(sdk08){
  command("BASIC LONG.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,42,1,0]);
  assert(screen().includes("42"));
  command("OPEN LONG.BAS",12);command("OPEN NOFILE.BAS",9);
  send("OPEN EXAMPLE.PY");until(()=>cpu.mem[155]===14&&!cpu.textPending);
  const state=cpu.page(208+cpu.mem[2806]);assert.equal(String.fromCharCode(...state.slice(64,64+state[0])),"if n:\n    pass\n");assert.equal(state[1],0);
  key(90);const edited=cpu.page(208+cpu.mem[2806]);assert.equal(String.fromCharCode(...edited.slice(64,64+edited[0])),"Zif n:\n    pass\n");
  close();send("OPEN EXAMPLE.PY");until(()=>cpu.mem[155]===14&&!cpu.textPending);
  const original=cpu.page(208+cpu.mem[2806]);assert.equal(String.fromCharCode(...original.slice(64,64+original[0])),"if n:\n    pass\n");close();
 }

}
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS "+(sdk08?"SDK0.8":"SDK0.7")+" actual guest "+(process.argv[4]||"sample")+", no disk writes, cycles="+cpu.cycles);
