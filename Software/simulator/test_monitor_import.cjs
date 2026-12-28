"use strict";
const assert=require("node:assert/strict");
const {parseHackBytes}=require("./monitor_import.js");
const bytes=s=>Buffer.from(s,"ascii");
assert.deepEqual(parseHackBytes(bytes("0000000000000010\r\n1110101010000111\n")),[2,0xea87]);
assert.deepEqual(parseHackBytes(bytes("0000000000000000")),[0]);
assert.equal(parseHackBytes(bytes("0000000000000000\r\n".repeat(128))).length,128);
for(const text of ["","\n","000000000000000\n","00000000000000000","1000000000000000","1111111111111111","0000000000000000\n\n","0000000000000000\r","000000000000000x"," 0000000000000000","0000000000000000\n".repeat(129)]){
    assert.throws(()=>parseHackBytes(bytes(text)),RangeError,text);
}
assert.throws(()=>parseHackBytes(Uint8Array.from([0xef,0xbb,0xbf,0x30])),RangeError);
console.log("PASS bounded ASCII .hack import parser: LF/CRLF, exact words, malformed/reserved/oversize rejected before guest input");
