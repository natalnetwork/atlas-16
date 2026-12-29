/* Pure functional raster exactness: bitmap, cursor edge/alpha, actual
 * 854x480 -> 1280x720 sampling, host elapsed observational. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Uint8ClampedArray,Array,Map,Math,Number});
for(const f of ["plus_core.js","text854_core.js","native_desktop_core.js"])vm.runInContext(fs.readFileSync(__dirname+"/"+f,"utf8"),ctx);
const api=ctx.AtlasDesktopRuntime,cpu=new api.AtlasDesktopCPU(true),original=api.render;
vm.runInContext(fs.readFileSync(__dirname+"/native_desktop_fast_raster.js","utf8"),ctx);
const f=new Uint16Array(8192),before=new Uint8ClampedArray(1280*720*4),after=new Uint8ClampedArray(before.length);
cpu.graphics=true;cpu.frontBase=0x40000;
let seed=0x12345678;
for(let i=0;i<427*480;i++){seed=(Math.imul(seed,1664525)+1013904223)|0;cpu.putWord(cpu.frontBase+i,seed>>>8)}
for(let i=0;i<16*8;i++)cpu.putWord(0xc0000+i,i%3===0?0xe3e3:i%3===1?0x00e3:0xe3ff);
let oldTime=0,newTime=0;
for(const [x,y,visible] of [[0,0,1],[850,477,1],[400,200,1],[0,0,0]]){
 cpu.cursorLive.set([x,y,0,0,visible,0]);
 let t=performance.now();original(cpu,f,before);oldTime+=performance.now()-t;
 t=performance.now();api.render(cpu,f,after);newTime+=performance.now()-t;
 assert.deepEqual(after,before);
}
cpu.graphics=false;original(cpu,f,before);api.render(cpu,f,after);assert.deepEqual(after,before);
console.log("PASS exact 4 x 921600 scaled pixels and TEXT fallback; old ms",oldTime.toFixed(1),"new ms",newTime.toFixed(1),"speedup",(oldTime/newTime).toFixed(2));
