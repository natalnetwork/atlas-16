"use strict";
const assert=require("node:assert/strict");
const {stageLease,stageRecords,checkStageRecords}=require("./atlas_native_stage.js");
// Independently calculated fixed CRC vector: 19 words, normal MSB-first,
// init all ones, no final xor.
const raw=[1,1,65,0,0,0,0,0,0,0,2,1,1,0,120,0];
const lease=stageLease(0x12345678);
assert.deepEqual(lease,[0x5678,0x1234,0,0]);
assert.deepEqual(stageLease(Number.MAX_SAFE_INTEGER),[65535,65535,65535,31]);
for(const n of [0,-1,1.5,NaN,Number.MAX_SAFE_INTEGER+1,"2"])assert.throws(()=>stageLease(n));
const expected=stageRecords([raw],lease);
assert.deepEqual(expected[0].slice(0,14),raw.slice(1,15));
assert.equal(expected[0].length,16);
assert.deepEqual(expected[0].slice(14),[3276,54465]);
const page=new Uint16Array(4096);page.set(expected[0]);
assert(checkStageRecords(page,expected));assert(checkStageRecords(null,[]));
for(const i of [0,5,13,14,15]){
 page[i]^=1;assert(!checkStageRecords(page,expected));page[i]^=1;
}
assert(!checkStageRecords(new Uint16Array(15),expected));
assert(!checkStageRecords(null,expected));
assert(!checkStageRecords(page,stageRecords([raw],stageLease(0x12345679))));
assert(!checkStageRecords(page,stageRecords([raw,raw],lease)));
assert.throws(()=>stageRecords([raw.slice(1)],lease));
assert.throws(()=>stageRecords([raw],[0,0,0,0]));
console.log("PASS independent generation and bank-record validation");
