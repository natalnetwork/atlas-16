/* Explicit fixture gate return-site policy: existing scratch guard stays strict. */
const assert=require("node:assert/strict"),fs=require("fs"),vm=require("vm"),path=require("path");
class Base {reset(){this.plus=true;this.pc=0;this.saved=false;this.irqEntries=0;}load(w){this.rom=w;}read(a){return 0;}write(a,v){}}
const src=fs.readFileSync(path.join(__dirname,"instruction_overlay_core.js"),"utf8");
const ctx=vm.createContext({AtlasDesktopRuntime:{AtlasDesktopCPU:Base}});vm.runInContext(src,ctx);
const raw=new Array(57344).fill(0),C=ctx.AtlasInstructionOverlay.bankedDesktop(raw,25760,9998,[100],[200]);
const c=new C();c.reset();c.load(raw.slice(0,32768));
c.pc=100;c.write(25760,3);assert.equal(c.instructionPage,3);
c.pc=200;c.write(25760,1);assert.equal(c.instructionPage,1);
c.pc=201;assert.throws(()=>c.write(25760,0),/Rejected/);
c.pc=200;assert.throws(()=>c.write(9998,0),/outside|Original/);
c.saved=true;assert.throws(()=>c.write(25760,0),/Rejected/);
c.saved=false;assert.throws(()=>c.write(25760,4),/Rejected/);
assert.throws(()=>ctx.AtlasInstructionOverlay.bankedDesktop(raw,25760,9998,[100],[24576]),/return/);
const Legacy=ctx.AtlasInstructionOverlay.bankedDesktop(raw,25760,9998,[100]);
const old=new Legacy();old.reset();old.load(raw.slice(0,32768));old.pc=200;
assert.throws(()=>old.write(25760,1),/Rejected/);
console.log("PASS exact selector return-site guard, existing gates and scratch bounds");
