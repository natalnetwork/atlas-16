"use strict";
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [dir,vectors,out]=process.argv.slice(2),h=fs.readFileSync(dir+'/candidate.html','utf8'),l=JSON.parse(fs.readFileSync(dir+'/labels.json')),rows=JSON.parse(fs.readFileSync(vectors+'/vectors.json'));
const results=[];
for(const v of rows){
 const disk=new Uint8Array(fs.readFileSync(vectors+'/'+v.file));assert.equal(crypto.createHash('sha256').update(disk).digest('hex'),v.sha256);
 const ctx=vm.createContext({Uint8Array,Uint16Array,Uint32Array,Array,Map,Math,Number,crypto:crypto.webcrypto});
 for(const marker of ['class AtlasPlusCPU','class AtlasTextCPU','class AtlasDesktopCPU']){const f=[...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes(marker));assert.equal(f.length,1);vm.runInContext(f[0],ctx);}
 const c=new ctx.AtlasDesktopRuntime.AtlasDesktopCPU(true);c.load(JSON.parse(h.match(/const ROM=(\[[\d,]+\]);/)[1]));c.setDisk(disk);c.mem[14463]=v.marker;
 const at=n=>l[n]&&c.pc===l[n][1]&&(l[n][0]===null||c.instructionPage===l[n][0]);
 const idle=()=>c.mem[155]===1&&!c.mem[146]&&!c.textPending&&!c.mem[13619]&&!c.mem[14461]&&!c.blitBusy&&!c.modeDelay&&!c.vgaDelay&&at('KEY_POLL')&&c.textValid;
 let modes=[],start=false;const wr=c.write.bind(c);c.write=(a,w)=>{if(start&&(a&32767)===0x6084)modes.push(w&65535);return wr(a,w);};
 for(let i=0;i<35000000;i++){if(at('DESKTOP_AUTO_BOOT'))start=true;if(start&&idle())break;c.step();if(i===34999999)throw Error(`boot budget ${v.name} pc=${c.pc} state=${c.mem[155]} status=${c.mem[188]}`);}
 const row={name:v.name,desktop:c.graphics&&c.mem[14084]===1,modes,cycles:c.cycles,mounted:c.mem[189],font:c.mem[3000],status:c.mem[188],expected:v.desktop};results.push(row);
 assert.deepEqual(c.disk,disk);assert.equal(c.unmodeledReads,0);assert.equal(c.unmodeledWrites,0);
 if(v.notice!==null)row.expectedNotice=v.notice;row.expectedMounted=v.mounted??(v.name.startsWith("manual")?0:1);row.expectedFont=v.font??row.expectedMounted;
 if(v.notice===78||v.notice===79){const text=Array.from(c.textFront,w=>String.fromCharCode(w&255)).join("");assert(text.includes(v.notice===78?"ATLAS.CONF INVALID":"ATLAS.CONF READ ERROR"),v.name+" native notice");}
}
console.log(JSON.stringify(results,null,2));if(out)fs.writeFileSync(out,JSON.stringify(results,null,2)+'\n');for(const r of results){assert.equal(r.desktop,r.expected,r.name);assert.deepEqual(r.modes,r.expected?[1]:[],r.name+' MODE trace');if(r.expectedNotice!==undefined)assert.equal(r.status,r.expectedNotice,r.name+' notice');assert.equal(r.mounted,r.expectedMounted,r.name+' automount');assert.equal(r.font,r.expectedFont,r.name+' font');}console.log('PASS actual guest native boot TEXT/DESKTOP preference, safe defaults and read-only images');
