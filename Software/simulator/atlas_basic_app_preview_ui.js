/* PC-side compile/export plus an independent actual ATX3 guest preview. */
let appPreviewJob=null;
function currentBasicApp(){
    if(!editorExportReady())return null;
    const slot=cpu.mem[9668],id=slot===1?cpu.mem[9670]:slot===2?cpu.mem[9673]:0;
    if(id!==1||cpu.mem[9905]!==1)return null;
    try{
        const snap=nativeDocumentSnapshot();
        if(snap.filename!=="atlas-edit.bas")return null;
        const line=snap.text.split("\n").map(v=>v.trim()).find(v=>v&&!v.startsWith("'")&&!/^REM(?:\s|$)/i.test(v));
        const match=line&&/^APP\s+(TEXT|GUI|BOTH)(?:\s|$)/i.exec(line);
        return match?{snap,mode:match[1].toUpperCase()}:line&&/^APP(?:\s|$)/i.test(line)?{snap,mode:"?"}:null;
    }catch(e){return null;}
}
function updateAppPreviewControls(){
    const a=appPreviewJob||basicTestJob?null:currentBasicApp();
    $("testAppText").disabled=!a||a.mode==="GUI";
    $("testAppGui").disabled=!a||a.mode==="TEXT";
    $("exportApp").disabled=!a;$("exportAppImage").disabled=!a;
    $("closeAppPreview").disabled=!appPreviewJob;
    $("appPreviewFullscreen").disabled=!appPreviewJob||!appPreviewJob.controller;
}
function currentCompiledApp(){
    const a=currentBasicApp();
    if(!a)throw Error("APP TEXT, GUI oder BOTH in AtlasEdit öffnen.");
    if(a.snap.text.length>1024)throw Error("AtlasEdit-Quelltext zu lang.");
    return AtlasBasicAppCompiler.compile(a.snap.text);
}
function downloadAppBytes(data,name){
    const url=URL.createObjectURL(new Blob([data],{type:"application/octet-stream"}));
    const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$("exportApp").onclick=()=>{
    try{
        const data=currentCompiledApp();downloadAppBytes(data,"atlas-app.atx");
        $("appPreviewStatus").textContent="ATX3 kompiliert (PC-Browser-Compiler), "+data.length+" Bytes · Editor unverändert";
    }catch(e){$("appPreviewStatus").textContent="APP-Compiler: "+e.message;}
};
$("exportAppImage").onclick=()=>{
    try{
        const data=currentCompiledApp(),name=$("appImageName").value.trim().toUpperCase();
        const image=AtlasFSCopy.copyWithApp(cpu.disk,name,data);
        downloadAppBytes(image,"atlas-app-kopie.img");
        $("appPreviewStatus").textContent=name+" in Abbild-Kopie · Original unverändert";
    }catch(e){$("appPreviewStatus").textContent="APP-Compiler: "+e.message;}
};
async function startAppPreview(mode){
    if(appPreviewJob||basicTestJob)return;
    const status=$("appPreviewStatus"),canvas=$("appPreviewCanvas"),ctx=canvas.getContext("2d",{alpha:false});
    let data,image;
    try{
        data=currentCompiledApp();if(!(AtlasFSCopy.validateApp(data)&mode))throw Error("APP unterstützt diesen Modus nicht");
        image=AtlasFSCopy.singleApp(cpu.disk,"APP.ATX",data);
    }catch(e){status.textContent="APP-Compiler: "+e.message;return;}
    const pixels=ctx.createImageData(1280,720);
    const job=appPreviewJob={controller:null,cancelled:false,busy:true,pending:0,chain:Promise.resolve()};
    canvas.hidden=false;status.textContent="PC-Compiler fertig · nativer ATX3-Gast startet …";updateAppPreviewControls();
    try{
        job.controller=await AtlasBasicAppPreview.open({Cpu:AtlasDesktopRuntime.AtlasDesktopCPU,rom:ROM,image,mode,renderOk:APP_PREVIEW_RENDER_OK,
            cancel:()=>job.cancelled,
            paint:guest=>{if(appPreviewJob===job){AtlasDesktopRuntime.render(guest,TEXTFONT,pixels.data);ctx.putImageData(pixels,0,0);}},
            progress:n=>{if(n%200000===0)status.textContent="Nativer Gast startet · "+n.toLocaleString("de-DE")+" Instruktionen";}});
        job.busy=false;status.textContent="APP läuft · "+(mode===1?"TEXT":"GUI")+" · F1 bei BOTH · Esc schließen · Editor unverändert";
        updateAppPreviewControls();canvas.focus();
    }catch(e){if(appPreviewJob===job){status.textContent=job.cancelled?"Vorschau beendet · Editor unverändert":e.message;
        appPreviewJob=null;canvas.hidden=true;updateAppPreviewControls();}}
}
$("testAppText").onclick=()=>startAppPreview(1);
$("testAppGui").onclick=()=>startAppPreview(2);
function finishAppPreview(job,message){
    if(appPreviewJob!==job)return;
    job.cancelled=true;appPreviewJob=null;$("appPreviewCanvas").hidden=true;
    $("appPreviewStatus").textContent=message;updateAppPreviewControls();$("screen").focus();
}
function queueAppPreview(action){
    const job=appPreviewJob;if(!job||!job.controller||job.pending>=32)return;
    job.pending++;job.busy=true;
    job.chain=job.chain.then(async()=>{
        if(job.cancelled)return;
        await action(job.controller);
        if(job.controller.closed)finishAppPreview(job,"APP geschlossen · Editor unverändert");
        else $("appPreviewStatus").textContent="APP läuft · "+(job.controller.guest.graphics?"GUI":"TEXT")+" · F1 bei BOTH · Esc schließen · Editor unverändert";
    }).catch(e=>{finishAppPreview(job,e.message);})
      .finally(()=>{job.pending--;job.busy=job.pending>0;updateAppPreviewControls();});
}
$("closeAppPreview").onclick=()=>{
    const job=appPreviewJob;if(!job)return;
    if(!job.controller||job.busy){finishAppPreview(job,"Vorschau beendet · Editor unverändert");return;}
    queueAppPreview(controller=>controller.close());
};
$("appPreviewCanvas").onkeydown=e=>{
    const code=keyCode(e);if(!code)return;
    e.preventDefault();e.stopPropagation();
    if(code===140&&appPreviewJob?.busy){finishAppPreview(appPreviewJob,"Vorschau beendet · Editor unverändert");return;}
    if(!e.repeat)queueAppPreview(controller=>controller.key(code));
};
function appPreviewPoint(e,buttons,connected=true,press=false){
    const canvas=$("appPreviewCanvas"),rect=canvas.getBoundingClientRect();
    const x=Math.floor((e.clientX-rect.left)*854/rect.width),y=Math.floor((e.clientY-rect.top)*480/rect.height);
    queueAppPreview(controller=>controller.pointer(x,y,buttons,connected,press));
}
$("appPreviewCanvas").addEventListener("pointermove",e=>{
    if(appPreviewJob&&appPreviewJob.pending===0)appPreviewPoint(e,e.buttons&15);
});
$("appPreviewCanvas").addEventListener("pointerdown",e=>{
    if(!appPreviewJob)return;
    e.preventDefault();$("appPreviewCanvas").focus();$("appPreviewCanvas").setPointerCapture(e.pointerId);appPreviewPoint(e,e.buttons&15,true,true);
});
$("appPreviewCanvas").addEventListener("pointerup",e=>{
    appPreviewPoint(e,e.buttons&15);const c=$("appPreviewCanvas");if(c.hasPointerCapture(e.pointerId))c.releasePointerCapture(e.pointerId);
});
$("appPreviewCanvas").addEventListener("pointercancel",e=>appPreviewPoint(e,0,false));
$("appPreviewCanvas").addEventListener("pointerleave",e=>{if(!e.buttons)appPreviewPoint(e,0,false);});
$("appPreviewFullscreen").onclick=async()=>{try{await $("appPreviewCanvas").requestFullscreen();}catch(e){$("appPreviewStatus").textContent=e.message;}};
