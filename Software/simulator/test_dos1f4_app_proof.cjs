"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out,filter]=process.argv.slice(2),v=vectors.find(x=>x.file==='SDK32.img');
const boundary=vectors.find(x=>x.file==='app-boundaries.img');assert(boundary,'generate app-boundaries fixture first');
function name(r){return Buffer.from(r.slice(2,10).flatMap(w=>[w&255,w>>8])).subarray(0,r[1]).toString();}
async function open(html=candidate,vec=v){const m=machine(html,vec,true);m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);return m;}
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
function launch(m,command){m.send(command);m.until(()=>ready(m.c));}
function close(m){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
function proof(c){return c.currentVerifiedNativeApplicationProof();}
function arm(m,p,file,mode){return m.c.armNextNativeApplicationProof(p,file,mode);}
async function main(){
 const ledger={schema:'atlas-dos1f4-app-payload-proof-v1',measurement:'functional guest instructions; no physical timing',pairs:[],faults:[]};
 for(const [command,file,mode,interrupt=false] of [['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI'],['RUN COUNTER.ATX','COUNTER.ATX','TEXT'],['RUNGUI WRITER.ATX','WRITER.ATX','GUI'],['RUNGUI NUMFIELD.ATX','NUMFIELD.ATX','GUI'],['RUNGUI MAXAPP.ATX','MAXAPP.ATX','GUI'],['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI',true]]){
  if(filter&&filter!=='positive')continue;
  const vec=file==='MAXAPP.ATX'?boundary:v,a=await open(base,vec),b=await open(candidate,vec);const old=a.proof(),checked=b.proof();
  assert.equal(typeof b.c.armNextNativeApplicationProof,'function','missing explicit app proof arm');assert(!arm(b,{...checked},file,mode));assert(!arm(b,checked,'../BAD.ATX',mode));assert(!arm(b,checked,file,'ANY'));
  assert(a.c.armNextNativeLookupRecheck(old));assert(arm(b,checked,file,mode));assert(!arm(b,checked,file,mode));
  let premature=0,found=null,oldLookup=null,owner=false,irqA=false,irqB=false;
  const inject=(c,l,which)=>{if(interrupt&&c.pc===l.SHELL_APP_RENDER_OK[1]+3){assert(c.irqEnable);c.irqPending|=4;if(which==='a')irqA=true;else irqB=true;}};a.setHook((c,l)=>inject(c,l,'a'));
  const r=vec.expect.records.find(x=>name(x)===file);const [lba,sectors,size,hi,checksum]=r.slice(10,15);assert.equal(hi,0);
  b.setHook((c,l)=>{inject(c,l,'b');if(c.pc===l.DOS1D_LOOKUP_RETURN[1]+1)oldLookup=c.currentVerifiedNativeLookupRecheck();if(c.pc===l.DOS_OWNER_ISSUE_DONE[1]){owner=true;assert(!proof(c));assert(!c.currentVerifiedNativeLookupRecheck());}if(c.mem[155]!==14){if(proof(c))premature++;}});
  launch(a,command);launch(b,command);if(interrupt){assert(irqA&&irqB);assert.equal(a.c.saved?.pc,a.labels.SHELL_APP_RENDER_OK[1]+4);assert.equal(b.c.saved?.pc,b.labels.SHELL_APP_RENDER_OK[1]+4);assert(!proof(b.c));for(const c of [a.c,b.c]){for(let i=0;c.saved&&i<64;i++)c.step();assert(!c.saved,"actual timer return must be bounded");}}a.c.step();b.c.step();found=proof(b.c);assert(found,'actual app proof missing '+command);assert(owner&&oldLookup&&premature===0);assert.notEqual(found,oldLookup);assert.equal(found.kind,'app-payload-proof');assert.equal(found.filename,file);assert.equal(found.mode,mode);assert.equal(found.byteLength,size);assert.equal(found.owner,b.c.mem[3610]);assert.equal(found.owner,b.c.mem[3611]);assert.equal(found.entryCount,vec.expect.records.length);assert.equal(found.fileRequests,sectors);assert.equal(found.halReadStrobes,sectors);assert.equal(found.fileSectorReads,sectors);assert.equal(found.fileWordStores,sectors*256);assert.equal(found.nativeValidationReads,(size-24)/2);assert.equal(found.nativeValidatedInstructions,(size-24)/4);assert.equal(found.imageWordStores,size/2);assert.equal(found.sha256,vec.pin);assert(Object.isFrozen(found));assert(b.c.isVerifiedNativeApplicationProofCurrent(found));assert(!b.c.isVerifiedNativeApplicationProofCurrent({...found}));assert(!b.c.isVerifiedNativeLookupRecheckCurrent(oldLookup));assert(!b.c.isVerifiedNativeCheckCurrent(checked));assert.equal(b.c.mem[3254],0);assert.equal(b.c.mem[3521],4);
  b.setHook(null);close(a);close(b);assert(!b.c.isVerifiedNativeApplicationProofCurrent(found));assert(!arm(b,checked,file,mode));const x=a.finish(),y=b.finish();assert.deepEqual([a.c.irqEntries,a.c.irqReturns],[b.c.irqEntries,b.c.irqReturns]);assert.deepEqual(x,y,'host-only candidate guest behavior and timing');ledger.pairs.push({command,file,mode,interrupt,size,sectors,checksum,counts:[found.fileRequests,found.halReadStrobes,found.fileSectorReads,found.fileWordStores,found.nativeValidationReads,found.nativeValidatedInstructions,found.imageWordStores],baseline:x,candidate:y,irqEntries:b.c.irqEntries,irqReturns:b.c.irqReturns});console.log('PASS actual app proof',command,size,sectors);
 }
 // Real failure paths with valid native program outcome where possible.
 for(const mode of ['unarmed','lookup-only','wrong-name','wrong-mode','unrelated','type','basic','missing','legacy','too-big','bad-header','pad-bad','sum-bad','stage-tamper','copy-tamper','owner-tamper','mode-tamper','same-checksum-line','decoded-file-store','decoded-copy-store','wrong-lba-substitute','retained-bank','cache-tamper','force-file-success','force-file-final','force-atx-validation','force-atx-ok','force-owner','force-render','reset','retire','media-replay','pending-reset','pending-retire','live-bank-revoke','live-owner-revoke','owner-exhaustion','fresh-owner']){
  if(filter&&mode!==filter)continue;
  const badFiles={'too-big':'TOOBIG.ATX','bad-header':'BADHDR.ATX','pad-bad':'PADBAD.ATX','sum-bad':'SUMBAD.ATX'};
  const maxCases=['stage-tamper','copy-tamper','same-checksum-line','force-file-success','force-file-final','force-atx-validation','force-atx-ok'];
  const file=badFiles[mode]||(maxCases.includes(mode)?'MAXAPP.ATX':mode==='missing'?'NOAPP.ATX':mode==='legacy'?'LOOPDEMO.ATX':mode==='wrong-name'?'WRITER.ATX':mode==='basic'?'COUNT.BAS':'COUNTER.ATX');
  const vec=badFiles[mode]||maxCases.includes(mode)?boundary:v;
  const m=await open(candidate,vec),p=m.proof();if(mode==='lookup-only')assert(m.c.armNextNativeLookupRecheck(p));else if(mode!=='unarmed')assert(arm(m,p,file,mode==='wrong-mode'||mode==='basic'?'TEXT':'GUI'));
  let touched=false,restored=false,originalD=0;
  const l=m.labels,c=m.c,command='RUNGUI '+(maxCases.includes(mode)?file:'COUNTER.ATX');
  const rec=vec.expect.records.find(x=>name(x)===file),raw=fs.readFileSync(path.join(vectorDir,vec.file));
  const words=rec?Array.from({length:rec[11]*256},(_,i)=>raw.readUInt16LE(rec[10]*512+2*i)):[];
  if(mode==='unrelated')m.cmd('VERSION',2);
  if(mode==='reset'){c.reset();assert(!proof(c));assert(!arm(m,p,'COUNTER.ATX','GUI'));ledger.faults.push(mode);continue;}
  if(mode==='retire'){c.retireMedia();assert(!proof(c));assert(!arm(m,p,'COUNTER.ATX','GUI'));ledger.faults.push(mode);continue;}
  if(mode==='media-replay'){await c.verifyMediaPin(v.pin);assert(!arm(m,p,'COUNTER.ATX','GUI'));}
  if(mode==='owner-exhaustion'){c.mem[3611]=65535;launch(m,command);c.step();assert.equal(c.mem[3610],0);assert.equal(c.mem[3611],65535);assert(!proof(c));ledger.faults.push(mode);close(m);continue;}
  if(mode==='fresh-owner'){launch(m,command);c.step();const first=proof(c);assert(first&&first.owner===1);close(m);assert(!c.isVerifiedNativeApplicationProofCurrent(first));await m.arm(true);m.cmd('MOUNT',6);const again=m.proof();assert(arm(m,again,'COUNTER.ATX','GUI'));launch(m,command);c.step();const fresh=proof(c);assert(fresh&&fresh.owner===2&&fresh.generation>first.generation);assert(!c.isVerifiedNativeApplicationProofCurrent(first));assert(c.isVerifiedNativeApplicationProofCurrent(fresh));close(m);ledger.faults.push(mode);continue;}

  if(mode==='missing'){m.cmd('RUNGUI NOAPP.ATX',9);assert(!proof(c));ledger.faults.push(mode);continue;}
  if(mode==='legacy'){m.cmd('RUNGUI LOOPDEMO.ATX',68);assert(!proof(c));ledger.faults.push(mode);continue;}
  if(mode==='type'||mode==='basic'){m.cmd(mode==='type'?'TYPE COUNTER.ATX':'BASIC COUNT.BAS',mode==='type'?7:73);assert(!proof(c));assert.equal(m.finish().nativeCheckedWrites,1,'app arm must not even recheck unrelated command');ledger.faults.push(mode);continue;}
  if(badFiles[mode]){m.send('RUNGUI '+file);m.until(()=>m.idle());assert(!proof(c));assert.notEqual(c.mem[188],69);ledger.faults.push(mode);console.log('PASS denied',mode,c.mem[188]);continue;}
  if(mode==='pending-reset'||mode==='pending-retire'){m.send(command);m.until(()=>c.pc===l.FILE_FINAL[1]);assert(!proof(c));if(mode==='pending-reset')c.reset();else c.retireMedia();assert(!proof(c));assert(!arm(m,p,'COUNTER.ATX','GUI'));ledger.faults.push(mode);continue;}
  if(mode==='live-bank-revoke'||mode==='live-owner-revoke'){launch(m,command);c.step();const q=proof(c);assert(q);const old=mode==='live-bank-revoke'?c.page(218)[0]:c.mem[3610];if(mode==='live-bank-revoke')c.page(218)[0]^=1;else c.mem[3610]++;assert(!proof(c));if(mode==='live-bank-revoke')c.page(218)[0]=old;else c.mem[3610]=old;assert(!c.isVerifiedNativeApplicationProofCurrent(q));ledger.faults.push(mode);close(m);continue;}

  m.setHook((c,l)=>{
   if(touched&&!restored&&mode==='decoded-file-store'&&c.pc===l.FILE_STORE_WORD[1]+5){c.mem[4096]=words[0];c.d=originalD;restored=true;}
   if(touched&&!restored&&mode==='decoded-copy-store'&&c.pc===l.ATX3_COPY[1]+10){c.mem[14752]=words[0];c.d=originalD;restored=true;}
   if(touched&&!restored&&mode==='wrong-lba-substitute'&&c.storageDone&&c.storageValid&&c.requestLBA===rec[10]+1){c.storageLine.set(words.slice(0,256));c.mem[132]=rec[10];restored=true;}
   if(touched)return;
   if(mode==='decoded-file-store'&&c.pc===l.FILE_STORE_WORD[1]+4){originalD=c.d;assert.equal(originalD,words[0]);c.d^=1;touched=true;}
   if(mode==='decoded-copy-store'&&c.pc===l.ATX3_COPY[1]+9){originalD=c.d;assert.equal(originalD,words[0]);c.d^=1;touched=true;}
   if(mode==='wrong-lba-substitute'&&c.pc===l.FILE_SUBMIT[1]){assert.equal(c.mem[132],rec[10]);c.mem[132]++;touched=true;}
   if(mode==='stage-tamper'&&c.pc===l.ATX3_LOAD[1]){assert.equal(c.mem[6141],0);assert.equal(c.mem[6143],0);c.mem[6141]=1;c.mem[6143]=65535;touched=true;}
   if(mode==='copy-tamper'&&c.pc===l.SHELL_APP_START_MODE[1]){assert.equal(c.mem[2781],0);assert.equal(c.mem[2783],0);c.mem[2781]=1;c.mem[2783]=65535;touched=true;}
   if(mode==='owner-tamper'&&c.pc===l.DOS_OWNER_ISSUE_DONE[1]){c.mem[3610]=2;c.mem[3611]=2;touched=true;}
   if(mode==='mode-tamper'&&c.pc===l.SHELL_APP_START_MODE[1]){c.mem[2802]=1;touched=true;}
   if(mode==='same-checksum-line'&&c.storageDone&&c.storageValid&&c.requestLBA===rec[10]+rec[11]-1&&c.storageLine){assert.equal(c.storageLine[253],0);assert.equal(c.storageLine[255],0);c.storageLine[253]=1;c.storageLine[255]=65535;touched=true;}
   if(mode==='retained-bank'&&c.pc===l.SHELL_APP_START_MODE[1]){c.page(218)[0]^=1;touched=true;}
   if(mode==='cache-tamper'&&c.pc===l.SHELL_APP_START_MODE[1]){c.mem[6912]^=1;touched=true;}
   if(mode==='force-file-success'&&c.pc===l.FILE_READ_BEGIN[1]){c.mem.set(words,4096);c.mem[124]=rec[12];c.mem[43]=0;c.mem[44]=11;c.pc=l.FILE_SUCCESS[1];touched=true;}
   if(mode==='force-file-final'&&c.pc===l.FILE_FINAL[1]+1){c.pc=l.FILE_SUCCESS[1];touched=true;}
   if(mode==='force-atx-validation'&&c.pc===l.ATX3_CHECK_NEXT[1]){c.mem[2788]=0;c.mem[2787]=4096+rec[12]/2;c.pc=l.ATX3_VALIDATED[1];touched=true;}
   if(mode==='force-atx-ok'&&c.pc===l.ATX3_VALIDATED[1]){for(let i=0;i<rec[12]/2;i++)c.mem[i<1632?14752+i:2368+i-1632]=words[i];c.pc=l.ATX3_OK[1];touched=true;}
   if(mode==='force-owner'&&c.pc===l.SHELL_APP_START_MODE[1]){c.mem[3615]=0;c.mem[3610]=1;c.mem[3611]=1;c.pc=l.DOS_OWNER_ISSUE_DONE[1];touched=true;}
   if(mode==='force-render'&&c.pc===l.SHELL_APP_RENDER_OK[1]){c.mem[155]=14;c.pc=l.SHELL_APP_RENDER_OK[1]+4;touched=true;}
  });
  m.send(command);m.until(()=>ready(c)||m.idle()||c.pc===l.DOS_OWNER_STOP[1]);
  if(ready(c))c.step();
  if(maxCases.includes(mode)||['force-owner','force-render','decoded-file-store','decoded-copy-store','wrong-lba-substitute'].includes(mode))assert(ready(c),mode+' must reach actual native application; independent proof alone denies');
  if(['wrong-name','wrong-mode','unrelated','unarmed'].includes(mode))assert.equal(m.finish().nativeCheckedWrites,1);
  if(['decoded-file-store','decoded-copy-store','wrong-lba-substitute'].includes(mode))assert(restored,mode+' restored actual native input');assert(!proof(c),mode+' must not produce app proof');if(['stage-tamper','copy-tamper','owner-tamper','mode-tamper','same-checksum-line','decoded-file-store','decoded-copy-store','wrong-lba-substitute','retained-bank','cache-tamper','force-file-success','force-file-final','force-atx-validation','force-atx-ok','force-owner','force-render'].includes(mode))assert(touched,mode);assert.notEqual(c.mem[3254],6);ledger.faults.push(mode);console.log('PASS denied',mode);
 }
 if(!filter){if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');else assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_dos1f4_app_proof_cycles_v1.json'))).functional);}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
