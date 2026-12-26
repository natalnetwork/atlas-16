const assert=require("node:assert/strict");
const { chromium }=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
(async()=>{
 const browser=await chromium.launch({...(process.env.ATLAS_CHROMIUM?{executablePath:process.env.ATLAS_CHROMIUM}:{}),headless:true,args:["--no-sandbox"]});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:850}});
  const failures=[];const network=[];
  page.on("pageerror",e=>failures.push(e.message));page.on("request",r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
  await page.goto(pathToFileURL(path.join(__dirname,"Atlas-16-OS-Runtime-0.2.html")).href);
  await page.click("#run");
  await page.waitForFunction(()=>document.querySelector("#shell").textContent==="Bereit",{},{timeout:20000});
  assert.equal(await page.textContent("#boot"),"0x1601");
  async function command(text,count,outcome){
   await page.fill("#command",text);await page.click("#send");
   await page.waitForFunction(n=>Number(document.querySelector("#commands").textContent)===n&&document.querySelector("#shell").textContent==="Bereit",count,{timeout:20000});
   assert.equal(await page.textContent("#result"),String(outcome));
  }
  await command("MOUNT",1,6);await command("TYPE A.TXT",2,7);await command("DIR",3,16);await command("MORE",4,16);
  assert.equal(await page.textContent("#fs"),"12"); // TYPE verified data remains the last filesystem result
  assert.ok(await page.evaluate(()=>cpu.screenWord(1024)!==0||cpu.screenWord(1056)!==0));
  await page.click("#run");assert.equal(await page.textContent("#run"),"Start");
  await page.selectOption("#mode","classic");
  await page.click("#run");
  await page.waitForFunction(()=>document.querySelector("#shell").textContent==="Bereit",{},{timeout:20000});
  assert.equal(await page.textContent("#boot"),"0x1602");await command("MOUNT",1,8);
  assert.deepEqual(failures,[]);assert.deepEqual(network,[]);
  console.log("PASS actual Chromium offline UI: both modes, run/pause, native MOUNT/TYPE/DIR/MORE, no network");
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exit(1)});
