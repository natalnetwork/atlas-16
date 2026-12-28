/* Automatic NEW name extension selection and verified resource rejection. */
const assert=require("node:assert/strict"),fs=require("node:fs");
globalThis.AtlasTextRuntime=require("./text854_core.js");require("./native_desktop_core.js");
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),rom=fs.readFileSync(process.argv[2],"utf8").trim().split(/\s+/).map(s=>parseInt(s,16));
cpu.load(rom);const disk=new Uint8Array(fs.readFileSync(process.argv[3]));cpu.setDisk(disk);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]+" status="+cpu.mem[188]+" flag="+cpu.mem[9664]+" detect="+cpu.mem[6844]+"/"+cpu.mem[6845]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(name,profile){let old=cpu.mem[187];send("NEW "+name);until(()=>cpu.mem[155]===14||cpu.mem[155]===1&&cpu.mem[187]>old&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[155],14,"NEW "+name+" status="+cpu.mem[188]+" flag="+cpu.mem[9664]);assert.equal(cpu.mem[9915],profile);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function view(){const f=cpu.page(210+cpu.mem[2806]);for(let i=0;i<f[0];i++){const pos=4+8*i;if(f[pos]===37)return [String.fromCharCode(...f.slice(260+f[pos+6],260+f[pos+6]+f[pos+7])),f[pos+5]];}throw Error("missing text view");}
function active(){return cpu.mem[9668]===1?cpu.mem[9670]:cpu.mem[9673];}
until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);
if(process.argv[4]!=="good"){
 command("SETUP BASIC.ASP",76);assert.equal(active(),1);
 command("NEW test.py",process.argv[4]==="missing"?9:77);assert.equal(active(),1);
 assert.equal(cpu.mem[9905],0);
}else{
 for(const [name,id,line,expected] of [
  ["mixed.Py",2,"if n:","if n:\n    "],
  ["new.bas",1,"IF A=1 THEN","IF A=1 THEN\n  "],
  ["X.c",3,"int main(){","int main(){\n    "],
  ["M.jack",4,"class Main {","class Main {\n    "],
  ["test.asm",5,"  D=M","  D=M\n  "],
  ["notes.txt",0,"if n:","if n:\n"],
  ["README",0,"hello","hello\n"]
 ]){
  start(name,id);assert.deepEqual(view(),["",0]);assert.equal(active(),id);
  for(const ch of line)key(ch.charCodeAt(0));key(128);
  assert.deepEqual(view(),[expected,expected.length],name);close();
 }
}
assert.deepEqual(Array.from(cpu.disk),Array.from(disk));assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
console.log("PASS native NEW "+(process.argv[4]||"all extension profiles")+", verified resource, exact blank buffer and smart Enter, read-only disk, cycles="+cpu.cycles);
