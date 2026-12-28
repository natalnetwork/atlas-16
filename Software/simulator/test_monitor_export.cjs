"use strict";
const assert=require("node:assert/strict");
const {makeHackFile,validWord}=require("./monitor_export.js");
assert.equal(Array.from({length:65536},(_,w)=>w).filter(validWord).length,32768+1792);
for (const w of [0,0x7fff,0xFDD1,0xEA87,0xEC10])assert.equal(validWord(w),true);
for (const w of [-1,65536,NaN,0x8000,0xDFFF,0xFFFF])assert.equal(validWord(w),false);
const mem=new Uint16Array(16384);
function rejects(){assert.throws(()=>makeHackFile(mem),RangeError)}
rejects();
mem[14140]=1;mem[14143]=1;mem[14200]=0;mem[14624]=1;rejects();
mem[14624]=0;mem[14200]=2;mem[14140]=2;mem[14201]=0xea87;
assert.equal(makeHackFile(mem),"0000000000000010\n1110101010000111\n");
mem[14140]=129;rejects();mem[14140]=2;mem[14143]=17;rejects();mem[14143]=1;
mem[14201]=0xffff;rejects();mem[14201]=0x8000;rejects();
mem[14140]=128;
for (let i=0;i<128;i++) {mem[14200+i]=i;mem[14624+i]=0;}
assert.equal(makeHackFile(mem).split("\n").length,129);
mem[14624+127]=1;rejects();
assert.throws(()=>makeHackFile(new Uint16Array(100)),RangeError);
console.log("PASS exact bounded .hack export; unresolved, bad encoding, empty, corrupt counts and short RAM rejected");
