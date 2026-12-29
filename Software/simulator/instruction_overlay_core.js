/* Test-only banked instruction fetch adapter for existing functional guest.
 * Physical loader, synchronous fetch and IRQ timing are tested separately
 * by RTL. No host MMIO, storage writes or physical memory operations.
 */
(function(root){
"use strict";
const api=root.AtlasDesktopRuntime;
function bankedDesktop(physical,selector,scratch,gates,returnSites=[]){
 if(!Array.isArray(returnSites)||returnSites.some(pc=>!Number.isInteger(pc)||pc<0||pc>=24576)||new Set(returnSites).size!==returnSites.length)
  throw Error("Invalid checked selector return sites");
 const returns=new Set(returnSites);
 if(physical.length<32768||physical.length>57344||(physical.length-24576)%8192)throw Error("Invalid candidate storage geometry");
 const common=physical.slice(0,24576),banks=[];
 for(let off=24576;off<physical.length;off+=8192)banks.push(common.concat(physical.slice(off,off+8192)));
 const bank0=banks[0];
 const inside=(pc)=>gates.some(start=>pc>=start&&pc<start+16);
 return class AtlasOverlayDesktopCPU extends api.AtlasDesktopCPU{
  reset(){super.reset();this.instructionPage=0;this.overlaySelectWrites=0;this.overlayChanges=0;
   if(this.instructionBanks)this.rom=this.instructionBanks[0];}
  load(words){
   if(words.length!==bank0.length||words.some((w,i)=>w!==bank0[i]))throw Error("Banked baseline mismatch");
   this.instructionBanks=null;super.load(words);this.instructionBanks=banks;this.rom=bank0;
  }
  read(a,count=true){
   a&=32767;
   if(a===scratch&&!inside(this.pc))throw Error("Original code read overlay gate scratch at PC "+this.pc);
   if(a===selector)return this.plus?this.instructionPage:0;
   return super.read(a,count);
  }
  write(a,v){
   a&=32767;v&=65535;
   if(a===scratch&&!inside(this.pc))throw Error("Original code wrote overlay gate scratch at PC "+this.pc);
   if(a===selector){
    if(!this.plus)return;
    if(this.pc>=24576||this.saved||v>=this.instructionBanks.length||(!inside(this.pc)&&!returns.has(this.pc)))
     throw Error("Rejected candidate overlay selector at PC "+this.pc+" value "+v);
    this.overlaySelectWrites++;
    if(v!==this.instructionPage){this.instructionPage=v;this.rom=this.instructionBanks[v];this.overlayChanges++;}
    return;
   }
   super.write(a,v);
  }
  step(){
   const irq=this.irqEntries,w=super.step();
   if(this.irqEntries!==irq&&this.pc>=24576)throw Error("Candidate IRQ vector outside common ROM");
   return w;
  }
 };
}
root.AtlasInstructionOverlay={bankedDesktop};
})(globalThis);
