/* Exact candidate machine, native key path, all console characters incl.
 * more than one screen, and canonical independent single-file image. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8"),ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,DataView});
for(const marker of ["class AtlasPlusCPU","class AtlasTextCPU","class AtlasDesktopCPU"]){
 const found=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(found.length,1);vm.runInContext(found[0],ctx);
}
vm.runInContext(fs.readFileSync(__dirname+"/atlasfs_copy.js","utf8"),ctx);
vm.runInContext(fs.readFileSync(__dirname+"/atlas_basic_editor_test.js","utf8"),ctx);
const rom=JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]);
const profile=JSON.parse(html.match(/const BASIC_TEST_PROFILE=({[^;]+});/)[1]);
const source='PRINT "Hello World"\nEXIT 0';
const img=ctx.AtlasFSCopy.singleText("RUN.BAS",source);
assert.deepEqual(Buffer.from(img),fs.readFileSync(process.argv[3]));
assert.deepEqual([...ctx.AtlasFSCopy.parse(img).keys()],["RUN.BAS"]);
assert.throws(()=>ctx.AtlasFSCopy.singleText("RUN.BAS","x".repeat(1025)));
assert.throws(()=>ctx.AtlasFSCopy.singleText("RUN.ATX","x"));
const base={Cpu:ctx.AtlasDesktopRuntime.AtlasDesktopCPU,rom,...profile,yieldNow:async()=>{}};
(async()=>{
 let r=await ctx.AtlasBasicEditorTest.run({...base,source});
 assert.deepEqual(Array.from(r.result),[1,0,1,0]);assert(r.transcript.includes("Hello World\nBASIC OK 0"));
 r=await ctx.AtlasBasicEditorTest.run({...base,source:'FOR A=1 TO 64\nPRINT A\nNEXT A'});
 assert.deepEqual(Array.from(r.result),[1,0,64,0]);assert(r.transcript.includes(Array.from({length:64},(_,i)=>i+1).join("\n")+"\nBASIC OK 0"));
 r=await ctx.AtlasBasicEditorTest.run({...base,source:'PRINT "NEVER"\nPRINT A$'});
 assert.deepEqual(Array.from(r.result),[4,0,0,2]);assert(!r.transcript.includes("NEVER"));assert(r.transcript.includes("BASIC ERROR 4 LINE 2"));
 let calls=0;
 await assert.rejects(ctx.AtlasBasicEditorTest.run({...base,source,cancel:()=>calls>2,yieldNow:async()=>{calls++}}),/Abgebrochen/);
 console.log("PASS exact second native guest: 64-line transcript, independent AtlasFS image, atomic error and cooperative cancellation");
})().catch(e=>{console.error(e);process.exit(1)});
