/* ATX3 interactive application ABI reference. Not current Hack+ guest ROM.
 * The host supplies typed events and renders immutable guest frames;
 * the only editor logic is the bytecode loaded by this VM. */
(function(root){
"use strict";
const TEXT=1,GUI=2,BOTH=3,START=0,KEY=1,ACTION=2,MODE=3;
class AppError extends Error{constructor(code){super(code);this.code=code;}}
function fail(code){throw new AppError(code);}
function decode(bytes){
 if(!(bytes instanceof Uint8Array)||bytes.length<24||bytes.length>4096)fail("APP_FORMAT");
 const dv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 const magic=String.fromCharCode(...bytes.slice(0,4)),v=[];
 for(let i=0;i<10;i++)v.push(dv.getUint16(4+2*i,true));
 const [version,header,n,flags,t,g,mem,budget,r0,r1]=v;
 if(magic!=="ATX3"||version!==3||header!==24||n<1||n>1018||![1,2,3].includes(flags)||
    mem<1||mem>2048||budget<1||budget>32767||r0||r1||bytes.length!==24+4*n||
    ((flags&TEXT)?t>=n:t!==65535)||((flags&GUI)?g>=n:g!==65535))fail("APP_FORMAT");
 const code=[];
 for(let i=0;i<n;i++){
  const op=dv.getUint16(24+4*i,true),arg=dv.getUint16(26+4*i,true);let valid=false;
  if(op===1)valid=true;
  else if(op===18)valid=arg>=32&&arg<=39;
  else if(op===13||op===14)valid=arg<n;
  else if(op===15||op===16)valid=arg<64;
  else valid=((op>=2&&op<=12)||[19,20,21].includes(op))&&arg===0;
  if(!valid)fail("APP_FORMAT");
  code.push(Object.freeze([op,arg]));
 }
 return Object.freeze({flags,text_entry:t,gui_entry:g,memory_words:mem,budget,code:Object.freeze(code)});
}
const signed=x=>x<32768?x:x-65536;
const keyValid=x=>Number.isInteger(x)&&([8,10,256,257,258,259,260,261,262].includes(x)||(x>=32&&x<=126));
class AppMachine{
 constructor(image,mode){
  this.program=decode(image);this._memory=new Uint16Array(this.program.memory_words);this._locals=new Uint16Array(64);this.frame=null;
  this.#dispatch(mode??((this.program.flags&TEXT)?TEXT:GUI),START,0);
 }
 get memory(){return Array.from(this._memory);}
 key(v){if(!keyValid(v))fail("APP_EVENT");return this.#dispatch(this.frame.mode,KEY,v);}
 action(v){if(this.frame.mode!==GUI||!Number.isInteger(v)||!this.frame.buttons.some(b=>b.action===v))fail("APP_EVENT");return this.#dispatch(GUI,ACTION,v);}
 switch(mode){if(mode===this.frame.mode)return this.frame;return this.#dispatch(mode,MODE,0);}
 #dispatch(mode,kind,value){
  const p=this.program;
  if(![TEXT,GUI].includes(mode)||!(p.flags&mode))fail("APP_MODE");
  let pc=mode===TEXT?p.text_entry:p.gui_entry,stack=[],mem=this._memory.slice(),locals=this._locals.slice(),labels=[],buttons=[],view=null,viewport=null,begun=false,sealed=false;
  const extent=mode===TEXT?[106,34]:[854,480];
  function push(v){if(stack.length>=64)fail("APP_STACK");stack.push(v&65535);}
  function pop(n){if(stack.length<n)fail("APP_STACK");return stack.splice(stack.length-n,n);}
  function addr(a){if(a>=mem.length)fail("APP_MEMORY");return a;}
  function string(a,n,cap,multi=false){
   if(n>cap||a>mem.length||n>mem.length-a)fail("APP_MEMORY");
   const chars=mem.slice(a,a+n);
   if(chars.some(v=>!((v>=32&&v<=126)||(multi&&v===10))))fail("APP_UI");
   return String.fromCharCode(...chars);
  }
  function box(x,y,w,h){if(!w||!h||x+w>extent[0]||y+h>extent[1])fail("APP_UI");}
  for(let i=0;i<p.budget;i++){
   if(pc<0||pc>=p.code.length)fail("APP_PC");
   const [op,arg]=p.code[pc++];
   if(op===21){
    if(stack.length)fail("APP_STACK");if(!sealed)fail("APP_UI");
    this._memory=mem;this._locals=locals;
    this.frame=Object.freeze({mode,labels:Object.freeze(labels),buttons:Object.freeze(buttons),viewport:viewport&&Object.freeze(viewport),view:view&&Object.freeze(view)});
    return this.frame;
   }
   if(op===18){
    if(arg<=34)push({32:kind,33:value,34:mode}[arg]);
    else if(arg===35){if(begun)fail("APP_UI");begun=true;}
    else if(arg===39){if(!begun||sealed)fail("APP_UI");sealed=true;}
    else{
     if(!begun||sealed||labels.length+buttons.length+(view!==null?1:0)>=32)fail("APP_UI");
     if(arg===36){const [x,y,a,n]=pop(4);box(x,y,1,1);labels.push(Object.freeze({x,y,text:string(a,n,80)}));}
     else if(arg===37){const [x,y,w,h,a,n,caret]=pop(7);box(x,y,w,h);if(view!==null||caret>n)fail("APP_UI");view={text:string(a,n,1024,true),caret};viewport=[x,y,w,h];}
     else if(arg===38){const [x,y,w,h,action,a,n]=pop(7);box(x,y,w,h);if(mode!==GUI||action===0||buttons.some(b=>b.action===action))fail("APP_UI");buttons.push(Object.freeze({x,y,w,h,action,text:string(a,n,80)}));}
    }
    continue;
   }
   if(op===1)push(arg);
   else if(op===2)pop(1);
   else if(op===3){const [v]=pop(1);push(v);push(v);}
   else if(op===10){const [v]=pop(1);push(v^65535);}
   else if(op===13)pc=arg;
   else if(op===14){const [v]=pop(1);if(v===0)pc=arg;}
   else if(op===15)push(locals[arg]);
   else if(op===16){const [v]=pop(1);locals[arg]=v;}
   else if(op===19){const [a]=pop(1);push(mem[addr(a)]);}
   else if(op===20){const [a,v]=pop(2);mem[addr(a)]=v;}
   else{const [x,y]=pop(2);
    if(op===4){push(y);push(x);}else if(op===5)push(x+y);else if(op===6)push(x-y);else if(op===7)push(x&y);else if(op===8)push(x|y);else if(op===9)push(x^y);else if(op===11)push(x===y?65535:0);else if(op===12)push(signed(x)<signed(y)?65535:0);else fail("APP_FORMAT");
   }
  }
  fail("APP_BUDGET");
 }
}
const api={AppMachine,AppError,decode,TEXT,GUI,BOTH};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasAppReference=api;
})(globalThis);
