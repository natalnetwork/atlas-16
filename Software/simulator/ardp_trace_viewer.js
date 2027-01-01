/* Read-only ARDP functional trace receipt viewer; no guest or network access. */
(function(root){
"use strict";
const integer=(v,lo,hi)=>Number.isSafeInteger(v)&&lo<=v&&v<=hi;
const fields=["pc","a","d","cycles","instruction_page","data_bank"];
const state=s=>s&&fields.every(k=>integer(s[k],0,k==="cycles"?Number.MAX_SAFE_INTEGER:k==="pc"?32767:65535));
const same=(a,b)=>fields.every(k=>a[k]===b[k]);
function validateTrace(receipt){
 if(!receipt||receipt.v!==1||receipt.ok!==true||receipt.provider!=="simulator-sdk32"||!integer(receipt.generation,1,0xffffffff))throw Error("Kein bestätigter SDK32-Gast-Trace");
 const t=receipt.result;
 if(!t||t.provenance!=="functional-sdk32-executed"||t.provider!==receipt.provider||t.generation!==receipt.generation||!["editor","preview"].includes(t.target)||typeof t.complete!=="boolean"||typeof t.trigger_hit!=="boolean"||!(t.trigger===null||integer(t.trigger,0,32767))||!Array.isArray(t.events)||t.events.length>64)throw Error("Ungültige Trace-Identität");
 if(!t.events.length){if(t.complete||t.trigger_hit)throw Error("Fehlende Trace-Ereignisse");return t;}
 if(!t.trigger_hit||(t.trigger!==null&&t.events[0]?.before?.pc!==t.trigger))throw Error("Trigger stimmt nicht");
 for(let i=0;i<t.events.length;i++){
  const e=t.events[i];
  if(!e||!state(e.before)||!state(e.after)||!integer(e.word,0,65535)||e.after.cycles!==e.before.cycles+1||typeof e.truncated!=="boolean"||!Array.isArray(e.memory)||e.memory.length>8)throw Error("Ungültiges Ereignis "+i);
  if(i&&!same(t.events[i-1].after,e.before))throw Error("Unterbrochene Trace-Folge");
  for(const m of e.memory)if(!m||!["read","write"].includes(m.op)||!integer(m.address,0,32767)||!integer(m.value,0,65535))throw Error("Ungültiger Buszugriff");
 }
 return t;
}
const hex=n=>"0x"+n.toString(16).toUpperCase().padStart(4,"0");
function install(doc,initial){
 const $=id=>doc.getElementById(id);
 let trace=null,index=0,timer=null;
 const stop=()=>{if(timer!==null){clearInterval(timer);timer=null;$("play").textContent="Abspielen";}};
 function draw(){
  if(!trace)return;
  const list=trace.events,e=list[index];$("where").textContent=list.length?String(index+1)+" / "+list.length:"Keine ausgeführten Ereignisse";
  $("provenance").textContent=trace.provider+" · Generation "+trace.generation+" · "+trace.target+" · "+(trace.complete?"vollständiges Fenster":"unvollständig");
  $("slider").max=String(Math.max(0,list.length-1));$("slider").value=String(index);
  $("trigger").textContent=trace.trigger===null?"Nächster Schritt":hex(trace.trigger)+(trace.trigger_hit?" · erreicht":" · ausstehend");
  for(const id of ["pc","instr","a","d","bank","cycles","bus"])$(id).textContent="–";
  $("buslist").replaceChildren();$("fetch").classList.toggle("hot",!!e);$("memory").classList.toggle("hot",!!e?.memory.length);$("arrow").classList.toggle("hot",!!e?.memory.length);
  if(!e)return;
  $("pc").textContent=hex(e.before.pc)+" → "+hex(e.after.pc);
  $("instr").textContent=hex(e.word)+" · "+e.word.toString(2).padStart(16,"0");
  $("a").textContent=hex(e.before.a)+" → "+hex(e.after.a);
  $("d").textContent=hex(e.before.d)+" → "+hex(e.after.d);
  $("bank").textContent=e.before.instruction_page+" / "+e.before.data_bank+" → "+e.after.instruction_page+" / "+e.after.data_bank;
  $("cycles").textContent=e.before.cycles.toLocaleString("de-DE")+" → "+e.after.cycles.toLocaleString("de-DE");
  $("bus").textContent=e.memory.length?e.memory.length+" beobachtete Zugriffe":"Kein beobachteter Buszugriff";
  for(const m of e.memory){const tr=doc.createElement("div");tr.className=m.op;tr.textContent=(m.op==="read"?"LESEN  ":"SCHREIBEN  ")+hex(m.address)+"  =  "+hex(m.value);$("buslist").append(tr);}
  if(e.truncated){const tr=doc.createElement("div");tr.textContent="Weitere Zugriffe ausgelassen (Aufnahmelimit).";$("buslist").append(tr);}
 }
 function load(receipt){stop();trace=validateTrace(receipt);index=0;$("error").textContent="";draw();}
 $("slider").oninput=()=>{stop();index=Number($("slider").value);draw();};
 $("prev").onclick=()=>{stop();index=Math.max(0,index-1);draw();};
 $("next").onclick=()=>{stop();index=Math.max(0,Math.min(trace.events.length-1,index+1));draw();};
 $("play").onclick=()=>{if(timer!==null){stop();return;}if(!trace?.events.length)return;index=0;draw();$("play").textContent="Pause";timer=setInterval(()=>{if(index>=trace.events.length-1){stop();return;}index++;draw();},450);};
 $("file").onchange=async()=>{
  const f=$("file").files[0];if(!f)return;
  try{if(f.size>65536)throw Error("Trace-Datei zu groß (max. 64 KiB)");load(JSON.parse(await f.text()));}
  catch(e){$("error").textContent=e.message;}
 };
 load(initial);
 return {load};
}
const api={validateTrace,install};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.ARDPTraceViewer=api;
})(typeof globalThis!=="undefined"?globalThis:this);
