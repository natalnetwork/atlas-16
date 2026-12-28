/* Native pixel sizing for the text preview; no change to the guest ROM.
 * Fullscreen may be denied by an embedded preview. Fallback expands the
 * panel inside the page and keeps one physical pixel per source pixel.
 */
(function(){
 const panel=document.getElementById('terminalPanel');
 const screen=document.getElementById('screen');
 const button=document.getElementById('fullscreen');
 const status=document.getElementById('pixelScale');
 let fallback=false;
 function active(){return fallback||document.fullscreenElement===panel;}
 function scale(){
  if(!active()){screen.style.width='';screen.style.height='';button.textContent='Vollbild';status.textContent='';return;}
  const dpr=window.devicePixelRatio||1;
  const w=Math.max(0,window.innerWidth-32),h=Math.max(0,window.innerHeight-110);
  const factor=Math.max(1,Math.floor(Math.min(w*dpr/854,h*dpr/480)));
  screen.style.width=(854*factor/dpr)+'px';screen.style.height=(480*factor/dpr)+'px';
  status.textContent=factor+'× Pixelmaßstab'+((854*factor/dpr>w||480*factor/dpr>h)?' · Scrollen oder HTML separat öffnen':'');
  button.textContent='Vollbild verlassen';
 }
 function setFallback(value){fallback=value;panel.classList.toggle('fullscreen-fallback',value);scale();}
 async function toggle(){
  if(active()){
   if(fallback){setFallback(false);return;}
   if(document.exitFullscreen)await document.exitFullscreen();scale();return;
  }
  if(panel.requestFullscreen){try{await panel.requestFullscreen();if(document.fullscreenElement===panel){scale();screen.focus();return;}}catch(e){/* permitted fallback */}}
  setFallback(true);screen.focus();
 }
 button.addEventListener('click',()=>{toggle().catch(()=>setFallback(false));});
 document.addEventListener('fullscreenchange',scale);
 window.addEventListener('resize',scale);
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&fallback){e.preventDefault();setFallback(false);}});
 scale();
})();
