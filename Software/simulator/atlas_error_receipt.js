/* ERR2a, opt-in trusted functional-host diagnostic receipt.
 * No guest RAM writes, MMIO, native ABI, or authority to recover a device.
 * The packer pins the complete ROM, label table, and reviewed status sites.
 * This class trusts the emulator's instruction retirement and host lifetime;
 * it cannot authenticate arbitrary edits made by a hostile JS host. */
(function(root){
"use strict";
function wrap(Base,profile){
 const hooks=profile.hooks,sites=new Map(profile.sites.map(s=>[(s.page===null?"C":s.page)+":"+s.pc,s]));
 const basic=profile.basic,terminal=profile.terminal;
 const states=new WeakMap();
 const fresh=()=>({active:null,proof:null,pending:null,retired:false,inStep:false,loaded:false});
 const invalidate=s=>{s.active=null;s.proof=null;s.pending=null;};
 const rotate=s=>{if(s){invalidate(s);s.inStep=false;}};
 const tuple=c=>Array.from(c.mem.slice(9990,9994));
 const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
 const detailMatches=(a,m)=>a.every((x,i)=>m[9990+i]===x);
 const page=c=>c.pc<24576?null:c.instructionPage;
 const key=c=>(page(c)===null?"C":page(c))+":"+c.pc;
 const next=n=>(n+1)&65535;
 const loopAt=(c,pc)=>c.pc===pc||c.pc===pc+1||!!c.saved&&(c.saved.pc===pc||c.saved.pc===pc+1);
 function record(s,d,extra,guard){
  const receipt=Object.freeze({code:d.code,kind:d.kind,certainty:d.certainty,problem:d.problem,recovery:d.recovery,data:d.data,
   terminal:extra.terminal,domain:d.domain??null,raw:extra.raw??null,page:extra.page??null,pc:extra.pc??null,line:extra.line??null});
  s.proof={receipt,guard};s.active=null;s.pending=null;
 }
 function current(c,s){
  if(!s||s.retired||!s.proof)return null;
  if(!s.proof.guard(c)){s.proof=null;return null;}
  return s.proof.receipt;
 }
 function finalize(c,s){
  const a=s.active,m=c.mem;
  if(!a||!a.done)return;
  if(a.badBoundary||m[187]!==next(a.start)||m[155]!==1){s.active=null;return;}
  // The actual shell publishes its response count before the console's
  // final frame commit. Wait for the next genuine drained idle boundary.
  if(m[146]||c.textPending||m[13619]||c.modeDelay||c.vgaDelay||c.storageBusy||c.storageDone)return;
  s.active=null;
  const w=a.writer;
  if(!w||a.badWriter||m[188]!==w.raw){
   const count=m[187],raw=m[188];
   record(s,terminal.unknown,{terminal:"response"},x=>x.mem[155]===1&&x.mem[187]===count&&x.mem[188]===raw);return;
  }
  let d=w.site.diagnostic,line=null,detail=null;
  if(w.site.tag==="SB_ERROR"||w.site.tag==="SB_SUCCESS"){
   const valid=!a.badDetail&&a.detail.length===4&&equal(a.detail,tuple(c))&&w.detail&&equal(a.detail,w.detail);
   const v=a.detail;
   if(w.site.tag==="SB_ERROR"&&valid&&v[1]===0&&v[2]===0&&v[3]<=256&&basic[v[0]]&&["error","cancelled"].includes(basic[v[0]].kind)){
    d=basic[v[0]];line=v[3]||null;detail=v.slice();
   }else if(w.site.tag==="SB_SUCCESS"){
    if(!valid||v[0]!==1||v[3]!==0)d=terminal.unknown;
    else detail=v.slice();
   }
  }
  const count=m[187],raw=w.raw;
  record(s,d,{terminal:"response",raw:d===terminal.unknown?null:d.raw,page:w.site.page,pc:w.site.pc,line},
    x=>x.mem[155]===1&&x.mem[187]===count&&x.mem[188]===raw&&(!detail||detailMatches(detail,x.mem)));
 }
 function before(c,s,p){
  if(s.proof&&!s.proof.guard(c))s.proof=null;
  if(p===hooks.SHELL_DISPATCH){
   invalidate(s);
   const m=c.mem;
   if(m[155]===1&&m[24]===m[156]&&[128,10,13].includes(m[25])&&!m[146]&&!c.textPending)
    s.active={start:m[187],writer:null,badWriter:false,badDetail:false,detail:[],done:false,badBoundary:false,output:false};
  }else if(p===hooks.SHELL_INIT){invalidate(s);}
  else if(p===hooks.SHELL_APP_BEGIN||p===hooks.SHELL_APP_RESTORE){
   s.proof=null;
   if(s.active){if(s.active.writer)s.active.badWriter=true;s.active.writer=null;s.active.detail=[];s.active.badDetail=false;}
  }else if(p===hooks.SB_EXEC_RETURN){if(s.active){s.active.detail=[];s.active.badDetail=false;}}
  else if(p===hooks.SHELL_OUTPUT_DONE){
   if(s.active){
    if(s.active.output||c.mem[155]!==2||c.mem[187]!==s.active.start)s.active.badBoundary=true;
    s.active.output=true;
   }
  }else if(p===hooks.FAIL||p===hooks.DOS_OWNER_TRAP||p===hooks.DOS1D_FATAL||p===hooks.SHELL_APP_QUARANTINE){
   // A previous response may have succeeded. These are native terminal
   // transitions, not another completed shell event.
   invalidate(s);
   s.pending=p===hooks.FAIL?"boot":p===hooks.DOS_OWNER_TRAP?"owner":p===hooks.DOS1D_FATAL?"gate":"quarantine";
  }
 }
 function after(c,s,p){
  if(s.retired)return;
  if(p===hooks.KEY_POLL){
   if(s.pending==="quarantine"&&c.mem[155]===15){
    record(s,terminal.quarantine,{terminal:"quarantine",page:null,pc:hooks.SHELL_APP_QUARANTINE},
      x=>x.mem[155]===15);return;
   }
   finalize(c,s);
  }
  for(const [name,loop] of [["boot",hooks.IDLE],["owner",hooks.DOS_OWNER_STOP],["gate",hooks.DOS1D_TRAP]]){
   // Retire actual jump back into its fixed native loop. Merely reaching
   // the entry or reading a previous status cannot mint a terminal receipt.
   if(s.pending===name&&p===loop+1&&loopAt(c,loop)&&(name!=="boot"||c.mem[16]===5887)){
    record(s,terminal[name],{terminal:"fail-stop",page:null,pc:loop},
      x=>loopAt(x,loop)&&(name!=="boot"||x.mem[16]===5887));return;
   }
  }
 }
 const beforeHooks=new Set([hooks.SHELL_DISPATCH,hooks.SHELL_INIT,hooks.SHELL_APP_BEGIN,hooks.SHELL_APP_RESTORE,
   hooks.SB_EXEC_RETURN,hooks.SHELL_OUTPUT_DONE,hooks.FAIL,hooks.DOS_OWNER_TRAP,hooks.DOS1D_FATAL,hooks.SHELL_APP_QUARANTINE]);
 return class AtlasDiagnosticCPU extends Base{
  constructor(...args){super(...args);states.set(this,fresh());}
  reset(){rotate(states.get(this));return super.reset();}
  load(words){const s=states.get(this);rotate(s);if(s)s.loaded=false;const r=super.load(words);if(s)s.loaded=true;return r;}
  setDisk(bytes){rotate(states.get(this));return super.setDisk(bytes);}
  retireDiagnosticSession(){const s=states.get(this);rotate(s);if(s)s.retired=true;}
  currentDiagnosticReceipt(){return current(this,states.get(this));}
  isDiagnosticReceiptCurrent(receipt){return !!receipt&&receipt===this.currentDiagnosticReceipt();}
  write(address,value){
   const r=super.write(address,value),s=states.get(this),addr=address&32767;
   if(!s||s.retired||!s.loaded)return r;
   if(addr!==187&&addr!==188&&(addr<9990||addr>9993))return r;
   if(!s.inStep){invalidate(s);return r;}
   const a=s.active;if(!a){s.proof=null;return r;}
   if(addr===187){
    if(this.pc!==hooks.SHELL_OUTPUT_DONE+5||page(this)!==null||!a.output||a.done||this.mem[187]!==next(a.start))
     a.badBoundary=true;
    else a.done=true;
   }else if(addr===188){
    const site=sites.get(key(this)),raw=value&65535;
    if(!site||site.raw!==raw||this.mem[188]!==raw||a.writer!==null||a.output)a.badWriter=true;
    else a.writer={site,raw,detail:a.detail.length===4?tuple(this):null};
   }else{
    const index=addr-9990;
    if(page(this)!==1||this.pc!==profile.detailPCs[index]||index!==a.detail.length||a.writer!==null||a.output||this.mem[addr]!== (value&65535))
     a.badDetail=true;
    else a.detail.push(value&65535);
   }
   return r;
  }
  step(){
   const s=states.get(this);
   if(!s||s.retired||!s.loaded)return super.step();
   const p=this.pc,pg=page(this),a=s.active;
   // Check live candidate/receipt against the bounded committed fields,
   // even when a temporary change is restored before the next accessor.
   if(s.proof&&!s.proof.guard(this))s.proof=null;
   if(a){
    if(a.writer&&this.mem[188]!==a.writer.raw)a.badWriter=true;
    if(a.detail.length===4&&!detailMatches(a.detail,this.mem))a.badDetail=true;
   }
   // Profile hook labels are common except the explicitly reviewed
   // BASIC commit entry on page 1. Do not equate different page PCs.
   if((pg===null||p===hooks.SB_EXEC_RETURN&&pg===1)&&beforeHooks.has(p))before(this,s,p);
   s.inStep=true;
   let r;
   try{r=super.step();}catch(e){invalidate(s);throw e;}finally{s.inStep=false;}
   if(pg===null&&(p===hooks.KEY_POLL||p===hooks.IDLE+1||p===hooks.DOS_OWNER_STOP+1||p===hooks.DOS1D_TRAP+1))after(this,s,p);
   return r;
  }
 };
}
root.AtlasErrorReceiptAPI={wrap};
})(globalThis);
