/* Actual native shell outcome writes at completion boundaries.
 * Observer records only allowlisted technical fields, no user text/trace.
 * Test-only: exact SDK32 ROM; no changes to guest state or device behavior. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const [htmlPath,labelsPath,diskPath,out]=process.argv.slice(2);
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const html=fs.readFileSync(htmlPath,'utf8'),disk=new Uint8Array(fs.readFileSync(diskPath));
assert.equal(sha(html),'fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c');
assert.equal(sha(fs.readFileSync(labelsPath)),'d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608');
assert.equal(sha(disk),'3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51');
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
 assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const commandList=['HELP','VERSION','ZZZZ','', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ','TYPE LETTER.TXT','RUNGUI COUNTER.ATX',
 'MOUNT','TYPE','TYPE MISSING.TXT','DIR A/B','DIR ZZZZZZ.*','DIR *.BAS','MORE','RUN','RUN BAD.TXT','RUN LOOPDEMO.ATX',
 'FONT','FONT BAD.TXT','FONT ATLAS.FNT','RUNGUI','RUNGUI BAD.TXT','BASIC','BASIC BAD.BAS','BASIC DIVZERO.BAS','BASIC VALERR.BAS','BASIC FORZERO.BAS','BASIC SLERR.BAS','BASIC HELLO.BAS','MONITOR','ASM','MODE GRAPHICS','MODE TEXT','BASIC ARITH.BAS','SETUP','SETUP BAD.TXT','BASIC DIVDEMO.BAS'];
function run(observe){
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(rom);c.setDisk(disk);
 const writes=[],results=[];let active=false;
 if(observe){const w=c.write.bind(c);c.write=(a,v)=>{if(active&&(a&32767)===188)writes.push({page:c.pc<24576?null:c.instructionPage,pc:c.pc,raw:v&65535});return w(a,v)}}
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.modeDelay&&!c.vgaDelay;
 function until(p,max=35000000){for(let i=0;i<max;i++){c.step();if(p())return;}throw Error('budget '+c.pc+' '+c.instructionPage+' '+c.mem[155]);}
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0&&!c.mem[146]&&!c.textPending);}
 function screenHash(){let b=Buffer.alloc(c.textFront.length*2);for(let i=0;i<c.textFront.length;i++)b.writeUInt16LE(c.textFront[i],i*2);return sha(b);}
 until(()=>c.textValid&&idle());
 for(let i=0;i<commandList.length;i++){
  const t=commandList[i],start=c.cycles,old=c.mem[187];writes.length=0;active=true;
  for(const x of t)press(x.charCodeAt(0));press(128);until(()=>idle()&&c.mem[187]===old+1);
  active=false;
  const r={case:i,command:t,raw:c.mem[188],cycles:c.cycles-start,screen:screenHash(),basic:c.mem[188]===73||c.mem[188]===74?Array.from(c.mem.slice(9990,9994)):null};
  if(observe){assert(writes.length>0,t);r.observed=writes.slice();}
  results.push(r);
 }
 assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 return results;
}
const old=run(false),observed=run(true);assert.deepEqual(observed.map(({observed,...r})=>r),old);
for(const r of observed)console.log(r.case,r.command,r.raw,r.basic,r.observed,r.cycles);
fs.writeFileSync(out,JSON.stringify({schema:'atlas-err1-shell-capture-v1',measurement:'functional guest instruction counts, unchanged baseline versus passive observer',rows:observed},null,2)+'\n');
console.log('PASS paired actual native shell events',observed.length);
