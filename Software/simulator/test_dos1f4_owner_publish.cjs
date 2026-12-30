"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out,filter]=process.argv.slice(2),v=vectors.find(x=>x.file==='SDK32.img');
const bytes=fs.readFileSync(path.join(vectorDir,v.file));
function name(r){return Buffer.from(r.slice(2,10).flatMap(w=>[w&255,w>>8])).subarray(0,r[1]).toString();}
async function open(html=candidate,allow=true){const m=machine(html,v,true,allow);m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);return m;}
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
function grant(c){return c.currentVerifiedNativeOwnerGrant();}
function arm(m,p,file='COUNTER.ATX',mode='GUI'){return m.c.armNextNativeOwnerPublication(p,file,mode);}
function launch(m,command,expectGrant=true){m.send(command);m.until(()=>ready(m.c)&&m.c.pc===m.labels.KEY_POLL[1]&&!m.c.saved&&(!expectGrant||!!grant(m.c)));}
function close(m){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
function cleared(c){assert.deepEqual([c.mem[3254],c.mem[3521],c.mem[3522],c.mem[3341],c.mem[3342],c.mem[3527],c.mem[3528],c.mem[3529]],[0,0,0,0,0,0,0,0]);assert.deepEqual(Array.from(c.mem.slice(3250,3254)),[0,0,0,0]);}
function fixture(m,start,stop){const c=m.c,l=m.labels,prev={pc:c.pc,a:c.a,d:c.d,page:c.instructionPage,bank:c.bank,protect:c.protect};assert(!c.saved);c.pc=l[start][1];m.until(()=>c.pc===l[stop][1]&&!c.saved);assert.equal(c.instructionPage,prev.page);assert.equal(c.bank,prev.bank);assert.equal(c.protect,prev.protect);c.pc=prev.pc;c.a=prev.a;c.d=prev.d;}
function query(m,op,token=0,mask=''){const c=m.c;c.mem.set([op,65535,token,0,mask.length,...Array.from(mask,s=>s.charCodeAt(0)),...Array(20-mask.length).fill(0)],3300);fixture(m,'DOS1D_CALL_QUERY','DOS1D_AFTER_QUERY');return Array.from(c.mem.slice(3230,3247));}
function file(m,op,token=0,index=0){const c=m.c;c.mem.set([op,65535,token,index],3530);fixture(m,'DOS1D_CALL_FILE','DOS1D_AFTER_FILE');return Array.from(c.mem.slice(3540,3545));}
function drain(m){const c=m.c;let n=0;while(c.mem[27]||c.mem[33]||c.mem[31]===1){assert(n++<10000);fixture(m,'SECTOR_STEP','CONSOLE_STEP');}}
async function run(){const ledger={schema:'atlas-dos1f4-owner-publication-v1',measurement:'functional guest instructions; isolated private fixture, not physical timing',pairs:[],faults:[]};
 for(const [command,fileName,mode,interrupt=false] of [['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI'],['RUN COUNTER.ATX','COUNTER.ATX','TEXT'],['RUNGUI WRITER.ATX','WRITER.ATX','GUI'],['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI',true]]){
  if(filter&&filter!=='positive')continue;
  const a=await open(base,false),b=await open(),p=a.proof(),q=b.proof();assert.equal(typeof b.c.armNextNativeOwnerPublication,'function');assert(!arm(b,{...q},fileName,mode));assert(a.c.armNextNativeApplicationProof(p,fileName,mode));assert(arm(b,q,fileName,mode));assert(!arm(b,q,fileName,mode));
  let readCount=0,commit=false,request=false,irqInjected=false;const c=b.c;
  b.setHook((c,l)=>{if(c.pc===l.DOS1D_APP_BOUNDARY[1]&&c.mem[3254]===6){request=true;assert.equal(c.mem[3521],4);assert(!grant(c));}if(c.pc===l.APP_READ[1]+2&&c.instructionPage===4){readCount++;assert(!grant(c));if(interrupt&&!irqInjected){assert(c.irqEnable);c.irqPending|=4;irqInjected=true;}}if(c.pc===l.APP_COMMIT[1]+22&&c.instructionPage===4){commit=true;assert.equal(c.mem[3521],2);assert(!grant(c));}});
  launch(a,command,false);launch(b,command);const g=grant(c);assert(g&&request&&commit);if(interrupt)assert(irqInjected);assert.equal(g.kind,'native-owner-grant-fixture');assert.equal(g.owner,1);assert.equal(g.filename,fileName);assert.equal(g.mode,mode);assert.equal(g.recordWords,16*v.expect.records.length);assert.equal(readCount,g.recordWords);assert.equal(c.mem[3254],1);assert.deepEqual(Array.from(c.mem.slice(3527,3530)),[1,0,mode==='GUI'?2:1]);assert.equal(c.mem[3521],2);assert.equal(c.mem[3341],1);assert(!c.currentVerifiedNativeApplicationProof());assert(!c.isVerifiedNativeOwnerGrantCurrent({...g}));assert(c.isVerifiedNativeOwnerGrantCurrent(g));b.setHook(null);
  close(a);close(b);cleared(c);assert(!c.isVerifiedNativeOwnerGrantCurrent(g));const x=a.finish(),y=b.finish();assert.equal(x.text,y.text);assert.equal(x.sectors,y.sectors);assert.equal(x.writes,y.writes);assert.equal(y.reads-x.reads,readCount);assert.equal(b.c.irqEntries,b.c.irqReturns);ledger.pairs.push({command,interrupt,readCount,baseline:x,candidate:y,extra:y.cycles-x.cycles,irqEntries:b.c.irqEntries,irqReturns:b.c.irqReturns});console.log('PASS actual owner publication',command,readCount,y.cycles-x.cycles);
 }
 if(!filter||filter==='private'){
  // The actual owner is issued by the normal executable loader. Only
  // the private test fixture supplies request parameters and entry PC;
  // no guest application SYS/public API is claimed.
  const m=await open(),p=m.proof();assert(arm(m,p));launch(m,'RUNGUI COUNTER.ATX');const g=grant(m.c);assert(g);
  const rec=v.expect.records.find(r=>name(r)==='LETTER.TXT');const expectIndex=v.expect.records.indexOf(rec),size=rec[12],raw=bytes.subarray(rec[10]*512,rec[10]*512+size);
  let q=query(m,1,0,'LETTER.TXT');assert.equal(q[0],1);const tok=q[1];assert(tok);assert.equal(m.c.mem[3301],1);let tries=0;
  do{q=query(m,2,tok);assert(++tries<=v.expect.records.length);}while(q[0]===3);
  assert.equal(q[0],1);assert.equal(q[2],expectIndex);assert.deepEqual(q.slice(3,12),rec.slice(1,10));assert.deepEqual(q.slice(12),rec.slice(10,15));assert.equal(m.c.mem[3574],1);
  assert.deepEqual(file(m,1,tok),[0,0,0,0,0]);assert.equal(m.c.mem[3545],1);assert(!grant(m.c));assert.equal(query(m,2,tok)[0],11);assert.deepEqual(file(m,3,65535),[0,0,0,0,0]);assert.deepEqual(file(m,2,65535),[0,0,0,0,0]);let n=0;while(m.c.mem[3545]===1){assert(n++<8);drain(m);file(m,2,65535);}
  assert.equal(n,rec[11]);assert.equal(m.c.mem[3540],1);const handle=m.c.mem[3541];assert(handle);assert.equal(m.c.mem[3542],size);assert(grant(m.c));let payload=[];
  for(let i=0;i<Math.ceil(size/2);i++){const r=file(m,3,handle,i);assert.deepEqual(r.slice(0,3),[1,handle,size]);const expected=raw[2*i]|((raw[2*i+1]||0)<<8);assert.equal(r[3],expected);assert.equal(r[4],Math.min(2,size-2*i));payload.push(r[3]);}
  assert.deepEqual(file(m,3,handle,Math.ceil(size/2)),[9,0,0,0,0]);assert.deepEqual(file(m,3,handle+1,0),[5,0,0,0,0]);assert.equal(file(m,4,handle)[0],1);assert(grant(m.c));close(m);cleared(m.c);assert(!grant(m.c));const after=query(m,1,0,'*');assert.equal(after[0],5);ledger.private={record:rec,index:expectIndex,tries,handle,payload,cycles:m.finish().cycles};console.log('PASS actual private query/file fetch/close',size,payload.length);
 }
 if(!filter||filter==='ordinary'){
  const a=await open(base,false),b=await open(candidate,false),p=a.proof(),q=b.proof();assert(a.c.armNextNativeApplicationProof(p,'COUNTER.ATX','GUI'));assert(b.c.armNextNativeApplicationProof(q,'COUNTER.ATX','GUI'));launch(a,'RUNGUI COUNTER.ATX',false);launch(b,'RUNGUI COUNTER.ATX',false);assert(a.c.currentVerifiedNativeApplicationProof());assert(b.c.currentVerifiedNativeApplicationProof());assert(!grant(b.c));
  for(const key of [88,141,141])for(const m of [a,b]){const n=m.c.mem[2806];m.press(key);m.until(()=>ready(m.c)&&m.c.mem[2806]!==n&&m.c.pc===m.labels.KEY_POLL[1]);}
  close(a);close(b);const x=a.finish(),y=b.finish();assert.deepEqual({...x,cycles:y.cycles},y);assert(y.cycles-x.cycles<=200);ledger.ordinary={baseline:x,candidate:y,extra:y.cycles-x.cycles};console.log('PASS ordinary app-only path, exact outputs and bounded cold overhead',y.cycles-x.cycles);
 }
 // Test host publication rejection and native fail-closed boundaries.
 for(const mode of ['unarmed','app-only','wrong-name','wrong-mode','unrelated','fake-marker6','fake-marker1','wrong-request-owner','wrong-native-mode','lease','count','crc','crc-valid-tamper','withdraw-owner','withdraw-lease','post-read-tamper','forced-return','forced-partial-return','owner-exhaustion','reset-pending','retire-pending','reset-live','retire-live','live-cache','live-owner','same-mode-event','toggle-revoke','fresh-owner','pending-file-trap','basic-after-close','basic-unknown-marker1','basic-unknown-marker6','basic-unknown-request']){
  if(filter&&filter!==mode&&filter!=='faults')continue;
  const m=await open(),p=m.proof(),c=m.c,l=m.labels;let touched=false,activeProof=null,checkedWrites=0,appReads=0;
  const explicit=!['unarmed','app-only','fake-marker6','fake-marker1'].includes(mode);
  if(mode==='app-only'||mode==='fake-marker6'||mode==='fake-marker1')assert(c.armNextNativeApplicationProof(p,'COUNTER.ATX','GUI'));
  if(explicit)assert(arm(m,p,mode==='wrong-name'?'WRITER.ATX':'COUNTER.ATX',mode==='wrong-mode'?'TEXT':'GUI'));
  if(mode==='unrelated')m.cmd('VERSION',2);
  if(mode==='owner-exhaustion')c.mem[3611]=65535;
  function crc(r,lease,index){let crc=0xffffffff;for(const w of [...r,...lease,index])for(let i=15;i>=0;i--){const bit=((crc>>>31)^((w>>>i)&1));crc=((crc<<1)^(bit?0x04c11db7:0))>>>0;}return [crc>>>16,crc&65535];}
  function corruptValid(){const b=c.page(218);b[0]^=1;const [hi,lo]=crc(Array.from(b.slice(0,14)),Array.from(c.mem.slice(3255,3259)),0);b[14]=hi;b[15]=lo;}
  function forgeReturn(){c.mem[3527]=c.mem[3610];c.mem[3528]=0;c.mem[3529]=c.mem[2805];c.mem[3342]=c.mem[3522];c.mem[3341]=1;c.mem[3254]=1;c.mem[3521]=2;c.mem[3523]=0;c.mem[3524]=0;c.mem[3525]=0;c.mem[3526]=0;c.pc=l.DOS1D_CHECK_RETURN[1];}
  // The trusted fixture injects faults at observed native boundaries.
  m.setHook((c,l)=>{
   if(c.pc===l.APP_READ[1]+2&&c.instructionPage===4)appReads++;
   if(c.pc===l.APP_COMMIT[1]+22&&c.instructionPage===4)checkedWrites++;
   if(touched)return;
   if(c.pc===l.DOS1D_APP_BOUNDARY[1]){
    if(mode==='fake-marker6'||mode==='fake-marker1'){c.mem.set(c.mem.slice(3255,3259),3250);c.mem[3528]=c.mem[3610];c.mem[3254]=mode==='fake-marker6'?6:1;touched=true;}
    if(mode==='wrong-request-owner'){c.mem[3528]=c.mem[3610]+1;touched=true;}
    if(mode==='wrong-native-mode'){c.mem[2805]=1;touched=true;}
    if(mode==='lease'){c.mem[3253]^=1;touched=true;}
    if(mode==='count'){c.mem[3522]^=1;touched=true;}
    if(mode==='crc'){c.page(218)[14]^=1;touched=true;}
    if(mode==='crc-valid-tamper'){corruptValid();touched=true;}
    if(mode==='forced-return'){forgeReturn();touched=true;}
   }
   if(c.pc===l.APP_READ[1]+2&&c.instructionPage===4){if(mode==='withdraw-owner'){c.mem[3610]=2;touched=true;}if(mode==='withdraw-lease'){c.mem[3253]^=1;touched=true;}}
   if(c.pc===l.APP_COMMIT[1]&&c.instructionPage===4&&mode==='post-read-tamper'){corruptValid();touched=true;}
   if(c.pc===l.APP_COMMIT[1]+4&&c.instructionPage===4&&mode==='forced-partial-return'){// Cannot jump between overlay pages using raw common return
    c.mem[3529]=c.mem[2805];c.mem[3528]=0;c.mem[3342]=c.mem[3522];c.mem[3341]=1;c.mem[3254]=1;c.mem[3521]=2;c.pc=l.APP_COMMIT[1]+22;touched=true;
   }
  });
  if(mode.startsWith('basic-unknown-')){const addr=mode==='basic-unknown-request'?3528:3254,value=mode==='basic-unknown-marker1'?1:mode==='basic-unknown-marker6'?6:9;m.setHook((c,l)=>{if(!touched&&c.pc===l.BP_PHASE_ENTER[1]&&c.instructionPage===1){c.mem[addr]=value;touched=true;}});m.send('BASIC COUNT.BAS');m.until(()=>c.pc===l.BP_PHASE_TRAP[1]);assert(touched);assert.equal(c.mem[addr],value,'host must not sanitize unknown BASIC entry authority');assert.equal(c.mem[9926],0);assert(!grant(c));ledger.faults.push({mode});continue;}
  if(mode==='reset-pending'||mode==='retire-pending'){m.send('RUNGUI COUNTER.ATX');m.until(()=>c.pc===l.APP_READ[1]&&c.instructionPage===4);assert(!grant(c));if(mode==='reset-pending')c.reset();else c.retireMedia();assert(!grant(c));assert.equal(c.mem[3254],0);ledger.faults.push({mode});continue;}
  if(['reset-live','retire-live','live-cache','live-owner','same-mode-event','toggle-revoke','fresh-owner','pending-file-trap','basic-after-close','basic-unknown-marker1','basic-unknown-marker6','basic-unknown-request'].includes(mode)){
   launch(m,'RUNGUI COUNTER.ATX');activeProof=grant(c);assert(activeProof);m.setHook(null);
   if(mode==='reset-live'||mode==='retire-live'){if(mode==='reset-live')c.reset();else c.retireMedia();assert(!grant(c));assert.equal(c.mem[3254],0);ledger.faults.push({mode});continue;}
   if(mode==='live-cache'||mode==='live-owner'){const addr=mode==='live-cache'?6912:3610,old=c.mem[addr];c.mem[addr]^=1;assert(!grant(c));c.mem[addr]=old;assert(!c.isVerifiedNativeOwnerGrantCurrent(activeProof));assert.equal(c.mem[3254],0);close(m);cleared(c);}
   if(mode==='same-mode-event'){const old=c.mem[2806];m.press(88);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===l.KEY_POLL[1]);assert(c.isVerifiedNativeOwnerGrantCurrent(activeProof),'same owner and mode retain grant');close(m);cleared(c);}
   if(mode==='toggle-revoke'){const old=c.mem[2806];m.press(141);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===l.KEY_POLL[1]);assert(!grant(c));assert.equal(c.mem[3254],0);const n=c.mem[2806];m.press(141);m.until(()=>ready(c)&&c.mem[2806]!==n&&c.pc===l.KEY_POLL[1]);assert(!grant(c));close(m);cleared(c);}
   if(mode==='fresh-owner'){let oldTok=query(m,1,0,'*')[1];assert.equal(oldTok,1);close(m);cleared(c);await m.arm(true);m.cmd('MOUNT',6);const again=m.proof();assert(arm(m,again));launch(m,'RUNGUI COUNTER.ATX');const fresh=grant(c);assert(fresh&&fresh.owner===2&&fresh.generation>activeProof.generation);assert(!c.isVerifiedNativeOwnerGrantCurrent(activeProof));assert.equal(query(m,2,oldTok)[0],5);close(m);cleared(c);}
   if(mode==='pending-file-trap'){const q=query(m,1,0,'LETTER.TXT');let step;do{step=query(m,2,q[1]);}while(step[0]===3);assert.equal(step[0],1);file(m,1,q[1]);assert.equal(c.mem[3545],1);assert.equal(c.mem[27],1);c.pc=l.SHELL_APP_RESTORE[1];m.until(()=>c.pc===l.DOS_OWNER_STOP[1]);assert.equal(c.mem[3545],1);assert.equal(c.mem[27],1);assert(!grant(c));cleared(c);}
   if(mode==='basic-after-close'){close(m);cleared(c);m.cmd('BASIC COUNT.BAS',73);assert(!grant(c));cleared(c);}
   ledger.faults.push({mode});console.log('PASS lifecycle',mode);continue;
  }
  m.send('RUNGUI COUNTER.ATX');m.until(()=>ready(c)&&c.pc===l.KEY_POLL[1]||[l.DOS_OWNER_STOP[1],l.BP_PHASE_TRAP[1],l.DOS1D_TRAP[1]].includes(c.pc));
  assert(!grant(c),mode+' must not produce owner grant');assert.notEqual(c.mem[3254],1,mode);assert.notEqual(c.mem[3254],6,mode);
  if(['fake-marker6','fake-marker1','wrong-request-owner','wrong-native-mode','lease','count','crc','crc-valid-tamper','withdraw-owner','withdraw-lease','post-read-tamper','forced-return','forced-partial-return'].includes(mode))assert(touched,mode);
  if(['unarmed','app-only','wrong-name','wrong-mode','unrelated','fake-marker6','fake-marker1','wrong-request-owner','wrong-native-mode','lease','count','forced-return','owner-exhaustion'].includes(mode))assert.equal(appReads,0,mode);
  if(mode==='app-only')assert(c.currentVerifiedNativeApplicationProof(),'b2a opt-in remains separate and read-only');
  if(['crc-valid-tamper','post-read-tamper','forced-return','forced-partial-return'].includes(mode)){assert.equal(c.mem[3521],2,'native commit/forgery may leave inert state, never valid marker');assert.equal(query(m,1,0,'*')[0],10,'actual private query rejects withdrawn marker');cleared(c);}
  ledger.faults.push({mode,appReads,checkedWrites});console.log('PASS denied',mode,appReads,checkedWrites);
 }
 for(const mode of ['private-record-tamper','private-file-record-tamper','private-entry-cache','private-payload-checksum']){
  if(filter&&filter!==mode&&filter!=='faults')continue;
  const m=await open(),p=m.proof(),c=m.c,l=m.labels;assert(arm(m,p));launch(m,'RUNGUI COUNTER.ATX');const g=grant(c);assert(g);
  const rec=v.expect.records.find(r=>name(r)==='LETTER.TXT'),index=v.expect.records.indexOf(rec),q=query(m,1,0,'LETTER.TXT');assert.equal(q[0],1);let touched=false,step;
  function alter(){const b=c.page(218),off=index*16;b[off+13]^=1;let crc=0xffffffff;for(const w of [...b.slice(off,off+14),...c.mem.slice(3255,3259),index])for(let i=15;i>=0;i--){const bit=((crc>>>31)^((w>>>i)&1));crc=((crc<<1)^(bit?0x04c11db7:0))>>>0;}b[off+14]=crc>>>16;b[off+15]=crc&65535;touched=true;}
  if(mode==='private-entry-cache'){c.mem[6912]^=1;const old=m.finish().reads;step=query(m,2,q[1]);assert.equal(step[0],10);assert.equal(m.finish().reads,old);touched=true;}
  else{
   if(mode==='private-record-tamper')m.setHook((c,l)=>{if(!touched&&c.pc===l.SNAP_READ_RECORD[1]+2&&c.instructionPage===3)alter();});
   do{step=query(m,2,q[1]);}while(step[0]===3);
   if(mode==='private-record-tamper')assert.deepEqual(step,[10,...Array(16).fill(0)]);
   else {
    assert.equal(step[0],1);if(mode==='private-file-record-tamper')m.setHook((c,l)=>{if(!touched&&c.pc===l.SNAP_READ_RECORD[1]+2&&c.instructionPage===3)alter();});
    const f=file(m,1,q[1]);if(mode==='private-file-record-tamper')assert.deepEqual(f,[10,0,0,0,0]);
    else{assert.deepEqual(f,[0,0,0,0,0]);m.setHook((c,l)=>{if(!touched&&c.storageDone&&c.storageValid&&c.requestLBA===rec[10]){c.storageLine[0]^=1;touched=true;}});drain(m);assert.deepEqual(file(m,2,65535),[10,0,0,0,0]);}
   }
  }
  assert(touched);assert(!grant(c));cleared(c);assert(!c.isVerifiedNativeOwnerGrantCurrent(g));ledger.faults.push({mode});m.setHook(null);close(m);console.log('PASS denied actual private service',mode);
 }
 if(!filter){if(out==='--cold-profile')assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_cold_messages_owner_regression_v1.json'))));else if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_dos1f4_owner_publish_cycles_v1.json'))).functional);}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
