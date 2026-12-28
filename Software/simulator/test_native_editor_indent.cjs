/* Native smart Enter via opt-in event plan, real frame/state publication.
 * The oracle is generated independently by the configured JS planner. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true);
cpu.load(fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16)));
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
const cases=JSON.parse(fs.readFileSync(process.argv[4],"utf8"));
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(){send("RUN EDIT.ATX");until(()=>cpu.mem[155]===14||cpu.mem[155]===1&&!cpu.mem[13619]&&!cpu.textPending&&cpu.mem[188]===68);assert.equal(cpu.mem[155],14,"smart editor must load");}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function view(){
 const f=cpu.page(210+cpu.mem[2806]);assert(f);
 for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===37){
  return [String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])),f[pos+5]];
 }}
 throw Error("missing text view");
}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
let count=0;
for(const c of cases){
 command("SETUP "+c.setup,76);start();
 for(const step of c.steps){
  if(step.op==="enter")key(128);
  else if(step.op==="f1")key(141);
  else if(step.op==="left")for(let i=0;i<step.n;i++)key(130);
  else for(const ch of step.op)key(ch.charCodeAt(0));
  assert.deepEqual(view(),[step.text,step.caret],c.setup+" "+step.op);
  count++;
 }
 close();
}
assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));
console.log("PASS actual native smart Enter "+count+" document states, BASIC/Python/C/Jack/Hack, TEXT/GUI switch, exact text/caret, read-only disk, cycles="+cpu.cycles);
