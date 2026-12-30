"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out]=process.argv.slice(2),v=vectors.find(x=>x.file==='SDK32.img');
const sha=x=>crypto.createHash('sha256').update(Buffer.from(x.buffer,x.byteOffset,x.byteLength)).digest('hex');
const a=machine(base,v),b=machine(candidate,v);
function snapshot(m){const c=m.c;return {status:c.mem[188],basic:Array.from(c.mem.slice(9990,9994)),text:sha(c.textFront),graphics:c.graphics,selector:c.instructionPage,bank:c.bank,protect:c.protect,owner:c.mem[3610],high:c.mem[3611]};}
const rows=[];
for(const m of [a,b]){m.irqCycles=0;const step=m.c.step.bind(m.c);m.c.step=()=>{if(m.c.saved)m.irqCycles++;return step();};}
assert.deepEqual(a.finish(),b.finish(),'boot hot path byte identical');
function command(m,t){const n=m.c.mem[187];m.send(t);m.until(()=>m.idle()&&m.c.mem[187]===((n+1)&65535));m.c.step();}
function paired(t,cold){
 const x=a.finish(),y=b.finish(),n=b.bankEvents.length,ia=a.irqCycles,ib=b.irqCycles;let actual=0;b.setHook((c,l)=>{if(c.pc===l.COLD_PAGE_ENTRY[1]&&c.instructionPage===4){actual++;assert.equal(c.mem[3526],2);}});
 command(a,t);command(b,t);b.setHook(null);const aa=a.finish(),bb=b.finish();
 assert.deepEqual(snapshot(a),snapshot(b),t);
 assert.equal(aa.sectors-x.sectors,bb.sectors-y.sectors);assert.equal(bb.reads-y.reads,0);assert.equal(bb.writes-y.writes,0);
 assert.equal(actual,cold?1:0,'cold entry '+t);
 if(cold){assert.equal(b.bankEvents.length-n,2);assert.equal(b.bankEvents[n][1],4);assert.equal(b.bankEvents[n+1][3],b.labels.COLD_RETURN_WRITE[1]);}
 else assert.equal(b.bankEvents.length,n);
 for(const q of [a,b])assert.deepEqual(Array.from(q.c.mem.slice(3523,3527)),[0,0,0,0]);
 const ai=a.irqCycles-ia,bi=b.irqCycles-ib;const d=(bb.cycles-y.cycles-bi)-(aa.cycles-x.cycles-ai);
 assert(cold?d>=0&&d<=350:d===0,('cycle regression '+t+' '+d));
 rows.push({command:t,status:b.c.mem[188],cold,baselineCycles:aa.cycles-x.cycles,candidateCycles:bb.cycles-y.cycles,extraForeground:d,baselineIrqCycles:ai,candidateIrqCycles:bi,text:bb.text});
 console.log('PASS paired shell',t,b.c.mem[188],d);
}
for(const [t,cold] of [['VERSION',true],['MONITOR',true],['ASM',true],['LIST 0',true],['TYPE LETTER.TXT',true],['MOUNT',false],['DIR A/B',true],['DIR ZZZZZZ.*',false],['DIR *.BAS',false],['MORE',false],['TYPE MISSING.TXT',true],['TYPE LETTER.TXT',false],['RUNGUI',true],['RUN LOOPDEMO.ATX',false],['FONT ATLAS.FNT',false],['BASIC COUNT.BAS',false],['SETUP LETTER.TXT',true],['SETUP BASIC.ASP',false]])paired(t,cold);
const ready=m=>m.c.mem[155]===14&&!m.c.mem[146]&&!m.c.textPending&&!m.c.mem[13619]&&!m.c.blitBusy&&!m.c.vgaDelay&&!m.c.modeDelay&&m.c.pc===m.labels.KEY_POLL[1];
function visual(m){const c=m.c;return {frame:sha(Uint16Array.from({length:204960},(_,i)=>c.word(c.frontBase+i))),state:sha(c.page(208+c.mem[2806]).slice(0,2112)),font:sha(c.page(213+c.mem[3001]).slice(0,2003)),...snapshot(m)};}
const writer=[];
for(const m of [a,b]){m.send('RUNGUI WRITER.ATX');m.until(()=>ready(m));}
assert.deepEqual(visual(a),visual(b),'actual Writer initial frame');
for(const k of [130,129,139,65,66,128,67,132,130,134,141,141]){
 const x=a.c.cycles,y=b.c.cycles,ia=a.irqCycles,ib=b.irqCycles,events=b.bankEvents.length;
 for(const m of [a,b]){const n=m.c.mem[2806];m.press(k);m.until(()=>ready(m)&&m.c.mem[2806]!==n);}
 const p=visual(a),q=visual(b);assert.deepEqual(p,q,'actual Writer event '+k);assert.equal(a.c.cycles-x-(a.irqCycles-ia),b.c.cycles-y-(b.irqCycles-ib),'hot Writer foreground cycle budget '+k);assert.equal(b.bankEvents.length,events);
 writer.push({key:k,baselineCycles:a.c.cycles-x,candidateCycles:b.c.cycles-y,baselineIrqCycles:a.irqCycles-ia,candidateIrqCycles:b.irqCycles-ib,frame:q.frame,state:q.state});console.log('PASS identical Writer event',k,b.c.cycles-y);
}
for(const m of [a,b]){m.press(140);m.until(()=>m.idle()&&!m.c.graphics&&m.c.mem[188]===69);}
assert.deepEqual(snapshot(a),snapshot(b));a.finish();b.finish();
const ledger={schema:'atlas-cold-shell-functional-v1',measurement:'functional guest instructions; no board timing',rows,writer};
if(out)fs.writeFileSync(out,JSON.stringify(ledger,null,2)+'\n');
else assert.deepEqual(ledger,JSON.parse(fs.readFileSync(path.join(__dirname,'../../Spec/atlas_cold_messages_host_cycles_v1.json'))));
console.log('PASS actual paired cold shell and hot Writer/BASIC/DIR commands');
