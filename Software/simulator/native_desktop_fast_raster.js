/* Exact faster functional raster: decode each native RGB332 word once
 * per logical row and reuse duplicate scaled rows. Same mapping and
 * transparent cursor as native_desktop_core; TEXT unchanged. */
(function(root){
"use strict";
const api=root.AtlasDesktopRuntime,legacy=api.render;
const colors=Uint32Array.from({length:256},(_,c)=>{
 const r=c>>>5,g=(c>>>2)&7,b=c&3;
 return (0xff000000|((b*85)<<16)|(((g<<5)|(g<<2)|(g>>>1))<<8)|((r<<5)|(r<<2)|(r>>>1)))>>>0;
});
const xmap=Uint16Array.from({length:1280},(_,x)=>Math.floor(x*427/640));
api.render=(cpu,font,pixels)=>{
 if(!cpu.graphics)return legacy(cpu,font,pixels);
 if(font.length!==8192||pixels.length!==1280*720*4)throw Error("Native raster geometry");
 const dst=new Uint32Array(pixels.buffer,pixels.byteOffset,pixels.length/4),row=new Uint32Array(854);
 const cursor=cpu.cursorLive;let previous=-1;
 for(let y=0;y<720;y++){
   const sy=Math.floor(y*2/3),off=y*1280;
   if(sy===previous){dst.copyWithin(off,off-1280,off);continue;}
   previous=sy;
   for(let word=0;word<427;word++){
     const v=cpu.word(cpu.frontBase+sy*427+word);
     row[word*2]=colors[v>>>8];row[word*2+1]=colors[v&255];
   }
   if((cursor[4]&1)&&sy>=cursor[1]&&sy<cursor[1]+16){
     const py=sy-cursor[1];
     for(let word=0;word<8;word++){
       const v=cpu.word(0xc0000+py*8+word),x=cursor[0]+word*2,hi=v>>>8,lo=v&255;
       if(x>=0&&x<854&&hi!==0xe3)row[x]=colors[hi];
       if(x+1>=0&&x+1<854&&lo!==0xe3)row[x+1]=colors[lo];
     }
   }
   for(let x=0;x<1280;x++)dst[off+x]=row[xmap[x]];
 }
};
})(globalThis);
