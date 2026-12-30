/* Native boot automount/default font and Writer menu: actual guest.
 * Expected resources passed from an independent AtlasFS parser. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const fontNames=["ATLAS.FNT","MONO.FNT","SERIF.FNT"],fonts=fontNames.map(n=>fs.readFileSync(process.argv[4]+"/"+n));
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));
const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
cpu.mem[14463]=23130;
function until(p,max=35000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" bank="+cpu.instructionPage+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function idle(){return cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]}
function appReady(){return cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const c of t){press(c.charCodeAt(0));until(()=>!cpu.mem[146]&&!cpu.textPending);}press(128)}
function activeFont(){const p=cpu.page(213+cpu.mem[3001]);assert(p);const b=Buffer.alloc(4006);for(let i=0;i<2003;i++)b.writeUInt16LE(p[i],i*2);return b}
function doc(){const s=cpu.page(208+cpu.mem[2806]);return {text:String.fromCharCode(...s.slice(64,64+s[0])),caret:s[1],sel:cpu.mem[2806]}}
function click(x,y){
 for(const b of [0,1]){cpu.setPointer(x,y,b,true);const seq=cpu.mouseSeq;until(()=>((cpu.mem[14067]&0x3fff)===seq)||cpu.mem[155]!==14);}
 cpu.setPointer(x,y,0,true);
}
until(()=>idle()&&cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[14463]===0&&cpu.mem[14461]===0);
assert.deepEqual(activeFont(),fonts[0]);
console.log("PASS actual boot marker consumed, default filesystem mounted and ATLAS.FNT verified");
send("WOPEN LETTER.TXT");until(()=>cpu.mem[155]===14&&!cpu.textPending);
press(141);until(appReady);
press(135);until(appReady);press(65);until(appReady);
const original=doc();assert(original.text.endsWith("A"));

let presents=0;const write=cpu.write.bind(cpu);cpu.write=(a,v)=>{if((a&32767)===0x6006)presents++;return write(a,v)};
const old=cpu.mem[3001];click(370,40);
until(()=>appReady()&&cpu.mem[14460]===0&&cpu.mem[188]===Number(process.argv[5]));
assert.equal(cpu.mem[3001],old);assert.deepEqual(activeFont(),fonts[0]);assert.deepEqual(doc(),original);
if(process.argv.includes('--writer-reuse')){
 assert(presents>0&&cpu.mem[3590]===1&&cpu.mem[3603]===2,'font failure forces redraw before rearm');
 const before=cpu.frontBase,oldPair=cpu.mem[2806],n=presents;
 press(132);until(()=>appReady()&&cpu.mem[2806]!==oldPair);
 assert.equal(cpu.frontBase,before);assert.equal(presents,n);assert.equal(cpu.mem[3590],1);
 assert.equal(doc().text,original.text);assert.equal(doc().caret,original.caret);
}
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS missing/corrupt Writer font retains prior active font, source/caret and image; native status "+cpu.mem[188]);
