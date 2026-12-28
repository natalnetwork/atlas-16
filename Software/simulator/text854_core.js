/* Functional model of the experimental four-register text plane.
 * Native AtlasOS writes all characters, shadow and frame publication.
 * Timing is deliberately approximate; actual RTL verifies frame-bank CDC. */
(function(root){
'use strict';
const base=typeof module!=='undefined'&&module.exports?require('./plus_core.js'):root.AtlasPlusRuntime;
const TEXT=0x6080,N=3604;
const PALETTE=[0x00,0x02,0x10,0x12,0x80,0x82,0x94,0xb6,0x49,0x03,0x1c,0x1f,0xe0,0xe3,0xfc,0xff];
class AtlasTextCPU extends base.AtlasPlusCPU{
 reset(){super.reset();this.textFront=new Uint16Array(N);this.textBack=new Uint16Array(N);this.textCount=0;this.textStage=false;this.textPending=0;this.textReject=false;this.textValid=false;this.textPublishes=0;}
 read(a,count=true){a&=0x7fff;if(this.plus&&a>=TEXT&&a<TEXT+4){if(a===TEXT+1)return +(!this.textStage&&!this.textPending)|(+!!(this.textStage&&!this.textPending&&this.textCount<N)<<1)|(+!!this.textPending<<2)|(+this.textReject<<3);if(a===TEXT+3)return this.textCount;return 0;}return super.read(a,count);}
 write(a,v){a&=0x7fff;v&=65535;if(!this.plus||a<TEXT||a>=TEXT+4)return super.write(a,v);
  if(a===TEXT){if(v===1&&!this.textStage&&!this.textPending){this.textStage=true;this.textCount=0;this.textReject=false;}
    else if(v===2&&this.textStage&&!this.textPending&&this.textCount===N){this.textStage=false;this.textCount=0;this.textPending=128;}
    else if(v===3&&this.textStage&&!this.textPending){this.textStage=false;this.textCount=0;}
    else this.textReject=true;
  }else if(a===TEXT+2&&this.textStage&&!this.textPending&&this.textCount<N)this.textBack[this.textCount++]=v;
  else this.textReject=true;
 }
 advanceDevices(){super.advanceDevices();if(this.textPending&&!--this.textPending){const old=this.textFront;this.textFront=this.textBack;this.textBack=old;this.textValid=true;this.textPublishes++;this.dirty=true;}}
}
function rgba(c){const r=c>>>5,g=(c>>>2)&7,b=c&3;return [(r<<5)|(r<<2)|(r>>>1),(g<<5)|(g<<2)|(g>>>1),b*85,255];}
const RGBA=PALETTE.map(rgba);
function render(cpu,font,pixels){
 if(font.length!==4096||pixels.length!==854*480*4)throw Error('text render geometry');
 const border=cpu.textValid?RGBA[1]:RGBA[0];for(let q=0;q<pixels.length;q+=4)pixels.set(border,q);
 if(!cpu.textValid)return;
 for(let row=0;row<34;row++)for(let col=0;col<106;col++){
  const w=cpu.textFront[row*106+col],fg=RGBA[(w>>>8)&15],bg=RGBA[w>>>12],f=(w&255)*16;
  for(let gy=0;gy<14;gy++){let q=((2+row*14+gy)*854+3+col*8)*4,mask=font[f+gy];for(let gx=0;gx<8;gx++,q+=4)pixels.set(mask&(128>>>gx)?fg:bg,q);}
 }
}
const api={AtlasTextCPU,render,PALETTE};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.AtlasTextRuntime=api;
})(typeof globalThis!=='undefined'?globalThis:this);
