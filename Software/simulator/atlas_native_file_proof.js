/* DOS1f4b2c: independent host witness of the actual private FILE gate.
 * Explicit fixture only. No public SYS, host-served data or guest grants.
 */
(function(root){
"use strict";
const same=(a,b)=>a?.length===b?.length&&b.every((v,i)=>a[i]===v);
function expectation(records,header,bytes,filename){
 const q=root.AtlasNativeAppProofAPI.packedName(filename);
 if(!q||!Array.isArray(records)||records.length>256||!(bytes instanceof Uint8Array)||header?.length!==5)return null;
 const word=v=>Number.isInteger(v)&&v>=0&&v<=65535;
 if(!header.every(word)||records.some(r=>!Array.isArray(r)||r.length!==16||!r.every(word)))return null;
 const i=records.findIndex(r=>same(r.slice(0,9),q));if(i<0||records.filter(r=>same(r.slice(0,9),q)).length!==1)return null;
 const r=records[i],[lba,sectors,size,hi,checksum]=r.slice(9,14);
 if(hi||size>4096||sectors!==Math.ceil(size/512))return null;
 if(!size){if(lba||sectors||checksum)return null;}
 else if(lba<header[3]||lba+sectors>header[0]||(lba+sectors)*512>bytes.length)return null;
 const words=[];let sum=0;
 for(let j=0;j<sectors*256;j++){
  const p=lba*512+2*j,x=bytes[p],y=bytes[p+1];
  if((2*j>=size&&x)||(2*j+1>=size&&y))return null;
  const w=x|y<<8;words.push(w);sum=(sum+w)&65535;
 }
 if(sum!==checksum)return null;
 return Object.freeze({filename,lba,sectors,size,checksum,recordIndex:i,record:Object.freeze(r.slice()),words:Object.freeze(words)});
}
class AtlasNativeFileTrace{
 constructor(e,l,id){
  this.e=e;this.l=l;this.id=id;this.bad=false;this.closed=false;this.started=false;this.inCall=false;this.call=0;this.ticket=id.ticket;this.receipt=null;this.recordReads=0;this.matched=false;
  this.requests=0;this.strobes=0;this.lines=0;this.indexes=0;this.halReads=0;this.halStores=0;this.reads=0;this.stores=0;this.localBack=0;this.back=0;this.success=false;this.commit=0;this.fetchRead=0;this.fetchStores=0;
 }
 fail(){this.bad=true;this.receipt=null;return false;}
 ticketMatches(c){const m=c.mem,e=this.e,i=this.id;return m[3545]===0&&m[3548]===0&&m[3546]===i.high&&m[3577]===1&&m[3574]===i.owner&&m[3575]===this.ticket&&m[3576]===e.recordIndex&&m[3230]===1&&m[3231]===0&&m[3232]===e.recordIndex&&same(m.slice(3233,3247),e.record.slice(0,14));}
 bankMatches(c){return this.e.words.length===0||this.e.words.every((w,i)=>c.page(219)?.[i]===w);}
 stageMatches(c){const m=c.mem,e=this.e,i=this.id;return m[3545]===2&&m[3546]===i.high+1&&m[3548]===i.high+1&&m[3547]===i.owner&&same(m.slice(3549,3553),[e.lba,e.sectors,e.size,e.checksum])&&m[3562]===0&&m[3539]===1&&same(m.slice(3565,3569),m.slice(3250,3254))&&same(m.slice(3569,3574),m.slice(45,50))&&this.bankMatches(c);}
 complete(){const e=this.e,n=e.words.length;return this.matched&&this.recordReads===16&&this.requests===e.sectors&&this.strobes===e.sectors&&this.lines===e.sectors&&this.indexes===n&&this.halReads===n&&this.halStores===n&&this.reads===n&&this.stores===n&&this.localBack===n&&this.back===n;}
 beginCall(c,idle){
  const m=c.mem,e=this.e,i=this.id,op=m[3530];
  if(this.inCall||m[3526]||m[3525]||m[3277]||m[43]||m[3562]||m[155]!==14||m[3531]!==65535)return this.fail();
  this.selector=c.instructionPage;if(!Number.isInteger(this.selector)||this.selector<0||this.selector>3)return this.fail();this.bank=c.bank;this.protect=c.protect;this.call=op;this.inCall=true;
  if(!this.started){
   if(op!==1||!idle||m[3532]!==this.ticket||!this.ticketMatches(c))return this.fail();
   this.started=true;return true;
  }
  if(!this.receipt){if(op!==2||m[3545]!==1||m[3532]!==65535)return this.fail();return true;}
  if(!idle||!this.stageMatches(c)||![3,4].includes(op))return this.fail();
  this.fetchRead=0;this.fetchStores=0;this.index=m[3533];
  this.expectedStatus=m[3532]!==i.high+1?5:op===3&&this.index>=Math.ceil(e.size/2)?9:1;
  return true;
 }
 before(c,live,idle){
  if(this.bad||this.closed||!live)return this.fail();
  const m=c.mem,p=c.pc,l=this.l;
  // No other private service may replace the ticket or compete for the
  // protected stage while this explicit transaction is pending.
  if(p===l.query||(p===l.after&&this.inCall))return this.fail();
  if(p===l.entry&&p<24576)return this.beginCall(c,idle);
  if(!this.started&&!this.ticketMatches(c))return this.fail();
  if(this.started&&!this.receipt&&!this.inCall&&m[3545]!==1)return this.fail();
  if(this.receipt&&!this.inCall&&(m[3545]!==2||m[3548]!==this.id.high+1||m[3546]!==this.id.high+1||m[3547]!==this.id.owner))return this.fail();
  if(c.instructionPage===3&&p===l.match){
   if(!this.inCall||this.call!==1||this.matched||this.recordReads!==16||!same(m.slice(3233,3247),this.e.record.slice(0,14)))return this.fail();
   this.matched=true;
  }
  if(c.instructionPage===3&&this.success&&!this.receipt&&p===l.success+519&&!this.bankMatches(c))return this.fail();
  if(c.instructionPage===3&&p===l.success){
   if(!this.inCall||this.success||!this.complete()||!this.bankMatches(c)||!idle||(this.e.size&&(m[3555]||m[3556]!==this.e.checksum))||m[3562]||m[3546]!==this.id.high)return this.fail();
   this.success=true;
  }
  return true;
 }
 line(c,token,lba,line){
  const i=this.lines,e=this.e;
  if(!this.started||this.receipt||token!==this.id.token||i>=e.sectors||this.requests!==i+1||this.strobes!==i+1||lba!==e.lba+i||this.back!==256*i||!(line instanceof Uint16Array)||line.length!==256)return this.fail();
  if(!line.every((v,j)=>v===e.words[256*i+j]))return this.fail();
  this.lines++;return true;
 }
 returned(c,w,a,idle){
  const m=c.mem,e=this.e,i=this.id;
  if(!this.inCall||w!==60039||a!==this.l.after||c.instructionPage!==this.selector||c.bank!==this.bank||c.protect!==this.protect||m[3525]||m[3526]||m[3277]||m[3562])return this.fail();
  this.inCall=false;
  if(!this.receipt){
   if(!this.success){
    if(m[3545]!==1||m[3540]||m[3548]||idle||!this.matched)return this.fail();return true;
   }
   if(this.commit!==6||!this.complete()||!idle||!this.stageMatches(c)||!same(m.slice(3540,3545),[1,i.high+1,e.size,0,0]))return this.fail();
   this.receipt=Object.freeze({kind:'native-file-payload-fixture',generation:i.generation,sha256:i.sha256,filename:e.filename,owner:i.owner,mode:i.mode,handle:i.high+1,recordIndex:e.recordIndex,byteLength:e.size,recordWords:this.recordReads,fileRequests:this.requests,halReadStrobes:this.strobes,fileSectorReads:this.lines,halWordStores:this.halStores,fileWordStores:this.stores,protectedReadbacks:this.back});
   return true;
  }
  if(!idle||m[3540]!==this.expectedStatus)return this.fail();
  if(this.call===4&&this.expectedStatus===1){
   if(m[3545]||m[3548]||m[3547]||this.fetchRead||!same(m.slice(3540,3545),[1,0,0,0,0]))return this.fail();
   this.closed=true;this.receipt=null;return true;
  }
  if(!this.stageMatches(c))return this.fail();
  if(this.call===3&&this.expectedStatus===1){
   if(this.fetchRead!==1||this.fetchStores!==(this.index*2+1===e.size?6:5)||!same(m.slice(3540,3545),[1,i.high+1,e.size,e.words[this.index],Math.min(2,e.size-2*this.index)]))return this.fail();
  }else if(this.fetchRead||!same(m.slice(3541,3545),[0,0,0,0]))return this.fail();
  return true;
 }
 retired(c,w,a,y,out,dest,idle){
  if(this.bad||this.closed)return false;
  const p=c.pc,l=this.l,e=this.e,m=c.mem,store=!!(dest&1),read=!!(w&0x1000),common=p<24576,deep=c.instructionPage===3;
  if(common&&p===l.returnJump)return this.returned(c,w,a,idle);
  if(!this.started)return true;
  if(!this.receipt){
   if(deep&&p===l.recordRead){
    const j=this.recordReads;if(!this.inCall||this.call!==1||this.matched||!read||j>=16||a!==28672+16*e.recordIndex+j||c.bank!==218||!c.protect||y!==e.record[j])return this.fail();this.recordReads++;
   }
   if(deep&&p===l.submit){
    const j=this.requests;if(!this.inCall||!this.matched||!store||a!==27||out!==1||j>=e.sectors||this.back!==256*j||this.lines!==j||this.strobes!==j||m[28]!==e.lba+j||m[29]||m[30]||m[3553]!==e.lba+j||m[3545]!==1||m[3547]!==this.id.owner)return this.fail();this.requests++;
   }else if(store&&a===27&&out===1)return this.fail();
   if(store&&a===25728&&out===2){
    const j=this.strobes;if(!common||p!==l.strobe||j>=e.sectors||this.requests!==j+1||this.lines!==j||c.requestLBA!==e.lba+j||!c.storageBusy)return this.fail();this.strobes++;
   }
   if(common&&p===l.index){
    const j=this.indexes;if(!store||a!==25732||j>=256*this.lines||out!==(j&255)||this.halStores!==j||this.halReads!==j)return this.fail();this.indexes++;
   }
   if(common&&p===l.halRead){
    const j=this.halReads;if(!read||a!==25733||j>=256*this.lines||this.indexes!==j+1||this.halStores!==j||y!==e.words[j])return this.fail();this.halReads++;
   }
   if(common&&p===l.halStore){
    const j=this.halStores;if(!store||a!==3840+(j&255)||j>=256*this.lines||this.halReads!==j+1||out!==e.words[j]||m[a]!==out)return this.fail();this.halStores++;
   }else if(store&&a>=3840&&a<4096)return this.fail();
   if(deep&&p===l.dataRead){
    const j=this.reads;if(!this.inCall||!read||a!==3840+(j&255)||j>=256*this.lines||this.halStores<256*(1+(j>>8))||this.stores!==j||y!==e.words[j])return this.fail();this.reads++;
   }
   if(deep&&p===l.dataStore){
    const j=this.stores;if(!store||j>=e.words.length||c.bank!==219||c.protect||a!==28672+j||this.reads!==j+1||out!==e.words[j]||c.page(219)?.[j]!==out)return this.fail();this.stores++;
   }else if(store&&a>=28672&&c.bank===219)return this.fail();
   if(deep&&p===l.backLocal){
    const j=this.localBack;if(!read||a!==3840+(j&255)||j>=e.words.length||this.back!==j||this.stores<256*(1+(j>>8))||y!==e.words[j])return this.fail();this.localBack++;
   }
   if(deep&&p===l.backRead){
    const j=this.back;if(!read||c.bank!==219||!c.protect||a!==28672+j||j>=e.words.length||this.localBack!==j+1||y!==e.words[j]||out!==0)return this.fail();this.back++;
   }else if(read&&a>=28672&&c.bank===219)return this.fail();
   const commit=[[251,3546,this.id.high+1],[253,3548,this.id.high+1],[257,3545,2],[261,3541,this.id.high+1],[265,3542,e.size],[519,3540,1]];
   if(deep&&commit.some(v=>p===l.success+v[0])){
    const k=commit[this.commit];if(!this.success||!k||p!==l.success+k[0]||!store||a!==k[1]||out!==k[2]||m[a]!==out||!this.complete()||!this.bankMatches(c))return this.fail();this.commit++;
   }else if(store&&((a===3545&&out===2)||(a===3546&&out)||(a===3548&&out)||(a>=3541&&a<=3544&&out)||(a===3540&&out===1)))return this.fail();
   return true;
  }
  if(deep&&p===l.fetchRead){
   if(!this.inCall||this.call!==3||this.expectedStatus!==1||!read||this.fetchRead||c.bank!==219||!c.protect||a!==28672+this.index||y!==e.words[this.index])return this.fail();this.fetchRead++;
  }else if((read||store)&&a>=28672&&c.bank===219)return this.fail();
  if(this.inCall&&this.call===3&&this.expectedStatus===1){
   const stores=[[l.fetch+585,3541,this.id.high+1],[l.fetch+589,3542,e.size],[l.fetch+593,3543,e.words[this.index]],[l.fetch+597,3544,2]];
   if(this.index*2+1===e.size)stores.push([l.fetch+615,3544,1]);
   stores.push([l.fetchDone+253,3540,1]);
   if(deep&&stores.some(v=>p===v[0])){
    const k=stores[this.fetchStores];if(!k||p!==k[0]||!store||a!==k[1]||out!==k[2]||m[a]!==out||this.fetchRead!==1)return this.fail();this.fetchStores++;
   }else if(store&&((a===3540&&out===1)||(a>=3541&&a<=3544&&out)))return this.fail();
  }
  return true;
 }
}
root.AtlasNativeFileProofAPI=Object.freeze({expectation,AtlasNativeFileTrace});
})(globalThis);
