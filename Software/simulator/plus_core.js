/* Atlas-16 functional guest runtime, no physical bus or timing model.
 * Same ALU/old-A semantics as the existing Classic simulator. The
 * optional Hack+ logical devices here are only those required by the
 * native read-only shell ROM: bank window, timer/IRQ and sector READ.
 * No disk write, network, host execution or vendor FPGA emulation. */
(function(root){
"use strict";
const MASK=0xffff,ADDR=0x7fff;
const BANK=0x6430,TMR=0x6420,IRQ=0x6470,STORAGE=0x6480;
function alu(x,y,c){x&=MASK;y&=MASK;if(c&32)x=0;if(c&16)x^=MASK;if(c&8)y=0;if(c&4)y^=MASK;let o=((c&2)?x+y:x&y)&MASK;return c&1?o^MASK:o;}
class AtlasPlusCPU{
 constructor(plus=false){
  this.plus=!!plus;this.mem=new Uint16Array(0x6000);this.pages=new Map();this.disk=null;this.rom=[];this.reset();
 }
 reset(){
  this.mem.fill(0);this.pages.clear();this.a=this.d=this.pc=this.cycles=this.keyboard=0;
  this.bank=0;this.protect=false;this.dirty=true;this.unmodeledReads=this.unmodeledWrites=0;
  this.timerCount=this.timerReload=0xffff;this.timerEnable=this.timerOverflow=false;
  this.irqEnable=false;this.irqMask=this.irqPending=this.irqSource=0;
  this.vectors=new Uint16Array(8);this.saved=null;this.irqReturns=0;this.irqEntries=0;
  this.irqWrite=false;this.returnRequested=false;
  this.storageLBAlo=this.storageLBAhi=this.storageIndex=this.storageError=0;
  this.storageBusy=this.storageDone=this.storageBad=this.storageValid=this.storageReject=false;
  this.storageReadValid=false;this.storageDelay=0;this.storageIndexDelay=0;this.storageLine=null;
 }
 load(words){
  if(!words.length||words.length>32768||Array.from(words).some(w=>!Number.isInteger(w)||w<0||w>MASK||(w>=0x8000&&(w>>>13)!==7)))throw Error("Invalid Hack ROM");
  this.rom=Array.from(words);this.reset();
 }
 setDisk(bytes){
  if(this.storageBusy||this.storageDone)throw Error("Finish/ACK guest storage request before replacing image");
  if(bytes===null){this.disk=null;return;}
  if(!(bytes instanceof Uint8Array)||bytes.length<512||bytes.length%512||bytes.length>32767*512)throw Error("Expected bounded sector-aligned image");
  this.disk=new Uint8Array(bytes);
 }
 get armed(){return this.plus&&this.disk!==null;}
 page(index,allocate=false){
  let p=this.pages.get(index);
  if(!p&&allocate){p=new Uint16Array(4096);this.pages.set(index,p);}
  return p;
 }
 screenWord(index){
  if(index<0||index>=8192)return 0;
  if(!this.plus)return this.mem[0x4000+index];
  return this.page(index>>>12)?.[index&4095]||0;
 }
 read(a,count=true){
  a&=ADDR;
  if(a<0x6000)return this.mem[a];
  if(a===0x6000)return this.keyboard&MASK;
  if(!this.plus)return 0;
  if(a>=0x7000)return this.page(this.bank)?.[a&4095]||0;
  if(a===BANK)return this.bank|(this.protect?0x4000:0);
  if(a>=TMR&&a<=TMR+3)return [this.timerCount,this.timerReload,+this.timerEnable,+this.timerOverflow][a-TMR];
  if(a>=IRQ&&a<=IRQ+15){
   switch(a-IRQ){
    case 0:return +this.irqEnable;case 1:return this.irqMask;case 2:return this.irqPending;
    case 4:return (this.irqSource<<8)|(this.saved?1:0)|((this.irqEnable&&!this.saved&&(this.irqMask&this.irqPending))?2:0);
    default:return a>=IRQ+8?this.vectors[a-IRQ-8]:0;
   }
  }
  if(a>=STORAGE&&a<=STORAGE+6){
   switch(a-STORAGE){
    case 1:return (+this.armed)|(+this.storageBusy<<1)|(+this.storageDone<<2)|(+this.storageBad<<3)|(+this.storageValid<<4)|(+this.storageReject<<6)|(+this.storageReadValid<<7);
    case 2:return this.storageLBAlo;case 3:return this.storageLBAhi;case 4:return this.storageIndex;
    case 5:return this.storageReadValid&&this.storageLine?this.storageLine[this.storageIndex]:0;
    case 6:return this.storageError;
    default:return 0;
   }
  }
  if(count)this.unmodeledReads++;return 0;
 }
 write(a,v){
  a&=ADDR;v&=MASK;
  if(a<0x6000){if(a>=0x4000&&!this.plus&&this.mem[a]!==v)this.dirty=true;this.mem[a]=v;return;}
  if(a===0x6000||!this.plus)return;
  if(a>=0x7000){
   if(!this.protect){const p=this.page(this.bank,true);if(this.bank<2&&p[a&4095]!==v)this.dirty=true;p[a&4095]=v;}
   return;
  }
  if(a===BANK){this.bank=v&0x3fff;this.protect=!!(v&0x4000);return;}
  if(a>=TMR&&a<=TMR+3){
   if(a===TMR+1)this.timerReload=v;
   if(a===TMR+2)this.timerEnable=!!(v&1);
   if(a===TMR+3&&(v&1))this.timerOverflow=false;return;
  }
  if(a>=IRQ&&a<=IRQ+15){
   this.irqWrite=true;
   switch(a-IRQ){
    case 0:this.irqEnable=!!(v&1);break;
    case 1:this.irqMask=v&255;break;
    case 3:this.irqPending&=~(v&255);break;
    case 5:this.returnRequested=!!(this.saved&&(v&1));break;
    default:if(a>=IRQ+8)this.vectors[a-IRQ-8]=v&ADDR;
   }
   return;
  }
  if(a>=STORAGE&&a<=STORAGE+6){
   switch(a-STORAGE){
    case 0:this.storageCommand(v);break;
    case 2:if(!this.storageBusy)this.storageLBAlo=v;else this.storageReject=true;break;
    case 3:if(!this.storageBusy)this.storageLBAhi=v;else this.storageReject=true;break;
    case 4:
     if(this.storageBusy||v>255){this.storageReject=true;break;}
     this.storageIndex=v;this.storageReadValid=false;this.storageIndexDelay=this.storageValid?2:0;break;
    default:this.storageReject=true;break; // no CPU DATA writes
   }
   return;
  }
  this.unmodeledWrites++;
 }
 storageCommand(v){
  if(v===0){
   if(this.storageBusy){this.storageReject=true;return;}
   this.storageDone=this.storageBad=this.storageValid=this.storageReject=this.storageReadValid=false;
   this.storageError=0;this.storageLine=null;this.storageIndexDelay=0;return;
  }
  if(v===5){this.storageReject=false;return;}
  if(v===4&&this.storageBusy){
   this.storageBusy=this.storageValid=this.storageReadValid=false;this.storageDone=this.storageBad=true;this.storageError=5;this.storageDelay=0;return;
  }
  if(v!==2||this.storageBusy||this.storageDone){this.storageReject=true;return;} // unsupported PREP/WRITE
  if(!this.armed){this.storageDone=this.storageBad=true;this.storageError=1;return;}
  this.requestLBA=this.storageLBAlo+65536*this.storageLBAhi;
  this.storageBusy=true;this.storageReadValid=false;this.storageDelay=16;
 }
 advanceDevices(){
  if(!this.plus)return;
  // Functional model: two nominal clocks per retired instruction,
  // no DDR waits, no timing guarantees; event dominates a prior ACK.
  for(let i=0;i<2;i++)if(this.timerEnable){
   if(this.timerCount===0){this.timerCount=this.timerReload;this.timerOverflow=true;this.irqPending|=4;}
   else this.timerCount--;
  }
  if(this.storageIndexDelay&&--this.storageIndexDelay===0)this.storageReadValid=this.storageValid;
  if(this.storageBusy&&--this.storageDelay===0){
   this.storageBusy=false;this.storageDone=true;
   const start=this.requestLBA*512;
   if(!this.disk||start+512>this.disk.length){
    this.storageBad=true;this.storageError=0x0103;return;
   }
   this.storageLine=new Uint16Array(256);
   for(let i=0;i<256;i++)this.storageLine[i]=this.disk[start+2*i]|(this.disk[start+2*i+1]<<8);
   this.storageValid=true;
  }
 }
 step(){
  if(this.pc>=this.rom.length)throw Error("PC outside loaded ROM: "+this.pc);
  const w=this.rom[this.pc],oldA=this.a;
  let next=(this.pc+1)&ADDR;
  this.irqWrite=false;this.returnRequested=false;
  if(w<0x8000)this.a=w;
  else{
   if((w>>>13)!==7)throw Error("Invalid C instruction");
   const y=(w&0x1000)?this.read(oldA):oldA,out=alu(this.d,y,(w>>>6)&63),dest=(w>>>3)&7;
   if(dest&1)this.write(oldA,out);if(dest&2)this.d=out;if(dest&4)this.a=out;
   const flag=out&0x8000?4:out===0?2:1;
   if(w&7&flag)next=oldA&ADDR;
  }
  this.pc=next;this.cycles++;
  this.advanceDevices();
  if(this.returnRequested&&this.saved){
   ({a:this.a,d:this.d,pc:this.pc}=this.saved);this.saved=null;this.irqSource=0;this.irqReturns++;
  }else if(this.plus&&!this.irqWrite&&!this.saved&&this.irqEnable){
   const eligible=this.irqPending&this.irqMask;
   if(eligible){
    let source=0;while(!(eligible&(1<<source)))source++;
    this.saved={a:this.a,d:this.d,pc:this.pc};this.irqSource=source;this.pc=this.vectors[source];this.irqEntries++;
   }
  }
  return w;
 }
}
const api={AtlasPlusCPU,alu};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
else root.AtlasPlusRuntime=api;
})(typeof globalThis!=="undefined"?globalThis:this);
