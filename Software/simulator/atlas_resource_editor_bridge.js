/* Host-side AtlasEdit companion, not a native ROM editor feature.
 * No document overwrite, keyboard injection, guest memory or live disk writes.
 */
let resourceEditorSession=null;
function resourceEditorTarget(){
    if(!editorExportReady()||nativeDocumentKind()!=="editor"||appPreviewJob||basicTestJob)return null;
    try{
        const snap=nativeDocumentSnapshot(),ext=snap.filename.split(".").at(-1).toUpperCase();
        if(!["BAS","C","PY","JACK","ASM"].includes(ext))return null;
        return "NEWFORM."+ext;
    }catch(e){return null;}
}
function updateDesignerControls(){
    $("resourceDesigner").disabled=!resourceEditorTarget()||!!resourceEditorSession;
}
$("resourceDesigner").onclick=()=>{
    const target=resourceEditorTarget();if(!target)return;
    const iframe=$("resourceFrame"),dialog=$("resourceDialog");
    resourceEditorSession={disk:cpu.disk,frame:iframe.contentWindow,target};
    iframe.onload=()=>{if(resourceEditorSession){resourceEditorSession.frame=iframe.contentWindow;iframe.contentWindow.postMessage({kind:"atlas-resource-init",target},"*");}};
    iframe.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(RESOURCE_DESIGNER_HTML),c=>c.charCodeAt(0)));
    dialog.showModal();updateDesignerControls();
};
$("resourceClose").onclick=()=>$("resourceDialog").close();
$("resourceDialog").addEventListener("close",()=>{resourceEditorSession=null;$("resourceFrame").removeAttribute("srcdoc");updateDesignerControls();});
window.addEventListener("message",e=>{
    const session=resourceEditorSession;
    if(!session||e.source!==session.frame||e.data?.kind!=="atlas-resource-export")return;
    const answer=(ok,text)=>session.frame.postMessage({kind:"atlas-resource-result",ok,text},"*");
    try{
        if(cpu.disk!==session.disk||!editorExportReady()||nativeDocumentKind()!=="editor"||appPreviewJob||basicTestJob||cpu.mem[189]!==1)throw Error("AtlasEdit oder Datenträger nicht mehr bereit.");
        // The child's source is not trusted. Validate the resource and
        // regenerate using the parent's pinned compiler before copying.
        const project=AtlasResourceDesigner.parse(e.data.project);
        const result=AtlasResourceDesigner.generate(project,AtlasBasicAppCompiler.compile);
        if(!result.ok)throw Error(result.diagnostics.join("; "));
        if(result.source.length>1024)throw Error("AtlasEdit-Puffer: maximal 1024 ASCII-Zeichen, Entwurf verkleinern.");
        const sourceName=project.target.toUpperCase(),appName=sourceName.replace(/\.BAS$/,".ATX");
        if(!sourceName.endsWith(".BAS"))throw Error("Nur Atlas BASIC APPs verfügbar.");
        let copy=AtlasFSCopy.copyWithText(session.disk,sourceName,result.source,false);
        copy=AtlasFSCopy.copyWithApp(copy,appName,result.bytes,false);
        downloadAppBytes(copy,"atlas-designer-kopie.img");
        answer(true,sourceName+" und "+appName+" in neuer Abbild-Kopie. Original, Editorpuffer und Gast unverändert.");
    }catch(err){answer(false,String(err.message||err));}
});
updateDesignerControls();
