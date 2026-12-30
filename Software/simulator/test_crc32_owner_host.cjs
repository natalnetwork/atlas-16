"use strict";
// Actual pinned host proof/guest programs + explicit test-only arithmetic
// adapter. Guest instructions are functional retirements, NOT FPGA timing.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out]=process.argv.slice(2);
const v=vectors.find(x=>x.file==='SDK32.img'),raw=fs.readFileSync(path.join(vectorDir,v.file));
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
function crcAdapter(c,present){
  let active=false,fault=false,count=0,remaining=0,crc=0xffffffff,word=0,mode='normal',words=null;
  let owner={cap:0,ctrl:0,data:0,status:0,result:0};
  const clear=()=>{active=false;fault=false;count=0;remaining=0;crc=0xffffffff;word=0;words=null;};
  const fail=()=>{clear();fault=true;};
  const rd=c.read.bind(c),wr=c.write.bind(c),step=c.step.bind(c),reset=c.reset.bind(c);
  const scope=()=>{assert.equal(c.mem[3526],1,'CRC accesses confined to real private gate');assert([3,4].includes(c.instructionPage));return c.mem[3525]===11;};
  const ready=()=>active&&!fault&&!remaining&&count<19,done=()=>active&&!fault&&!remaining&&count===19;
  c.read=(a,countRead=true)=>{
    a&=32767;
    if(a<0x6600||a>0x6607)return rd(a,countRead);
    if(c.saved)return 0;
    const o=scope();
    if(o&&a===0x6600)owner.cap++;
    if(!present)return 0;
    if(a===0x6600)return 0xc319;
    if(a===0x6602){if(o)owner.status++;const status=(count<<8)|(fault?8:0)|(done()?4:0)|(remaining?2:0)|(ready()?1:0);
      if(o&&mode==='stuck_busy'&&count===1)return 0x0102;return status;}
    if(a===0x6604||a===0x6605){if(o)owner.result++;if(!done())return 0;
      const x=a===0x6604?crc>>>16:crc&65535;return o&&mode==='wrong_result'&&a===0x6604?x^1:x;}
    return 0;
  };
  c.write=(a,n)=>{
    a&=32767;n&=65535;
    if(a<0x6600||a>0x6607)return wr(a,n);
    if(c.saved)return;
    const o=scope();
    assert(present,'absent capability never receives write');
    if(a===0x6601){if(o)owner.ctrl++;if(n===0){clear();return;}
      if(n===1&&!active&&!fault&&!remaining){clear();active=true;words=Array.from(c.mem.slice(3280,3299));return;}
      fail();return;}
    if(a===0x6603&&ready()){if(o)owner.data++;assert.equal(n,words[count],'exact relocated input order');count++;word=n;remaining=16;return;}
    fail();
  };
  c.step=()=>{
    // Two illustrative local CRC bit edges per functional CPU step;
    // measured real clock counts are in independent RTL ledgers.
    for(let i=0;i<2&&remaining;i++){const bit=(crc>>>31)^(word>>>15);crc=((crc<<1)^(bit?0x04c11db7:0))>>>0;word=(word<<1)&65535;remaining--;}
    return step();
  };
  c.reset=(...args)=>{clear();return reset(...args);};
  return {setMode:x=>{mode=x;},owner:()=>({...owner}),clean:()=>!active&&!fault&&!count&&!remaining};
}
async function open(html,profile){
  const m=machine(html,v,true,true);
  const dev=profile==='baseline'?null:crcAdapter(m.c,profile!=='absent');
  m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);
  assert(m.proof());if(dev){assert(dev.clean());dev.setMode(profile);}
  assert(m.c.armNextNativeOwnerPublication(m.proof(),'COUNTER.ATX','GUI'));
  return {m,dev};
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
function drain(m){const c=m.c;let n=0;while(c.mem[27]||c.mem[33]||c.mem[31]===1){assert(n++<10000);fixture(m,'SECTOR_STEP','CONSOLE_STEP');}}
function readFile(m,tok){let r=file(m,1,tok);let n=0;while(m.c.mem[3545]===1){assert(n++<8);drain(m);r=file(m,2,65535);}return r;}
function closeApp(m){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
function grant(c){return c.currentVerifiedNativeOwnerGrant();}
function launch(m,expect,profile){
 const c=m.c,l=m.labels;
 const start=c.cycles;let at=0,returned=false,reads=0,irq=false,tampered=false;
 m.setHook((c,l)=>{
   if(c.pc===l.DOS1D_APP_BOUNDARY[1]&&c.mem[3254]===6){assert(!at);at=c.cycles;assert(!grant(c));}
   if(c.pc===l.APP_READ[1]+2&&c.instructionPage===4){
     if(profile==='crc_valid_tamper'&&!tampered){
       // The test fault changes a record and its CRC consistently. Native
       // CRC can legitimately pass; the independent host must still deny.
       tampered=true;const bank=c.page(218);bank[0]^=1;let crc=0xffffffff;
       for(const w of [...bank.slice(0,14),...c.mem.slice(3255,3259),0])
         for(let bit=15;bit>=0;bit--)crc=((crc<<1)^((((crc>>>31)^((w>>>bit)&1)))?0x04c11db7:0))>>>0;
       bank[14]=crc>>>16;bank[15]=crc&65535;
     }
     reads++;assert(!grant(c));
   }
   if(expect&&!irq&&c.pc===l.WIDE_CHECK_CRC[1]&&c.instructionPage===4&&c.irqEnable){irq=true;c.irqPending|=4;}
   if(at&&c.pc===l.DOS1D_CHECK_RETURN[1])returned=true;
 });
 m.send('RUNGUI COUNTER.ATX');m.until(()=>ready(c)&&c.pc===l.KEY_POLL[1]&&!c.saved&&(!expect||!!grant(c)));
 m.setHook(null);assert(at&&returned);
 assert.equal(!!grant(c),expect);
 if(expect){const g=grant(c);assert.equal(g.kind,'native-owner-grant-fixture');assert.equal(g.owner,1);assert.equal(g.filename,'COUNTER.ATX');assert.equal(g.recordWords,16*v.expect.records.length);assert.equal(reads,g.recordWords);assert(!c.isVerifiedNativeOwnerGrantCurrent({...g}));}
 else{
   assert.equal(reads,profile==='crc_valid_tamper'?16*v.expect.records.length:16);
   assert.equal(c.mem[3254],0);
   if(profile==='crc_valid_tamper'){
     assert(tampered&&c.mem[3521]===2,'native CRC may pass, but host-valid lease revoked');
   }
 }
 return {launch:c.cycles-start,ownerCycles:c.cycles-at,reads,irqInjected:irq,tampered};
}
function verifyFile(m){
 const name='LETTER.TXT',r=v.expect.records.find(r=>Buffer.from(r.slice(2,10).flatMap(w=>[w&255,w>>8])).subarray(0,r[1]).toString()===name);
 assert(r);let q=query(m,1,0,name);assert.equal(q[0],1);const tok=q[1];let steps=0;
 do{q=query(m,2,tok);assert(++steps<=v.expect.records.length);}while(q[0]===3);
 assert.equal(q[0],1);assert.equal(q[2],v.expect.records.indexOf(r));assert.deepEqual(q.slice(3,12),r.slice(1,10));assert.deepEqual(q.slice(12),r.slice(10,15));
 const g=grant(m.c);assert(g);assert(m.c.armNextNativeFileProof(g,name));assert(!m.c.currentVerifiedNativeFileProof());
 const ret=readFile(m,tok);assert.equal(ret[0],1);
 const proof=m.c.currentVerifiedNativeFileProof();assert(proof&&m.c.isVerifiedNativeFileProofCurrent(proof));
 assert(!m.c.isVerifiedNativeFileProofCurrent({...proof}));assert.equal(proof.byteLength,r[12]);assert.equal(proof.fileWordStores,r[11]*256);
 const output=[];
 for(let i=0;i<Math.ceil(r[12]/2);i++){const expect=raw[r[10]*512+2*i]|(raw[r[10]*512+2*i+1]<<8);assert.deepEqual(file(m,3,ret[1],i),[1,ret[1],r[12],expect,Math.min(2,r[12]-2*i)]);output.push(expect);}
 assert.equal(file(m,4,ret[1])[0],1);assert(!m.c.isVerifiedNativeFileProofCurrent(proof));assert(grant(m.c));
 return {bytes:r[12],words:output.length,sectors:r[11],steps};
}
(async()=>{
 const profiles=[];
 for(const profile of ['baseline','absent','enabled','stuck_busy','wrong_result','crc_valid_tamper']){
   const {m,dev}=await open(profile==='baseline'?base:candidate,profile);
   const expect=!['wrong_result','crc_valid_tamper'].includes(profile),l=launch(m,expect,profile);
   if(dev){
      const o=dev.owner();
      assert.equal(o.cap,profile==='wrong_result'?1:v.expect.records.length);
      assert.equal(o.ctrl,profile==='absent'?0:3*o.cap);
      assert.equal(o.data,profile==='absent'?0:profile==='stuck_busy'?o.cap:19*o.cap);
      assert.equal(o.result,profile==='absent'||profile==='stuck_busy'?0:2*o.cap);
      assert(dev.clean());
   }
   const f=expect?verifyFile(m):null;if(profile==='crc_valid_tamper')assert.equal(query(m,1,0,'*')[0],10,'actual private gate denies revoked CRC-valid record');if(dev)assert(dev.clean());
   closeApp(m);assert(!grant(m.c));assert(!m.c.currentVerifiedNativeFileProof());
   const finish=m.finish();
   profiles.push({profile,...l,file:f,finish,crc:dev?.owner()??null});
   console.log('PASS actual CRC host/owner/file',profile,l.ownerCycles,l.reads,finish.cycles);
 }
 const [a,b,c,d,e,f]=profiles;
 for(const x of [b,c,d]){assert.deepEqual(x.file,a.file);assert.equal(x.finish.text,a.finish.text);assert.equal(x.finish.sectors,a.finish.sectors);assert.equal(x.finish.writes,a.finish.writes);assert.equal(x.finish.reads,a.finish.reads);}
 assert(c.ownerCycles<a.ownerCycles&&b.ownerCycles>a.ownerCycles);assert(e.file===null&&f.file===null&&f.tampered);
 if(out)fs.writeFileSync(out,JSON.stringify({schema:'atlas-crc32-owner-host-v1',measurement:'functional guest instructions with actual private host witness + separate modeled CRC adapter; not physical timing',profiles},null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1;});
