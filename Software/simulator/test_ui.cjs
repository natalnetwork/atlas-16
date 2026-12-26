const vm=require('vm'),fs=require('fs'),assert=require('assert');
class El {
 constructor(tag,id=''){this.tag=tag;this.id=id;this.children=[];this.dataset={};this.listeners={};this.value=id==='demo'?'video':id==='speed'?'100000':id==='memAddr'?'0':'';this.checked=false;this.disabled=false;this.textContent='';this.className='';this.files=[]}
 getContext(){return {createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),putImageData:img=>{this.image=img}}}
 append(el){this.children.push(el)}replaceChildren(){this.children=[]}addEventListener(k,fn){this.listeners[k]=fn}click(){this.onclick?.()}setPointerCapture(){}
}
const els=new Map(), keys=[130,131,132,133,32,128].map(k=>{let e=new El('button');e.dataset.key=String(k);return e});
const document={getElementById:id=>{if(!els.has(id))els.set(id,new El(id==='screen'?'canvas':'div',id));return els.get(id)},createElement:t=>new El(t),querySelectorAll:s=>s==='[data-key]'?keys:[]};
const ctx=vm.createContext({document,window:{addEventListener(){}},Uint16Array,Uint8ClampedArray,assert,console,performance:{now:()=>0},requestAnimationFrame:()=>1,cancelAnimationFrame:()=>{}});
const html=fs.readFileSync('Atlas-16-Classic-Runtime-0.1.html','utf8'),scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(let s of scripts)vm.runInContext(s,ctx);
vm.runInContext(String.raw`
assert(cpu.rom.length>0);assert($('status').textContent.includes('Assembly erfolgreich'));
$('step').click();assert.equal(cpu.cycles,1);$('step100').click();assert.equal(cpu.cycles,101);
$('reset').click();assert.equal(cpu.pc,0);assert.equal(cpu.cycles,0);
$('demo').value='math';$('example').click();$('step100').click();assert.equal(cpu.read(0),42);
$('memAddr').value='0';$('memEdit').value='99';$('writeMem').click();assert.equal(cpu.read(0),99);
$('reset').click();assert.equal(cpu.read(0),99);$('cold').click();assert.equal(cpu.read(0),0);
$('bp').value='2';$('setbp').click();$('step100').click();assert.equal(cpu.pc,2);
$('clearbp').click();$('run').click();assert(running);loop(1);assert(cpu.read(0)===42);$('pause').click();assert(!running);
$('demo').value='video';$('example').click();tick(125000);update();assert.equal(cpu.read(0x4001),0xaaaa);assert.equal(cpu.read(0x5fff),0xaaaa);
can.listeners.keydown({key:'Z',code:'KeyZ',preventDefault(){}});tick(40);assert.equal(cpu.read(0),90);
can.listeners.keyup({key:'Z',code:'KeyZ',preventDefault(){}});tick(40);assert.equal(cpu.read(0),0);
assert($('memTable').children.length===16);assert($('romTable').children.length>0);
$('invert').checked=true;$('invert').onchange();assert(can.image.data[0]===238);
console.log('PASS UI initialization, demos, step/run/pause, breakpoint, edit RAM, reset modes, screen, KBD and invert.');
`,ctx);
