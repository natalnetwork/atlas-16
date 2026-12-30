/* DOS1f3 independent reference for protected native metadata staging.
 * Trusted functional emulator host only. No native read/write grant. */
(function(root){
"use strict";
const word=v=>Number.isSafeInteger(v)&&v>=0&&v<=65535;
function denseWords(a,n){
 return Array.isArray(a)&&a.length===n&&Array.from({length:n},(_,i)=>Object.hasOwn(a,i)&&word(a[i])).every(Boolean);
}
function stageLease(generation){
 if(!Number.isSafeInteger(generation)||generation<1)throw Error("Invalid stage generation");
 let g=BigInt(generation);const words=[];
 for(let i=0;i<4;i++){words.push(Number(g&65535n));g>>=16n;}
 return Object.freeze(words);
}
// Independent normal MSB-first CRC32 over native 16-bit words,
// initial all ones, no final xor. CRC is not an authentication tag.
function crcWords(words){
 let c=0xffffffff;
 for(const w of words){
  c=(c^(w<<16))>>>0;
  for(let i=0;i<16;i++)c=((c<<1)^((c>>>31)?0x04c11db7:0))>>>0;
 }
 return [c>>>16,c&65535];
}
function stageRecords(records,lease){
 if(!Array.isArray(records)||records.length>256||!denseWords(lease,4)||lease.every(x=>x===0))throw Error("Bad native stage");
 const out=[];
 for(let i=0;i<records.length;i++){
  const r=records[i];if(!Object.hasOwn(records,i)||!denseWords(r,16))throw Error("Bad native metadata record");
  const data=r.slice(1,15);out.push(Object.freeze(data.concat(crcWords([...data,...lease,i]))));
 }
 return Object.freeze(out);
}
function checkStageRecord(page,expected,index){
 if(!(page instanceof Uint16Array)||page.length!==4096||!Number.isSafeInteger(index)||index<0||index>=256||!denseWords(expected,16))return false;
 for(let j=0;j<16;j++)if(page[index*16+j]!==expected[j])return false;
 return true;
}
function checkStageRecords(page,expected){
 if(!Array.isArray(expected)||expected.length>256)return false;
 if(expected.length===0)return page==null||page instanceof Uint16Array&&page.length===4096;
 if(!(page instanceof Uint16Array)||page.length!==4096)return false;
 for(let i=0;i<expected.length;i++)if(!Object.hasOwn(expected,i)||!checkStageRecord(page,expected[i],i))return false;
 return true;
}
const api={stageLease,stageRecords,checkStageRecord,checkStageRecords};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
else root.AtlasNativeStageAPI=api;
})(typeof globalThis!=="undefined"?globalThis:this);
