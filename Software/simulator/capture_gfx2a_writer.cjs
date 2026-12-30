// Test-only capture of actual native ROM carets and both DDR surfaces.
// No simulated replacement renderer; no changes to guest state.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const [htmlPath,labelsPath,diskPath,out]=process.argv.slice(2);
const sha=(path)=>require('node:crypto').createHash('sha256').update(fs.readFileSync(path)).digest('hex');
assert.equal(sha(htmlPath),'fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c');
assert.equal(sha(labelsPath),'d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608');
assert.equal(sha(diskPath),'3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51');
const html=fs.readFileSync(htmlPath,'utf8'),labels=JSON.parse(fs.readFileSync(labelsPath));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
 assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);
cpu.load(JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]));
cpu.setDisk(new Uint8Array(fs.readFileSync(diskPath)));
fs.mkdirSync(out,{recursive:true});
const bases=[0x40000,0x80000],frames=[];
function surface(base){let buf=Buffer.alloc(409920);for(let i=0;i<204960;i++)buf.writeUInt16LE(cpu.word(base+i),i*2);return buf}
let pending=null,blits=0,presents=0;const w=cpu.write.bind(cpu);
cpu.write=(a,v)=>{if((a&32767)===0x6209)blits++;if((a&32767)===0x6006)presents++;return w(a,v)};
const step=cpu.step.bind(cpu);
cpu.step=()=>{
 if(cpu.pc===labels.AG_FILL[1]&&cpu.mem[3066]===labels.AG_CARET_DRAWN[1]&&cpu.mem[9905]===2){
  const target=cpu.mem[13721];assert(bases.includes(bases[target]));
  pending={target,rect:Array.from(cpu.mem.slice(13700,13704)),color:cpu.mem[13704],top:cpu.mem[3086],cols:cpu.mem[3090],rows:cpu.mem[3091],stride:cpu.mem[3095],plain:surface(bases[target])};
 }
 return step();
};
function until(p,max=35000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error('budget '+cpu.pc);}
const idle=()=>cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619];
const ready=()=>cpu.mem[155]===14&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay;
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0)}
function type(t){for(const c of t){press(c.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending)}press(128)}
function command(t,status){let old=cpu.mem[187];type(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t)}
function capture(name,oldCycles,oldBlits,oldPresents){
 assert(pending,'expected an actual native full render');assert.equal(cpu.frontBase,bases[pending.target]);
 const sel=cpu.mem[2806],s=cpu.page(208+sel),f=cpu.page(210+sel),font=cpu.page(213+cpu.mem[3001]);
 const id=frames.length;fs.writeFileSync(out+'/'+id+'.paper',pending.plain);
 fs.writeFileSync(out+'/'+id+'.front',surface(cpu.frontBase));fs.writeFileSync(out+'/'+id+'.back',surface(bases[1-pending.target]));
 delete pending.plain;
 frames.push({...pending,id,name,caret:s[1],frame:Array.from(f.slice(0,260+f[1])),font:Array.from(font.slice(0,2003)),fontBank:cpu.mem[3001],ascent:cpu.mem[3034],lineHeight:cpu.mem[3035],mode:cpu.mem[2805],identity:cpu.mem[9905],syntax:cpu.mem[9909],menu:cpu.mem[14460],quarantine:cpu.mem[13747],cycles:cpu.cycles-oldCycles,blits:blits-oldBlits,presents:presents-oldPresents});
 assert(frames[id].presents>0);pending=null;
}
function event(k,name){const b=cpu.mem[2806],n=cpu.cycles,l=blits,p=presents;press(k);until(()=>ready()&&cpu.mem[2806]!==b);capture(name,n,l,p)}
function launch(t){let n=cpu.cycles,l=blits,p=presents;type(t);until(ready);capture(t,n,l,p)}
until(()=>idle()&&cpu.textValid);command('MOUNT',6);command('FONT ATLAS.FNT',70);launch('RUNGUI WRITER.ATX');
event(65,'A');event(66,'AB');event(67,'ABC');event(130,'left');event(130,'left again');event(132,'right');event(134,'home');event(135,'end');
event(128,'newline');event(68,'second line');event(130,'second line left');event(130,'previous line');event(132,'next line');
press(140);until(()=>idle()&&!cpu.graphics&&cpu.mem[188]===69);
assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
fs.writeFileSync(out+'/frames.json',JSON.stringify(frames));console.log('PASS native full draws captured',frames.length);
