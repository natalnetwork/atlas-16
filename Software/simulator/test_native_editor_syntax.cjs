/* Actual guest renderer, verified AtlasFS setup/font and editor file identity. */
const assert=require("node:assert/strict"),fs=require("node:fs"),crypto=require("node:crypto");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true);
cpu.load(fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16)));
const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
const want=JSON.parse(fs.readFileSync(process.argv[4],"utf8"));
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name){send("RUN "+name);until(()=>cpu.mem[155]===14&&!cpu.graphics&&!cpu.textPending);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function type(t){for(const ch of t)key(ch==="\n"?128:ch.charCodeAt(0));}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function plain(){assert.equal(cpu.textFront[2*106],0x1e49);assert.equal(cpu.textFront[2*106+1],0x1e46);}
function textCells(){assert.deepEqual(Array.from(cpu.textFront),want.text,"native TEXT syntax colors");}
function guiHash(){const pixels=Buffer.alloc(409920);for(let i=0;i<204960;i++)pixels.writeUInt16BE(cpu.word(cpu.frontBase+i),2*i);return crypto.createHash("sha256").update(pixels).digest("hex");}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);
// Without an active setup, the editor stays the original plain view.
start("EDIT.ATX");type("IF");plain();close();
command("SETUP BASIC.ASP",76);command("FONT ATLAS.FNT",70);
// Same bytecode under another exact file name must not acquire editor colors.
start("OTHER.ATX");type("IF");plain();close();
start("EDIT.ATX");type(want.source);textCells();
key(141);assert(cpu.graphics);assert.equal(guiHash(),want.gui,"native GUI syntax colors");
key(129);assert.equal(guiHash(),want.gui_after_backspace,"reclassify after GUI editing");
key(141);assert(!cpu.graphics);assert.deepEqual(Array.from(cpu.textFront),want.text_after_backspace);
close();assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));
console.log("PASS actual editor syntax TEXT/GUI, exact name gate, no-setup fallback, edit reclassifies, F1/ESC, full cells/raster, read-only disk, cycles="+cpu.cycles);
