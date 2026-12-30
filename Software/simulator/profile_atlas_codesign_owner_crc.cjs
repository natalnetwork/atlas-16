"use strict";
// Read-only instrumentation of real, pinned, isolated native owner launches.
// No modification of ROM or authority, no private data beyond public SDK fixture.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out,paramsPath]=process.argv.slice(2);
const p=JSON.parse(fs.readFileSync(paramsPath)),v=vectors.find(x=>x.file==='SDK32.img');
const ready=c=>c.mem[155]===14&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.blitBusy&&!c.vgaDelay&&!c.modeDelay;
const get=c=>c.currentVerifiedNativeOwnerGrant();
async function open(html,allow){const m=machine(html,v,true,allow);m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);return m;}
function launch(m,command,grant){m.send(command);m.until(()=>ready(m.c)&&m.c.pc===m.labels.KEY_POLL[1]&&!m.c.saved&&(!grant||!!get(m.c)));}
function close(m){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
function crc(words){let s=0xffffffff;for(const w of words)for(let bit=15;bit>=0;bit--)s=((s<<1)^((((s>>>31)^(w>>>bit))&1)?0x04c11db7:0))>>>0;return s;}
(async()=>{
 const pairs=[];
 for(const [command,fileName,mode,interrupt=false] of [['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI'],['RUN COUNTER.ATX','COUNTER.ATX','TEXT'],['RUNGUI WRITER.ATX','WRITER.ATX','GUI'],['RUNGUI COUNTER.ATX','COUNTER.ATX','GUI',true]]){
   const a=await open(base,false),b=await open(candidate,true),c=b.c,l=b.labels;
   assert(a.c.armNextNativeApplicationProof(a.proof(),fileName,mode));assert(c.armNextNativeOwnerPublication(b.proof(),fileName,mode));
   let records=[],active=null,readCount=0,irqInjected=false,commit=false;
   b.setHook((c,l)=>{
     if(c.instructionPage!==p.page || c.mem[3525]!==11)return;
     if(c.pc===l.APP_READ[1]+2){
        readCount++;
        if(interrupt&&!irqInjected){assert(c.irqEnable);c.irqPending|=4;irqInjected=true;}
     }
     if(c.pc===p.start){
        assert(!active);const words=Array.from(c.mem.slice(p.buf,p.buf+19));
        assert.equal(words[18],records.length);active={words,retirements:0};
     }
     if(c.pc>=p.start&&c.pc<p.end){assert(active);active.retirements++;}
     if(c.pc===l.APP_CRC_DONE[1]){
        assert(active);const actual=((c.mem[p.hi]<<16)|c.mem[p.lo])>>>0;
        assert.equal(actual,crc(active.words));assert.equal(c.mem[p.return_addr],l.APP_CRC_DONE[1]);
        records.push({...active,crc:actual.toString(16).padStart(8,'0')});active=null;
     }
     if(c.pc===l.APP_COMMIT[1]+22)commit=true;
   });
   launch(a,command,false);launch(b,command,true);
   const grant=get(c);assert(grant&&commit&&!active);
   if(interrupt)assert(irqInjected);assert.equal(records.length,v.expect.records.length);assert.equal(readCount,16*records.length);
   b.setHook(null);close(a);close(b);assert(!get(c));
   const x=a.finish(),y=b.finish();assert.equal(x.text,y.text);assert.equal(x.sectors,y.sectors);assert.equal(x.writes,y.writes);assert.equal(y.reads-x.reads,readCount);assert.equal(c.irqEntries,c.irqReturns);
   const crcRetirements=records.reduce((n,r)=>n+r.retirements,0);
   pairs.push({command,interrupt,readCount,baseline:x,candidate:y,extra:y.cycles-x.cycles,crcRetirements,otherDelta:y.cycles-x.cycles-crcRetirements,records});
   console.log('PASS actual owner CRC attribution',command,crcRetirements,y.cycles-x.cycles);
 }
 fs.writeFileSync(out,JSON.stringify({pairs},null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1;});
