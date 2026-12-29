/* Reference Python packer generates canonical source/expected images. */
const assert=require("node:assert/strict"),fs=require("node:fs");
const codec=require("./atlasfs_copy.js");
const read=p=>new Uint8Array(fs.readFileSync(p));
const original=read(process.argv[2]),before=original.slice(),newName="EDITED.BAS",text="PRINT 42\n";
const expected=read(process.argv[3]),updated=read(process.argv[4]);
const data=codec.copyWithText(original,newName,text);
assert.deepEqual(data,expected);
assert.deepEqual(original,before);assert.notEqual(data,original);
assert.throws(()=>codec.copyWithText(original,"A.TXT","x"),/exist|vorhanden/i);
assert.deepEqual(codec.copyWithText(original,"A.TXT","x",true),updated);
assert.deepEqual(original,before);
for(const [name,value] of [["../A.BAS","x"],["A.BAS\n","x"],["a.bas","x"],["A.ATX","x"],["EDITOR.ASE","x"],["A.BAS","\0"],["A.BAS","\r"],["A.BAS","é"],["A.BAS","x".repeat(1025)]])
 assert.throws(()=>codec.copyWithText(original,name,value),/name|datei|text|source|zeichen|länge|supported/i);
const entries=codec.parse(original);assert(entries instanceof Map);assert.equal(entries.get("A.TXT").length,3);entries.get("A.TXT")[0]=0;assert.deepEqual(original,before);
for(const v of [10,510,512,512+31,1024,original.length-1]){
 const corrupt=original.slice();corrupt[v]^=1;assert.throws(()=>codec.copyWithText(corrupt,newName,text));
}
for(const p of process.argv.slice(5)){
 const image=read(p),copy=image.slice();assert.throws(()=>codec.copyWithText(image,newName,text));assert.deepEqual(image,copy);
}
console.log("PASS AtlasFS immutable host copy exact Python reference, validation, duplicate/replacement, capacity and source safety");
