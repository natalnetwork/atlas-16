/* Paired actual native Writer renderer and acknowledged-front reuse.
 * No host rendering substitute. Compare complete guest-visible surfaces,
 * actual native app state, exact active font and actual submitted blits.
 */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const disk=new Uint8Array(fs.readFileSync(process.argv[4]));
function machine(path){
 const html=fs.readFileSync(path,'utf8'),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
  assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
 const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
 const counts={blits:0,presents:0};const w=cpu.write.bind(cpu);
 cpu.write=(a,v)=>{if((a&32767)===0x6209)counts.blits++;if((a&32767)===0x6006)counts.presents++;return w(a,v)};
 function until(p,max=35000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error('budget '+cpu.pc+' '+cpu.instructionPage+' '+cpu.mem[155]+' '+cpu.mem[188]);}
 const idle=()=>cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619];
 const ready=()=>cpu.mem[155]===14&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay;
 function press(k){const old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0)}
 function type(t){for(const c of t){press(c.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending)}press(128)}
 function command(t,status){let old=cpu.mem[187];type(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t)}
 function launch(t){type(t);until(ready)}
 function key(k){let b=cpu.mem[2806],n=cpu.cycles;press(k);until(()=>ready()&&cpu.mem[2806]!==b);return cpu.cycles-n}
 function click(x,y){
  for(const b of [0,1]){cpu.setPointer(x,y,b,true);const seq=cpu.mouseSeq;until(()=>((cpu.mem[14067]&0x3fff)===seq)||cpu.mem[155]!==14);}
  cpu.setPointer(x,y,0,true);
 }
 function changeFont(x){const old=cpu.mem[3001];click(x,40);until(()=>ready()&&cpu.mem[3001]!==old&&cpu.mem[14460]===0)}
 function close(){press(140);until(()=>idle()&&!cpu.graphics&&cpu.mem[188]===69)}
 const words=()=>Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i));
 function state(){const s=cpu.page(208+cpu.mem[2806]),f=cpu.page(210+cpu.mem[2806]);return {text:String.fromCharCode(...s.slice(64,64+s[0])),caret:s[1],frame:Array.from(f.slice(0,260+f[1])),font:Array.from(cpu.page(213+cpu.mem[3001]).slice(0,2003)),mode:cpu.mem[2805],identity:cpu.mem[9905],syntax:cpu.mem[9909],visible:cpu.graphics?words():null}}
 until(()=>idle()&&cpu.textValid);command('MOUNT',6);command('FONT ATLAS.FNT',70);
 return {cpu,counts,key,state,launch,changeFont,close,guest:()=>Array.from(cpu.page(208+cpu.mem[2806]).slice(0,2112))};
}
const old=machine(process.argv[2]),opt=machine(process.argv[3]);
const measurements=[],frames={};
function compare(){assert.deepEqual(opt.state(),old.state());assert.deepEqual(opt.guest(),old.guest());assert.equal(opt.cpu.instructionPage,old.cpu.instructionPage);}
function receipt(){assert.equal(opt.cpu.mem[3590],1,'Writer acknowledged frame must arm');assert.equal(opt.cpu.mem[3603],2,'receipt binds Writer renderer');assert.equal(opt.cpu.instructionPage,0);}
function bothLaunch(s){old.launch(s);opt.launch(s);compare();}
function repeat(k,label){
 const before=opt.state(),front=opt.cpu.frontBase,counts={...opt.counts},baseCounts={...old.counts};
 const a=old.key(k),b=opt.key(k);compare();assert.deepEqual(opt.state(),before,label);
 assert.equal(opt.cpu.frontBase,front);assert.deepEqual(opt.counts,counts);assert(old.counts.presents>baseCounts.presents);
 assert(b<a);receipt();const blits=[old.counts.blits-baseCounts.blits,opt.counts.blits-counts.blits];measurements.push({kind:'no-effect',label,key:k,baselineCycles:a,candidateCycles:b,baselineBlits:blits[0],candidateBlits:blits[1]});console.log('PERF',label,a,b,'blits',...blits);
}
function change(k){const p=opt.counts.presents,a=old.key(k),b=opt.key(k);compare();if(opt.cpu.graphics)assert(opt.counts.presents>p);receipt();measurements.push({kind:"changed",key:k,baselineCycles:a,candidateCycles:b});console.log("CHANGED",k,a,b);}
bothLaunch('RUNGUI WRITER.ATX');receipt();frames.empty=opt.state().frame;
repeat(130,'empty-left');repeat(129,'empty-backspace');repeat(139,'empty-delete');
change(65);change(66);change(128);change(67);repeat(132,'end-right');
change(130);change(134);repeat(134,'document-home');
// Exact font change paths must force a real publication before rearming.
for(const x of [370,460,298]){
 const p=opt.counts.presents;old.changeFont(x);opt.changeFont(x);compare();assert(opt.counts.presents>p);
 receipt();repeat(134,'after-font-home-'+x);
}
old.key(141);opt.key(141);compare();assert.equal(opt.cpu.mem[3590],0);
old.key(141);opt.key(141);compare();receipt();
old.close();opt.close();assert.equal(opt.cpu.mem[3590],0);
// Seeded real file view, same nonempty pixels and document across both.
bothLaunch('WOPEN LETTER.TXT');old.key(141);opt.key(141);compare();receipt();frames.seeded=opt.state().frame;
repeat(130,'seeded-left');repeat(134,'seeded-home');change(135);repeat(132,'seeded-end-right');
old.close();opt.close();
for(const name of ['EDIT','BUFFER']){
 bothLaunch('RUNGUI '+name+'.ATX');
 const p=opt.counts.presents;
 old.key(130);opt.key(130);compare();assert(opt.counts.presents>p,'other TEXTVIEW must redraw');
 old.close();opt.close();
}
for(const m of [old,opt]){assert.deepEqual(m.cpu.disk,disk);assert.equal(m.cpu.unmodeledReads,0);assert.equal(m.cpu.unmodeledWrites,0);}
if(process.argv[5])fs.writeFileSync(process.argv[5],JSON.stringify({schema:'atlas-writer-functional-v1',measurement:'functional guest cycles, not logical RTL clocks or board timings',measurements,frames},null,2)+'\n');
console.log('PASS paired actual Writer surfaces, same native state, font menu and mode/close, other views remain full redraw');
