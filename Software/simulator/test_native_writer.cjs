/* Actual native Writer app, seeded WOPEN and common page-width view. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=scripts.filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);assert(rom.length<=32768);
const embedded=Buffer.from(html.match(/const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)/)[1],"base64");
const copy=process.argv[4]==="copy",actual=fs.readFileSync(process.argv[3]);
if(!copy)assert.deepEqual(embedded,actual);
const disk=new Uint8Array(actual),cpu=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);cpu.load(rom);cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(t,wantIdentity,graphics=false){send(t);until(()=>cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);assert.equal(cpu.mem[9905],wantIdentity,t);assert.equal(cpu.graphics,graphics);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);}
function view(){
 const f=cpu.page(210+cpu.mem[2806]),s=cpu.page(208+cpu.mem[2806]);
 for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===37){
  const text=String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7]));
  assert.equal(text,String.fromCharCode(...s.slice(64,64+s[0])));assert.equal(f[pos+5],s[1]);
  return {rect:Array.from(f.slice(pos+1,pos+5)),text,caret:s[1]};
 }}
 throw Error("missing text view");
}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);assert.equal(cpu.mem[9905],0);}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);command("FONT ATLAS.FNT",70);
const atlasFont=[3000,3001,3034,3035].map(a=>cpu.mem[a]),cache=Array.from(cpu.mem.slice(6912,9216));
if(copy){
 start("WOPEN NEW.TXT",2,false);
 assert.equal(view().text,"Dear Reader,\nA letter from Atlas16.\nRegards");
 key(141);assert.equal(view().text,"Dear Reader,\nA letter from Atlas16.\nRegards");close();
 assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
 console.log("PASS Writer copy remounted and reopened exact source, cycles="+cpu.cycles);process.exit(0);
}
start("RUNGUI WRITER.ATX",2,true);
assert.deepEqual(view(),{rect:[31,62,792,382],text:"",caret:0});
for(const c of "FOR A=1 TO 3")key(c.charCodeAt(0));key(128);
assert.equal(view().text,"FOR A=1 TO 3\n");assert.equal(cpu.mem[9909],0);
key(141);assert.equal(cpu.graphics,false);assert.deepEqual(view(),{rect:[25,3,56,29],text:"FOR A=1 TO 3\n",caret:13});
close();
start("WOPEN LETTER.TXT",2,false);
assert.deepEqual(view(),{rect:[25,3,56,29],text:"Dear Reader,\nA letter from Atlas16.\n",caret:0});
key(135);for(const c of "Regards")key(c.charCodeAt(0));key(141);
assert.equal(cpu.graphics,true);assert.deepEqual(view(),{rect:[31,62,792,382],text:"Dear Reader,\nA letter from Atlas16.\nRegards",caret:43});
close();
command("WOPEN MISSING.TXT",9);command("WOPEN BAD.TXT",13);
start("RUN WRITER.ATX",2,false);assert.equal(view().text,"");close();
start("WOPEN COUNT.BAS",2,false);assert.equal(cpu.mem[9915],0);assert.equal(cpu.mem[9909],0);close();
// Subsequent ordinary OPEN still launches the real programming editor.
start("OPEN LETTER.TXT",1,false);assert.equal(view().text,"Dear Reader,\nA letter from Atlas16.\n");close();
start("NEW TEST.BAS",1,false);for(const c of "FOR A=1 TO 3")key(c.charCodeAt(0));key(128);
assert.equal(view().text,"FOR A=1 TO 3\n  ");close();
assert.deepEqual(cpu.disk,disk);assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
assert.deepEqual([3000,3001,3034,3035].map(a=>cpu.mem[a]),atlasFont);assert.deepEqual(Array.from(cpu.mem.slice(6912,9216)),cache);
console.log("PASS actual native AtlasWriter seed/GUI/TEXT plain page width, failed WOPEN, preserved AtlasEdit/cache/font, cycles="+cpu.cycles);
