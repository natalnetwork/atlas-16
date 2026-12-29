/* Full native guest boot + shell via the exact temporary candidate HTML.
 * No browser or hardware assertion; the runtime executes genuine guest ROM.
 * The fixture guard rejects any attempted staging without a lease.
 */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const inventory=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
assert.equal(rom.length,32768);
const embedded=Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64");
let commands=0,cycles=0;
function run(disk,names,full){
 const cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true),original=disk.slice();
 cpu.load(rom);cpu.setDisk(disk);
 function until(p,max=30000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
 function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
 function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
 function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending&&!cpu.modeDelay&&!cpu.vgaDelay);assert.equal(cpu.mem[188],status,t);commands++;
  assert.equal(cpu.mem[3521],0,"private metadata stage must remain closed");
  assert.equal(cpu.mem[3254],0,"no lease");
  assert.equal(cpu.mem[3526],0,"gate returned");
 }
 function screen(){return Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)));}
 function verify(wanted,more){const rows=screen(),actual=wanted.map((_,i)=>rows[Math.floor(i/4)].slice((i%4)*26,(i%4)*26+26).trim());assert.deepEqual(actual,wanted);
  const end=Math.ceil(wanted.length/4);assert.equal(rows[end].trim(),more?"MORE":"ATLAS>");
 }
 function maskPages(mask,match){const want=names.filter(match);assert(want.length);
  const cache=Array.from(cpu.mem.slice(6912,9216));command("DIR "+mask,16);
  for(let i=0;i<want.length;i+=112){if(i)command("MORE",16);verify(want.slice(i,i+112),i+112<want.length);}
  command("MORE",17);assert(screen().join("\n").includes("END OF DIRECTORY"));
  assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
 }
 until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
 maskPages("*.BAS",n=>n.endsWith(".BAS"));
 maskPages("W*.*",n=>n.startsWith("W"));
 maskPages("*.*",()=>true);
 if(!full){
  command("DIR ZZZZZZ.*",18);command("DIR A/B",11);
  for(const [name,wants] of [["LOOPDEMO.ATX",["12345"]],["NUMDEMO.ATX",["-32768","32768"]],["JACK.ATX",["12345"]]]){
   command("RUN "+name,19);assert.equal(cpu.mem[9218],42);for(const want of wants)assert(screen().join("\n").includes(want));
  }
  command("MODE GRAPHICS",41);command("MODE TEXT",40);
 }
 assert.deepEqual(cpu.disk,original);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
 assert(cpu.overlaySelectWrites>0&&cpu.overlayChanges>0);cycles+=cpu.cycles;
}
run(new Uint8Array(embedded),inventory.original,false);
run(new Uint8Array(fs.readFileSync(process.argv[4])),inventory.full,true);
console.log("PASS private four-page native boot, DIR/MORE on original and 256 files, three ATX2 demos, MODE, no lease or staging, immutable disk; "+commands+" commands, "+cycles+" functional guest cycles");
