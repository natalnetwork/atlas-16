const assert=require("node:assert/strict");
const fs=require("node:fs");
const {AtlasPlusCPU}=require("./plus_core.js");
const rom=fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16));
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));
function until(cpu,predicate,max=2000000){
 for(let n=0;n<max;n++){cpu.step();if(predicate())return;}
 throw Error("functional step budget exceeded PC="+cpu.pc);
}
function char(cpu,ch){
 const old=cpu.mem[24];cpu.keyboard=ch;
 until(cpu,()=>cpu.mem[156]!==old,10000);
 for(let i=0;i<500;i++)cpu.step();
 cpu.keyboard=0;until(cpu,()=>cpu.mem[23]===0,200000);
}
function screenText(cpu,row,col,text){
 for(let i=0;i<text.length;i++)for(let y=0;y<8;y++){
  const index=(32+row*8+y)*32+col+i;
  assert.equal(cpu.screenWord(index),cpu.mem[6144+(text.charCodeAt(i)-32)*8+y],row+":"+col+":"+text);
 }
}
function command(cpu,text,count,outcome){
 for(const ch of text)char(cpu,ch.charCodeAt(0));
 char(cpu,128);
 until(cpu,()=>cpu.mem[155]===1&&cpu.mem[187]===count,500000);
 assert.equal(cpu.mem[188],outcome,text);
}
let n=0;
for(const plus of [false,true]){
 const cpu=new AtlasPlusCPU(plus);cpu.load(rom);cpu.setDisk(disk);
 until(cpu,()=>cpu.mem[155]===1);
 assert.equal(cpu.mem[16],plus?0x1601:0x1602);
 assert.equal(cpu.mem[142],2);assert.equal(cpu.mem[143],7);screenText(cpu,0,0,"ATLAS> ");
 command(cpu,"VERSION",1,2);screenText(cpu,1,0,"ATLAS OS 0.1");
 command(cpu,"MOUNT",2,plus?6:8);
 if(plus){
  command(cpu,"TYPE A",3,7);assert.equal(cpu.mem[131],11);
  assert.equal(cpu.mem[4096],0x6548);screenText(cpu,5,0,"Hello");screenText(cpu,6,0,"World");
  command(cpu,"DIR",4,16);assert.equal(cpu.mem[245],17);screenText(cpu,0,0,"A");screenText(cpu,16,0,"MORE");
  command(cpu,"MORE",5,16);assert.equal(cpu.mem[246],17);screenText(cpu,0,0,"F015");
  assert.ok(cpu.irqReturns>0);
 }else assert.equal(cpu.irqReturns,0);
 assert.equal(cpu.bank,0);
 n++;
}
const cpu=new AtlasPlusCPU(true);
cpu.write(0x6430,2);cpu.write(0x7000,0xbeef);cpu.write(0x6430,3);assert.equal(cpu.read(0x7000),0);
cpu.write(0x6430,0x4002);cpu.write(0x7000,0x1234);assert.equal(cpu.read(0x7000),0xbeef);
// Exact functional IRQ save/return with acknowledgment; no nesting.
const irq=new AtlasPlusCPU(true), words=Array(20).fill(0);
words[0]=5;words[1]=0xea87;words[10]=4;words[11]=0xec10;words[12]=0x6473;
words[13]=0xe308;words[14]=0x6475;words[15]=0xefc8;
irq.load(words);irq.d=0x1234;irq.vectors[2]=10;irq.irqMask=4;irq.irqEnable=true;irq.irqPending=4;
irq.step();assert.equal(irq.pc,10);assert.ok(irq.saved);assert.equal(irq.saved.pc,1);
for(let i=0;i<6;i++)irq.step();
assert.equal(irq.pc,1);assert.equal(irq.a,5);assert.equal(irq.d,0x1234);assert.equal(irq.irqPending,0);assert.equal(irq.irqReturns,1);
irq.timerEnable=true;irq.timerCount=0;irq.timerReload=2;irq.step();assert.ok(irq.timerOverflow);
const media=new AtlasPlusCPU(true);media.load([0,0xea87]);media.setDisk(disk);
media.write(0x6480,2);assert.ok(media.read(0x6481)&2);for(let i=0;i<20;i++)media.step();
assert.equal(media.read(0x6481),21);assert.equal(media.read(0x6485),0);
media.write(0x6484,0);assert.equal(media.read(0x6485),0);media.step();media.step();
assert.equal(media.read(0x6485),0x5441);assert.ok(media.read(0x6481)&128);
media.write(0x6480,0);assert.equal(media.read(0x6481),1);
media.write(0x6483,1);media.write(0x6480,2);for(let i=0;i<20;i++)media.step();assert.equal(media.read(0x6486),0x103);
media.write(0x6480,0);media.write(0x6483,0);media.write(0x6480,2);media.write(0x6480,4);assert.equal(media.read(0x6486),5);
media.write(0x6480,0);media.write(0x6480,3);assert.ok(media.read(0x6481)&64);assert.deepEqual(media.disk,disk);
console.log("PASS",n,"native shell ROM functional boots; exact pixels, bank, timer/IRQ and read-only media checks");
