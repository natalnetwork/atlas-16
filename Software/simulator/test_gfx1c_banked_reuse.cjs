/* Actual SDK32 HTML CPU, native mounted disk, real IRQ/timer and GUI.
 * Instrument device submission, never substitute app/renderer behavior. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8'),disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
 assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]),labels=JSON.parse(fs.readFileSync(process.argv[4]));
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
let blits=0,presents=0,compares=0,irqDuring=0;
const write=cpu.write.bind(cpu);
cpu.write=(a,v)=>{if((a&32767)===0x6209)blits++;if((a&32767)===0x6006)presents++;return write(a,v)};
function step(){const pc=cpu.pc,irq=cpu.irqEntries;if(cpu.instructionPage===3&&pc===labels.ATX3_FRAME_COMPARE[1])compares++;
 cpu.step();if(cpu.irqEntries!==irq&&pc>=24576)irqDuring++}
function until(p,max=35_000_000){for(let i=0;i<max;i++){step();if(p())return}throw Error('budget '+cpu.pc+' '+cpu.instructionPage+' '+cpu.mem[155]+' '+cpu.mem[188])}
const idle=()=>cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619];
const ready=()=>cpu.mem[155]===14&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay;
function press(k){const old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0)}
function type(t){for(const c of t){press(c.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending)}press(128)}
function command(t,status){let old=cpu.mem[187];type(t);until(()=>idle()&&cpu.mem[187]===old+1);assert.equal(cpu.mem[188],status,t)}
function launch(t){type(t);until(ready);assert(cpu.graphics);assert.equal(cpu.mem[3598],0)}
function key(k){const b=cpu.mem[2806];let n=cpu.cycles;press(k);until(()=>ready()&&cpu.mem[2806]!==b);return cpu.cycles-n}
function close(){press(140);until(()=>idle()&&!cpu.graphics&&cpu.mem[188]===69);assert.equal(cpu.mem[3590],0)}
function words(){return Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))}
function labelsText(){const f=cpu.page(210+cpu.mem[2806]),out=[];for(let i=0;i<f[0];i++){const p=4+8*i;if(f[p]===36)out.push(String.fromCharCode(...f.slice(260+f[p+6],260+f[p+6]+f[p+7])))}return out}
until(()=>cpu.textValid&&idle());command('MOUNT',6);command('FONT ATLAS.FNT',70);
launch('RUNGUI COUNTER.ATX');assert.equal(cpu.mem[9905],0);assert.equal(cpu.mem[3590],1);
assert.equal(labelsText().at(-1),'0');
const before=words(),base=cpu.frontBase,b0=blits,p0=presents,c0=compares;
const noops=[];
for(const k of [88,89,88]){noops.push(key(k));assert.equal(cpu.frontBase,base);assert.equal(blits,b0);assert.equal(presents,p0);assert.deepEqual(words(),before);assert.equal(cpu.mem[3590],1)}
assert.equal(compares,c0+3);assert.equal(cpu.mem[3598],0);
// A discarded receipt forces the same frame through normal renderer,
// giving a same-guest comparison under identical functional timing.
cpu.mem[3590]=0;const forced=key(88);assert.deepEqual(words(),before);
assert.notEqual(cpu.frontBase,base);assert(blits>b0&&presents>p0);assert.equal(compares,c0+3);
const afterForced=cpu.frontBase;
key(43);assert.equal(labelsText().at(-1),'1');assert.notEqual(cpu.frontBase,afterForced);assert(blits>b0&&presents>p0);
const changed=words();assert.notDeepEqual(changed,before);
let f=cpu.frontBase,b=blits,p=presents,c=compares;key(88);assert.equal(cpu.frontBase,f);assert.equal(blits,b);assert.equal(presents,p);assert.equal(compares,c+1);assert.deepEqual(words(),changed);
key(141);assert(!cpu.graphics);assert.equal(cpu.mem[3590],0);key(141);assert(cpu.graphics);assert.equal(labelsText().at(-1),'1');
close();
launch('RUNGUI EDIT.ATX');assert.equal(cpu.mem[9905],1);assert.equal(cpu.mem[3590],0);
c=compares;p=presents;key(130);assert.equal(compares,c);assert(presents>p);assert.equal(cpu.mem[3590],0);close();
launch('RUNGUI WRITER.ATX');assert.equal(cpu.mem[9905],2);const writerReuse=process.argv.includes('--writer-reuse');assert.equal(cpu.mem[3590],writerReuse?1:0);
c=compares;p=presents;key(130);assert.equal(compares,c+(writerReuse?1:0));assert(writerReuse?presents===p:presents>p);assert.equal(cpu.mem[3590],writerReuse?1:0);close();
launch('RUNGUI BUFFER.ATX');assert.equal(cpu.mem[9905],0);
c=compares;p=presents;key(130);assert(presents>p);assert.equal(compares,c+1);close();
command('BASIC FORDEMO.BAS',73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,5,5,0]);
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);assert(!cpu.textReject);
assert(cpu.irqEntries>0&&irqDuring>0);
console.log('PASS actual SDK32 CPU GUI no-op cycles',noops,'forced same frame',forced,'timer IRQs',cpu.irqEntries,'IRQ from overlay',irqDuring,'comparisons',compares,'blits',blits,'presents',presents,'cycles',cpu.cycles);
