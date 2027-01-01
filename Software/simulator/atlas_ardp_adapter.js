/* ARDP native IDE provider, local-only SDK32 qualification.
 * Trusted caller injects an authenticated SDK32 CPU/ROM/compiler and
 * an in-memory fixture image. No wire listener, FS, shell or real board.
 * A future dispatcher must retain explicit session/lifetime gates.
 */
"use strict";
const {createHash}=require("node:crypto");
const DIGEST="3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51";
const hash=b=>createHash("sha256").update(b).digest("hex");
const snap=c=>({pc:c.pc,a:c.a,d:c.d,cycles:c.cycles,instruction_page:c.instructionPage??0,data_bank:c.bank??0});
class TraceRecorder{
 constructor({target,pc,budget}){
  if(!["editor","preview"].includes(target)||!Number.isInteger(budget)||budget<1||budget>64||
     (pc!==undefined&&(!Number.isInteger(pc)||pc<0||pc>32767)))throw Error("ARGUMENT");
  this.target=target;this.pc=pc??null;this.budget=budget;this.events=[];this.hit=false;
 }
 capture(c,step){
  if(this.events.length>=this.budget)return step();
  if(!this.hit&&(this.pc===null||this.pc===c.pc))this.hit=true;
  if(!this.hit)return step();
  const before=snap(c),memory=[],read=c.read,write=c.write;
  const ownRead=Object.prototype.hasOwnProperty.call(c,"read"),ownWrite=Object.prototype.hasOwnProperty.call(c,"write");
  let truncated=false;
  function observe(op,address,value){
   if(memory.length<8)memory.push({op,address:address&32767,value:value&65535});
   else truncated=true;
  }
  c.read=function(address,...args){const v=read.call(this,address,...args);observe("read",address,v);return v;};
  c.write=function(address,value,...args){const r=write.call(this,address,value,...args);observe("write",address,value);return r;};
  let word;
  try{word=step();}finally{if(ownRead)c.read=read;else delete c.read;if(ownWrite)c.write=write;else delete c.write;}
  if(!Number.isInteger(word)||word<0||word>65535)throw Error("TRACE_RETIREMENT");
  this.events.push({before,word,after:snap(c),memory,truncated});
  return word;
 }
 snapshot(){
  return {provenance:"functional-sdk32-executed",target:this.target,trigger:this.pc,trigger_hit:this.hit,
   complete:this.events.length===this.budget,events:structuredClone(this.events)};
 }
}
class NativeIDE{
 constructor(cfg){
  if(!(cfg.disk instanceof Uint8Array)||hash(cfg.disk)!==DIGEST)throw Error("FIXTURE_SCOPE");
  this.cfg=cfg;this.cpu=new cfg.Cpu(true);this.cpu.load(cfg.rom);this.cpu.setDisk(cfg.disk);
  this.identity="simulator-sdk32";this.generation=1;this.name=null;this.app=null;this.failed=false;this.booted=false;this.trace=null;
 }
 until(pred,max=35000000){
  for(let i=0;i<max;i++){if(pred())return;if(this.trace?.target==="editor")this.trace.capture(this.cpu,()=>this.cpu.step());else this.cpu.step();}
  this.failed=true;this.cpu.keyboard=0;throw Error("NATIVE_TIMEOUT");
 }
 idle(){const c=this.cpu;return c.textValid&&c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.modeDelay&&!c.vgaDelay;}
 ready(){return this.cfg.exporter.ready(this.cpu);}
 press(k){
  const c=this.cpu,old=c.mem[24];c.keyboard=k;
  try{this.until(()=>c.mem[156]!==old);}finally{c.keyboard=0;}
  this.until(()=>c.mem[23]===0&&!c.mem[146]&&!c.textPending);
 }
 send(text){for(const k of text)this.press(k.charCodeAt(0));this.press(128);}
 command(text,want){
  const c=this.cpu,old=c.mem[187];this.until(()=>this.idle());this.send(text);
  this.until(()=>this.idle()&&c.mem[187]===((old+1)&65535));
  if(c.mem[188]!==want){this.failed=true;throw Error("NATIVE_STATUS_"+c.mem[188]);}
 }
 boot(){
  if(this.booted||this.failed)throw Error("SESSION_STATE");
  this.until(()=>this.idle());this.command("MOUNT",6);this.command("FONT ATLAS.FNT",70);
  this.booted=true;
 }
 start(name,cmd){
  if(!this.booted||this.failed||this.name||this.app)throw Error("SESSION_STATE");
  this.until(()=>this.idle());this.send(cmd+" "+name);this.until(()=>this.ready());
  this.name=name;
 }
 open(name){
  if(!["CYCLE.BAS","CASECHK.BAS"].includes(name))throw Error("FIXTURE_SCOPE");
  this.start(name,"OPEN");
 }
 create(name){
  if(name!=="ARDPTEST.BAS")throw Error("FIXTURE_SCOPE");
  this.start(name,"NEW");
 }
 snapshot(){
  if(!this.name||this.failed||this.app)throw Error("NO_EDITOR");
  this.until(()=>this.ready());
  return this.cfg.exporter.snapshot(this.cpu,this.cfg.editor);
 }
 type(text){
  if(typeof text!=="string"||text.length<1||text.length>256||/[^\x20-\x7e\n]/.test(text))throw Error("ARGUMENT");
  if(this.snapshot().text.length+text.length>1024)throw Error("DOCUMENT_LIMIT");
  for(const c of text){
   const prev=this.cpu.mem[2806];this.press(c==="\n"?128:c.charCodeAt(0));
   this.until(()=>this.cpu.mem[2806]!==prev&&this.ready());
  }
  return this.snapshot();
 }
 compile(){
  const source=this.snapshot().text;let code;
  try{code=this.cfg.compiler.compile(source);}catch(e){throw Error("COMPILER_REJECTED");}
  if(!(code instanceof Uint8Array)||code.length>65536)throw Error("COMPILER_RESULT");
  return {code,bytes:code.length,sha256:hash(code),provenance:"sdk32-browser-crosscompiler"};
 }
 armTrace(args){
  if(!this.booted||this.failed||this.app)throw Error("SESSION_STATE");
  this.trace=new TraceRecorder(args);return {armed:true,target:this.trace.target,budget:this.trace.budget};
 }
 readTrace(){
  if(!this.trace)throw Error("TRACE_NOT_ARMED");
  return {provider:this.identity,generation:this.generation,...this.trace.snapshot()};
 }
 async run(){
  const compiled=this.compile();
  const image=this.cfg.fs.singleApp(this.cpu.disk,"APP.ATX",compiled.code);
  try{
   const trace=this.trace?.target==="preview"?this.trace:null;
   const Cpu=trace?class TracedCPU extends this.cfg.Cpu{step(){return trace.capture(this,()=>super.step());}}:this.cfg.Cpu;
   this.app=await this.cfg.preview.open({Cpu,rom:this.cfg.rom,image,mode:1,renderOk:this.cfg.renderOk,yieldNow:()=>Promise.resolve()});
   if(!this.mediaUnchanged())throw Error("IMAGE_CHANGED");
   const g=this.app.guest;
   if(g.mem[155]!==14||!g.textValid||g.graphics||g.textPending||g.unmodeledReads||g.unmodeledWrites)throw Error("NATIVE_PREVIEW");
   const rows=Array.from({length:34},(_,i)=>String.fromCharCode(...g.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd());
   return {provider:this.identity,generation:this.generation,provenance:"native-sdk32-guest-preview",mode:"text",rows};
  }catch(e){this.failed=true;throw e;}
 }
 async close(){
  if(this.app){try{await this.app.close();}finally{this.app=null;}}
  if(this.name){this.press(140);this.until(()=>this.idle());this.name=null;}
  if(!this.mediaUnchanged())throw Error("IMAGE_CHANGED");
 }
 mediaUnchanged(){return hash(this.cpu.disk)===DIGEST;}
}
module.exports={NativeIDE};
