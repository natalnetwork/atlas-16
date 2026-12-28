/* Exact delivered HTML: real native AtlasOS text-driver and fixed-cell device. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const full=process.argv.includes('--fullscreen');const html=fs.readFileSync(path.join(__dirname,full?'Atlas-16-OS-Runtime-0.5.1.html':'Atlas-16-OS-Runtime-0.5.html'),'utf8');
const elements={};let scheduled=null,lastPixels=null,paintCount=0;
for(const name of ['run','step','reset','mode','screen','speed','rate','command','send','error','modeStatus','boot','shell','result','commands','fs','pc','regs','steps','irq','diskname','disk','demo','atx','terminalPanel','fullscreen','pixelScale'])elements[name]={textContent:'',value:'',disabled:false,style:{},classList:{toggle(){}},addEventListener(){},focus(){},getContext(){return {createImageData(w,h){assert.equal(w,854);assert.equal(h,480);return {data:new Uint8ClampedArray(w*h*4)}},putImageData(p){lastPixels=p.data.slice();paintCount++}}}};
elements.mode.value='plus';elements.speed.value='500000';
const context=vm.createContext({document:{getElementById:id=>elements[id],addEventListener(){}},window:{innerWidth:1920,innerHeight:1080,devicePixelRatio:1,addEventListener(){}},Uint8Array,Uint16Array,Uint8ClampedArray,Map,atob,console,requestAnimationFrame:cb=>{scheduled=cb}});
for(const [,script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(script,context);
let time=0;function cpu(){return vm.runInContext('cpu',context);}
function until(pred){for(let i=0;i<5000;i++){time+=16;scheduled(time);assert.equal(elements.error.textContent,'');if(pred())return;}throw Error('text UI frame budget');}
function row(n){return String.fromCharCode(...cpu().textFront.slice(n*106,(n+1)*106).map(w=>w&255));}
function lineAt(rowNum,col,text){assert.equal(row(rowNum).slice(col,col+text.length),text);}
function anyLine(text){assert.ok(Array.from({length:34},(_,i)=>row(i)).some(s=>s.includes(text)),text);}
function cmd(text,count,result){let old=cpu().textPublishes;elements.command.value=text;elements.send.onclick();until(()=>+elements.commands.textContent===count&&elements.shell.textContent==='Bereit'&&cpu().textPublishes>old&&!cpu().textPending&&!cpu().mem[13619]);assert.equal(elements.result.textContent,String(result));}
elements.run.onclick();until(()=>cpu().textValid&&elements.shell.textContent==='Bereit');lineAt(0,0,'ATLAS16');lineAt(1,0,'ATLAS> ');
cmd('MOUNT',1,6);anyLine('MOUNT OK');
cmd('DIR',2,16);lineAt(0,0,'A.TXT');lineAt(0,26,'API.ATX');lineAt(0,52,'COUNT.ATX');lineAt(0,78,'F000');lineAt(4,78,'HELLO.ATX');lineAt(5,0,'ATLAS> ');
cmd('RUN API.ATX',3,19);assert.equal(cpu().mem[9218],42);assert.equal(elements.atx.textContent,'HALT · 0x002A');anyLine('HELLO ATLAS16');anyLine('RUN OK 0x002A');
assert.equal(cpu().unmodeledWrites,0);assert.equal(cpu().textReject,false);assert.ok(paintCount>5);assert.ok(cpu().irqReturns>0);
const output=process.argv.slice(2).find(a=>a!=='--fullscreen');if(output)fs.writeFileSync(output,lastPixels);
console.log('PASS exact HTML '+(full?'0.5.1':'0.5')+' native AtlasOS boot, MOUNT/DIR four columns, RUN AtlasPython 42, true text plane and RGB332 pixels');
