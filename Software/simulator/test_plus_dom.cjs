/* Deterministic UI smoke test, no browser/timing claims. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const html=fs.readFileSync(path.join(__dirname,"Atlas-16-OS-Runtime-0.2.html"),"utf8");
const elements={};let scheduled=null,paintCount=0;
for(const name of ["run","step","reset","mode","screen","speed","rate","command","send","error","modeStatus","boot","shell","result","commands","fs","pc","regs","steps","irq","diskname","disk","demo"]){
 elements[name]={textContent:"",value:"",disabled:false,focus(){},getContext(){return {
  createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){paintCount++}
 }}};
}
elements.mode.value="plus";elements.speed.value="500000";
const context=vm.createContext({document:{getElementById:id=>elements[id]},Uint8Array,Uint16Array,Uint8ClampedArray,Map,atob,console,requestAnimationFrame:cb=>{scheduled=cb}});
for(const [,script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(script,context);
let time=0;
function until(predicate){for(let i=0;i<5000;i++){time+=16;scheduled(time);assert.equal(elements.error.textContent,"");if(predicate())return;}throw Error("UI frame budget");}
elements.run.onclick();until(()=>elements.shell.textContent==="Bereit");
assert.equal(elements.boot.textContent,"0x1601");
function cmd(text,count,result){elements.command.value=text;elements.send.onclick();until(()=>+elements.commands.textContent===count&&elements.shell.textContent==="Bereit");assert.equal(elements.result.textContent,String(result));}
cmd("MOUNT",1,6);cmd("TYPE A.TXT",2,7);cmd("DIR",3,16);cmd("MORE",4,16);
assert.ok(paintCount>10);elements.run.onclick();assert.equal(elements.run.textContent,"Start");
elements.mode.value="classic";elements.mode.onchange();elements.run.onclick();until(()=>elements.shell.textContent==="Bereit");
assert.equal(elements.boot.textContent,"0x1602");cmd("MOUNT",1,8);
assert.equal(elements.error.textContent,"");
console.log("PASS deterministic offline DOM/actual ROM UI smoke in both modes");
