/* Native guest reads a snapshot created from ordinary PC files.
 * This is the functional model, not an actual HPS mount. */
const assert=require("node:assert/strict"),fs=require("node:fs");
const {AtlasPlusCPU}=require("./plus_core.js");
const cpu=new AtlasPlusCPU(true);
cpu.load(fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16)));
cpu.setDisk(new Uint8Array(fs.readFileSync(process.argv[3])));
function until(pred,max=2000000){for(let i=0;i<max;i++){cpu.step();if(pred())return;}throw Error("step budget PC="+cpu.pc);}
function key(c){let old=cpu.mem[24];cpu.keyboard=c;until(()=>cpu.mem[156]!==old,10000);for(let i=0;i<500;i++)cpu.step();cpu.keyboard=0;until(()=>cpu.mem[23]===0,200000);}
function command(text,count,outcome){for(const c of text)key(c.charCodeAt(0));key(128);until(()=>cpu.mem[155]===1&&cpu.mem[187]===count,500000);assert.equal(cpu.mem[188],outcome);}
function rowText(row,col,text){for(let i=0;i<text.length;i++)for(let y=0;y<8;y++)assert.equal(cpu.screenWord((32+row*8+y)*32+col+i),cpu.mem[6144+(text.charCodeAt(i)-32)*8+y],row+":"+col+":"+text);}
until(()=>cpu.mem[155]===1);assert.equal(cpu.mem[16],0x1601);
command("MOUNT",1,6);rowText(1,0,"MOUNT OK");
command("TYPE LETTER.TXT",2,7);rowText(3,0,"WINDOWS AND LINUX SAY HELLO");
command("RUN HELLO.ATX",3,19);assert.equal(cpu.mem[9218],42);
rowText(6,0,"PC EXCHANGE DEMO");
rowText(8,0,"RUN OK 0x002A");
console.log("PASS native guest MOUNT / TYPE ordinary host file / RUN imported ATX program");
