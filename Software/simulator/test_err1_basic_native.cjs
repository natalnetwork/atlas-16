/* Paired cold diagnostic candidate versus pinned existing ROM.
 * The actual shell writes the output and publishes BASIC results. Fresh
 * machines per event prevent differing prior console length from biasing
 * cycle counts. No host-generated display or replacement interpreter. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const [oldPath,oldLabels,newPath,newLabels,diskPath,report]=process.argv.slice(2);
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const disk=new Uint8Array(fs.readFileSync(diskPath));assert.equal(sha(disk),'3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51');
const cases=[
 ['MOUNT',6],['DIR *.BAS',16],['RUN LOOPDEMO.ATX',19],['FONT ATLAS.FNT',70],
 ['BASIC DIVDEMO.BAS',73,1],['BASIC FORDEMO.BAS',73,1],
 ['BASIC ARITH.BAS',74,2,'SYNTAX'],['BASIC VALERR.BAS',74,3,'NUMBER RANGE'],
 ['BASIC BAD.BAS',74,4,'UNDEFINED VAR'],['BASIC CONCAP.BAS',74,6,'CAPACITY'],
 ['BASIC DIVZERO.BAS',74,8,'DIVIDE BY ZERO'],['BASIC FORZERO.BAS',74,9,'FOR STEP ZERO'],
 ['BASIC SLERR.BAS',74,10,'BAD BOUNDS'],['BASIC INPUT.BAS',74,11,'INPUT CANCEL',true],
 ['BASIC STRCAP.BAS',74,6,'CAPACITY']];
function load(path,labelsPath,expected){
 const html=fs.readFileSync(path,'utf8');assert.equal(sha(html),expected);
 const labels=JSON.parse(fs.readFileSync(labelsPath)),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){
  const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));
  assert.equal(found.length,1);vm.runInContext(found[0],ctx);
 }
 return {labels,CPU:ctx.AtlasDesktopRuntime.AtlasDesktopCPU,rom:JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1])};
}
const old=load(oldPath,oldLabels,'fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c');
const neu=load(newPath,newLabels,'5e74a9083dea57c5dc1bc80ef73c078dd2ee29003b9be7b745e1399ef95f9179');
function machine(profile,cas,candidate){
 const [command,status,bas,reason,cancel]=cas;
 const c=new profile.CPU(true),l=profile.labels;c.load(profile.rom);c.setDisk(disk);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.modeDelay&&!c.vgaDelay;
 let capture=false,start,entry=null,exit=null,queue=null,entryState=null;
 function step(){
  if(capture&&c.instructionPage===1&&c.pc===l.SB_ERROR[1]){
    assert.equal(entry,null); entry=c.cycles;entryState=Array.from(c.mem.slice(9990,9994));
  }
  if(capture&&entry!==null&&exit===null&&c.pc===l.SHELL_START_OUTPUT[1]){
    exit=c.cycles;const q=Array.from(c.mem.slice(192,233)),end=q.indexOf(0);assert(end>=0);
    queue=String.fromCharCode(...q.slice(0,end));
  }
  c.step();
 }
 function until(p,max=35000000){for(let i=0;i<max;i++){step();if(p())return;}throw Error('budget '+c.pc+' '+c.instructionPage+' '+c.mem[155]);}
 function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0&&!c.mem[146]&&!c.textPending);}
 function type(t){for(const x of t)press(x.charCodeAt(0));press(128);}
 until(()=>c.textValid&&idle());
 if(command!=='MOUNT'){let n=c.mem[187];type('MOUNT');until(()=>idle()&&c.mem[187]===n+1);assert.equal(c.mem[188],6)}
 const n=c.mem[187];start=c.cycles;capture=true;type(command);
 if(cancel){until(()=>c.mem[155]===19&&c.mem[5866]===6&&!c.mem[146]&&!c.textPending&&!c.mem[13619]);press(140);}
 until(()=>idle()&&c.mem[187]===n+1);capture=false;
 assert.equal(c.mem[188],status,command);
 const state=Array.from(c.mem.slice(9990,9994));
 const screen=Array.from({length:34},(_,i)=>String.fromCharCode(...c.textFront.slice(i*106,(i+1)*106).map(w=>w&255))).join('\n');
 if(bas!==undefined)assert.equal(state[0],bas,command);
 if(reason){
  assert.deepEqual(state.slice(1,3),[0,0]);assert.deepEqual(entryState,state);
  const expected=candidate?'BAS-'+String(bas).padStart(3,'0')+' '+reason+' LINE '+state[3]:'BASIC ERROR '+bas+' LINE '+state[3];
  assert.equal(queue,'\n'+expected+'\nATLAS> ');assert(screen.includes(expected),command+' screen');
  assert(!screen.includes('Withheld')&&!screen.includes('Before'),command+' no buffered PRINT');
 }
 assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 const b=Buffer.alloc(c.textFront.length*2);for(let i=0;i<c.textFront.length;i++)b.writeUInt16LE(c.textFront[i],i*2);
 return {total:c.cycles-start,entry:entry===null?null:entry-start,formatter:entry===null?null:exit-entry,state,queue,screen:sha(b),bank:c.instructionPage};
}
const rows=[];
for(const cas of cases){
 const a=machine(old,cas,false),b=machine(neu,cas,true);
 assert.deepEqual(a.state,b.state,cas[0]);assert.equal(a.bank,b.bank);
 if(cas[3]){
  assert.equal(a.entry,b.entry,'error computation must remain exact');
  assert(b.formatter<a.formatter,'cold error formatter must improve');
 }else assert.deepEqual(a,b,'normal path changed '+cas[0]);
 const record={command:cas[0],baseline:a,candidate:b};rows.push(record);
 console.log(cas[0],a.total,b.total,'format',a.formatter,b.formatter,'state',b.state);
}
const evidence={schema:'atlas-err1-native-basic-cycles-v1',measurement:'functional guest instructions on identical native shell event; fresh boot per case; format entry to SHELL_START_OUTPUT',rows};
const pinned=require('node:path').resolve(__dirname,'../../Spec/atlas_error_basic_cycles_v1.json');
assert.deepEqual(evidence,JSON.parse(fs.readFileSync(pinned)),'fixed full native event ledger drift');
if(report)fs.writeFileSync(report,JSON.stringify(evidence,null,2)+'\n');
console.log('PASS paired actual native diagnostics; exact normal paths, same error inputs/results, actual screen and prompt',rows.length);
