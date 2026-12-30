/* Real extracted SDK/native guest launch, event, font, close and exhaustion.
 * No private media lease supplied; no public file syscall. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8'),disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
 assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(disk);
function until(p,max=35000000){for(let i=0;i<max;i++){c.step();if(p())return;}throw Error('budget '+c.pc+' '+c.instructionPage+' '+c.mem[155]+' '+c.mem[188]);}
const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619];
const ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0)}
function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending)}press(128)}
function cmd(t,status){let old=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===old+1);assert.equal(c.mem[188],status,t);}
function owner(a,h){assert.equal(c.mem[3610],a);assert.equal(c.mem[3611],h);assert.deepEqual(Array.from(c.mem.slice(3612,3616)),[0,0,0,0]);assert.equal(c.mem[3254],0);}
function launch(t,a,h){send(t);until(ready);owner(a,h);}
function key(k,a,h){let b=c.mem[2806];press(k);until(()=>ready()&&c.mem[2806]!==b);owner(a,h);}
function close(h){press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);owner(0,h);for(const q of [3390,3422,3454,3486,3545,3577,3230,3540])assert.equal(c.mem[q],0);}
function click(x,y){for(const b of [0,1]){c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq)||c.mem[155]!==14);}c.setPointer(x,y,0,true);}
until(()=>c.textValid&&idle());owner(0,0);cmd('MOUNT',6);cmd('FONT ATLAS.FNT',70);owner(0,0);
launch('RUNGUI COUNTER.ATX',1,1);key(88,1,1);key(141,1,1);key(141,1,1);close(1);
cmd('RUNGUI MISSING.ATX',9);owner(0,1);
cmd('RUNGUI BAD.TXT',68);owner(0,1);
launch('RUNGUI WRITER.ATX',2,2);
let old=c.mem[3001];click(370,40);until(()=>ready()&&c.mem[3001]!==old&&c.mem[14460]===0);owner(2,2);
key(130,2,2);close(2);cmd('MOUNT',6);owner(0,2);
launch('WOPEN LETTER.TXT',3,3);key(141,3,3);close(3);
// Deliberate private fixture high-water placement; no wrap or guest grant.
c.mem[3611]=65534;launch('RUNGUI COUNTER.ATX',65535,65535);close(65535);
launch('RUNGUI COUNTER.ATX',0,65535);key(88,0,65535);close(65535);
assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
console.log('PASS actual SDK ATX3 lifecycle: valid launch generations, no issue on bad/missing app, F1/font/event stable, close/mount revoke, exhaustion cannot wrap; immutable disk, no lease');
