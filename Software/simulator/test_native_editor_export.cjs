/* Export the exact committed real guest document, never framebuffer pixels. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const exporter=require("./native_editor_export.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),rom=fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16));
cpu.load(rom);const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
const bytes=fs.readFileSync(process.argv[4]),code=Array.from({length:bytes.length/2},(_,i)=>bytes.readUInt16LE(i*2));
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name){send("NEW "+name);until(()=>cpu.mem[155]===14&&!cpu.textPending);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function type(s){for(const ch of s)key(ch==="\n"?128:ch.charCodeAt(0));}
function exp(want,name,caret=want.length){
 const sel=cpu.mem[2806],before=cpu.mem.slice(),bank=cpu.bank;
 const s=cpu.page(208+sel).slice(),f=cpu.page(210+sel).slice(),cycles=cpu.cycles;
 assert.equal(exporter.ready(cpu),true);
 assert.deepEqual(exporter.snapshot(cpu,code),{text:want,filename:name,caret});
 assert.deepEqual(cpu.mem,before);assert.deepEqual(cpu.page(208+sel),s);assert.deepEqual(cpu.page(210+sel),f);
 assert.equal(cpu.cycles,cycles);assert.equal(cpu.bank,bank);
}
function reject(){assert.throws(()=>exporter.snapshot(cpu,code),/editor|document|frame|profile|code|busy/i);}
function tamper(a,i,v){let x=a[i];a[i]=v;reject();a[i]=x;}
until(()=>cpu.textValid&&cpu.mem[155]===1);assert.equal(exporter.ready(cpu),false);reject();
command("MOUNT",6);command("FONT ATLAS.FNT",70);
start("TEST.BAS");exp("","atlas-edit.bas");
type("IF A=1 THEN\nPRINT 2");exp("IF A=1 THEN\n  PRINT 2","atlas-edit.bas");
key(130);exp("IF A=1 THEN\n  PRINT 2","atlas-edit.bas",20);
key(141);assert.equal(cpu.graphics,true);exp("IF A=1 THEN\n  PRINT 2","atlas-edit.bas",20);
const sel=cpu.mem[2806],state=cpu.page(208+sel),frame=cpu.page(210+sel);
let vp=4;while(frame[vp]!==37)vp+=8;
tamper(state,0,1025);tamper(state,1,1024);tamper(state,64,127);
tamper(frame,1,3505);tamper(frame,vp+6,3504);tamper(frame,vp+7,1025);tamper(frame,vp+5,0);
tamper(frame,260+frame[vp+6],65);tamper(cpu.mem,14752,0);tamper(cpu.mem,2368,0);
tamper(cpu.mem,9905,0);tamper(cpu.mem,155,13);tamper(cpu.mem,2806,2);
cpu.keyboard=65;assert.equal(exporter.ready(cpu),false);reject();cpu.keyboard=0;
exp("IF A=1 THEN\n  PRINT 2","atlas-edit.bas",20);
key(141);key(129);exp("IF A=1 THEN\n  PRINT2","atlas-edit.bas",19);
close();reject();start("work.py");type("if n:\npass");exp("if n:\n    pass","atlas-edit.py");
close();reject();start("notes.txt");type("hello");exp("hello","atlas-edit.txt");close();reject();
send("RUNGUI COUNTER.ATX");until(()=>cpu.mem[155]===14&&cpu.graphics);assert.equal(exporter.ready(cpu),false);reject();close();
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS actual native editor committed source export, two modes, auto profiles, rejected busy/corrupt/wrong code, non-editor, no writes, cycles="+cpu.cycles);
