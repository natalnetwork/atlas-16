/* Native SDK32 local IDE exercise; no browser DOM, no attached FPGA. */
"use strict";
const fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),assert=require("node:assert/strict"),path=require("node:path"),cp=require("node:child_process");
const {NativeIDE}=require("./atlas_ardp_adapter.js");
const html=fs.readFileSync(process.argv[2],"utf8"),disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
assert.equal(sha(Buffer.from(html)),"90749a4037bdc62a7be8fc3ee37c46a1f069380d8c727a54feaf7109cf690fbb");
assert.equal(sha(disk),"3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,DataView,setTimeout});
for(const i of [0,1,4,5,6])vm.runInContext(scripts[i],ctx);
for(const n of ["atlas_basic_app_compiler.js","atlas_basic_app_preview.js"]){
 const source=fs.readFileSync(path.join(__dirname,n),"utf8");assert(html.includes(source));vm.runInContext(source,ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const editor=vm.runInContext("EDITOR_CODE",ctx),exporter=vm.runInContext("AtlasNativeEditorExport",ctx);
const cfg={Cpu:ctx.AtlasDesktopRuntime.AtlasDesktopCPU,rom,disk,editor,exporter,compiler:ctx.AtlasBasicAppCompiler,preview:ctx.AtlasBasicAppPreview,fs:ctx.AtlasFSCopy,renderOk:20339};
const root=path.resolve(__dirname,"../..");
function independent(text){
 return cp.execFileSync("python",["-c","import sys,hashlib;sys.path.insert(0,sys.argv[1]);from atlas_basic_app import compile_app;print(hashlib.sha256(compile_app(sys.stdin.read())).hexdigest())",path.join(root,"Software/sdk")],{input:text}).toString().trim();
}
(async()=>{
 // Independently execute the exact shipped CPU/guest keyboard sequence.
 const direct=new cfg.Cpu(true);direct.load(rom);direct.setDisk(disk);
 const wait=pred=>{for(let i=0;i<35000000;i++){if(pred())return;direct.step();}throw Error("direct budget");};
 const idle=()=>direct.textValid&&direct.mem[155]===1&&!direct.mem[146]&&!direct.textPending&&!direct.mem[13619]&&!direct.modeDelay&&!direct.vgaDelay;
 const key=k=>{const prev=direct.mem[24];direct.keyboard=k;wait(()=>direct.mem[156]!==prev);direct.keyboard=0;wait(()=>direct.mem[23]===0&&!direct.mem[146]&&!direct.textPending);};
 const command=t=>{for(const c of t)key(c.charCodeAt(0));key(128);};
 wait(idle);command("MOUNT");wait(idle);command("FONT ATLAS.FNT");wait(idle);
 const directSteps=[],baseStep=direct.step;
 direct.step=function(){const before={pc:this.pc,a:this.a,d:this.d,cycles:this.cycles};const word=baseStep.call(this);if(directSteps.length<16)directSteps.push({before,word,after:{pc:this.pc,a:this.a,d:this.d,cycles:this.cycles}});return word;};
 command("OPEN CYCLE.BAS");wait(()=>exporter.ready(direct));delete direct.step;
 const a=new NativeIDE(cfg);a.boot();
 assert.throws(()=>a.open("../CYCLE.BAS"),/SCOPE/);assert.throws(()=>a.create("MYREAL.BAS"),/SCOPE/);
 a.armTrace({target:"editor",budget:16});a.open("CYCLE.BAS");const s=a.snapshot();const trace=a.readTrace();assert.equal(trace.events.length,16);assert.equal(trace.provenance,"functional-sdk32-executed");assert.equal(trace.target,"editor");assert(trace.events.every((e,i)=>e.after.cycles===e.before.cycles+1&&Number.isInteger(e.word)&&(!i||e.before.cycles===trace.events[i-1].after.cycles)));assert.deepEqual(a.readTrace(),trace);
 const project=x=>({pc:x.pc,a:x.a,d:x.d,cycles:x.cycles});
 assert.deepEqual(trace.events.map(e=>({before:project(e.before),word:e.word,after:project(e.after)})),directSteps);
 assert(trace.events.some(e=>e.memory.length>0));assert.equal(a.cpu.cycles,direct.cycles);assert.deepEqual(s,exporter.snapshot(direct,editor));console.log("PASS equal direct vs adapter guest cycles="+direct.cycles);assert.equal(s.text,fs.readFileSync(path.join(root,"Software/sdk/CYCLE.BAS"),"utf8"));
 const c=a.compile();assert.equal(c.sha256,independent(s.text));
 a.armTrace({target:"preview",pc:20339,budget:16});const r=await a.run();const pt=a.readTrace();assert.equal(pt.events.length,16);assert.equal(pt.events[0].before.pc,20339);assert.equal(pt.target,"preview");assert(r.rows.some(x=>x.includes("58")));assert.equal(r.provenance,"native-sdk32-guest-preview");
 await a.close();a.armTrace({target:"editor",pc:32767,budget:1});const empty=a.readTrace();assert(!empty.trigger_hit&&!empty.complete&&empty.events.length===0);a.create("ARDPTEST.BAS");
 a.type("APP TEXT\nDIM N\nON START\nN=42\nENDON\nDRAW TEXT\nLABEL 0,0,N\nENDDRAW");
 const n=a.snapshot();assert(n.text.includes("N=42"));assert.equal(a.compile().sha256,independent(n.text));
 const q=await a.run();assert(q.rows.some(x=>x.includes("42")));await a.close();assert(a.mediaUnchanged());
 assert.deepEqual(a.cpu.disk,disk);assert.equal(a.cpu.unmodeledReads,0);assert.equal(a.cpu.unmodeledWrites,0);
 console.log("PASS native SDK32 actual editor open/new/type, exact crosscompiler vs Python, genuine preview outputs 58/42, untouched image; no DOM/network/device");
})().catch(e=>{console.error(e);process.exitCode=1});
