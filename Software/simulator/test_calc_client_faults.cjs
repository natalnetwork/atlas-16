"use strict";
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [dir,out]=process.argv.slice(2),h=fs.readFileSync(dir+'/candidate.html','utf8'),l=JSON.parse(fs.readFileSync(dir+'/labels.json')),disk=new Uint8Array(fs.readFileSync(dir+'/APPS32.IMG'));
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&at('KEY_POLL');
const desk=()=>idle()&&c.graphics&&c.mem[14084]===1&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay;
const app=()=>c.mem[155]===14&&c.graphics&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay&&at('KEY_POLL');
function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;c.step();}throw Error(`budget pc=${c.pc} page=${c.instructionPage} shell=${c.mem[155]} status=${c.mem[188]} graphics=${c.graphics}`);}
function press(k){let n=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==n);c.keyboard=0;until(()=>c.mem[23]===0);}
function cmd(t,status){let n=c.mem[187];for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
function point(x,y,b){c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq));}
function click(x,y,rx=x,ry=y){point(x,y,0);point(x,y,1);point(rx,ry,0);}
function tick(n=12000){for(let i=0;i<n;i++)c.step();}
function pixel(x,y){const w=c.word(c.frontBase+y*427+(x>>1));return (x&1)?w&255:w>>>8;}
function image(){const a=Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i));return crypto.createHash('sha256').update(Buffer.from(a.buffer)).digest('hex');}
until(()=>idle()&&c.textValid);cmd('DESKTOP',47);until(desk);const orig=image();
const modes=[],events=[];let seenText=false;const wr=c.write.bind(c),step=c.step.bind(c);
c.write=(a,v)=>{if((a&32767)===0x6084)modes.push(v&65535);return wr(a,v);};
c.step=()=>{if(at('SHELL_APP_EVENT'))events.push([c.mem[2801],c.mem[2803]]);step();if(!c.graphics)seenText=true;};
click(530,303);until(app);assert.equal(c.mem[14109],3);assert.equal(c.mem[9905],0);
// Direct fault-injection entry only after a genuine verified Calc launch.
// The real CPU executes actual linked native renderer; no synthetic image.
const front=image(),frontBase=c.frontBase,bank=c.bank,protect=c.protect,frame=c.page(210+c.mem[2806]);
const backup=Array.from(frame),rows=[];
function check(name,edit,failFill=false){
 frame.set(backup);if(edit)edit(frame);
 const payload=Array.from(frame),wr=c.write.bind(c);let blits=0,presents=0,modeRequests=0,frameWrites=0,fillFaults=0;
 c.write=(a,v)=>{a&=32767;v&=65535;
   if(a===0x6209){blits++;const r=wr(a,v);if(failFill&&blits===2){fillFaults++;c.blitError=true;c.blitBusy=0;}return r;}
   if(a===0x6006)presents++;if(a===0x6084)modeRequests++;
   if(a>=28672&&[210,211].includes(c.bank))frameWrites++;
   return wr(a,v);
 };
 c.mem[3040]=l.KEY_POLL[1];c.pc=l.ATX3_GUI_DRAW[1];
 const t=c.cycles;until(()=>at('KEY_POLL'));
 c.write=wr;
 assert.equal(c.mem[3041],2,name+' rejected');assert.equal(c.mem[13744],0);
 assert.equal(c.frontBase,frontBase);assert.equal(image(),front);
 assert.equal(c.bank,bank);assert.equal(c.protect,protect);assert.deepEqual(Array.from(frame),payload);
 assert.equal(frameWrites,0);assert.equal(presents,0);assert.equal(modeRequests,0);
 assert.equal(blits,failFill?2:0,name+' draw before validation or fault');
 assert.equal(fillFaults,failFill?1:0);rows.push({name,cycles:c.cycles-t,blits,presents});
}
const edits=[
 ['raw x high bit',f=>f[5]=0x8000],['raw y negative',f=>f[6]=65535],['label width beyond client',f=>f[11]=80],
 ['label vertical margin',f=>f[6]=185],['label invalid type',f=>f[4]=37],['button x+width',f=>f[13]=431],
 ['button y+height',f=>f[14]=231],['button negative x',f=>f[13]=65535],['button negative y',f=>f[14]=32768],
 ['zero width',f=>f[15]=0],['zero height',f=>f[16]=0],['reserved native close action',f=>f[17]=32767],
 ['unknown type',f=>f[12]=39],['huge size',f=>f[15]=65535],['invalid data extent',f=>f[19]=65535]
];
assert.deepEqual(backup.slice(4,8),[36,12,8,1]);assert.deepEqual(backup.slice(12,18),[38,12,30,80,30,1]);
for(const [name,edit] of edits)check(name,edit);check('partial backframe chrome fill failure',null,true);
frame.set(backup);assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
if(out)fs.writeFileSync(out,JSON.stringify(rows,null,2)+'\n');console.log('PASS actual renderer rejected malformed Calc frames before blits or PRESENT; chrome fill fault not visible',rows);
