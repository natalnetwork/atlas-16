/* Exact generated page scripts with a small DOM/download adapter.
 * Functional guest and real click handler; not layout or browser DOM proof. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
assert.match(html,/<button id="exportEditor" disabled/);
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const nodes=new Map(),downloads=[],urls=new Map();
for(const m of html.matchAll(/id="([^"]+)"/g)){const id=m[1];nodes.set(id,{style:{},classList:{toggle(){}},files:[],value:id==="speed"?"1000000":"",disabled:false,textContent:"",addEventListener(){},focus(){},getContext(){return {createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}}}});}
const document={getElementById(id){assert(nodes.has(id),"unknown DOM id "+id);return nodes.get(id)},addEventListener(){},createElement(tag){assert.equal(tag,"a");return {click(){downloads.push({name:this.download,blob:urls.get(this.href)})}}}};
const window={addEventListener(){},devicePixelRatio:1,innerWidth:1920,innerHeight:1080};
const URL={createObjectURL(blob){const url="blob:"+urls.size;urls.set(url,blob);return url},revokeObjectURL(url){urls.delete(url)}};
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Uint8ClampedArray,Array,Map,Math,Number,Blob,URL,document,window,atob,requestAnimationFrame(){},setTimeout(){}});
for(const script of scripts)vm.runInContext(script,ctx);
const cpu=vm.runInContext("cpu",ctx),update=()=>vm.runInContext("update()",ctx);
const btn=nodes.get("exportEditor");assert(btn.disabled);btn.onclick();assert.equal(downloads.length,0);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name){send("NEW "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
(async()=>{
 until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
 start("TEST.BAS");for(const ch of "PRINT 42")key(ch.charCodeAt(0));key(128);
 update();assert.equal(btn.disabled,false);btn.onclick();assert.equal(downloads.length,1);
 assert.equal(downloads[0].name,"atlas-edit.bas");assert.equal(await downloads[0].blob.text(),"PRINT 42\n");
 if(process.argv[3])fs.writeFileSync(process.argv[3],await downloads[0].blob.text(),{flag:"wx"});
 key(141);update();assert.equal(btn.disabled,false);btn.onclick();assert.equal(downloads.length,2);
 assert.equal(await downloads[1].blob.text(),"PRINT 42\n");
 // Live pending app input must not export a stale document.
 vm.runInContext("appInput.push(65)",ctx);update();assert(btn.disabled);btn.onclick();assert.equal(downloads.length,2);
 vm.runInContext("appInput=[]",ctx);close();update();assert(btn.disabled);btn.onclick();assert.equal(downloads.length,2);
  if(process.argv[4]){
  start("MYAPP.BAS");
  for(const ch of 'APP TEXT\nDRAW TEXT\nLABEL 0,0,42\nENDDRAW\n')key(ch==="\n"?128:ch.charCodeAt(0));
  update();assert(!btn.disabled);btn.onclick();assert.equal(downloads.length,3);
  const out=await downloads[2].blob.text();
  assert.equal(out,"APP TEXT\nDRAW TEXT\n  LABEL 0,0,42\nENDDRAW\n");
  fs.writeFileSync(process.argv[4],out,{flag:"wx"});close();
 }
 if(process.argv[5]==="open"){
  send("OPEN COUNT.BAS");until(()=>cpu.mem[155]===14&&!cpu.textPending);update();assert(!btn.disabled);btn.onclick();
  const out=await downloads[3].blob.text();assert(out.includes("WHILE")&&out.includes("PRINT"));
  const doc=cpu.page(208+cpu.mem[2806]);assert.equal(out,String.fromCharCode(...doc.slice(64,64+doc[0])));
  key(141);update();btn.onclick();assert.equal(await downloads[4].blob.text(),out);
  close();
 }
assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
 console.log("PASS exact generated UI export button, download bytes from real guest TEXT/GUI, stale input and closed-app gate");
})().catch(err=>{console.error(err);process.exitCode=1;});
