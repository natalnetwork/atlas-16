/* Exact generated page scripts, real native guest, small download adapter.
 * The Python test independently validates the generated copy bytes. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
assert.match(html,/<button id="copyEditorImage" disabled/);
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const nodes=new Map(),downloads=[],urls=new Map();
for(const m of html.matchAll(/id="([^"]+)"/g)){const id=m[1];nodes.set(id,{style:{},classList:{toggle(){}},files:[],value:id==="speed"?"1000000":"",checked:false,disabled:false,textContent:"",addEventListener(){},focus(){},getContext(){return {createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}}}});}
const document={getElementById(id){assert(nodes.has(id),"unknown DOM id "+id);return nodes.get(id)},addEventListener(){},createElement(tag){assert.equal(tag,"a");return {click(){downloads.push({name:this.download,blob:urls.get(this.href)})}}}};
const window={addEventListener(){},devicePixelRatio:1,innerWidth:1920,innerHeight:1080};
const URL={createObjectURL(blob){const url="blob:"+urls.size;urls.set(url,blob);return url},revokeObjectURL(url){urls.delete(url)}};
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Uint8ClampedArray,Array,Map,Math,Number,Blob,URL,document,window,atob,requestAnimationFrame(){},setTimeout(){}});
for(const script of scripts)vm.runInContext(script,ctx);
const cpu=vm.runInContext("cpu",ctx),update=()=>vm.runInContext("update()",ctx);
const btn=nodes.get("copyEditorImage"),name=nodes.get("editorImageName"),replace=nodes.get("editorImageReplace"),status=nodes.get("editorImageStatus");
assert(btn.disabled);btn.onclick();assert.equal(downloads.length,0);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name){send("NEW "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
(async()=>{
 until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
 const original=cpu.disk.slice();start("TEST.BAS");
 const modern=process.argv[6]==="native-language";
 const lines=modern?['PRINT "HELLO ATLAS16"','FOR A=1 TO 3','PRINT A*2','NEXT A','EXIT A']:["PRINT 42"];
 for(const line of lines){for(const ch of line)key(ch.charCodeAt(0));key(128);}
 if(modern){const state=cpu.page(208+cpu.mem[2806]);
  assert.equal(String.fromCharCode(...state.slice(64,64+state[0])),'PRINT "HELLO ATLAS16"\nFOR A=1 TO 3\n  PRINT A*2\nNEXT A\nEXIT A\n');}
 update();assert(!btn.disabled);name.value="new.bas";btn.onclick();assert.equal(downloads.length,1);assert.equal(downloads[0].name,"atlas-edited.img");
 assert.match(status.textContent,/NEW.BAS/);assert.deepEqual(cpu.disk,original);
 fs.writeFileSync(process.argv[4],Buffer.from(await downloads[0].blob.arrayBuffer()),{flag:"wx"});
 key(141);assert(cpu.graphics);update();name.value="COUNT.BAS";btn.onclick();assert.equal(downloads.length,1);assert.match(status.textContent,/vorhanden/i);assert.deepEqual(cpu.disk,original);
 replace.checked=true;btn.onclick();assert.equal(downloads.length,2);assert.equal(replace.checked,false);
 fs.writeFileSync(process.argv[5],Buffer.from(await downloads[1].blob.arrayBuffer()),{flag:"wx"});
 name.value="../x.BAS";btn.onclick();assert.equal(downloads.length,2);assert.match(status.textContent,/name/i);
 vm.runInContext("appInput.push(65)",ctx);update();assert(btn.disabled);name.value="SAFE.BAS";btn.onclick();assert.equal(downloads.length,2);
 vm.runInContext("appInput=[]",ctx);close();update();assert(btn.disabled);btn.onclick();assert.equal(downloads.length,2);
 assert.deepEqual(cpu.disk,original);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
 console.log("PASS actual guest copy UI: new image, explicit replacement, invalid/queued/closed gates, original disk unchanged");
})().catch(err=>{console.error(err);process.exitCode=1;});
