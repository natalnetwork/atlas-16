/* Local standard-stream worker. Only the trusted dispatcher starts this;
 * no listening socket, shell, device or arbitrary file command. */
"use strict";
const fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),rl=require("node:readline");
const {NativeIDE}=require("./atlas_ardp_adapter.js");
const sha=b=>crypto.createHash("sha256").update(b).digest("hex"),send=x=>process.stdout.write(JSON.stringify(x)+"\n");
function load(htmlPath,diskPath){
 if(fs.statSync(htmlPath).size!==700184||fs.statSync(diskPath).size!==100352)throw Error('FIXTURE_SCOPE');
 const buf=fs.readFileSync(htmlPath),disk=new Uint8Array(fs.readFileSync(diskPath));
 if(sha(buf)!=="90749a4037bdc62a7be8fc3ee37c46a1f069380d8c727a54feaf7109cf690fbb"||sha(disk)!=="3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51")throw Error("FIXTURE_SCOPE");
 const html=buf.toString("utf8"),scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,DataView,setTimeout});
 for(const i of [0,1,4,5,6])vm.runInContext(scripts[i],ctx);
 for(const name of ["atlas_basic_app_compiler.js","atlas_basic_app_preview.js"]){
  const source=fs.readFileSync(require("node:path").join(__dirname,name),"utf8");
  if(!html.includes(source))throw Error("FIXTURE_CODE");vm.runInContext(source,ctx);
 }
 return new NativeIDE({Cpu:ctx.AtlasDesktopRuntime.AtlasDesktopCPU,rom:JSON.parse(html.match(/const ROM=(\[[\d,]+\]);/)[1]),disk,editor:vm.runInContext("EDITOR_CODE",ctx),exporter:vm.runInContext("AtlasNativeEditorExport",ctx),compiler:ctx.AtlasBasicAppCompiler,preview:ctx.AtlasBasicAppPreview,fs:ctx.AtlasFSCopy,renderOk:20339});
}
(async()=>{
 const ide=load(process.argv[2],process.argv[3]);ide.boot();send({ready:true,provider:ide.identity,generation:ide.generation});
 let last=0;
 for await(const line of rl.createInterface({input:process.stdin,crlfDelay:Infinity})){
  let id=null;
  try{
   if(line.length>65536)throw Error("FRAME");
   const m=JSON.parse(line);id=m.id;
   if(!Number.isInteger(id)||id!==last+1||typeof m.cmd!=="string"||!m.args||Array.isArray(m.args)||typeof m.args!=="object")throw Error("FRAME");
   last=id;let result;
   switch(m.cmd){
    case "status":result={state:ide.app?"native-preview":ide.name?"editor":"console",image:"sdk32-test-only"};break;
    case "editor.open":ide.open(m.args.name);result={name:m.args.name};break;
    case "editor.new":ide.create(m.args.name);result={name:m.args.name};break;
    case "editor.type":result=ide.type(m.args.text);break;
    case "editor.snapshot":result=ide.snapshot();break;
    case "editor.compile":{const c=ide.compile();result={bytes:c.bytes,sha256:c.sha256,provenance:c.provenance};break;}
    case "editor.run":result=await ide.run();break;
    case "editor.close":await ide.close();result={closed:true};break;
    case "trace.arm":result=ide.armTrace(m.args);break;
    case "trace.read":result=ide.readTrace();break;
    default:throw Error("UNSUPPORTED");
   }
   send({id,provider:ide.identity,generation:ide.generation,ok:true,result});
  }catch(e){
   const code=["FRAME","FIXTURE_SCOPE","SESSION_STATE","NO_EDITOR","ARGUMENT","DOCUMENT_LIMIT","UNSUPPORTED","COMPILER_REJECTED","TRACE_NOT_ARMED"].includes(e.message)?e.message:null;
   if(code)send({id,provider:ide.identity,generation:ide.generation,ok:false,error:code});
   else{send({id,provider:ide.identity,generation:ide.generation,ok:false,error:"UNCERTAIN"});break;}
  }
 }
})().catch(e=>{console.error("SDK32 worker failed: "+e.message);process.exitCode=1;});
