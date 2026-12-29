#!/usr/bin/env python3
"""Build standalone native functional desktop preview from actual linked ROM."""
import argparse,base64,json,re,tempfile,hashlib,html
from pathlib import Path
from build_plus import ROOT,build_boot

def build(font,output,sdk_image=None,font_license=None,apps=False,native_basic=False,native_editor_services=False,native_editor_export=False,native_basic_division=False,shell_key_match=False,native_basic_compact=False,native_editor_open=False,native_basic_unpack_safe=False,native_editor_copy=False,rom_tail_merge=False,native_basic_for=False,native_basic_text=False,native_writer=False):
    if native_editor_copy and not (native_editor_open and native_editor_export):raise ValueError("image copy requires OPEN and export")
    if native_editor_open and not native_editor_services:raise ValueError("OPEN requires native editor services")
    if native_editor_export and not native_editor_services:raise ValueError("editor export requires native editor services")
    if native_basic_division and not native_basic:raise ValueError("division requires native BASIC")
    if native_editor_services and not native_basic:raise ValueError("editor runtime requires native BASIC/GUI profile")
    if native_basic and not apps:raise ValueError("unified native BASIC runtime requires apps")
    here=Path(__file__).parent
    template=(here/"Atlas-16-OS-Runtime-0.8-Exchange.html").read_text()
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
                   desktop_compact=True,sound_test=True,monitor_import=True,
                   cursor_compact=apps,scene_compact=apps,shell_compact=apps,app_gui=apps,native_basic=native_basic,native_editor_services=native_editor_services,native_basic_division=native_basic_division,shell_key_match=shell_key_match,native_basic_compact=native_basic_compact,native_editor_open=native_editor_open,native_basic_unpack_safe=native_basic_unpack_safe,rom_tail_merge=rom_tail_merge,native_basic_for=native_basic_for,native_basic_text=native_basic_text,native_writer=native_writer)
        rom=(Path(td)/"atlas_boot.hex").read_bytes()
        words=[int(line,16) for line in rom.splitlines()]
        reference=(Path(td)/"Atlas16-Desktop-Shell-Reference-720p.png").read_bytes()
    template,n=re.subn(r'const ROM=\[[\d,]+\];','const ROM='+json.dumps(words,separators=(',',':'))+';',template,count=1);assert n==1
    font_rom=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(font_rom)==8192
    template,n=re.subn(r'const TEXTFONT=Uint8Array.from\(atob\("[A-Za-z0-9+/=]+"\),c=>c.charCodeAt\(0\)\);',
                       'const TEXTFONT='+json.dumps(font_rom,separators=(',',':'))+';',template,count=1);assert n==1
    template=template.replace('</script><script>\nconst ROM=','</script><script>\n'+(here/"native_desktop_core.js").read_text()+'\n</script><script>\nconst ROM=',1)
    template=template.replace('new AtlasTextRuntime.AtlasTextCPU(true)','new AtlasDesktopRuntime.AtlasDesktopCPU(true)')
    template=template.replace('AtlasTextRuntime.render(cpu,TEXTFONT,pixels.data)','AtlasDesktopRuntime.render(cpu,TEXTFONT,pixels.data)')
    template=template.replace('width="854" height="480"','width="1280" height="720"').replace('ctx.createImageData(854,480)','ctx.createImageData(1280,720)')
    template=template.replace('854*factor/dpr','1280*factor/dpr').replace('480*factor/dpr','720*factor/dpr').replace('dpr/854','dpr/1280').replace('dpr/480','dpr/720')
    template=template.replace('main{max-width:1380px}','main{max-width:1800px}').replace('max-width:874px','max-width:1300px').replace('canvas{width:854px','canvas{width:1280px').replace('@media(max-width:1320px)','@media(max-width:1700px)')
    if sdk_image:
        disk=Path(sdk_image).read_bytes()
        assert len(disk)%512==0 and disk.startswith(b"ATFS")
        replacement=base64.b64encode(disk).decode("ascii")
        template,n=re.subn(r'(const DEMO=Uint8Array.from\(atob\(")[A-Za-z0-9+/=]+(")',lambda m:m.group(1)+replacement+m.group(2),template,count=1);assert n==1
        template=template.replace("Demo-Abbild (nur lesen)","SDK02.IMG (eingebaut, nur lesen)").replace("Demo laden","SDK02 laden")
    template=template.replace('AtlasOS Exchange Runtime 0.8','AtlasOS Desktop Runtime 0.9 Preview')
    template=template.replace('value="200000"','value="500000"')
    template=template.replace('placeholder="Monitor: PUTHEX 002A"','placeholder="DESKTOP"')
    template=template.replace('MOUNT\nDIR\nMORE\nTYPE A.TXT','DESKTOP\nMOUNT\nDIR\nMORE\nTYPE A.TXT')
    if sdk_image:
        template=template.replace("DESKTOP\nMOUNT\nDIR\nMORE\nTYPE A.TXT\nRUN HELLO.ATX\nRUN COUNT.ATX\nRUN API.ATX","DESKTOP\nMOUNT\nDIR\nRUN LOOPDEMO.ATX\nRUN NUMDEMO.ATX\nRUN JACK.ATX\nRUN HELLO.ATX")
    template=template.replace('e.key==="Enter"?128:', 'e.key==="Escape"?140:e.key==="Enter"?128:')
    template=template.replace('reset();requestAnimationFrame(frame);','''// Mouse events update the native mouse registers. Guest code performs all hit testing.
function desktopPoint(e,connected){
  if(!cpu.graphics)return;
  const r=$("screen").getBoundingClientRect();
  const x=Math.floor((e.clientX-r.left)*854/r.width),y=Math.floor((e.clientY-r.top)*480/r.height);
  cpu.setPointer(x,y,(e.buttons&1)|((e.buttons&2)?2:0),connected);
}
$("screen").addEventListener("pointermove",e=>desktopPoint(e,true));
$("screen").addEventListener("pointerdown",e=>{if(cpu.graphics){e.preventDefault();$("screen").focus();$("screen").setPointerCapture(e.pointerId);desktopPoint(e,true);}});
$("screen").addEventListener("pointerup",e=>{desktopPoint(e,true);if($("screen").hasPointerCapture(e.pointerId))$("screen").releasePointerCapture(e.pointerId);});
$("screen").addEventListener("pointerleave",e=>desktopPoint(e,false));
$("screen").addEventListener("pointercancel",e=>desktopPoint(e,false));
window.addEventListener("blur",()=>cpu.setPointer(427,240,0,false));
reset();requestAnimationFrame(frame);''')
    template=template.replace('<section class="panel" id="terminalPanel">','<section class="panel" id="terminalPanel"><p class="muted">Desktop-Test: Start → DESKTOP, Maus bewegen; X oben rechts oder Esc kehrt zum Textmodus zurück. Symbole melden Auswahl, öffnen noch keine Anwendungen.</p>',1)
    template=template.replace('<dt>CLI-Zustand</dt>','<dt>Desktop-Auswahl</dt><dd id="pointerEvent">—</dd><dt>CLI-Zustand</dt>',1)
    template=template.replace('$("commands").textContent=String(cpu.mem[187]);', """$("commands").textContent=String(cpu.mem[187]);$("pointerEvent").textContent=cpu.mem[14083]?(['—','Fenster schließen','BASIC','Python','C','File','Tools','System','Disk','Terminal','BASIC-Symbol'][cpu.mem[14082]]||'—')+" · "+cpu.mem[14083]:"—";""",1)
    template=re.sub(r'Starte Hack\+, dann MOUNT\..*?Die unveränderten Classic-Runtimes bleiben separat\.', 'DESKTOP startet den tatsächlichen Gast-Desktop. X oder Esc kehrt in den Textmodus zurück. BASIC, Python, C und die übrigen Symbole erzeugen bisher Auswahlereignisse, keine geöffneten Anwendungen. Textmodus 1280×720 mit 106×34 Zellen (12×21). Grafikmodus 854×480 RGB332, auf 720p abgebildet. Nur funktionales Modell; kein FPGA-Timing, kein Audio und kein Netzwerk.',template,count=1)
    text_license=html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text())
    font_details='<details class="muted"><summary>Textfont: Liberation Mono Bold (OFL 1.1)</summary><pre style="white-space:pre-wrap">'+text_license+'</pre></details>'
    if font_license:
        font_details+='<details class="muted"><summary>Desktopfont: GNU FreeSans, Lizenz und Herkunft</summary><pre style="white-space:pre-wrap">'+html.escape(Path(font_license).read_text())+'</pre><p>Quellfont: Debian fonts-freefont-ttf_20120503-10_all.deb; GNU FreeFont Projekt: https://savannah.gnu.org/projects/freefont/</p></details>'
    template,n=re.subn(r'<details class="muted"><summary>Font: Atlas Text 8×14,.*?</details>',lambda _:font_details,template,count=1,flags=re.S);assert n==1
    template=template.replace('</main><script>','<details class="muted"><summary>Desktop-Vorschau: echtes ROM, funktionales Geräte-Modell</summary><p>Native 1280×720 Ausgabe mit 854×480 RGB332-Framebuffer beziehungsweise 106×34 Textzellen. Keine FPGA-Timing-, Audio-, Ethernet- oder USB-Abnahme.</p></details></main><script>',1)
    if apps:
        if sdk_image is None:raise ValueError("app runtime needs explicit AtlasFS image")
        from atlasfs import parse_image
        names={e.name for e in parse_image(Path(sdk_image).read_bytes()).entries}
        if not {"ATLAS.FNT","EDIT.ATX","COUNTER.ATX"}<=names:raise ValueError("missing app/font data in image")
        template=template.replace("AtlasOS Desktop Runtime 0.9 Preview","AtlasOS Native App Runtime 0.10 Preview")
        template=template.replace("SDK02","APPS04")
        template=template.replace("Desktop-Test: Start → DESKTOP, Maus bewegen; X oben rechts oder Esc kehrt zum Textmodus zurück. Symbole melden Auswahl, öffnen noch keine Anwendungen.",
          "App-Test: Start → MOUNT → FONT ATLAS.FNT → RUNGUI COUNTER.ATX. Klicke +/−, F1 wechselt TEXT/GUI, Esc kehrt in die Konsole zurück. RUN EDIT.ATX startet den Editor im TEXT-Modus.")
        template=template.replace("DESKTOP startet den tatsächlichen Gast-Desktop. X oder Esc kehrt in den Textmodus zurück. BASIC, Python, C und die übrigen Symbole erzeugen bisher Auswahlereignisse, keine geöffneten Anwendungen.",
          "RUN und RUNGUI starten tatsächliche ATX3-Gastprogramme. F1 wechselt bei BOTH-Anwendungen den Modus, Esc schließt die App. FONT ATLAS.FNT lädt die geprüfte Schriftressource. DESKTOP-Symbole bleiben Auswahlereignisse.")
        template=template.replace("DESKTOP\nMOUNT\nDIR\nRUN LOOPDEMO.ATX\nRUN NUMDEMO.ATX\nRUN JACK.ATX\nRUN HELLO.ATX",
          "MOUNT\nFONT ATLAS.FNT\nRUNGUI COUNTER.ATX\nRUN EDIT.ATX\nRUNGUI EDIT.ATX\nRUN LOOPDEMO.ATX\nDESKTOP")
        template=template.replace('placeholder="DESKTOP"','placeholder="MOUNT / FONT ATLAS.FNT"')
        old='function keyCode(e){return e.key==="Escape"?140:e.key==="Enter"?128:e.key==="Backspace"?129:e.key.length===1&&e.key.charCodeAt(0)>=32&&e.key.charCodeAt(0)<=126?e.key.charCodeAt(0):0;}'
        new='function keyCode(e){const codes={Escape:140,Enter:128,Backspace:129,ArrowLeft:130,ArrowUp:131,ArrowRight:132,ArrowDown:133,Home:134,End:135,Delete:139,F1:141};return codes[e.key]||((e.key.length===1&&e.key.charCodeAt(0)>=32&&e.key.charCodeAt(0)<=126)?e.key.charCodeAt(0):0);}'
        assert template.count(old)==1
        template=template.replace(old,new)
        # Native HAL exposes current key, not queue. Keep browser app input
        # separate and bounded, only inject once actual guest can consume it.
        old="let importActive=false,importCancelled=false;"
        assert template.count(old)==1
        template=template.replace(old,old+"let appInput=[];function appActive(){return [13,14,16].includes(cpu.mem[155]);}",1)
        template=template.replace("function reset(){running=false;queue=[];keyPhase=0;","function reset(){running=false;queue=[];appInput=[];keyPhase=0;")
        old="if(keyPhase===0&&queue.length&&cpu.mem[155]===1){oldKeyCount=cpu.mem[24];cpu.keyboard=queue.shift();keyPhase=1;}"
        assert template.count(old)==1
        template=template.replace(old,'''if(cpu.mem[155]===1)appInput=[];
 if(keyPhase===0&&!queue.length&&appInput.length&&cpu.mem[155]===14){oldKeyCount=cpu.mem[24];cpu.keyboard=appInput.shift();keyPhase=1;}
 else if(keyPhase===0&&queue.length&&cpu.mem[155]===1){oldKeyCount=cpu.mem[24];cpu.keyboard=queue.shift();keyPhase=1;}''')
        old='if(k){e.preventDefault();if(!queue.length&&!keyPhase&&!e.repeat)cpu.keyboard=k;}'
        assert template.count(old)==1
        template=template.replace(old,'if(k){e.preventDefault();if(appActive()){if(!e.repeat&&appInput.length<64)appInput.push(k);}else if(!queue.length&&!keyPhase&&!e.repeat)cpu.keyboard=k;}')
        template=template.replace('if(keyCode(e)&&!queue.length&&!keyPhase){','if(keyCode(e)&&!appActive()&&!queue.length&&!keyPhase){')
        template=template.replace('cpu.mem[155]===1?"Bereit":cpu.mem[155]===0?"Startet":"Arbeitet ("+cpu.mem[155]+")"',
          'cpu.mem[155]===1?"Bereit":cpu.mem[155]===14?"App bereit ("+(cpu.mem[2805]===2?"GUI":"TEXT")+")":cpu.mem[155]===0?"Startet":"Arbeitet ("+cpu.mem[155]+")"')
        template=template.replace('<dt>Desktop-Auswahl</dt>','<dt>App-Ereignis</dt><dd id="appEvent">—</dd><dt>Desktop-Auswahl</dt>',1)
        old='$("commands").textContent=String(cpu.mem[187]);'
        assert template.count(old)==1
        template=template.replace(old,old+'$("appEvent").textContent=appActive()?"ATX3 · "+cpu.mem[2804]:"—";',1)
        template=template.replace('value="500000"','value="1000000"').replace('max="500000"','max="2000000"')
    if native_basic:
        if not {"COUNT.BAS","BAD.BAS"}<=names:raise ValueError("native BASIC source missing from disk")
        template=template.replace("AtlasOS Native App Runtime 0.10 Preview","AtlasOS Native App Runtime 0.11 Preview")
        template=template.replace("APPS04","APPS05")
        template=template.replace("App-Test: Start → MOUNT → FONT ATLAS.FNT → RUNGUI COUNTER.ATX.","Programmieren: Start → MOUNT → BASIC COUNT.BAS (Quelltext direkt im Atlas). Danach FONT ATLAS.FNT → RUNGUI COUNTER.ATX.")
        template=template.replace("MOUNT\nFONT ATLAS.FNT\nRUNGUI COUNTER.ATX","MOUNT\nBASIC COUNT.BAS\nBASIC BAD.BAS\nFONT ATLAS.FNT\nRUNGUI COUNTER.ATX")
        template=template.replace("RUN und RUNGUI starten tatsächliche ATX3-Gastprogramme.","BASIC NAME.BAS interpretiert die begrenzte numerische Quelltextsprache mit WHILE und IF in der Gast-ROM. RUN und RUNGUI starten tatsächliche ATX3-Gastprogramme.")
    if native_editor_services:
        required={"EDITOR.ASE",*(f"L{i}.ASP" for i in range(6))}
        if not required<=names:raise ValueError("native editor profile resources missing")
        template=template.replace("AtlasOS Native App Runtime 0.11 Preview","AtlasOS Native Editor Runtime 0.12 Preview")
        template=template.replace("APPS05","APPS06")
        template=template.replace("RUN EDIT.ATX startet den Editor im TEXT-Modus.","NEW TEST.BAS startet einen leeren nativen Editor mit automatisch gewähltem BASIC-Profil. Der Puffer ist ungespeichert.")
        template=template.replace("RUN EDIT.ATX\nRUNGUI EDIT.ATX","NEW TEST.BAS\nNEW TEST.PY")
    if native_editor_export:
        import struct
        from atlas_edit_app import editor_image
        expected=editor_image(smart=True,seeded=native_editor_open)
        entries={e.name:e.data for e in parse_image(Path(sdk_image).read_bytes()).entries}
        if entries.get("EDIT.ATX")!=expected:raise ValueError("editor export needs the exact bundled smart editor")
        code=list(struct.unpack("<"+"H"*(len(expected)//2),expected))
        insertion='</script><script>\nconst ROM='
        assert template.count(insertion)==1
        template=template.replace(insertion,'</script><script>\n'+(here/"native_editor_export.js").read_text()+
            '\nconst EDITOR_CODE='+json.dumps(code,separators=(',',':'))+';\n'+insertion,1)
        anchor_button='.hack exportieren</button></div>'
        assert template.count(anchor_button)==1
        template=template.replace(anchor_button,'.hack exportieren</button><button id="exportEditor" disabled title="Aktuellen AtlasEdit-Quelltext als PC-Datei herunterladen">Quelltext exportieren</button></div><p class="muted">Im nativen AtlasEdit: Quelltext exportieren speichert eine Kopie als PC-Datei (passende Erweiterung, Originalpuffer bleibt offen). Kein AtlasFS-Schreibzugriff.</p>',1)
        anchor_update='updateMonitorImportControls();}'
        assert template.count(anchor_update)==1
        template=template.replace(anchor_update,'updateMonitorImportControls();$("exportEditor").disabled=!editorExportReady();}',1)
        anchor_click='function keyCode(e){'
        assert template.count(anchor_click)==1
        template=template.replace(anchor_click,"""
function editorExportReady(){
    return !importActive&&!queue.length&&!keyPhase&&!appInput.length&&!$("error").textContent&&AtlasNativeEditorExport.ready(cpu);
}
$("exportEditor").onclick=()=>{
    if(!editorExportReady())return;
    try{
        const out=AtlasNativeEditorExport.snapshot(cpu,EDITOR_CODE);
        const url=URL.createObjectURL(new Blob([out.text],{type:"text/plain;charset=utf-8"}));
        const a=document.createElement("a");a.href=url;a.download=out.filename;a.click();
        setTimeout(()=>URL.revokeObjectURL(url),1000);
    }catch(e){$("error").textContent=e.message;update();}
};
function keyCode(e){""",1)
        template=template.replace("AtlasOS Native Editor Runtime 0.12 Preview","AtlasOS Native Editor Runtime 0.12.1 Preview")
    if native_basic_division:
        template=template.replace("numerische Quelltextsprache mit WHILE und IF","numerische Quelltextsprache mit WHILE, IF und ganzzahliger Division /")
    if native_basic_for:
        template=template.replace("mit WHILE, IF und ganzzahliger Division /","mit WHILE, IF, FOR/NEXT und ganzzahliger Division /").replace("mit WHILE und IF","mit WHILE, IF und FOR/NEXT")
    if native_basic_text:
        template=template.replace("begrenzte numerische Quelltextsprache","begrenzte Quelltextsprache mit PRINT-Textliteralen")
    if native_editor_open:
        template=template.replace("Der Puffer ist ungespeichert.","OPEN COUNT.BAS liest vorhandenen BASIC-Quelltext in einen ungespeicherten Puffer. Kein Schreiben ins AtlasFS.")
        template=template.replace("NEW TEST.BAS\nNEW TEST.PY","NEW TEST.BAS\nOPEN COUNT.BAS\nNEW TEST.PY")
    if native_editor_copy:
        insertion='</script><script>\nconst ROM='
        assert template.count(insertion)==1
        template=template.replace(insertion,'</script><script>\n'+(here/"atlasfs_copy.js").read_text()+'\n'+insertion,1)
        anchor_button='Kein AtlasFS-Schreibzugriff.</p>'
        assert template.count(anchor_button)==1
        template=template.replace(anchor_button,anchor_button+'<div class="controls"><input id="editorImageName" maxlength="16" placeholder="Dateiname in der Kopie" aria-label="AtlasFS-Dateiname"><label><input id="editorImageReplace" type="checkbox"> Vorhandene Textdatei in der Kopie ersetzen</label><button id="copyEditorImage" disabled>Abbild-Kopie herunterladen</button></div><p class="muted" id="editorImageStatus" aria-live="polite">Das aktuelle Abbild bleibt unverändert. Die neue IMG-Datei kann später eingebunden werden.</p>',1)
        anchor_update='$("exportEditor").disabled=!editorExportReady();}'
        assert template.count(anchor_update)==1
        template=template.replace(anchor_update,'$("exportEditor").disabled=!editorExportReady();$("copyEditorImage").disabled=!editorImageReady();}',1)
        anchor_click='function keyCode(e){'
        assert template.count(anchor_click)==1
        template=template.replace(anchor_click,"""
function editorImageReady(){
    return editorExportReady()&&cpu.disk instanceof Uint8Array&&cpu.mem[189]===1;
}
$("copyEditorImage").onclick=()=>{
    if(!editorImageReady())return;
    const permitReplace=$("editorImageReplace").checked===true;
    $("editorImageReplace").checked=false;
    try{
        const out=AtlasNativeEditorExport.snapshot(cpu,EDITOR_CODE);
        const raw=$("editorImageName").value||out.filename;
        const name=raw.replace(/[a-z]/g,c=>c.toUpperCase());
        const copy=AtlasFSCopy.copyWithText(cpu.disk,name,out.text,permitReplace);
        const url=URL.createObjectURL(new Blob([copy],{type:"application/octet-stream"}));
        const a=document.createElement("a");a.href=url;a.download="atlas-edited.img";a.click();
        setTimeout(()=>URL.revokeObjectURL(url),1000);
        $("editorImageStatus").textContent=name+" in neuer Abbild-Kopie. Original und aktueller Editorpuffer unverändert.";
    }catch(e){$("editorImageStatus").textContent=e.message;}
    update();
};
function keyCode(e){""",1)
    if native_writer and native_editor_export:
        expected_writer=editor_image(writer=True,seeded=True)
        if entries.get("WRITER.ATX")!=expected_writer:raise ValueError("Writer export needs exact bundled Writer")
        writer_code=list(struct.unpack("<"+"H"*(len(expected_writer)//2),expected_writer))
        insertion='</script><script>\nconst ROM='
        assert template.count(insertion)==1
        template=template.replace(insertion,'</script><script>\n'+(here/"atlas_writer_print.js").read_text()+
            '\nconst WRITER_CODE='+json.dumps(writer_code,separators=(',',':'))+';\n'+insertion,1)
        # Keep editor+writer document identity separate. Export verifies
        # exact code, committed frame and state, not just filename.
        template=template.replace("AtlasNativeEditorExport.ready(cpu);","AtlasNativeEditorExport.ready(cpu,nativeDocumentKind());",1)
        template=template.replace("AtlasNativeEditorExport.snapshot(cpu,EDITOR_CODE)","nativeDocumentSnapshot()")
        anchor_button='Quelltext exportieren</button>'
        assert template.count(anchor_button)==1
        template=template.replace(anchor_button,'Quelltext exportieren</button><button id="printWriter" disabled>Writer: A4-PDF herunterladen</button><span id="writerPrintStatus" class="muted" aria-live="polite"></span>',1)
        anchor_update='$("exportEditor").disabled=!editorExportReady();'
        assert template.count(anchor_update)==1
        template=template.replace(anchor_update,anchor_update+'$("printWriter").disabled=!writerPrintReady();',1)
        anchor_click='function keyCode(e){'
        assert template.count(anchor_click)==1
        template=template.replace(anchor_click,"""
function nativeDocumentKind(){return cpu.mem[9905]===2?"writer":"editor";}
function nativeDocumentSnapshot(){
    const kind=nativeDocumentKind();
    return AtlasNativeEditorExport.snapshot(cpu,kind==="writer"?WRITER_CODE:EDITOR_CODE,kind);
}
function writerPrintReady(){
    return nativeDocumentKind()==="writer"&&editorExportReady()&&cpu.mem[3000]===1&&[0,1].includes(cpu.mem[3001]);
}
$("printWriter").onclick=()=>{
    if(!writerPrintReady())return;
    try{
        const out=nativeDocumentSnapshot(),font=AtlasWriterPrint.fontFromCPU(cpu);
        const pdf=AtlasWriterPrint.pdf(out.text,font);
        const url=URL.createObjectURL(new Blob([pdf],{type:"application/pdf"}));
        const a=document.createElement("a");a.href=url;a.download="atlas-writer.pdf";a.click();
        setTimeout(()=>URL.revokeObjectURL(url),1000);
        $("writerPrintStatus").textContent="A4-PDF-Kopie erstellt. Kein Drucker kontaktiert.";
    }catch(e){$("writerPrintStatus").textContent=e.message;}
    update();
};
function keyCode(e){""",1)
        template=template.replace("Im nativen AtlasEdit: Quelltext exportieren","In AtlasEdit und AtlasWriter: Quelltext exportieren")
        template=template.replace("OPEN COUNT.BAS\nNEW TEST.PY","OPEN COUNT.BAS\nWOPEN LETTER.TXT\nRUNGUI WRITER.ATX\nNEW TEST.PY")
    output.write_text(template)
    output.with_suffix(".reference.png").write_bytes(reference)
    print("ROM words",len(words),"SHA256",hashlib.sha256(rom).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--font",type=Path,required=True);p.add_argument("--sdk-image",type=Path);p.add_argument("--font-license",type=Path);p.add_argument("--apps",action="store_true");p.add_argument("--native-basic",action="store_true");p.add_argument("--native-editor-services",action="store_true");p.add_argument("--native-editor-export",action="store_true");p.add_argument("--native-basic-division",action="store_true");p.add_argument("--shell-key-match",action="store_true");p.add_argument("--native-basic-compact",action="store_true");p.add_argument("--native-editor-open",action="store_true");p.add_argument("--native-basic-unpack-safe",action="store_true");p.add_argument("--native-editor-copy",action="store_true");p.add_argument("--rom-tail-merge",action="store_true");p.add_argument("--native-basic-for",action="store_true");p.add_argument("--native-basic-text",action="store_true");p.add_argument("--native-writer",action="store_true");p.add_argument("output",type=Path);a=p.parse_args();build(a.font,a.output,a.sdk_image,a.font_license,a.apps,a.native_basic,a.native_editor_services,a.native_editor_export,a.native_basic_division,a.shell_key_match,a.native_basic_compact,a.native_editor_open,a.native_basic_unpack_safe,a.native_editor_copy,a.rom_tail_merge,a.native_basic_for,a.native_basic_text,a.native_writer)
