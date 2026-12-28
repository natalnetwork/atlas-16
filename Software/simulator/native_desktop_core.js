/* Functional native video/pointer devices for the actual AtlasOS guest ROM.
 * Register semantics only; no DDR latency, physical IRQ/HDMI, USB, Ethernet
 * or sound waveform. The guest alone draws framebuffer and cursor. */
(function(root){
"use strict";
const base=root.AtlasTextRuntime;
const W=854,H=480,STRIDE=427,SPAN=STRIDE*H,A=0x40000,B=0x80000;
class AtlasDesktopCPU extends base.AtlasTextCPU{
 reset(){super.reset();this.gfxRegs=new Uint16Array(0x20);this.blitRegs=new Uint16Array(16);
  this.blitBusy=0;this.blitError=false;this.frontBase=0;this.vgaDelay=0;this.modeDelay=0;this.graphics=false;this.modeTarget=false;
  this.cursorShadow=new Uint16Array(6);this.cursorLive=new Uint16Array(6);
  this.mouse=[427,240,0,0];this.mouseSeq=0;this.psg=new Uint16Array(2);
 }
 word(addr){return this.page(addr>>>12)?.[addr&4095]||0;}
 putWord(addr,value){this.page(addr>>>12,true)[addr&4095]=value&65535;}
 setPointer(x,y,buttons,connected=true){
  this.mouseSeq=(this.mouseSeq+1)&0x3fff;
  this.mouse=[Math.max(0,Math.min(W-1,x|0)),Math.max(0,Math.min(H-1,y|0)),
    connected?0x8000|(buttons&15):0,connected?0xc000|this.mouseSeq:0];
 }
 read(a,count=true){a&=0x7fff;
  if(a===0x6085)return 0x8000|(+!!this.modeDelay)|(+this.graphics<<2);
  if(a===0x6007)return +!!this.vgaDelay;
  if(a>=0x6001&&a<=0x6006)return this.gfxRegs[a-0x6000];
  if(a===0x620a)return (+!!this.blitBusy)|(+this.blitError<<1);
  if(a>=0x6200&&a<0x620a)return this.blitRegs[a-0x6200];
  if(a===0x6107)return 0xc016;
  if(a>=0x6440&&a<=0x6443)return this.mouse[a-0x6440];
  if(a===0x6300||a===0x6301)return this.psg[a-0x6300];
  return super.read(a,count);
 }
 write(a,v){a&=0x7fff;v&=65535;
  if(a===0x6084){if(v>1)throw Error("Unsupported display mode");this.modeTarget=!!v;this.modeDelay=8;return;}
  if(a>=0x6001&&a<=0x6005){this.gfxRegs[a-0x6000]=v;return;}
  if(a===0x6006){if(v!==1||this.vgaDelay)throw Error("Unsupported VGA commit");
   this.nextBase=this.gfxRegs[2]+(this.gfxRegs[3]<<16);if(![0,A,B].includes(this.nextBase))throw Error("Unsupported framebuffer base");
   this.vgaDelay=8;return;}
  if(a>=0x6200&&a<0x6209){this.blitRegs[a-0x6200]=v;return;}
  if(a===0x6209){
   if(v!==1||this.blitBusy){this.blitError=true;return;}
   const b=this.blitRegs,addr=b[2]+(b[3]<<16),w=b[4],h=b[5],color=b[6]&255,op=b[8];
   const back=this.frontBase===A?B:A;
   if(op!==1||w<1||w>W||h<1||h>H||addr<back||addr+((h-1)*STRIDE)+Math.ceil(w/2)>back+SPAN){this.blitError=true;return;}
   this.blitError=false;this.blitBusy=8;
   for(let y=0;y<h;y++)for(let x=0;x<w;x+=2){
    const i=addr+y*STRIDE+(x>>1),old=this.word(i);
    this.putWord(i,(color<<8)|(x+1<w?color:old&255));
   }return;
  }
  if(a>=0x6100&&a<=0x6105){this.cursorShadow[a-0x6100]=v;return;}
  if(a===0x6106){if(v!==0xc016)throw Error("Invalid cursor commit");this.cursorLive.set(this.cursorShadow);this.dirty=true;return;}
  if(a===0x6300||a===0x6301){this.psg[a-0x6300]=v;return;}
  return super.write(a,v);
 }
 advanceDevices(){super.advanceDevices();
  if(this.blitBusy)this.blitBusy--;
  if(this.vgaDelay&&!--this.vgaDelay){this.frontBase=this.nextBase;this.dirty=true;}
  if(this.modeDelay&&!--this.modeDelay){this.graphics=this.modeTarget;this.dirty=true;}
  if(this.cycles%512===0)this.irqPending|=8;
 }
}
const colors=new Uint32Array(256);
for(let c=0;c<256;c++){const r=c>>>5,g=(c>>>2)&7,b=c&3;colors[c]=(0xff000000|((b*85)<<16)|(((g<<5)|(g<<2)|(g>>>1))<<8)|((r<<5)|(r<<2)|(r>>>1)))>>>0;}
const xmap=Uint16Array.from({length:1280},(_,x)=>Math.floor(x*427/640));
const ymap=Uint16Array.from({length:720},(_,y)=>Math.floor(y*2/3));
function colorAt(cpu,x,y){
 const v=cpu.word(cpu.frontBase+y*STRIDE+(x>>1));let c=(x&1)?v&255:v>>>8;
 const d=cpu.cursorLive;
 if((d[4]&1)&&x>=d[0]&&x<d[0]+16&&y>=d[1]&&y<d[1]+16){
  const px=x-d[0],py=y-d[1],t=cpu.word(0xc0000+py*8+(px>>1)),p=(px&1)?t&255:t>>>8;
  if(p!==0xe3)c=p;
 }return c;
}
function render(cpu,font,pixels){
 if(font.length!==8192||pixels.length!==1280*720*4)throw Error("Native raster geometry");
 const dst=new Uint32Array(pixels.buffer,pixels.byteOffset,pixels.length/4);
 if(cpu.graphics){for(let y=0;y<720;y++)for(let x=0;x<1280;x++)dst[y*1280+x]=colors[colorAt(cpu,xmap[x],ymap[y])];return;}
 dst.fill(colors[cpu.textValid?2:0]);if(!cpu.textValid)return;
 for(let row=0;row<34;row++)for(let col=0;col<106;col++){
  const w=cpu.textFront[row*106+col],fg=colors[base.PALETTE[(w>>>8)&15]],bg=colors[base.PALETTE[w>>>12]],f=(w&255)*32;
  for(let gy=0;gy<21;gy++){let q=((3+row*21+gy)*1280+4+col*12),mask=font[f+gy];for(let gx=0;gx<12;gx++)dst[q+gx]=mask&(2048>>>gx)?fg:bg;}
 }
}
root.AtlasDesktopRuntime={AtlasDesktopCPU,render};
})(globalThis);
