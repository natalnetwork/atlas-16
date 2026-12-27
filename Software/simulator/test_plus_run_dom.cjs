/* Run the exact delivered HTML scripts in a deterministic DOM harness. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const html=fs.readFileSync(path.join(__dirname,"Atlas-16-OS-Runtime-0.3.html"),"utf8");
const elements={};let scheduled=null,paintCount=0;
for(const name of ["run","step","reset","mode","screen","speed","rate","command","send","error","modeStatus","boot","shell","result","commands","fs","pc","regs","steps","irq","diskname","disk","demo","atx"]){
 elements[name]={textContent:"",value:"",disabled:false,focus(){},getContext(){return {
  createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){paintCount++}
 }}};}
elements.mode.value="plus";elements.speed.value="500000";
const context=vm.createContext({document:{getElementById:id=>elements[id]},Uint8Array,Uint16Array,Uint8ClampedArray,Map,atob,console,requestAnimationFrame:cb=>{scheduled=cb}});
for(const [,script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(script,context);
let time=0;function until(predicate){for(let i=0;i<5000;i++){time+=16;scheduled(time);assert.equal(elements.error.textContent,"");if(predicate())return;}throw Error("UI frame budget");}
function cmd(text,count,result){elements.command.value=text;elements.send.onclick();until(()=>+elements.commands.textContent===count&&elements.shell.textContent==="Bereit");assert.equal(elements.result.textContent,String(result));}
function actual(){return vm.runInContext("cpu",context);}
function screenText(row,col,text){const cpu=actual();for(let i=0;i<text.length;i++)for(let y=0;y<8;y++)assert.equal(cpu.screenWord((32+row*8+y)*32+col+i),cpu.mem[6144+(text.charCodeAt(i)-32)*8+y],row+":"+col+":"+text);}
elements.run.onclick();until(()=>elements.shell.textContent==="Bereit");
cmd("MOUNT",1,6);cmd("RUN HELLO.ATX",2,19);
assert.equal(actual().mem[9218],42);assert.equal(elements.atx.textContent,"HALT · 0x002A");
screenText(3,0,"HELLO FROM ATLAS-16!");screenText(5,0,"RUN OK 0x002A");
cmd("RUN COUNT.ATX",3,19);assert.equal(actual().mem[9218],0);
screenText(7,0,"5 4 3 2 1 ");screenText(9,0,"RUN OK 0x0000");
cmd("RUN A.TXT",4,20);screenText(11,0,"ATX FORMAT");assert.equal(actual().mem[9219],0);
cmd("TYPE A.TXT",5,7);screenText(13,0,"Hello from native Atlas OS!");
cmd("HELP",6,1);screenText(16,0,"VERSION MOUNT TYPE DIR MORE RUN");
assert.ok(actual().irqReturns>0&&paintCount>10);
elements.mode.value="classic";elements.mode.onchange();elements.run.onclick();until(()=>elements.shell.textContent==="Bereit");
cmd("RUN HELLO.ATX",1,10);cmd("MOUNT",2,8);
assert.equal(elements.atx.textContent,"—");
console.log("PASS exact HTML 0.3 embedded real ROM, both native programs, pixels, invalid file, Classic fallback");
