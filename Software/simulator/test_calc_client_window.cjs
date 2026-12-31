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
const before=image(),points=[[200,80,36],[210,85,10],[205,105,255],[614,84,182],[100,100,219]];
for(const [x,y,v] of points)assert.equal(pixel(x,y),v,`native window pixel ${x},${y}`);
let n=events.length;click(32,44);tick();until(app);assert.equal(events.length,n,'old local coordinate must not send +');assert.equal(image(),before);
click(236,148);until(()=>events.length>n);assert.deepEqual(events.at(-1),[2,1]);until(app);const plus=image();assert.notEqual(plus,before,'+ must change actual app frame');
n=events.length;click(324,148);until(()=>events.length>n);assert.deepEqual(events.at(-1),[2,2]);until(app);assert.equal(image(),before,'minus restores initial app frame');
// The modal borrows the inactive frame. It must not be interpreted
// as Calc coordinates while polling, yet restore the translated Calc.
// Reproduce the actual browser regression (modal phase2, 3724 already 0).
c.keyboard=142;until(()=>c.mem[3832]===1&&c.mem[3706]===2);
c.keyboard=0;until(()=>c.mem[3836]===1&&at('AES_MODAL_POLL'));tick(12000);
assert.equal(c.mem[3832],1,'F2 pointer poll must not translate modal frame');assert.equal(c.mem[13747],0);
c.keyboard=128;until(app);c.keyboard=0;until(()=>c.mem[23]===0);
assert.equal(image(),before,'F2 native restore must translate Calc frame');assert.equal(c.mem[3832],0);
n=events.length;click(636,92);tick();until(app);assert.equal(events.length,n,'half-open close right edge ignored');assert.equal(image(),before);
n=events.length;click(625,92,600,92);tick();until(app);assert.equal(events.length,n,'drag off close must cancel');assert.equal(image(),before);
click(625,92);until(desk);assert.equal(image(),orig,'native X returns original desktop');assert.equal(events.length,n,'native close must not be guest event');
assert(!seenText&&!modes.includes(0),'no transient text');assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
const result={window:before,plus,desktop:orig,modes,cycles:c.cycles,events};
if(out)fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n');console.log('PASS actual Calc regular application translated, coherent native close, unchanged disk',result);
