/* Functional real guest core trace: no extra guest instructions or I/O. */
const assert=require('node:assert/strict');
const {AtlasPlusCPU,alu}=require('./plus_core.js');
const {TraceSession}=require('./visual_trace_core.js');
const rom=[5,0xec10,3,0xe090,20,0xe308,6,0xea87]; // @5 D=A @3 D=D+A @20 M=D @6 0;JMP
const map=rom.map((word,pc)=>({pc,word,line:pc+1,source:['@5','D=A','@3','D=D+A','@20','M=D','@6','0;JMP'][pc],trigger:pc===3?'addition':null}));
function state(c){return [c.a,c.d,c.pc,c.cycles,c.irqEntries,c.irqReturns,c.unmodeledReads,c.unmodeledWrites,Array.from(c.mem),Array.from(c.pages.entries()).map(([k,v])=>[k,Array.from(v)])];}
const a=new AtlasPlusCPU(true),b=new AtlasPlusCPU(true);a.load(rom);b.load(rom);const t=new TraceSession(a,map);
assert.equal(t.runToTrigger(20).trigger,'addition');assert.equal(a.pc,3);assert.equal(a.cycles,3);
for(let i=0;i<3;i++)b.step();assert.deepEqual(state(a),state(b));
const e=t.step();assert.equal(e.before.d,5);assert.equal(e.before.a,3);assert.equal(e.alu.x,5);assert.equal(e.alu.y,3);assert.equal(e.alu.out,8);assert.equal(e.after.d,8);assert.deepEqual(e.memory,[]);b.step();
t.step();b.step();const w=t.step();b.step();assert.deepEqual(w.memory,[{op:'write',address:20,value:8}]);assert.equal(a.mem[20],8);assert.deepEqual(state(a),state(b));
// All control bit combinations, actual invoked read/write, old A even
// when A/D/M are all destinations. No invented additional memory access.
let checks=0;
for(let c=0;c<64;c++)for(const [x,y] of [[0,0],[1,1],[0xffff,0x8000],[0x1234,0xabcd]]){
 const p=new AtlasPlusCPU(true),q=new AtlasPlusCPU(true), word=0xf000|(c<<6)|(7<<3);p.load([word]);q.load([word]);p.a=q.a=10;p.d=q.d=x;p.mem[10]=q.mem[10]=y;const s=new TraceSession(p,[{pc:0,word,line:1,source:'AM D=M',trigger:null}]);const r=s.step();q.step();
 assert.equal(r.alu.out,alu(x,y,c));assert.equal(r.alu.y,y);assert.equal(r.alu.source,'M');assert.deepEqual(r.memory,[{op:'read',address:10,value:y},{op:'write',address:10,value:alu(x,y,c)}]);assert.deepEqual(state(p),state(q));checks+=5;
}
// IRQ changes final PC; trace must distinguish actual retirement from IRQ.
const irq=new AtlasPlusCPU(true);irq.load([10,0xea87,...Array(9).fill(0)]);irq.irqEnable=true;irq.irqMask=4;irq.irqPending=4;irq.vectors[2]=10;const q=new TraceSession(irq,[{pc:0,word:10,line:1,source:'@10'}]);const i=q.step();assert.equal(i.after.pc,10);assert.equal(i.irq.entry,true);assert.equal(i.irq.return,false);assert.equal(i.alu,null);
const bad=new AtlasPlusCPU();bad.load([1]);assert.throws(()=>new TraceSession(bad,[{pc:0,word:2,line:1,source:'@2'}]));
const beforeRead=bad.read,beforeWrite=bad.write;const trace=new TraceSession(bad,[{pc:0,word:1,line:1,source:'@1'}]);trace.step();assert.throws(()=>trace.step());assert.equal(bad.read,beforeRead);assert.equal(bad.write,beforeWrite);
console.log('PASS real functional CPU signal trace, PC trigger, old-A bus operations, state equality and IRQ',checks,'checks');
