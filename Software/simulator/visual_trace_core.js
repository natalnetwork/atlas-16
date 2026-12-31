/* Observational trace of the functional Hack+ model, not an RTL timing model. */
(function(root){
"use strict";
const api=typeof module!=="undefined"&&module.exports?require("./plus_core.js"):root.AtlasPlusRuntime;
const snapshot=c=>({pc:c.pc,a:c.a,d:c.d,retired:c.cycles,bank:c.bank,irqEntries:c.irqEntries,irqReturns:c.irqReturns});
class TraceSession{
 constructor(cpu,map=[]){
  if(!(cpu instanceof api.AtlasPlusCPU)||!Array.isArray(map)||map.length>cpu.rom.length)throw Error("Invalid trace input");
  this.cpu=cpu;this.map=new Map();this.rom=cpu.rom;
  for(const entry of map){
   if(!entry||!Number.isInteger(entry.pc)||entry.pc<0||entry.pc>=cpu.rom.length||entry.word!==cpu.rom[entry.pc]||this.map.has(entry.pc)||
      !Number.isInteger(entry.line)||entry.line<1||typeof entry.source!=="string"||entry.source.length>1024||
      (entry.trigger!=null&&(typeof entry.trigger!=="string"||entry.trigger.length>128)))throw Error("Invalid source map entry");
   this.map.set(entry.pc,Object.freeze({pc:entry.pc,word:entry.word,line:entry.line,source:entry.source,trigger:entry.trigger??null}));
  }
 }
 check(){if(this.cpu.rom!==this.rom)throw Error("ROM replaced; reload trace map");}
 step(){
  this.check();
  const cpu=this.cpu,before=snapshot(cpu),word=cpu.rom[before.pc],source=this.map.get(before.pc)||null,memory=[];
  if(source&&source.word!==word)throw Error("ROM/source map mismatch");
  const read=cpu.read,write=cpu.write,hasRead=Object.prototype.hasOwnProperty.call(cpu,"read"),hasWrite=Object.prototype.hasOwnProperty.call(cpu,"write");
  cpu.read=function(address,...args){const value=read.call(this,address,...args);memory.push({op:"read",address:address&0x7fff,value:value&0xffff});return value;};
  cpu.write=function(address,value,...args){const result=write.call(this,address,value,...args);memory.push({op:"write",address:address&0x7fff,value:value&0xffff});return result;};
  try{cpu.step();}finally{if(hasRead)cpu.read=read;else delete cpu.read;if(hasWrite)cpu.write=write;else delete cpu.write;}
  let alu=null;
  if(word>=0x8000){
   const useM=!!(word&0x1000),control=(word>>>6)&63,x=before.d,y=useM?memory.find(m=>m.op==="read").value:before.a;
   let a=(control&32)?0:x,b=(control&8)?0:y;if(control&16)a^=0xffff;if(control&4)b^=0xffff;
   const op=(control&2)?"ADD":"AND",combined=((control&2)?a+b:a&b)&0xffff;
   alu={x,y,source:useM?"M":"A",control,out:api.alu(x,y,control),stages:{x:a,y:b,op,combined,invert:!!(control&1)}};
  }
  const after=snapshot(cpu);
  return {word,source,before,after,alu,memory,irq:{entry:after.irqEntries!==before.irqEntries,return:after.irqReturns!==before.irqReturns}};
 }
 runToTrigger(max){
  if(!Number.isInteger(max)||max<0||max>100000)throw Error("Invalid trace budget");
  for(let n=0;n<=max;n++){
   this.check();const at=this.map.get(this.cpu.pc);
   if(at&&at.word!==this.cpu.rom[this.cpu.pc])throw Error("ROM/source map mismatch");
   if(at?.trigger)return at;if(n<max)this.step();
  }
  return null;
 }
}
const exports={TraceSession};
if(typeof module!=="undefined"&&module.exports)module.exports=exports;else root.AtlasVisualTrace=exports;
})(typeof globalThis!=="undefined"?globalThis:this);
