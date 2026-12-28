/* Included only in the optional exchange runtime. Uses the ordinary
 * keyboard queue and waits for the guest response to every PUTHEX.
 * Never writes guest RAM, never clears an existing program. */
function monitorImportIdle(){
    return cpu.mem[155]===1&&!queue.length&&!keyPhase&&
        cpu.mem[14140]===0&&cpu.mem[14143]===0&&cpu.mem[157]===0&&
        cpu.mem[158]===0&&cpu.keyboard===0&&cpu.mem[23]===0;
}
function updateMonitorImportControls(){
    for(const id of ["run","step","reset","mode","disk","demo","command","importHackFile"])$(id).disabled=importActive;
    if(importActive){$("send").disabled=true;$("exportHack").disabled=true;}
    $("importHack").disabled=importActive||!monitorImportIdle()||!$("importHackFile").files.length;
    $("importCancel").disabled=!importActive;
}
function importCommand(target,word,index,deadline){
    return new Promise((resolve,reject)=>{
        if(cpu!==target||cpu.mem[155]!==1||queue.length||keyPhase){reject(new Error("Gast nicht bereit"));return;}
        const before=cpu.mem[187],expected=(before+1)&65535,started=performance.now();
        queue=[..."PUTHEX "+hx(word)].map(c=>c.charCodeAt(0));queue.push(128);running=true;update();
        function poll(){
            if(cpu!==target||!running||$("error").textContent){reject(new Error("Gastlauf unterbrochen"));return;}
            if(performance.now()>deadline||performance.now()-started>45000){reject(new Error("Zeitlimit der Gasttastatur"));return;}
            if(cpu.mem[187]===expected&&cpu.mem[155]===1&&!queue.length&&!keyPhase&&!cpu.textPending&&!cpu.mem[13619]){
                if(cpu.mem[188]!==56||cpu.mem[14140]!==index+1||cpu.mem[14200+index]!==word||cpu.mem[14624+index]!==0){
                    reject(new Error("Gast hat das Wort nicht bestätigt"));return;
                }
                resolve();return;
            }
            requestAnimationFrame(poll);
        }
        requestAnimationFrame(poll);
    });
}
$("importHackFile").onchange=()=>{if(!importActive)update();};
$("importCancel").onclick=()=>{if(importActive){importCancelled=true;$("importStatus").textContent="Abbruch nach aktuellem Wort …";}};
$("importHack").onclick=async()=>{
    if(importActive||!monitorImportIdle())return;
    const f=$("importHackFile").files[0];if(!f)return;
    const target=cpu;let done=0,total=0;
    importActive=true;importCancelled=false;$("importStatus").textContent="Prüfe vollständige Datei …";update();
    try{
        if(f.size<16||f.size>2304)throw new RangeError(".hack muss 1–128 gültige 16-Bit-Binärwörter enthalten.");
        const words=AtlasMonitorImport.parseHackBytes(new Uint8Array(await f.arrayBuffer()));
        total=words.length;
        if(cpu!==target||!monitorImportIdle())throw new Error("Gast oder Puffer nicht mehr bereit.");
        const deadline=performance.now()+600000;
        for(let i=0;i<words.length&&!importCancelled;i++){
            $("importStatus").textContent="Übertrage "+(i+1)+"/"+total+" …";
            await importCommand(target,words[i],i,deadline);done=i+1;
        }
        $("importStatus").textContent=importCancelled&&done<total?
            "Abgebrochen: "+done+"/"+total+" Wörter übernommen.":
            done+"/"+total+" Wörter übernommen.";
    }catch(e){
        // No rollback or hidden clear. If a guest command failed, stop feeding
        // and leave the confirmed prefix visible for manual inspection/CLR.
        if(done||queue.length||keyPhase){
            queue=[];keyPhase=0;cpu.keyboard=0;running=false;
            $("importStatus").textContent="Import unterbrochen ("+done+"/"+total+"): "+e.message+". Puffer prüfen.";
        }else $("importStatus").textContent=e.message;
    }finally{
        importActive=false;importCancelled=false;update();
    }
};
