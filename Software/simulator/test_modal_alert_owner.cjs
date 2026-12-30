"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {machine,vectors}=require('./test_dos1f4_native_check.cjs');
const [base,candidate,vectorDir,out]=process.argv.slice(2),v=vectors.find(x=>x.file==='SDK32.img');
const ready=m=>m.c.mem[155]===14&&!m.c.mem[146]&&!m.c.textPending&&!m.c.mem[13619]&&!m.c.blitBusy&&!m.c.vgaDelay&&!m.c.modeDelay&&m.c.pc===m.labels.KEY_POLL[1]&&!m.c.saved;
async function execute(html){const m=machine(html,v,true,true),c=m.c;
 m.cmd('MOUNT',6);m.cmd('FONT ATLAS.FNT',70);await m.arm(true);m.cmd('MOUNT',6);assert(m.c.armNextNativeOwnerPublication(m.proof(),'COUNTER.ATX','GUI'));
 m.send('RUNGUI COUNTER.ATX');m.until(()=>ready(m)&&!!c.currentVerifiedNativeOwnerGrant());const g=c.currentVerifiedNativeOwnerGrant();assert(g);
 const start=c.cycles;const writes=c.overlaySelectWrites;const frame=c.mem[2806];m.press(142);m.until(()=>ready(m));
 assert.equal(c.overlaySelectWrites,writes,'F2 with actual live owner grant never enters modal overlay');assert.equal(c.mem[2806],frame);assert(c.isVerifiedNativeOwnerGrantCurrent(g));assert.equal(c.mem[3832],0);
 const denied=c.cycles-start;m.press(140);m.until(()=>m.idle()&&!c.graphics&&c.mem[188]===69);assert(!c.currentVerifiedNativeOwnerGrant());
 m.cmd('BASIC COUNT.BAS',73);assert.deepEqual(Array.from(c.mem.slice(3616,3840)),Array(224).fill(0));assert.equal(c.mem[9926],0);
 return {denied,finish:m.finish(),basic:Array.from(c.mem.slice(9990,9994))};}
(async()=>{let a=await execute(base),b=await execute(candidate);assert.equal(a.finish.text,b.finish.text);assert.deepEqual(a.basic,b.basic);assert.equal(a.finish.reads,b.finish.reads);assert.equal(a.finish.writes,b.finish.writes);assert.equal(a.finish.sectors,b.finish.sectors);console.log('PASS actual live owner preserved, F2 denied before page select; BASIC phase cleared shared workspace',JSON.stringify({a,b}));if(out)fs.writeFileSync(out,JSON.stringify({a,b},null,2)+'\n');})().catch(e=>{console.error(e);process.exitCode=1;});
