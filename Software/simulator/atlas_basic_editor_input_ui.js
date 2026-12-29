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
    const pending=!!(basicTestJob&&basicTestJob.inputResolve&&!basicTestJob.cancelled);
    $("basicInputValue").disabled=!pending;$("basicInputSubmit").disabled=!pending;$("basicInputCancel").disabled=!pending;
    $("basicInputRow").hidden=!pending;$("basicInputRow").style.display=pending?"flex":"none";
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
    const job=basicTestJob={cancelled:false,inputResolve:null};
    output.hidden=false;output.textContent="";
    status.textContent="Läuft: Kopie des aktuellen Editorpuffers …";updateBasicTestControls();
    try{
        const r=await AtlasBasicEditorTest.run({Cpu:AtlasDesktopRuntime.AtlasDesktopCPU,rom:ROM,source,
            basicEntry:BASIC_TEST_PROFILE.basicEntry,postChar:BASIC_TEST_PROFILE.postChar,
            cancel:()=>job.cancelled,
            input:({target,transcript})=>new Promise(resolve=>{
                if(job.cancelled){resolve(null);return;}
                output.textContent=transcript;
                status.textContent="INPUT "+target+" · wartet auf eine Zahl";
                job.inputResolve=resolve;$("basicInputValue").value="";
                updateBasicTestControls();$("basicInputValue").focus();
            }),
            progress:n=>{if(n%200000===0)status.textContent="Läuft: "+n.toLocaleString("de-DE")+" Gastinstruktionen";}});
        output.textContent=r.transcript;
        status.textContent="Fertig · "+(r.result[0]===1?"BASIC OK":"BASIC-Fehler "+r.result[0]+" Zeile "+r.result[3])+" · Editor unverändert";
    }catch(e){status.textContent=job.cancelled?"Abgebrochen · Editor unverändert":e.message;}
    finally{basicTestJob=null;updateBasicTestControls();}
};
$("cancelBasicTest").onclick=()=>{
    if(!basicTestJob)return;
    basicTestJob.cancelled=true;
    const resolve=basicTestJob.inputResolve;basicTestJob.inputResolve=null;if(resolve)resolve(null);
    $("basicTestStatus").textContent="Abbruch …";updateBasicTestControls();
};

function finishBasicInput(cancelNative=false){
    const job=basicTestJob;
    if(!job||!job.inputResolve||job.cancelled)return;
    const value=$("basicInputValue").value;
    if(!cancelNative&&(value.length>64||!/^[ -~]*$/.test(value))){
        $("basicTestStatus").textContent="Bitte maximal 64 druckbare ASCII-Zeichen eingeben.";return;
    }
    const resolve=job.inputResolve;job.inputResolve=null;
    $("basicTestStatus").textContent="Läuft: native Eingabe …";updateBasicTestControls();
    resolve(cancelNative?null:value);
}
$("basicInputSubmit").onclick=()=>finishBasicInput(false);
$("basicInputCancel").onclick=()=>finishBasicInput(true);
$("basicInputValue").onkeydown=e=>{
    if(e.key==="Enter"||e.key==="Escape"){e.preventDefault();e.stopPropagation();finishBasicInput(e.key==="Escape");}
};
