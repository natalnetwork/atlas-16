/* Actual generated Writer SDK UI scripts and guest state, download adapter. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[2],"utf8");
assert.match(html,/<button id="printWriter" disabled/);
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const nodes=new Map(),downloads=[],urls=new Map();
for(const m of html.matchAll(/id="([^"]+)"/g)){const id=m[1];nodes.set(id,{style:{},classList:{toggle(){}},files:[],value:id==="speed"?"1000000":"",checked:false,disabled:false,textContent:"",addEventListener(){},focus(){},getContext(){return {createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}}}});}
const document={getElementById(id){assert(nodes.has(id),"unknown DOM id "+id);return nodes.get(id)},addEventListener(){},createElement(tag){assert.equal(tag,"a");return {click(){downloads.push({name:this.download,blob:urls.get(this.href)})}}}};
const window={addEventListener(){},devicePixelRatio:1,innerWidth:1920,innerHeight:1080};
const URL={createObjectURL(blob){const url="blob:"+urls.size;urls.set(url,blob);return url},revokeObjectURL(url){urls.delete(url)}};
const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Uint8ClampedArray,Array,Map,Math,Number,Blob,URL,document,window,atob,requestAnimationFrame(){},setTimeout(){}});
for(const script of scripts)vm.runInContext(script,ctx);
const cpu=vm.runInContext("cpu",ctx),update=()=>vm.runInContext("update()",ctx);
const btn=nodes.get("printWriter"),copy=nodes.get("copyEditorImage"),textButton=nodes.get("exportEditor"),name=nodes.get("editorImageName"),status=nodes.get("writerPrintStatus");
assert(btn.disabled);btn.onclick();assert.equal(downloads.length,0);
function until(p,max=24000000){for(let i=0;i<max;i++){cpu.step();if(p())return;}throw Error("budget pc="+cpu.pc+" state="+cpu.mem[155]);}
function press(k){let old=cpu.mem[24];cpu.keyboard=k;until(()=>cpu.mem[156]!==old);cpu.keyboard=0;until(()=>cpu.mem[23]===0);}
function send(t){for(const k of t)press(k.charCodeAt(0));press(128);}
function command(t,status){let old=cpu.mem[187];send(t);until(()=>cpu.mem[155]===1&&cpu.mem[187]===old+1&&!cpu.mem[13619]&&!cpu.textPending);assert.equal(cpu.mem[188],status,t);}
function start(t){send(t);until(()=>cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);}
function key(k){let prior=cpu.mem[2806];press(k);until(()=>cpu.mem[155]===14&&cpu.mem[2806]!==prior&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay);}
function close(){press(140);until(()=>cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]);}
function save(i,path){return downloads[i].blob.arrayBuffer().then(b=>fs.writeFileSync(path,Buffer.from(b),{flag:"wx"}));}
(async()=>{
 until(()=>cpu.textValid&&cpu.mem[155]===1);command("MOUNT",6);
 start("WOPEN LETTER.TXT");update();assert(btn.disabled);btn.onclick();assert.equal(downloads.length,0);
 assert(!textButton.disabled&&!copy.disabled);close();
 command("FONT ATLAS.FNT",70);start("WOPEN LETTER.TXT");key(135);for(const c of "Regards")key(c.charCodeAt(0));key(141);
 update();assert(!btn.disabled&&!copy.disabled&&!textButton.disabled);
 const sel=cpu.mem[2806],s=cpu.page(208+sel),f=cpu.page(210+sel),font=cpu.page(213+cpu.mem[3001]);
 const before=cpu.mem.slice(),state=s.slice(),frame=f.slice(),fontBefore=font.slice(),disk=cpu.disk.slice(),cycles=cpu.cycles;
 // Compare every actual native GUI framebuffer pixel in the 56-column
 // document viewport to the print plan (except the visible caret overlay).
 const plan=vm.runInContext("AtlasWriterPrint.layout(nativeDocumentSnapshot().text,AtlasWriterPrint.fontFromCPU(cpu))",ctx);
 assert.equal(plan.columns,56);
 const pitch=plan.rowPitch,rows=Math.floor(374/pitch),width=784,height=rows*pitch;
 const grid=new Uint8Array(width*height).fill(255);
 for(const [x,y,w] of plan.pages[0])if(y<height)grid.fill(0,y*width+x,y*width+x+w);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  if(y>=2*pitch&&y<3*pitch&&x>=7*14&&x<7*14+2)continue;
  const px=35+x,py=66+y,w=cpu.word(cpu.frontBase+py*427+(px>>1)),got=px&1?w&255:w>>>8;
  assert.equal(got,grid[y*width+x],`native print pixel ${x},${y}`);
 }
 btn.onclick();assert.equal(downloads.length,1);assert.equal(downloads[0].name,"atlas-writer.pdf");assert.match(status.textContent,/PDF/);
 await save(0,process.argv[4]);
 textButton.onclick();assert.equal(downloads.length,2);assert.equal(downloads[1].name,"atlas-writer.txt");await save(1,process.argv[5]);
 name.value="NEW.TXT";copy.onclick();assert.equal(downloads.length,3);assert.equal(downloads[2].name,"atlas-edited.img");await save(2,process.argv[6]);
 assert.deepEqual(cpu.mem,before);assert.deepEqual(s,state);assert.deepEqual(f,frame);assert.deepEqual(font,fontBefore);assert.deepEqual(cpu.disk,disk);assert.equal(cpu.cycles,cycles);
 if(process.argv[7]){
  const rgb=Buffer.alloc(854*480*3);
  for(let y=0;y<480;y++)for(let x=0;x<854;x++){
    const word=cpu.word(cpu.frontBase+y*427+(x>>1)),c=x&1?word&255:word>>>8;
    const r=c>>>5,g=(c>>>2)&7,b=c&3,at=(y*854+x)*3;
    rgb[at]=(r<<5)|(r<<2)|(r>>>1);rgb[at+1]=(g<<5)|(g<<2)|(g>>>1);rgb[at+2]=b*85;
  }
  fs.writeFileSync(process.argv[7],Buffer.concat([Buffer.from("P6\n854 480\n255\n"),rgb]),{flag:"wx"});
 }
 // Wrong exact code, paired frame geometry or validated font rejected,
 // even though filename/Writer identity still indicates Writer.
 const code=cpu.mem[14752];cpu.mem[14752]^=1;btn.onclick();assert.equal(downloads.length,3);cpu.mem[14752]=code;
 let vp=4;while(f[vp]!==37)vp+=8;
 f[vp+3]--;btn.onclick();assert.equal(downloads.length,3);f[vp+3]++;
 font[0]^=1;btn.onclick();assert.equal(downloads.length,3);font[0]^=1;
 vm.runInContext("appInput.push(65)",ctx);update();assert(btn.disabled);btn.onclick();assert.equal(downloads.length,3);
 vm.runInContext("appInput=[]",ctx);close();update();assert(btn.disabled&&!cpu.graphics);
 start("NEW TEST.BAS");update();assert(btn.disabled&&!textButton.disabled);close();
 assert.equal(cpu.unmodeledReads,0);assert.equal(cpu.unmodeledWrites,0);
 console.log("PASS actual Writer PDF/text/copy UI from exact guest source/font, corrupt/queued/non-Writer refused; no guest writes");
})().catch(err=>{console.error(err);process.exitCode=1;});
