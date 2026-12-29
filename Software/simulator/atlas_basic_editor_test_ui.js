/* Browser controls around the verified editor snapshot and second guest.
 * BASIC_TEST_PROFILE is injected from the actual linked label map. */
let basicTestJob=null;
function basicTestReady(){
    if(basicTestJob||cpu.mem[9905]!==1||!editorExportReady())return false;
    const slot=cpu.mem[9668],id=slot===1?cpu.mem[9670]:slot===2?cpu.mem[9673]:0;
    return id===1;
}
function updateBasicTestControls(){
    $("testBasic").disabled=!basicTestReady();
    $("cancelBasicTest").disabled=!basicTestJob||basicTestJob.cancelled;
}
$("testBasic").onclick=async()=>{
    if(!basicTestReady())return;
    const output=$("basicTestOutput"),status=$("basicTestStatus");
    let source;
    try{
        const snap=nativeDocumentSnapshot();
        if(snap.filename!=="atlas-edit.bas")throw Error("Nur Atlas BASIC kann direkt getestet werden");
        source=snap.text;
    }catch(e){status.textContent=e.message;return;}
    const job=basicTestJob={cancelled:false};
    output.hidden=false;output.textContent="";
    status.textContent="Läuft: Kopie des aktuellen Editorpuffers …";updateBasicTestControls();
    try{
        const r=await AtlasBasicEditorTest.run({Cpu:AtlasDesktopRuntime.AtlasDesktopCPU,rom:ROM,source,
            basicEntry:BASIC_TEST_PROFILE.basicEntry,postChar:BASIC_TEST_PROFILE.postChar,
            cancel:()=>job.cancelled,
            progress:n=>{if(n%200000===0)status.textContent="Läuft: "+n.toLocaleString("de-DE")+" Gastinstruktionen";}});
        output.textContent=r.transcript;
        status.textContent="Fertig · "+(r.result[0]===1?"BASIC OK":"BASIC-Fehler "+r.result[0]+" Zeile "+r.result[3])+" · Editor unverändert";
    }catch(e){status.textContent=job.cancelled?"Abgebrochen · Editor unverändert":e.message;}
    finally{basicTestJob=null;updateBasicTestControls();}
};
$("cancelBasicTest").onclick=()=>{
    if(!basicTestJob)return;
    basicTestJob.cancelled=true;$("basicTestStatus").textContent="Abbruch …";updateBasicTestControls();
};
