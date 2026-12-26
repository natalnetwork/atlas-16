const vm=require('vm'),fs=require('fs'),assert=require('assert');
const html=fs.readFileSync('Atlas-16-Classic-Runtime-0.1.html','utf8'),scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const fixture=JSON.parse(fs.readFileSync(process.argv[2] || 'fixtures.json','utf8'));
const ctx=vm.createContext({fixture,assert,console,Uint16Array});
vm.runInContext(scripts[0],ctx);
vm.runInContext(String.raw`
const core=new HackCPU();core.rom=Array(32768).fill(0);
let checks=0;
for(const [w,m,a,writing,out,ea,ed,epc] of fixture.vectors){
  assert.equal(core.a&ADDR,a);if(a<0x6000)core.write(a,m);else if(a===0x6000)core.keyboard=m;
  let pc=core.pc;core.rom[pc]=w;core.step();
  assert.equal(core.a,ea);assert.equal(core.d,ed);assert.equal(core.pc,epc);
  if(w>=0xe000&&writing&&a<0x6000)assert.equal(core.read(a),out);
  checks++;
}
const machine=assemble(fixture.assembly);
assert.deepEqual(Array.from(machine.words),fixture.expected);
for(const x of ['@32768','@-1','(X)\n(X)\n@X','D=Q','@1 2','@hello world','D=M;UNKNOWN','@'])assert.throws(()=>assemble(x));
assert.equal(assemble('@32767\nD = A').words[0],32767);
assert.deepEqual(Array.from(parseHack('0000000000000001\n1110111111001000').words),[1,0xefc8]);
assert.deepEqual(Array.from(parseBin([0,1,0xef,0xc8]).words),[1,0xefc8]);
assert.throws(()=>parseBin([1]));assert.throws(()=>parseHack('1000000000000000'));assert.throws(()=>parseHack('000011'));
core.reset(true);core.write(0x6000,17);assert.equal(core.keyboard,0);core.keyboard=65;assert.equal(core.read(0x6000),65);
core.write(0x7000,1234);assert.equal(core.read(0x7000),0);core.write(0x4000,0xa55a);core.reset(false);assert.equal(core.read(0x4000),0xa55a);assert.equal(core.keyboard,65);
core.reset(true);assert.equal(core.read(0x4000),0);assert.equal(core.keyboard,0);
console.log('PASS '+checks+' oracle CPU vectors, '+fixture.expected.length+' assembler words, illegal syntax, .hack/.bin parsing, classic MMIO and reset semantics');
`,ctx);
// Read actual embedded demo declarations independent from browser UI.
const demoSource=scripts[1].slice(0,scripts[1].indexOf('const $='));
vm.runInContext(demoSource,ctx);
vm.runInContext(String.raw`
for(const [name,source] of Object.entries(DEMOS)){let p=assemble(source),chip=new HackCPU();chip.load(p.words);
 if(name==='math'){for(let i=0;i<25;i++)chip.step();assert.equal(chip.read(0),42)}
 if(name==='loop'){for(let i=0;i<42;i++)chip.step();assert(chip.read(0)>0)}
 if(name==='video'){for(let i=0;i<125000;i++)chip.step();assert.equal(chip.read(0x4001),0xaaaa);assert.equal(chip.read(0x5fff),0xaaaa);chip.keyboard=90;for(let i=0;i<50;i++)chip.step();assert.equal(chip.read(0),90);assert.equal(chip.read(0x4000),90)}
 console.log('PASS demo '+name);
}
`,ctx);
console.log('PASS all demonstrations');
