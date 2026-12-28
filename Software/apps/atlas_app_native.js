/* Instruction-level Hack CPU emulator for the isolated native ATX3 guest.
 * No ATX3 opcode/service implementation exists here: assembled Hack ROM
 * validates the executable, runs events, and commits typed frame RAM.
 * Host renders committed data and supplies simulated filesystem/event inputs.
 */
(function(root){
"use strict";
const TEXT=1,GUI=2,BOTH=3,START=0,KEY=1,ACTION=2,MODE=3;
const statuses=["APP_FORMAT",null,"APP_FORMAT","APP_STACK","APP_PC","APP_BUDGET","APP_MEMORY","APP_UI","APP_MODE","APP_EVENT"];
const frames=[256,12416],states=[8192,10304];
class AppError extends Error{constructor(code){super(code);this.code=code;}}
function fail(code){throw new AppError(code);}
let config;
function configure(p){
 if(!Array.isArray(p.rom)||p.rom.length>32768||![p.load,p.event,p.ret].every(v=>Number.isInteger(v)&&v>=0&&v<p.rom.length))throw Error("bad native ROM");
 config={rom:Uint16Array.from(p.rom),load:p.load,event:p.event,ret:p.ret};
}
class Hack{
 constructor(){this.ram=new Uint16Array(16384);this.a=0;this.d=0;this.pc=0;this.instructions=0;}
 run(entry,limit,canRead,canWrite){
  this.pc=entry;
  const rom=config.rom,ram=this.ram;
  for(let n=0;n<limit;n++){
   if(this.pc===config.ret){this.instructions+=n;return;}
   if(this.pc>=rom.length)throw Error("native PC escaped ROM");
   const word=rom[this.pc],old=this.a,addr=old&32767;
   let next=(this.pc+1)&32767;
   if(word<32768)this.a=word;
   else{
    if((word>>>13)!==7)throw Error("invalid native instruction");
    const useMem=!!(word&4096),control=(word>>>6)&63,dest=(word>>>3)&7;
    if(useMem&&!canRead(addr))throw Error("native memory read escaped profile: "+addr);
    let x=this.d,y=useMem?ram[addr]:old;
    if(control&32)x=0;if(control&16)x^=65535;
    if(control&8)y=0;if(control&4)y^=65535;
    let v=((control&2)?(x+y):(x&y))&65535;if(control&1)v^=65535;
    if(dest&1){if(!canWrite(addr))throw Error("native memory write escaped profile: "+addr);ram[addr]=v;}
    if(dest&2)this.d=v;if(dest&4)this.a=v;
    const mask=v&32768?4:v===0?2:1;
    if((word&7)&mask)next=addr;
   }
   this.pc=next;
  }
  throw Error("native instruction quota exceeded");
 }
}
const range=(v,lo,hi)=>lo<=v&&v<hi;
function frame(ram,bank){
 const b=frames[bank],count=ram[b],used=ram[b+1],has=ram[b+2],mode=ram[b+3];
 if(count>32||used>3504||has>1||![TEXT,GUI].includes(mode))throw Error("bad committed frame");
 const labels=[],buttons=[];let view=null,viewport=null,expected=0;
 for(let i=0;i<count;i++){
  const p=b+4+8*i,[type,x,y,w,h,attr,offset,len]=ram.slice(p,p+8);
  if(offset!==expected||offset+len>used)throw Error("bad committed string range");
  const text=String.fromCharCode(...ram.slice(b+260+offset,b+260+offset+len));expected+=len;
  if(type===36){if(w!==1||h!==1||attr)throw Error("bad label");labels.push(Object.freeze({x,y,text}));}
  else if(type===37){if(view)throw Error("duplicate text view");view=Object.freeze({text,caret:attr});viewport=Object.freeze([x,y,w,h]);}
  else if(type===38)buttons.push(Object.freeze({x,y,w,h,action:attr,text}));
  else throw Error("bad committed widget");
 }
 if(expected!==used||has!==Number(view!==null))throw Error("bad frame lengths");
 return Object.freeze({mode,labels:Object.freeze(labels),buttons:Object.freeze(buttons),viewport,view});
}
class AppMachine{
 constructor(image,mode){
  if(!config)throw Error("native ROM not configured");
  if(!(image instanceof Uint8Array)||image.length>4096)fail("APP_FORMAT");
  this.cpu=new Hack();const r=this.cpu.ram;
  r[44]=12;r[131]=image.length;r[144]=config.ret;
  for(let i=0;i<image.length;i++)r[4096+(i>>>1)]|=image[i]<<((i&1)*8);
  const words=image.length>>>1;
  this.cpu.run(config.load,150000,a=>a===44||a===131||range(a,144,154)||range(a,4096,4096+words),
    a=>range(a,145,154)||range(a,6144,6144+words));
  if(r[145]!==1)fail("APP_FORMAT");
  // Deliberately erase untrusted staging; events can only read validated copy.
  r.fill(0xdead,4096,6144);this.codeWords=words;
  this.program=Object.freeze({flags:r[6149],text_entry:r[6150],gui_entry:r[6151],memory_words:r[6152],budget:r[6153]});
  r[165]=0;r[166]=0;this.frame=null;
  this.#dispatch(mode??((this.program.flags&TEXT)?TEXT:GUI),START,0);
 }
 get instructions(){return this.cpu.instructions;}
 get memory(){const b=states[this.cpu.ram[166]]+64;return Array.from(this.cpu.ram.slice(b,b+this.program.memory_words));}
 key(v){if(!Number.isInteger(v)||v<0||v>65535)fail("APP_EVENT");return this.#dispatch(this.frame.mode,KEY,v);}
 action(v){if(!Number.isInteger(v)||v<0||v>65535)fail("APP_EVENT");return this.#dispatch(this.frame.mode,ACTION,v);}
 switch(mode){return this.#dispatch(mode,MODE,0);}
 #dispatch(mode,kind,value){
  if(!Number.isInteger(mode)||mode<0||mode>65535)fail("APP_MODE");
  const r=this.cpu.ram,active=r[166],work=1-active,s=states[work],f=frames[work],mem=this.program.memory_words;
  r[160]=config.ret;r[161]=kind;r[162]=mode;r[163]=value;
  this.cpu.run(config.event,12000000,
   a=>a===145||range(a,6144,6144+this.codeWords)||range(a,160,210)||range(a,4020,4084)||states.some(b=>range(a,b,b+64+mem))||frames.some(b=>range(a,b,b+3764)),
   a=>range(a,164,210)||range(a,4020,4084)||range(a,s,s+64+mem)||range(a,f,f+3764));
  if(r[164]!==1)fail(statuses[r[164]]||"APP_NATIVE_ERROR");
  this.frame=frame(r,r[166]);return this.frame;
 }
}
const api={AppMachine,AppError,configure,TEXT,GUI,BOTH};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasAppReference=api;
})(globalThis);
