/* Native OPEN verified source file -> seeded guest editor, read-only disk. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),rom=fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16));cpu.load(rom);const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]+" flag="+cpu.mem[9917]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(t){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===14||cpu.mem[155]===1&&cpu.mem[187]>old&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[155],14,t+" status "+cpu.mem[188]+" flag="+cpu.mem[9664]+" len="+cpu.mem[131]+" scratch="+Array.from(cpu.mem.slice(9921,9926))+" seed="+Array.from(cpu.mem.slice(9917,9921))+" src="+Array.from(cpu.mem.slice(256,290))+" bank="+cpu.bank);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function view(){const f=cpu.page(210+cpu.mem[2806]);for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===37)return [String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])),f[pos+5]];}throw Error("missing text view");}
function active(){return cpu.mem[9668]===1?cpu.mem[9670]:cpu.mem[9673];}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
if(process.argv[4]==="missing"){
 command("SETUP BASIC.ASP",76);command("OPEN TEST.PY",9);assert.equal(cpu.mem[9917],0);assert.equal(active(),1);
}else if(process.argv[4]==="old"){
 command("OPEN TEST.BAS",68);assert.equal(cpu.mem[9917],0);
}else{
 start("OPEN test.bas");assert.equal(active(),1);assert.deepEqual(view(),["IF A=1 THEN\n  PRINT 42\nENDIF\n",0]);
 key(141);assert(cpu.graphics);assert.deepEqual(view(),["IF A=1 THEN\n  PRINT 42\nENDIF\n",0]);key(141);
 key(90);assert.deepEqual(view(),["ZIF A=1 THEN\n  PRINT 42\nENDIF\n",1]);close();
 start("OPEN TEST.PY");assert.equal(active(),2);assert.deepEqual(view(),["if n:\n    pass\n",0]);close();
 start("OPEN EMPTY.TXT");assert.equal(active(),0);assert.deepEqual(view(),["",0]);close();
 command("OPEN BAD.TXT",13);assert.equal(cpu.mem[9917],0);
 command("OPEN CR.TXT",13);command("OPEN TAB.TXT",13);command("OPEN HUGE.TXT",12);command("OPEN NO.TXT",9);
 start("OPEN MAX.TXT");assert.deepEqual(view(),["A".repeat(1024),0]);close();
 command("BASIC LONG.BAS",73);assert.deepEqual(Array.from(cpu.mem.slice(9990,9994)),[1,42,1,0]);
 // A failed seed-bank select must not access the window or alter disk.
 const write=cpu.write.bind(cpu);let failed=false,initial=cpu.bank;
 cpu.write=(a,v)=>{if((a&32767)===0x6430&&v===217&&!failed){failed=true;return;}write(a,v);};
 command("OPEN TEST.BAS",13);cpu.write=write;assert(failed);assert.equal(cpu.bank,initial);assert.equal(cpu.mem[9917],0);
 // Corrupt the pending bank in the synthetic model after verified writeback,
 // before editor START; the consume checksum must reject it.
 const step=cpu.step.bind(cpu);let flipped=false;
 cpu.step=()=>{step();if(cpu.mem[9917]===1&&!flipped){flipped=true;cpu.page(217)[0]^=1;}};
 command("OPEN TEST.BAS",68);cpu.step=step;assert(flipped);assert.equal(cpu.mem[9917],0);

 start("NEW CLEAN.BAS");assert.deepEqual(view(),["",0]);close();
}
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS native OPEN "+(process.argv[4]||"fixture")+" read-only, exact normalized source, rejection and NEW isolation, cycles="+cpu.cycles);
