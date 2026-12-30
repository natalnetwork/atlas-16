"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const A=require('./atlas_native_app_proof.js');
const d=process.argv[2],vectors=JSON.parse(fs.readFileSync(path.join(d,'vectors.json'))),v=vectors.find(x=>x.file==='app-boundaries.img'),bytes=new Uint8Array(fs.readFileSync(path.join(d,v.file)));
function check(file,mode='GUI',source=bytes,meta=v.expect,query=A.packedName(file),result=null){const r=meta.records.find(r=>JSON.stringify(r.slice(1,10))===JSON.stringify(A.packedName(file)));return A.expectation(meta,source,file,mode,query,result||r?.slice(10,15));}
const max=check('MAXAPP.ATX');assert(max);assert.equal(max.size,4096);assert.equal(max.sectors,8);assert.equal(max.imageWords,2048);assert(Object.isFrozen(max)&&Object.isFrozen(max.words));
for(const name of ['TOOBIG.ATX','BADHDR.ATX','PADBAD.ATX','SUMBAD.ATX','LOOPDEMO.ATX','NOAPP.ATX','ARITH.ATX'])assert(!check(name),name);
assert(check('ARITH.ATX','TEXT'));assert(!check('MAXAPP.ATX','ANY'));assert(!check('MAXAPP.ATX','GUI',bytes,v.expect,A.packedName('WRITER.ATX')));assert(!check('MAXAPP.ATX','GUI',bytes,v.expect,A.packedName('MAXAPP.ATX'),[max.lba+1,max.sectors,max.size,0,max.checksum]));
for(const bad of ['',null,'../MAXAPP.ATX','maxapp.atx','A B','A'.repeat(17),'A\0','A\n','A\r\n'])assert(!A.packedName(bad));
// Independently recompute the additive checksum after semantic mutation;
// rejected cases therefore cannot be explained by checksum mismatch.
let count=0;
for(const [off,value] of [[0,0],[1,0],[2,2],[3,12],[4,1017],[5,4],[5,1],[7,1018],[8,0],[8,2049],[9,0],[9,32768],[10,1],[11,1],[12,0],[12,17],[12,22],[12,18],[12,13],[12,15],[12,2]]){
 const raw=new Uint8Array(bytes),meta=JSON.parse(JSON.stringify(v.expect)),r=meta.records[max.recordIndex],view=new DataView(raw.buffer);view.setUint16(max.lba*512+2*off,value,true);
 // Isolate invalid operands for selected known opcodes.
 if(off===12&&value===18)view.setUint16(max.lba*512+26,42,true);
 if(off===12&&value===13)view.setUint16(max.lba*512+26,1018,true);
 if(off===12&&value===15)view.setUint16(max.lba*512+26,64,true);
 if(off===12&&value===2)view.setUint16(max.lba*512+26,1,true);
 let sum=0;for(let i=0;i<2048;i++)sum=(sum+view.getUint16(max.lba*512+2*i,true))&65535;r[14]=sum;
 assert(!check('MAXAPP.ATX','GUI',raw,meta),`semantic mutation ${off}=${value}`);count++;
}
console.log('PASS independent bound, metadata, ATX3 header/operand and padding checks',count,'checksum-preserving semantic mutations');
