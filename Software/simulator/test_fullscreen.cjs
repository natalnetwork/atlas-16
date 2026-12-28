const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
async function test(deny=false){
 const event={},wevent={},cls=new Set();let focused=0;
 const panel={classList:{toggle:(k,v)=>v?cls.add(k):cls.delete(k)}};
 const screen={style:{},focus(){focused++;}};const button={textContent:'',addEventListener:(k,fn)=>event[k]=fn};const status={textContent:''};
 const document={fullscreenElement:null,getElementById:id=>({terminalPanel:panel,screen,fullscreen:button,pixelScale:status}[id]),addEventListener:(k,fn)=>event[k]=fn,async exitFullscreen(){this.fullscreenElement=null;event.fullscreenchange();}};
 const window={innerWidth:1920,innerHeight:1080,devicePixelRatio:1,addEventListener:(k,fn)=>wevent[k]=fn};
 panel.requestFullscreen=async()=>{if(deny)throw Error('fullscreen denied by preview');document.fullscreenElement=panel;event.fullscreenchange();};
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,'fullscreen.js'),'utf8'),{document,window});
 assert.equal(button.textContent,'Vollbild');event.click();await new Promise(r=>setImmediate(r));
 assert.equal(screen.style.width,'1708px');assert.equal(screen.style.height,'960px');assert.equal(button.textContent,'Vollbild verlassen');assert.ok(focused);assert.equal(cls.has('fullscreen-fallback'),deny);
 window.innerWidth=1280;window.innerHeight=720;wevent.resize();assert.equal(screen.style.width,'854px');assert.equal(screen.style.height,'480px');
 window.innerWidth=400;window.innerHeight=300;wevent.resize();assert.equal(screen.style.width,'854px');assert.match(status.textContent,/Scrollen/);
 window.innerWidth=960;window.innerHeight=680;window.devicePixelRatio=2;wevent.resize();assert.equal(screen.style.width,'854px');assert.match(status.textContent,/2×/);
 if(deny){let prevented=false;event.keydown({key:'Escape',preventDefault(){prevented=true;}});assert.ok(prevented);assert.equal(cls.size,0);}else{event.click();await new Promise(r=>setImmediate(r));assert.equal(document.fullscreenElement,null);}
 assert.equal(screen.style.width,'');assert.equal(button.textContent,'Vollbild');
}
(async()=>{await test();await test(true);console.log('PASS fullscreen, integer physical scale, DPR, small-viewport overflow and denied-iframe fallback');})().catch(e=>{console.error(e);process.exit(1);});
