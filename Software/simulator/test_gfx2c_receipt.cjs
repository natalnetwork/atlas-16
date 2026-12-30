"use strict";
// Real native Writer full draws: independent pre-caret and paired baseline oracle.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),path=require('node:path');
const [htmlPath,labelsPath,diskPath,baseline,out]=process.argv.slice(2);
const labels=JSON.parse(fs.readFileSync(labelsPath)),expected=JSON.parse(fs.readFileSync(path.join(baseline,'frames.json')));
assert(labels.DC_CAPTURE&&labels.DC_COMMIT&&labels.DC_CAPTURE_DONE,'missing native relocated receipt manager');
const html=fs.readFileSync(htmlPath,'utf8'),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),disk=new Uint8Array(fs.readFileSync(diskPath));c.load(JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
const bases=[0x40000,0x80000],slots=[3776,3792],buffers=[3648,3712],pending=3808,serial=3809;
const surface=base=>{let b=Buffer.alloc(409920);for(let i=0;i<204960;i++)b.writeUInt16LE(c.word(base+i),i*2);return b;};
let regionWrites=0,frames=[],pendingPaper=null,blits=0,presents=0,reads=[],captures=0,commits=0,drain=[],phase='',beforeStep=null,lastBase=null;
const rd=c.read.bind(c),wr=c.write.bind(c),step=c.step.bind(c);
c.read=(a,count=true)=>{if((a&32767)>=0x7000&&c.instructionPage===4){assert.equal(phase,'capture');assert(c.protect,'capture bank must be write-protected');assert.equal(c.mem[3623],5);const at=c.bank*4096+(a&4095);assert(at>=bases[c.mem[13721]]&&at<bases[c.mem[13721]]+204960,'new helper must read only inactive surface');assert.notEqual(c.mem[13721],c.mem[13722]);reads.push(at);}return rd(a,count);};
c.write=(a,v)=>{a&=32767;if(a===0x6209)blits++;if(a===0x6006)presents++;if(a>=3616&&a<=3839){regionWrites++;if(c.instructionPage!==4)assert.equal(c.rom[c.pc-1],a,'only explicit lifecycle/gate direct stores outside page4 while Writer active');}if(c.instructionPage===4)assert(a<0x7000,'new helper must never write DDR');if(slots.includes(a)&&v===1){assert.equal(phase,'commit');assert.deepEqual(drain,['ack','v1','v2','mode']);assert.equal(c.mem[13746],0);assert.equal(c.mem[13722],c.mem[13721]);assert.equal(c.instructionPage,0);assert.equal(c.mem[3811],0);assert.equal(c.mem[pending],0);assert.equal(c.pc,labels['DC_PUBLISH_'+slots.indexOf(a)][1]);commits++;}return wr(a,v);};
c.step=()=>{
 if(beforeStep)beforeStep(c);
 const at=(n)=>c.pc===labels[n][1]&&(labels[n][0]===null||c.instructionPage===labels[n][0]);
 if(at('GFX_NATIVE_PRESENT'))drain=[];
 for(const [name,tag] of [['GFX_PRESENT_VGA_ACK','ack'],['GFX_PRESENT_VBLANK1','v1'],['GFX_PRESENT_VBLANK2','v2'],['GFX_PRESENT_MODE_ACK','mode']])if(at(name)){if(tag==='v1'||tag==='v2')assert((c.irqPending&8)!==0,'actual native VBlank pending before continuation');drain.push(tag);}
 if(at('DC_CAPTURE')){phase='capture';captures++;pendingPaper=surface(bases[c.mem[13721]]);lastBase=c.bank|(c.protect?16384:0);reads=[];}
 if(at('DC_CAPTURE_DONE')&&c.mem[3623]===0){assert.equal(c.bank|(c.protect?16384:0),lastBase);}
 if(at('DC_COMMIT'))phase='commit';
 if(at('SHELL_APP_GUI_OK')||at('AG_FILL'))phase='';
 return step();
};
function until(p,max=35000000){for(let i=0;i<max;i++){c.step();if(p())return;}throw Error('budget '+c.pc+' state '+c.mem[155]);}
const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619],ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
function type(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
function command(t,status){let old=c.mem[187];type(t);until(()=>idle()&&c.mem[187]===old+1);assert.equal(c.mem[188],status,t);}
function check(name,n,b,p){const i=frames.length,f=expected[i],t=f.target;
 assert.equal(name,f.name);assert.equal(c.frontBase,bases[t]);assert.deepEqual(surface(bases[t]),fs.readFileSync(path.join(baseline,i+'.front')));assert.deepEqual(surface(bases[1-t]),fs.readFileSync(path.join(baseline,i+'.back')));
 assert.equal(blits-b,f.blits);assert.equal(presents-p,f.presents);assert.equal(c.mem[pending],0);
 if(i===0){assert.equal(c.mem[slots[t]],0,'initial unknown front must not arm');}
 else {assert.equal(c.mem[slots[t]],1);assert.equal(c.mem[slots[t]+1],c.mem[3610]);assert.deepEqual(Array.from(c.mem.slice(slots[t]+6,slots[t]+9)),[f.rect[0],f.rect[1],f.rect[3]]);assert.deepEqual(pendingPaper,fs.readFileSync(path.join(baseline,i+'.paper')));const [x,y,,h]=f.rect;let words=[],addresses=[];for(let yy=y;yy<y+h;yy++)for(let a=Math.floor(x/2);a<=Math.floor((x+1)/2);a++){let w=yy*427+a,m=x%2===0?65535:a===Math.floor(x/2)?255:65280;words.push(pendingPaper.readUInt16LE(w*2)&m);addresses.push(bases[t]+w);}assert.deepEqual(reads,addresses);assert.equal(c.mem[slots[t]+9],words.length);assert.deepEqual(Array.from(c.mem.slice(buffers[t],buffers[t]+words.length)),words);assert.equal(c.mem[slots[t]+14],c.mem[serial]);if(i>1)assert.equal(c.mem[slots[1-t]],1);}
 frames.push({name,cycles:c.cycles-n,baseline:f.cycles,extra:c.cycles-n-f.cycles,reads:i===0?0:reads.length,front:t,blits:f.blits,presents:f.presents});
}
function event(k,name){const bank=c.mem[2806],n=c.cycles,b=blits,p=presents;press(k);until(()=>ready()&&c.mem[2806]!==bank);check(name,n,b,p);}
function launch(t){let n=c.cycles,b=blits,p=presents;type(t);until(ready);check(t,n,b,p);}
until(()=>idle()&&c.textValid);command('MOUNT',6);command('FONT ATLAS.FNT',70);launch('RUNGUI WRITER.ATX');
for(const [k,name] of [[65,'A'],[66,'AB'],[67,'ABC'],[130,'left'],[130,'left again'],[132,'right'],[134,'home'],[135,'end'],[128,'newline'],[68,'second line'],[130,'second line left'],[130,'previous line'],[132,'next line']])event(k,name);
assert.equal(commits,13);assert.equal(captures,13);press(140);until(()=>idle()&&!c.graphics&&c.mem[188]===69);assert.equal(c.mem[slots[0]],0);assert.equal(c.mem[slots[1]],0);assert.equal(c.mem[pending],0);
assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);assert.deepEqual(c.disk,disk);
const ledger={schema:'atlas-writer-dirty-receipt-v1',measurement:'functional guest retirements, full render retained',frames,captures,commits,regionWrites};if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else {const fixed=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_writer_dirty_receipt_cycles_v1.json')));delete fixed.rtl;delete fixed.secondary_native_regressions;delete fixed.lifetime;assert.deepEqual(ledger,fixed);}
console.log('PASS actual Writer native underlay capture/publish, all 14 surfaces and 13 drained receipts exact',JSON.stringify(ledger));
