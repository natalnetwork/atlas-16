"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {validateTrace}=require("./ardp_trace_viewer.js");
const captured=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const t=validateTrace(captured);
assert.equal(t.events.length,32);assert.equal(t.events[0].before.pc,20339);
assert.equal(t.events.reduce((a,e)=>a+e.memory.length,0),8);
for(const mutate of [
 q=>q.result.provenance="fpga",
 q=>q.result.events[0].word=65536,
 q=>q.result.events[0].after.cycles++,
 q=>q.result.events[1].before.pc++,
 q=>q.result.events[0].memory=[{op:"execute",address:0,value:0}],
 q=>q.result.events[0].memory=[{op:"read",address:32768,value:0}],
 q=>q.result.events=Array(65).fill(q.result.events[0]),
 q=>q.result.trigger_hit=false,
 q=>q.result.trigger=7,
]){const q=structuredClone(captured);mutate(q);assert.throws(()=>validateTrace(q))}
console.log("PASS exact native receipt and nine malformed/nonfunctional trace mutations");
const {install}=require("./ardp_trace_viewer.js");
const nodes=new Map();
function el(id){return {id,textContent:"",className:"",children:[],value:"",max:"",classList:{hot:false,toggle(k,b){this.hot=b}},replaceChildren(){this.children=[]},append(x){this.children.push(x)}}}
const doc={getElementById(id){if(!nodes.has(id))nodes.set(id,el(id));return nodes.get(id)},createElement(id){return el(id)}};
install(doc,captured);
assert.match(doc.getElementById("pc").textContent,/0x4F73/);
assert.equal(doc.getElementById("where").textContent,"1 / 32");
const idx=t.events.findIndex(e=>e.memory.length>0);assert(idx>=0);
doc.getElementById("slider").value=String(idx);doc.getElementById("slider").oninput();
assert.equal(doc.getElementById("memory").classList.hot,true);
assert.equal(doc.getElementById("buslist").children.length,t.events[idx].memory.length);
doc.getElementById("slider").value="31";doc.getElementById("slider").oninput();doc.getElementById("next").onclick();
assert.equal(doc.getElementById("where").textContent,"32 / 32");
doc.getElementById("prev").onclick();assert.equal(doc.getElementById("where").textContent,"31 / 32");
console.log("PASS offline viewer DOM fixture, PC/register/bus output and bounded navigation");
