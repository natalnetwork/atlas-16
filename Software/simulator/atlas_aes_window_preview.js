/* Isolated native Window proof. The browser only supplies trusted fixture
 * actions, invokes real guest ROM entries, and reads actual framebuffer.
 * No live AtlasOS app, physical board, file IO, or native API claim. */
(function(){
"use strict";
const W=854,H=480,STRIDE=427,BASE=[0x40000,0x80000];
const cpu=new AtlasDesktopRuntime.AtlasDesktopCPU(true),screen=document.getElementById("screen"),ctx=screen.getContext("2d",{alpha:false});
const image=ctx.createImageData(W,H),status=document.getElementById("status"),closeFlag=document.getElementById("closable"),maxFlag=document.getElementById("maximizable");
let handle=0,rev=0,row=null,last=0;
function run(name,budget=6000000){cpu.pc=WINDOW_LABELS[name];const began=cpu.cycles;for(let i=0;i<budget;i++){cpu.step();if(cpu.pc===WINDOW_LABELS.RETURN)return cpu.cycles-began;}throw Error("Native budget: "+name);}
function call(op,flags=0,rect=[0,0,0,0]){
 cpu.mem.set([op,1,op===1?0:handle,flags,...rect,op===1?0:rev],32);
 last=run("AES_WINDOW_CALL");const s=cpu.mem[41];
 if(s===1){const out=cpu.mem[42],event=cpu.mem[43];if(out){handle=out;row=Array.from(cpu.mem.slice(44,60));rev=row[5];}else if(op===6){handle=rev=0;row=null;}return [s,event];}
 return [s,0];
}
function render(){
 const front=cpu.mem[13722],target=front===0?1:0;cpu.mem[13721]=target;
 cpu.mem.set([0,0,W,H,45],13700);cpu.mem[13720]=WINDOW_LABELS.RETURN;
 run("GFX_NATIVE_FILL");if(cpu.mem[13723])throw Error("Native clear status "+cpu.mem[13723]);
 if(handle){if(call(3)[0]!==1)throw Error("Native GET");run("AES_WINDOW_CHROME_DRAW");if(cpu.mem[100])throw Error("Native chrome status "+cpu.mem[100]);}
 cpu.mem[13744]=1;cpu.mem[13745]=WINDOW_LABELS.RETURN;run("GFX_NATIVE_PRESENT");
 if(cpu.mem[13746]||!cpu.graphics||cpu.frontBase!==BASE[target])throw Error("Native presentation failed");
 let j=0;for(let n=0;n<STRIDE*H;n++){const q=cpu.word(cpu.frontBase+n);for(const v of [q>>>8,q&255]){let r=v>>>5,g=(v>>>2)&7,b=v&3;image.data[j++]=(r<<5)|(r<<2)|(r>>>1);image.data[j++]=(g<<5)|(g<<2)|(g>>>1);image.data[j++]=b*85;image.data[j++]=255;}}
 ctx.putImageData(image,0,0);
 status.textContent=handle?("Window "+handle+" · "+(row[4]===3?"maximiert":"normal")+" · "+row.slice(6,10).join(" × ")+" · Revision "+rev):"Fenster geschlossen.";
 if(row){closeFlag.checked=!!(row[3]&1);maxFlag.checked=!!(row[3]&2);}closeFlag.disabled=maxFlag.disabled=!handle;
 document.getElementById("new").disabled=!!handle;
}
function create(){
 if(handle)return;const s=call(1,3,[160,90,520,340])[0];if(s!==1||call(2)[0]!==1)throw Error("Native create/open");render();
}
function flags(){if(!handle)return;const v=(closeFlag.checked?1:0)|(maxFlag.checked?2:0);const s=call(4,v)[0];if(s!==1){status.textContent="Eigenschaft abgelehnt (nativer Status "+s+")";closeFlag.checked=!!(row[3]&1);maxFlag.checked=!!(row[3]&2);return;}render();}
screen.addEventListener("click",event=>{
 if(!handle)return;
 const b=screen.getBoundingClientRect(),x=Math.floor((event.clientX-b.left)*W/b.width),y=Math.floor((event.clientY-b.top)*H/b.height);
 const [s,action]=call(5,0,[x,y,0,0]);
 if(s===1&&action===1){if(call(6)[0]!==1)throw Error("Native delete");render();}
 else if(s===1&&action===2)render();
});
document.getElementById("new").onclick=create;closeFlag.onchange=maxFlag.onchange=flags;
window.windowFixture={state:()=>({handle,revision:rev,row,cycles:cpu.cycles,graphics:cpu.graphics,unmodeledReads:cpu.unmodeledReads,unmodeledWrites:cpu.unmodeledWrites}),words:()=>Array.from({length:STRIDE*H},(_,i)=>cpu.word(cpu.frontBase+i))};
cpu.load(WINDOW_ROM);cpu.mem[20]=2;cpu.mem[44]=12;cpu.mem[131]=WINDOW_FONT.length*2;cpu.mem.set(WINDOW_FONT,4096);cpu.mem[3002]=WINDOW_LABELS.RETURN;run("ATX3_FONT_LOAD");
if(cpu.mem[3003]!==1)throw Error("Native font load");
cpu.mem[13722]=2;create();
})();
