/* Isolated AES2b native Window/drag proof. DOM controls supply trusted
 * fixture requests; all geometry, hit decisions, capture and pixels come
 * from the native guest. No real app/physical mouse/production SYS claim. */
(function(){
"use strict";
const W=854,H=480,STRIDE=427,BASE=[0x40000,0x80000];
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),screen=document.getElementById("screen"),ctx=screen.getContext("2d",{alpha:false});
const image=ctx.createImageData(W,H),status=document.getElementById("status");
const ids=["closable","maximizable","movable","resizable"],checks=ids.map(x=>document.getElementById(x)),min=[document.getElementById("minw"),document.getElementById("minh")],geo=["x","y","w","h"].map(x=>document.getElementById(x));
let handle=0,rev=0,row=null,seq=0,gesture=null,last=0;
const modeWrites=[],nativeWrite=cpu.write.bind(cpu);cpu.write=(a,v)=>{if((a&32767)===0x6084)modeWrites.push(v&65535);return nativeWrite(a,v);};
function run(name,budget=6000000){cpu.pc=WINDOW_LABELS[name];const began=cpu.cycles;for(let i=0;i<budget;i++){cpu.step();if(cpu.pc===WINDOW_LABELS.RETURN)return cpu.cycles-began;}throw Error("Native budget: "+name);}
function call(op,flags=0,rect=[0,0,0,0],mins=[72,48],sample=0){
 cpu.mem.set([op,1,op===1?0:handle,flags,...rect,op===1?0:rev],32);
 cpu.mem.set(mins,62);cpu.mem[110]=sample;
 last=run("AES_WINDOW_CALL");const s=cpu.mem[41];
 if(s===1){const out=cpu.mem[42],event=cpu.mem[43];if(out){handle=out;row=Array.from(cpu.mem.slice(44,60));rev=row[5];}else if(op===6){handle=rev=0;row=null;}return [s,event];}
 return [s,0];
}
function sample(){seq=(seq+1)&16383;return seq;}
function cap(){return Array.from(cpu.mem.slice(64,80));}
function cursorFor(k){return k===1?"grab":(k===2||k===4?"ew-resize":(k===8||k===16?"ns-resize":(k===10||k===20?"nwse-resize":(k===12||k===18?"nesw-resize":"default"))));}
function stateText(){
 const c=cap(),live=!!handle;
 status.textContent=live?("Window "+handle+" · "+(row[4]===3?"maximiert":"normal")+" · "+row.slice(6,10).join(", ")+" · Revision "+rev+(c[0]?" · Vorschau: "+c.slice(11,15).join(", ")+" (noch nicht übernommen)":"")):"Fenster geschlossen.";
 if(row){checks.forEach((v,i)=>v.checked=!!(row[3]&(1<<i)));min.forEach((v,i)=>v.value=row[14+i]);geo.forEach((v,i)=>v.value=row[6+i]);}
 const locked=!live||!!c[0];[...checks,...min,...geo,document.getElementById("setmin"),document.getElementById("setrect")].forEach(v=>v.disabled=locked);
 document.getElementById("new").disabled=live;
 screen.style.cursor=c[0]?(c[4]===1?"grabbing":cursorFor(c[4])):"default";
}
function render(){
 const front=cpu.mem[13722],target=front===0?1:0;cpu.mem[13721]=target;
 cpu.mem.set([0,0,W,H,45],13700);cpu.mem[13720]=WINDOW_LABELS.RETURN;
 run("GFX_NATIVE_FILL");if(cpu.mem[13723])throw Error("Native clear status "+cpu.mem[13723]);
 if(handle){
  if(call(3)[0]!==1)throw Error("Native GET");
  run("AES_WINDOW_CHROME_DRAW");if(cpu.mem[100])throw Error("Native chrome status "+cpu.mem[100]);
  if(cpu.mem[64]){run("AES_WINDOW_DRAG_OUTLINE");if(cpu.mem[121])throw Error("Native outline status "+cpu.mem[121]);}
 }
 cpu.mem[13744]=1;cpu.mem[13745]=WINDOW_LABELS.RETURN;run("GFX_NATIVE_PRESENT");
 if(cpu.mem[13746]||!cpu.graphics||cpu.frontBase!==BASE[target])throw Error("Native presentation failed");
 let j=0;for(let n=0;n<STRIDE*H;n++){const q=cpu.word(cpu.frontBase+n);for(const v of [q>>>8,q&255]){let r=v>>>5,g=(v>>>2)&7,b=v&3;image.data[j++]=(r<<5)|(r<<2)|(r>>>1);image.data[j++]=(g<<5)|(g<<2)|(g>>>1);image.data[j++]=b*85;image.data[j++]=255;}}
 ctx.putImageData(image,0,0);stateText();
}
function create(){
 if(handle)return;const s=call(1,15,[160,90,520,340],[180,120])[0];if(s!==1||call(2)[0]!==1)throw Error("Native create/open");render();
}
function rejected(s){stateText();status.textContent+=" · Änderung abgelehnt (nativer Status "+s+")";}
function flags(){if(!handle)return;const v=checks.reduce((a,c,i)=>a|(c.checked?1<<i:0),0),s=call(4,v)[0];if(s!==1){rejected(s);return;}render();}
function number(v){const n=Number(v.value);return Number.isInteger(n)&&n>=0&&n<=65535?n:65535;}
function setmin(){if(!handle)return;const s=call(8,0,[0,0,0,0],min.map(number))[0];if(s!==1){rejected(s);return;}render();}
function setrect(){if(!handle)return;const s=call(7,0,geo.map(number))[0];if(s!==1){rejected(s);return;}render();}
function point(event){
 const b=screen.getBoundingClientRect();return [Math.max(0,Math.min(W-1,Math.floor((event.clientX-b.left)*W/b.width))),Math.max(0,Math.min(H-1,Math.floor((event.clientY-b.top)*H/b.height))),0,0];
}
function endGesture(){const g=gesture;gesture=null;if(g&&screen.hasPointerCapture(g.id))screen.releasePointerCapture(g.id);}
function cancel(reason){
 if(!gesture)return;const was=gesture.drag;endGesture();
 if(was&&cpu.mem[64]){const s=call(12)[0];if(s!==1)throw Error("Native cancel status "+s);render();status.textContent+=" · Ziehen abgebrochen ("+reason+")";}
}
screen.addEventListener("pointerdown",e=>{
 if(!handle||gesture||e.button!==0)return;e.preventDefault();
 const pt=point(e),q=call(9,0,pt,[0,0],sample());
 if(q[0]===1&&q[1]===3){gesture={id:e.pointerId,drag:true,rev};screen.setPointerCapture(e.pointerId);render();return;}
 // Read-only native control probe; confirmed release must hit same control
 // on the same revision. Host never calculates titlebar hit regions.
 const v=call(13,0,pt);gesture={id:e.pointerId,drag:false,rev,action:v[0]===1?v[1]:0};screen.setPointerCapture(e.pointerId);
});
screen.addEventListener("pointermove",e=>{
 if(!gesture){
  if(!handle)return;
  const pt=point(e),h=call(14,0,pt);
  if(h[0]===1&&h[1]>=17){screen.style.cursor=cursorFor(h[1]-16);return;}
  const a=call(13,0,pt);screen.style.cursor=a[0]===1&&a[1]?"pointer":"default";return;
 }
 if(gesture.id!==e.pointerId||!gesture.drag)return;
 const prev=cap().slice(11,15),q=call(10,0,point(e),[0,0],sample());
 if(q[0]!==1){endGesture();render();rejected(q[0]);return;}
 const next=cap().slice(11,15);
 // Native UPDATE consumes every forwarded sample. When clamping yields
 // exactly the already presented outline, no new pixels or swap needed.
 if(next.some((v,i)=>v!==prev[i]))render();else stateText();
});
screen.addEventListener("pointerup",e=>{
 if(!gesture||gesture.id!==e.pointerId||e.button!==0)return;
 const g=gesture;endGesture();const pt=point(e);
 if(g.drag){const q=call(11,0,pt,[0,0],sample());render();if(q[0]!==1)rejected(q[0]);return;}
 if(!g.action||g.rev!==rev)return;
 const probe=call(13,0,pt);
 if(probe[0]!==1||probe[1]!==g.action)return;
 const q=call(5,0,pt);
 if(q[0]===1&&q[1]===1){if(call(6)[0]!==1)throw Error("Native delete");render();}
 else if(q[0]===1&&q[1]===2)render();
});
screen.addEventListener("pointercancel",()=>cancel("Pointer getrennt"));
screen.addEventListener("lostpointercapture",()=>cancel("Pointer verloren"));
window.addEventListener("blur",()=>cancel("Fokus verloren"));
window.addEventListener("keydown",event=>{if(event.key==="Escape"&&gesture){event.preventDefault();cancel("Esc");}});
document.getElementById("new").onclick=create;checks.forEach(x=>x.onchange=flags);
document.getElementById("setmin").onclick=setmin;document.getElementById("setrect").onclick=setrect;
window.windowFixture={state:()=>({handle,revision:rev,row,capture:cap(),cycles:cpu.cycles,graphics:cpu.graphics,modeWrites:[...modeWrites],unmodeledReads:cpu.unmodeledReads,unmodeledWrites:cpu.unmodeledWrites}),words:()=>Array.from({length:STRIDE*H},(_,i)=>cpu.word(cpu.frontBase+i))};
cpu.load(WINDOW_ROM);cpu.mem[20]=2;cpu.mem[44]=12;cpu.mem[131]=WINDOW_FONT.length*2;cpu.mem.set(WINDOW_FONT,4096);cpu.mem[3002]=WINDOW_LABELS.RETURN;run("ATX3_FONT_LOAD");
if(cpu.mem[3003]!==1)throw Error("Native font load");
cpu.mem[13722]=2;create();
})();
