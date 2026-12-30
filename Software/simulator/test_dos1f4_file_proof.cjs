"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out,filter]=process.argv.slice(2);
const vector=name=>vectors.find(v=>v.file===name);
function record(v,name){return v.expect.records.find(r=>Buffer.from(r.slice(2,10).flatMap(w=>[w&255,w>>8])).subarray(0,r[1]).toString()===name);}
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
async function open(html=candidate,v=vector('SDK32.img')){
 const m=machine(html,v,true,true);m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);
 assert(m.c.armNextNativeOwnerPublication(m.proof(),'COUNTER.ATX','GUI'));m.send('RUNGUI COUNTER.ATX');
 m.until(()=>ready(m.c)&&m.c.pc===m.labels.KEY_POLL[1]&&!m.c.saved&&!!m.c.currentVerifiedNativeOwnerGrant());
 return m;
}
function fixture(m,start,stop){
 const c=m.c,l=m.labels,prev={pc:c.pc,a:c.a,d:c.d,page:c.instructionPage,bank:c.bank,protect:c.protect};assert(!c.saved);
 c.pc=l[start][1];m.until(()=>c.pc===l[stop][1]&&!c.saved);
 assert.equal(c.instructionPage,prev.page);assert.equal(c.bank,prev.bank);assert.equal(c.protect,prev.protect);c.pc=prev.pc;c.a=prev.a;c.d=prev.d;
}
function query(m,op,token=0,mask=''){
 m.c.mem.set([op,65535,token,0,mask.length,...Array.from(mask,s=>s.charCodeAt(0)),...Array(20-mask.length).fill(0)],3300);
 fixture(m,'DOS1D_CALL_QUERY','DOS1D_AFTER_QUERY');return Array.from(m.c.mem.slice(3230,3247));
}
function file(m,op,token=0,index=0){
 m.c.mem.set([op,65535,token,index],3530);fixture(m,'DOS1D_CALL_FILE','DOS1D_AFTER_FILE');return Array.from(m.c.mem.slice(3540,3545));
}
function seek(m,v,name){
 const r=record(v,name);assert(r,name);let q=query(m,1,0,name);assert.equal(q[0],1);const tok=q[1];let steps=0;
 do{q=query(m,2,tok);assert(++steps<=v.expect.records.length);}while(q[0]===3);
 assert.equal(q[0],1);assert.equal(q[2],v.expect.records.indexOf(r));assert.deepEqual(q.slice(3,12),r.slice(1,10));assert.deepEqual(q.slice(12),r.slice(10,15));return tok;
}
function drain(m){const c=m.c;let n=0;while(c.mem[27]||c.mem[33]||c.mem[31]===1){assert(n++<10000);fixture(m,'SECTOR_STEP','CONSOLE_STEP');}}
function readFile(m,tok){let r=file(m,1,tok);let n=0;while(m.c.mem[3545]===1){assert(n++<8);drain(m);r=file(m,2,65535);}return r;}
function closeApp(m){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
function proof(m){return m.c.currentVerifiedNativeFileProof();}
async function positive(v,name,interrupt=false){
 const a=await open(base,v),b=await open(candidate,v);const ta=seek(a,v,name),tb=seek(b,v,name),r=record(v,name);
 assert.equal(typeof b.c.armNextNativeFileProof,'function');assert.equal(typeof b.c.currentVerifiedNativeFileProof,'function');
 const g=b.c.currentVerifiedNativeOwnerGrant();assert(g);assert(!b.c.armNextNativeFileProof(null,name));assert(!b.c.armNextNativeFileProof({...g},name));assert(!b.c.armNextNativeFileProof(g,'NOSUCH.TXT'));
 assert(b.c.armNextNativeFileProof(g,name));assert(!b.c.armNextNativeFileProof(g,name));assert(!proof(b));
 let irq=false,pending=false,committing=false;b.setHook((c,l)=>{
  if(c.instructionPage===3&&c.pc===l.DATA_WORD[1]&&!pending){pending=true;assert(!proof(b));}
  if(c.instructionPage===3&&c.pc===l.DATA_SUCCESS[1]+519){committing=true;assert(!proof(b));}
  if(interrupt&&!irq&&c.pc===l.DATA_READBACK[1]+5&&c.instructionPage===3){irq=true;c.irqPending|=4;}
 });
 const x=a.c.cycles,y=b.c.cycles,ra=readFile(a,ta),rb=readFile(b,tb);if(interrupt)assert(irq);assert(committing&&pending===(r[12]>0));b.setHook(null);assert.deepEqual(ra,rb);assert.equal(rb[0],1);
 const p=proof(b);assert(p,'exact native staged file proof missing');assert.equal(p.kind,'native-file-payload-fixture');assert.equal(p.filename,name);assert.equal(p.byteLength,r[12]);assert.equal(p.recordIndex,v.expect.records.indexOf(r));assert.equal(p.recordWords,16);assert.equal(p.fileRequests,r[11]);assert.equal(p.halReadStrobes,r[11]);assert.equal(p.fileSectorReads,r[11]);assert.equal(p.halWordStores,r[11]*256);assert.equal(p.fileWordStores,r[11]*256);assert.equal(p.protectedReadbacks,r[11]*256);assert(!b.c.isVerifiedNativeFileProofCurrent({...p}));assert(b.c.isVerifiedNativeFileProofCurrent(p));
 const delta=(b.c.cycles-y)-(a.c.cycles-x);if(!interrupt)assert.equal(delta,0);
 const raw=fs.readFileSync(path.join(vectorDir,v.file)),payload=[];
 for(let i=0;i<Math.ceil(r[12]/2);i++){const expect=raw[r[10]*512+2*i]|(raw[r[10]*512+2*i+1]<<8);const aa=file(a,3,ra[1],i),bb=file(b,3,rb[1],i);assert.deepEqual(aa,bb);assert.deepEqual(bb,[1,rb[1],r[12],expect,Math.min(2,r[12]-2*i)]);assert(b.c.isVerifiedNativeFileProofCurrent(p));payload.push(expect);}
 assert.deepEqual(file(a,4,ra[1]),file(b,4,rb[1]));assert(!b.c.isVerifiedNativeFileProofCurrent(p));assert(b.c.currentVerifiedNativeOwnerGrant());
 closeApp(a);closeApp(b);const aa=a.finish(),bb=b.finish();assert.deepEqual({...aa,cycles:bb.cycles},bb);assert(!proof(b));
 return {name,size:r[12],sectors:r[11],delta,irq,words:payload.length,cycles:aa.cycles,candidateCycles:bb.cycles};
}
async function fault(mode){
 const v=vector('SDK32.img'),name='LETTER.TXT',m=await open(candidate,v),c=m.c,l=m.labels,g=c.currentVerifiedNativeOwnerGrant();
 assert(!c.armNextNativeFileProof(g,name),'no successful native STEP ticket yet');const tok=seek(m,v,name),rec=record(v,name);assert(c.armNextNativeFileProof(g,name));
 let hit=false,state,output=null;
 const inject=(fn)=>{hit=true;fn();};
 const pair=(arr,offset=0)=>{arr[offset]=(arr[offset]+1)&65535;arr[offset+1]=(arr[offset+1]-1)&65535;};
 // Real pending/committed path. Do not edit the private trace/counters or
 // substitute a host file service; only fault observed native input.
 if(mode==='wrong-ticket')c.mem[3576]++;
 if(mode==='wrong-token')c.mem[3575]++;
 if(mode==='wrong-owner')c.mem[3574]++;
 if(mode==='wrong-ticket'||mode==='wrong-token'||mode==='wrong-owner')hit=true;
 if(mode==='reset-armed'||mode==='retire-armed'){
  if(mode==='reset-armed')c.reset();else c.retireMedia();assert(!proof(m));assert(!c.currentVerifiedNativeOwnerGrant());return {mode};
 }
 if(mode==='hal-word'){
  const rd=c.read.bind(c);c.read=(a,count=true)=>{const y=rd(a,count);if(!hit&&c.pc===l.SECTOR_FETCH[1]+15&&a===25733){hit=true;return y^1;}return y;};
 }
 if(mode==='dropped-store'||mode==='changed-store'){
  const wr=c.write.bind(c);c.write=(a,n)=>{if(!hit&&c.pc===l.DATA_STORE_WORD[1]+4&&c.instructionPage===3&&a===28672&&c.bank===219){hit=true;if(mode==='dropped-store')return;return wr(a,n^1);}return wr(a,n);};
 }
 m.setHook((c,l)=>{
  if(hit)return;
  if(mode==='wrong-lba'&&c.pc===l.SECTOR_CHECK_DEVICE[1]+13)inject(()=>{c.mem[28]++;});
  if(mode==='record-tamper'&&c.pc===l.SNAP_READ_RECORD[1]+2&&c.instructionPage===3)inject(()=>{c.page(218)[16*v.expect.records.indexOf(rec)]^=1;});
  if(mode==='skip-store'&&c.pc===l.DATA_STORE_WORD[1]+4&&c.instructionPage===3)inject(()=>{c.pc++;});
  if(mode==='skip-readback'&&c.pc===l.DATA_READBACK[1]&&c.instructionPage===3)inject(()=>{c.pc+=8;c.d=0;});
  if(mode==='duplicate-readback'&&c.pc===l.DATA_READBACK[1]+3&&c.instructionPage===3)inject(()=>{c.pc--;});
  if(mode==='same-checksum'&&c.pc===l.DATA_WORD[1]&&c.instructionPage===3)inject(()=>pair(c.mem,3840));
  if(mode==='pad'&&c.pc===l.DATA_WORD[1]&&c.instructionPage===3)inject(()=>{c.mem[3860]=1;c.mem[3861]=65535;});
  if(mode==='readback-pair'&&c.pc===l.DATA_READBACK[1]&&c.instructionPage===3)inject(()=>{pair(c.mem,3840);pair(c.page(219));});
  if(mode==='wrong-readback-index'&&c.pc===l.DATA_READBACK[1]+3&&c.instructionPage===3)inject(()=>{c.mem[3558]++;});
  if(mode==='late-bank'&&c.pc===l.DATA_SUCCESS[1]+519&&c.instructionPage===3)inject(()=>pair(c.page(219)));
  if((mode==='partial-return'||mode==='direct-return')&&c.pc===l.DATA_SUCCESS[1]&&c.instructionPage===3)inject(()=>{
   c.mem[3545]=2;c.mem[3546]=1;c.mem[3548]=1;c.mem.set([1,1,rec[12],0,0],3540);
   c.mem[3525]=0;c.mem[3526]=0;c.mem[3524]=0;c.instructionPage=0;c.rom=c.instructionBanks[0];c.a=l.DOS1D_AFTER_FILE[1];c.pc=mode==='direct-return'?l.DOS1D_AFTER_FILE[1]:l.DOS1D_RESUME_FILE[1]+10;
  });
 });
 if(mode==='wrong-ticket'||mode==='wrong-token'||mode==='wrong-owner')output=file(m,1,tok);
 else {
  output=file(m,1,tok);
  if(mode==='reset-pending'||mode==='retire-pending'){
   assert.equal(c.mem[3545],1);assert(c.mem[27]||c.mem[33]);if(mode==='reset-pending')c.reset();else c.retireMedia();
   assert(!proof(m));assert(!c.currentVerifiedNativeOwnerGrant());return {mode};
  }
  if(mode==='lease-pending'){assert.equal(c.mem[3545],1);assert(c.mem[27]||c.mem[33]);c.mem[3254]=0;hit=true;}
  let n=0;while(c.mem[3545]===1){assert(n++<8);drain(m);output=file(m,2,65535);}
 }
 assert(hit,mode);m.setHook(null);assert(!proof(m),mode);assert(!c.currentVerifiedNativeOwnerGrant(),mode);assert.equal(c.mem[3254],0,mode);assert(!c.mem[27]&&!c.mem[33]&&c.mem[31]!==1,'drained HAL '+mode);
 // Late tamper may have already retired native success, but the
 // marker is revoked and a subsequent native fetch cannot return data.
 if(output?.[0]===1){const next=file(m,3,output[1],0);assert.notEqual(next[0],1,mode);assert.equal(next[3],0,mode);}
 state=c.mem[3545];m.finish();return {mode,status:output?.[0],state};
}
async function lifecycle(){
 const v=vector('file-boundaries.img'),m=await open(candidate,v),c=m.c;
 let g=c.currentVerifiedNativeOwnerGrant(),tok=seek(m,v,'FILE513.BIN');assert(c.armNextNativeFileProof(g,'FILE513.BIN'));let r=readFile(m,tok),p=proof(m);assert(p);
 assert.deepEqual(file(m,3,r[1]+1,0),[5,0,0,0,0]);assert(bare());
 assert.deepEqual(file(m,3,r[1],257),[9,0,0,0,0]);assert(bare());
 assert.equal(file(m,4,r[1]+1)[0],5);assert(bare());
 assert.equal(file(m,4,r[1])[0],1);assert(!bare());assert(c.currentVerifiedNativeOwnerGrant());
 function bare(){return c.isVerifiedNativeFileProofCurrent(p);}
 tok=seek(m,v,'FILE0.BIN');g=c.currentVerifiedNativeOwnerGrant();assert(c.armNextNativeFileProof(g,'FILE0.BIN'));r=readFile(m,tok);assert.equal(r[0],1);const empty=proof(m);assert(empty&&empty.handle===2&&empty.byteLength===0&&empty.fileRequests===0);assert(!bare());assert.equal(file(m,4,2)[0],1);
 tok=seek(m,v,'FILE1.BIN');assert(c.armNextNativeFileProof(c.currentVerifiedNativeOwnerGrant(),'FILE1.BIN'));r=readFile(m,tok);assert.equal(r[0],1);const fresh=proof(m);assert(fresh&&fresh.handle===3);const bank=c.page(219),old=bank[0];bank[0]^=1;assert(!proof(m));bank[0]=old;assert(!c.isVerifiedNativeFileProofCurrent(fresh));assert(!c.currentVerifiedNativeOwnerGrant());
 m.finish();return {mode:'negative-fetch-close-reopen-live-tamper',handles:[p.handle,empty.handle,fresh.handle]};
}
async function baselineSameChecksum(){
 const v=vector('SDK32.img'),m=await open(base,v),tok=seek(m,v,'LETTER.TXT');let hit=false,expected;
 m.setHook((c,l)=>{if(!hit&&c.pc===l.DATA_WORD[1]&&c.instructionPage===3){hit=true;expected=(c.mem[3840]+1)&65535;c.mem[3840]=expected;c.mem[3841]=(c.mem[3841]-1)&65535;}});
 const r=readFile(m,tok);assert(hit);assert.equal(r[0],1);m.setHook(null);const got=file(m,3,r[1],0);assert.equal(got[3],expected);assert(m.c.currentVerifiedNativeOwnerGrant());file(m,4,r[1]);m.finish();return {mode:'baseline-same-checksum-accepted',nativeStatus:r[0],changedWord:got[3]};
}
async function liveFault(mode){
 const v=vector('SDK32.img'),m=await open(candidate,v),c=m.c,l=m.labels,g=c.currentVerifiedNativeOwnerGrant(),tok=seek(m,v,'LETTER.TXT');assert(c.armNextNativeFileProof(g,'LETTER.TXT'));
 const result=readFile(m,tok),p=proof(m);assert(p);let hit=false,status=null;
 if(mode==='reset-live')c.reset();
 else if(mode==='retire-live')c.retireMedia();
 else if(mode==='mode-live'||mode==='exit-live'){
  if(mode==='mode-live'){const old=c.mem[2806];m.press(141);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===l.KEY_POLL[1]);}
  else closeApp(m);
 }else if(mode==='same-mode-event'){
  const old=c.mem[2806];m.press(88);m.until(()=>ready(c)&&c.mem[2806]!==old&&c.pc===l.KEY_POLL[1]);assert(c.isVerifiedNativeFileProofCurrent(p));assert.equal(file(m,4,result[1])[0],1);assert(!proof(m));return {mode};
 }else{
  if(mode==='fetch-read'){
   const rd=c.read.bind(c);c.read=(a,count=true)=>{const y=rd(a,count);if(!hit&&c.pc===l.DATA_FETCH[1]+317&&c.instructionPage===3&&a===28672&&c.bank===219){hit=true;return y^1;}return y;};
  }else if(mode==='fetch-result'){
   const wr=c.write.bind(c);c.write=(a,n)=>{if(!hit&&c.pc===l.DATA_FETCH[1]+593&&a===3543){hit=true;return wr(a,n^1);}return wr(a,n);};
  }else if(mode==='fetch-stale'){
   c.page(219)[0]^=1;hit=true;
  }
  const r=file(m,3,result[1],0);status=r[0];assert(hit);
  assert.notEqual(status,1,'bad fetch must fail before native completion');
 }
 assert(!proof(m),mode);assert(!c.isVerifiedNativeFileProofCurrent(p));assert(!c.currentVerifiedNativeOwnerGrant());
 return {mode,status};
}
async function oversize(){
 const v=vector('file-boundaries.img'),m=await open(candidate,v),c=m.c,g=c.currentVerifiedNativeOwnerGrant(),tok=seek(m,v,'FILE4097.BIN');assert(!c.armNextNativeFileProof(g,'FILE4097.BIN'));const r=file(m,1,tok);assert.equal(r[0],12);assert(!proof(m));assert(c.currentVerifiedNativeOwnerGrant());m.finish();return {mode:'oversize',status:r[0]};
}
async function expectationFaults(){
 const v=vector('file-boundaries.img'),m=await open(candidate,v),api=m.ctx.AtlasNativeFileProofAPI,bytes=new Uint8Array(fs.readFileSync(path.join(vectorDir,v.file))),rs=v.expect.records.map(r=>[...r.slice(1,15),0,0]),h=v.expect.header,idx=v.expect.records.indexOf(record(v,'FILE1.BIN'));
 assert(api.expectation(rs,h,bytes,'FILE1.BIN'));assert(api.expectation(rs,h,bytes,'FILE0.BIN'));assert(!api.expectation(rs,h,bytes,'FILE4097.BIN'));assert(!api.expectation(rs,h,bytes,'NOFILE.BIN'));assert(!api.expectation(rs,h,bytes,'file1.bin'));
 const bad=[];for(const [off,value] of [[9,0],[10,2],[11,4097],[12,1],[13,rs[idx][13]^1],[9,-1]]){
  const copy=rs.map(r=>r.slice());copy[idx][off]=value;assert(!api.expectation(copy,h,bytes,'FILE1.BIN'));bad.push(off);
 }
 const dup=[...rs,rs[idx]];assert(!api.expectation(dup,h,bytes,'FILE1.BIN'));
 const data=bytes.slice();data[rs[idx][9]*512+1]^=1;assert(!api.expectation(rs,h,data,'FILE1.BIN'));
 const payload=bytes.slice();payload[rs[idx][9]*512]^=1;assert(!api.expectation(rs,h,payload,'FILE1.BIN'));
 return {mode:'independent-expectation-malformed',rejections:12};
}
async function run(){
 const ledger={schema:'atlas-dos1f4-private-file-proof-v1',measurement:'functional guest instructions; isolated private fixture, not physical timing',positive:[],faults:[]};
 const v=vector('SDK32.img');
 for(const [vv,name,irq] of [[v,'LETTER.TXT',false],[v,'LETTER.TXT',true],...['FILE0.BIN','FILE1.BIN','FILE511.BIN','FILE512.BIN','FILE513.BIN','FILE4096.BIN'].map(n=>[vector('file-boundaries.img'),n,false])]){
  if(filter&&filter!=='positive'&&filter!==name)continue;const row=await positive(vv,name,irq);ledger.positive.push(row);console.log('PASS exact staged file and ordered fetch',row);
 }
 for(const mode of ['wrong-ticket','wrong-token','wrong-owner','record-tamper','wrong-lba','hal-word','same-checksum','pad','dropped-store','changed-store','skip-store','skip-readback','duplicate-readback','readback-pair','wrong-readback-index','late-bank','partial-return','direct-return','reset-armed','retire-armed','reset-pending','retire-pending','lease-pending']){
  if(filter&&filter!=='faults'&&filter!==mode)continue;const row=await fault(mode);ledger.faults.push(row);console.log('PASS denied',row);
 }
 if(!filter||filter==='lifecycle'){const row=await lifecycle();ledger.faults.push(row);console.log('PASS lifecycle',row);}
 if(!filter||filter==='baseline'){const row=await baselineSameChecksum();ledger.faults.push(row);console.log('PASS reproduced baseline vulnerability',row);}
 for(const mode of ['fetch-read','fetch-result','fetch-stale','reset-live','retire-live','same-mode-event','mode-live','exit-live']){
  if(filter&&filter!=='live'&&filter!==mode)continue;const row=await liveFault(mode);ledger.faults.push(row);console.log('PASS live proof lifecycle',row);
 }
 if(!filter||filter==='oversize'){const row=await oversize();ledger.faults.push(row);console.log('PASS bounded extent',row);}
 if(!filter||filter==='expectation'){const row=await expectationFaults();ledger.faults.push(row);console.log('PASS independent expectation',row);}
 if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else if(!filter)assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_dos1f4_file_proof_cycles_v1.json'))));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
