/* Emulator-only immutable media owner. No guest or physical authority.
 * The JS host and its crypto implementation are trusted. A generation
 * represents a specific private copy and lifetime, not a disk signature. */
(function(root){
"use strict";
let generation=0;
const typed=Object.getPrototypeOf(Uint8Array.prototype);
const bufferOf=Object.getOwnPropertyDescriptor(typed,"buffer").get;
const lengthOf=Object.getOwnPropertyDescriptor(typed,"byteLength").get;
const arrayBufferLength=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,"byteLength").get;
function privateAligned(bytes){
 if(!(bytes instanceof Uint8Array))return false;
 try{
  arrayBufferLength.call(bufferOf.call(bytes)); // intrinsic rejects SharedArrayBuffer, including cross-realm
  const n=lengthOf.call(bytes);
  return n>=512&&n%512===0&&n<=32767*512;
 }catch{return false;}
}
function fresh(){
 if(generation===Number.MAX_SAFE_INTEGER)throw Error("Media generation exhausted");
 return Object.freeze({generation:++generation});
}
class AtlasImmutableMedia{
 #bytes=null;#token=null;#verified=null;#attempt=null;#retired=false;
 #invalidate(){this.#token=null;this.#verified=null;this.#attempt=null;}
 #ensure(){if(this.#retired)throw Error("Media owner retired");}
 replace(bytes){
  this.#ensure();
  if(bytes!==null&&!privateAligned(bytes))
   throw Error("Expected private bounded sector-aligned image");
  // Copy before disturbing the current generation: invalid input or
  // allocation failure leaves the mounted generation unchanged.
  const copy=bytes===null?null:new Uint8Array(bytes);
  this.#invalidate();this.#bytes=copy;
  if(copy)this.#token=fresh();
 }
 rotate(){
  this.#ensure();this.#invalidate();if(this.#bytes)this.#token=fresh();
 }
 retire(){this.#invalidate();this.#bytes=null;this.#retired=true;}
 capture(){return this.#token;}
 snapshot(){return this.#token?new Uint8Array(this.#bytes):null;}
 readWords(token,lba){
  if(!token||token!==this.#token||!Number.isSafeInteger(lba)||lba<0||lba>=this.#bytes.length/512)return null;
  const start=lba*512,line=new Uint16Array(256);
  for(let i=0;i<256;i++)line[i]=this.#bytes[start+2*i]|this.#bytes[start+2*i+1]<<8;
  return line;
 }
 async verifyPinned(pin,subtle){
  // Never publish an invalid, stale or superseded verification.
  this.#verified=null;const attempt={};this.#attempt=attempt;
  if(typeof pin!=="string"||!/^[a-f0-9]{64}$/.test(pin)||!this.#token||!subtle)
   throw Error("Independent lowercase SHA-256 pin and mounted media required");
  const token=this.#token;
  // Pass only a disposable copy to the host digest implementation.
  const hash=new Uint8Array(await subtle.digest("SHA-256",this.snapshot()));
  if(token!==this.#token||attempt!==this.#attempt)throw Error("Media generation or verification changed");
  const digest=Array.from(hash,x=>x.toString(16).padStart(2,"0")).join("");
  if(hash.length!==32||digest!==pin)throw Error("Pinned media digest mismatch");
  return this.#verified=Object.freeze({generation:token.generation,sha256:digest});
 }
 isVerified(receipt){return !!receipt&&receipt===this.#verified&&!!this.#token;}
}
const api={AtlasImmutableMedia};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
else root.AtlasImmutableMediaAPI=api;
})(typeof globalThis!=="undefined"?globalThis:this);
