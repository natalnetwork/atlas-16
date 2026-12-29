/* Observational performance using actual guest retired instruction count.
 * No host wall-clock/hardware speed claim; compare same input trace. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
function trace(htmlPath,diskPath){
 const html=fs.readFileSync(htmlPath,"utf8"),disk=new Uint8Array(fs.readFileSync(diskPath));
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
 for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(disk);
 function until(p,max=35000000){for(let i=0;i<max;i++){c.step();if(p())return;}throw Error("budget "+c.pc);}
 function idle(){return c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]}
 function ready(){return c.mem[155]===14&&c.graphics&&!c.textPending&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay}
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
 function command(t){let old=c.mem[187];for(const k of t){press(k.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);until(()=>idle()&&c.mem[187]===old+1)}
 until(()=>idle()&&c.textValid);command("MOUNT");command("FONT ATLAS.FNT");
 for(const k of "RUNGUI WRITER.ATX"){press(k.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);until(ready);
 const text="Atlas16: Hello World. A line of text for the writer.";
 let samples=[];
 for(const k of text){let start=c.cycles;press(k.charCodeAt(0));until(ready);samples.push(c.cycles-start);}
 const st=c.page(208+c.mem[2806]);assert.equal(String.fromCharCode(...st.slice(64,64+st[0])),text);
 return {total:samples.reduce((a,b)=>a+b,0),last:samples.at(-1),first:samples[0],sampleCount:samples.length};
}
const old=trace(process.argv[2],process.argv[3]),next=trace(process.argv[4],process.argv[5]);
assert(next.total<old.total,"candidate must improve same guest typing trace");
console.log(JSON.stringify({old,next,reductionPercent:(100*(old.total-next.total)/old.total).toFixed(1),speedup:(old.total/next.total).toFixed(2)}));
