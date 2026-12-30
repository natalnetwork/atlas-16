"use strict";
// Actual linked GUI app and shell key entry, no test-only native PC jump.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),path=require('node:path');
const [dirname,baseDir,oraclePath,out]=process.argv.slice(2),oracle=oraclePath?JSON.parse(fs.readFileSync(oraclePath)):null;
const digest=w=>crypto.createHash('sha256').update(Buffer.from(w.buffer,w.byteOffset,w.byteLength)).digest('hex');
function machine(dir){
 const html=fs.readFileSync(dir+'/candidate.html','utf8'),l=JSON.parse(fs.readFileSync(dir+'/labels.json')),disk=new Uint8Array(fs.readFileSync(dir+'/APPS32.IMG'));
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);
 const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&at('KEY_POLL');
 const ready=()=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay&&c.mem[3832]===0&&at('KEY_POLL');
 const visible=()=>c.mem[3832]===1&&c.mem[3706]===2&&c.instructionPage===5;
 function until(p,max=35000000){for(let i=0;i<max;i++){if(p())return;c.step();}throw Error(`budget pc=${c.pc} page=${c.instructionPage} shell=${c.mem[155]} busy=${c.mem[3832]} phase=${c.mem[3706]} fault=${c.mem[3837]}`);}
 function ticks(n){for(let i=0;i<n;i++)c.step();}
 function press(k){let n=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==n);c.keyboard=0;until(()=>c.mem[23]===0);}
 function send(t){for(const x of t){press(x.charCodeAt(0));until(()=>!c.mem[146]&&!c.textPending);}press(128);}
 function cmd(t,status){let n=c.mem[187];send(t);until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],status,t);}
 const pixels=()=>digest(Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i)));
 function snap(){return {owner:c.mem[3610],bank:c.mem[2806],page:c.instructionPage,front:c.frontBase,pixels:pixels(),appFrame:digest(c.page(210+c.mem[2806])),appState:digest(c.page(208+c.mem[2806])),image:digest(c.mem.slice(14752,16384)),overflow:digest(c.mem.slice(2368,2784)),text:digest(c.mem.slice(10000,13604)),cache:digest(c.mem.slice(6912,9216)),stage:digest(c.mem.slice(4096,6144)),setup:digest(c.mem.slice(3110,3191)),fd:[c.mem[3000],c.mem[3001],c.mem[3034],c.mem[3035]]};}
 function launch(t){send(t);until(ready);assert(c.mem[3610]);}
 function finish(){assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);}
 function opening(){c.keyboard=142;until(visible,2000000);return c.cycles;}
 function releaseKey(){c.keyboard=0;until(()=>c.mem[3836]===1&&at('AES_MODAL_POLL'));}
 function modalKey(k){c.keyboard=k;until(()=>ready()&&c.mem[3832]===0);c.keyboard=0;until(()=>c.mem[23]===0);}
 function point(x,y,b,gap=1){for(let i=0;i<gap;i++)c.setPointer(x,y,b,true);const seq=c.mouseSeq;until(()=>((c.mem[14067]&0x3fff)===seq&&at('AES_MODAL_POLL'))||ready());}
 until(()=>idle()&&c.textValid);return {c,l,at,idle,ready,visible,until,ticks,press,send,cmd,pixels,snap,launch,finish,opening,releaseKey,modalKey,point};
}
function start(dir,app='RUNGUI COUNTER.ATX'){const m=machine(dir);m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);m.launch(app);return m;}
function guarded(m,before,fault=''){
 const c=m.c,wr=c.write.bind(c),rd=c.read.bind(c),stats={frameWrites:[],frameReads:[],blits:0,presents:0,selectors:[],faults:0,localWrites:new Set()};
 c.write=(a,v)=>{a&=32767;v&=65535;const busy=c.mem[3832]===1;
   if(busy){
    if(a<16384){stats.localWrites.add(a);assert(a===23||a===24||a===25||a===156||a===2806||a===9998||a===3589||a===3590||a===3102||a===21||a===22||(a>=3616&&a<=3839)||(a>=3000&&a<=3102)||(a>=13700&&a<=13753)||(a>=14000&&a<=14093),`unexpected local write ${a} at ${c.pc}`);}
    if(a===25760)stats.selectors.push(v);
    if(a>=0x7000&&[208,209,210,211].includes(c.bank)){
      assert.equal(c.bank,211-before.bank,'only inactive frame may be written');assert(!c.protect);stats.frameWrites.push(a-28672);
      if(fault==='install'&&!stats.faults){stats.faults++;return wr(a,v^1);}
    }
    if(a===0x6209){stats.blits++;const result=wr(a,v);if(!stats.faults&&((fault==='draw'&&c.mem[3724]===1)||(fault==='restore'&&c.mem[3706]===3))){c.blitError=true;c.blitBusy=0;stats.faults++;}return result;}
    if(a===0x6006)stats.presents++;
   }return wr(a,v);
 };
 c.read=(a,count=true)=>{a&=32767;
    if(c.mem[3832]===1&&a>=0x7000&&[210,211].includes(c.bank)){assert(c.protect);stats.frameReads.push([c.bank,a-28672]);}
    if(fault==='present'&&c.mem[3832]===1&&a===0x6085&&c.pc===m.l.GFX_PRESENT_MODE_ACK[1]+1){stats.faults++;return 0x8002;}
    return rd(a,count);
 };
 return stats;
}
function beforeAfter(m,before){const after=m.snap();assert.deepEqual(after,before,'entire original presentation/app/source/cache preserved');}
function positive(){
 const m=start(dirname),c=m.c,before=m.snap(),s=guarded(m,before);assert.equal(c.mem[9905],0);const first=c.cycles;
 m.opening();const openCycles=c.cycles-first;assert.equal(c.mem[2806],before.bank);assert.equal(c.mem[3707],1);
 const frame=Array.from(c.page(211-before.bank));assert.deepEqual(frame.slice(0,4),[4,49,0,2]);
 let payload=String.fromCharCode(...frame.slice(260,309));assert.equal(payload,'AtlasOSF1: dual-mode viewEsc: close appOK [Enter]');
 assert.deepEqual(frame.slice(4,36),[36,68,64,1,1,0,0,7,36,68,130,1,1,0,7,18,36,68,170,1,1,0,25,14,38,317,320,220,50,28673,39,10]);
 const modal=m.pixels();assert.notEqual(modal,before.pixels);if(oracle)assert.equal(modal,oracle.sha256);
 // Held opener or a changed nonzero key before a zero sample cannot close.
 c.keyboard=128;m.ticks(1500);assert(m.visible()&&c.mem[3836]===0);
 m.releaseKey();c.keyboard=65;m.ticks(1000);assert(m.visible());c.keyboard=0;m.ticks(1000);
 let closing=c.cycles;m.modalKey(128);const closeCycles=c.cycles-closing;beforeAfter(m,before);
 // Second modal with actual mouse. Connection held, drag out and dropped
 // sequence cannot choose; real fresh button release dismisses it.
 const second=c.cycles;m.opening();assert.equal(c.mem[3707],2);assert.equal(m.pixels(),modal);m.releaseKey();
 m.point(427,345,1);assert(m.visible());m.point(427,345,0);assert(m.visible());
 m.point(427,345,1);m.point(537,345,1);m.point(427,345,0);assert(m.visible());
 m.point(427,345,1);m.point(427,345,0,2);assert(m.visible());
 m.point(427,345,1);m.point(427,345,0);m.until(m.ready);beforeAfter(m,before);m.finish();
 assert.equal(s.presents,4);const span=[...Array.from({length:36},(_,i)=>i),...Array.from({length:49},(_,i)=>260+i)];assert.deepEqual(s.frameWrites,[...span,...span]);
 assert(s.frameReads.length>2*span.length);assert.equal(c.mem[3590],0);
 const secondCycles=c.cycles-second, firstTwo={presents:s.presents,blits:s.blits,frameWrites:s.frameWrites.length,frameReads:s.frameReads.length,selectorWrites:[...s.selectors],localWriteAddresses:[...s.localWrites].sort((a,b)=>a-b)};
 // A real application pointer action after modal restoration is neither
 // swallowed nor confused with the previous modal's OK button.
 function appPoint(x,y,b){c.setPointer(x,y,b,true);const seq=c.mouseSeq;m.until(()=>m.ready()&&(c.mem[14067]&0x3fff)===seq);}
 function appClick(x){appPoint(x,40,0);appPoint(x,40,1);const old=c.mem[2806];c.setPointer(x,40,0,true);m.until(()=>m.ready()&&c.mem[2806]!==old);}
 appClick(20);assert.notEqual(m.pixels(),before.pixels);appClick(110);assert.equal(m.pixels(),before.pixels);
 // Subsequent real F1 mode change, ordinary Escape and BASIC exclusive
 // ownership all work. New GUI help after BASIC's sweep is safe.
 m.press(141);m.until(m.ready);assert(!c.graphics);m.press(141);m.until(m.ready);assert(c.graphics);m.press(140);m.until(()=>m.idle()&&!c.graphics);assert.equal(c.mem[3610],0);
 m.cmd('BASIC COUNT.BAS',73);assert.deepEqual(Array.from(c.mem.slice(3616,3840)),Array(224).fill(0));m.launch('RUNGUI COUNTER.ATX');const fresh=m.snap();m.opening();assert.equal(c.mem[3707],1);m.releaseKey();m.modalKey(140);beforeAfter(m,fresh);m.finish();
 return {openCycles,closeCycles,secondCycles,appClicks:2,basicAfterModal:true,modalHash:modal,oldHash:before.pixels,...firstTwo};
}
function fault(which){const m=start(dirname),before=m.snap(),c=m.c,s=guarded(m,before,which);
 c.keyboard=142;
 if(which==='install'||which==='draw'){
   m.until(()=>m.at('AES_MODAL_OPENED'));c.keyboard=0;m.until(m.ready);assert.equal(s.faults,1);assert.equal(s.presents,0);beforeAfter(m,before);assert.equal(c.mem[3706],0);
 }else{
   if(which==='restore'){m.until(m.visible);c.keyboard=0;m.releaseKey();c.keyboard=128;}
   m.until(()=>m.at('AES_MODAL_STOP'));assert.equal(c.mem[3832],2);assert.equal(c.mem[13747],1);assert.equal(c.mem[13744],0);assert.equal(c.mem[2806],before.bank);assert.equal(c.mem[3610],before.owner);
   assert.equal(digest(c.page(208+before.bank)),before.appState);assert.equal(digest(c.page(210+before.bank)),before.appFrame);assert(s.faults);m.ticks(1024);assert(!m.ready());
 }
 m.finish();return {which,presents:s.presents,blits:s.blits,faults:s.faults,quarantine:c.mem[13747]};
}
function deny(){let rows=[];
 for(const app of ['RUN COUNTER.ATX','RUNGUI EDIT.ATX','RUNGUI WRITER.ATX']){
   const m=start(dirname,app),c=m.c,b=m.snap();m.press(142);m.until(m.ready);beforeAfter(m,b);assert.equal(c.mem[3707],0);m.finish();rows.push(app);}
 const m=start(dirname),c=m.c,b=m.snap(); // simulated provider flag only, not a genuine grant
 c.mem[3527]=1;m.press(142);m.until(m.ready);assert.equal(c.mem[3527],1);beforeAfter(m,b);c.mem[3527]=0;m.finish();rows.push('private owner field busy');
 return rows;
}
function normal(dir){const m=machine(dir),c=m.c;let ports={boot:c.cycles};for(const [cmd,status] of [['VERSION',2],['MOUNT',6],['FONT ATLAS.FNT',70],['DIR *.BAS',16]]){let before=c.cycles;m.cmd(cmd,status);ports[cmd]=c.cycles-before;}
 const before=c.cycles;m.launch('RUNGUI COUNTER.ATX');ports.launch=c.cycles-before;const view=m.pixels(),app=m.snap();let n=c.cycles;m.press(88);m.until(m.ready);ports.ignoredX=c.cycles-n;
 const afterX=m.snap();n=c.cycles;m.press(141);m.until(m.ready);m.press(141);m.until(m.ready);ports.toggle=c.cycles-n;assert.equal(m.pixels(),view);m.press(140);m.until(()=>m.idle()&&!c.graphics);m.finish();return {ports,view,owner:app.owner,afterX:afterX.pixels,text:digest(c.textFront)};
}
if(!baseDir){start(dirname).opening();process.exit(0);}
const result={positive:positive(),faults:['install','draw','present','restore'].map(fault),denied:deny()};
const old=normal(baseDir),next=normal(dirname);assert.equal(old.view,next.view);assert.equal(old.afterX,next.afterX);assert.equal(old.text,next.text);result.paired={old,next,delta:Object.fromEntries(Object.keys(old.ports).map(k=>[k,next.ports[k]-old.ports[k]]))};
console.log('PASS actual linked F2 help and faults',JSON.stringify(result));if(out)fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n');else assert.deepEqual(result,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_modal_alert_shell_cycles_v1.json'))).functional);
