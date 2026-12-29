"""Reproducible PC-only SDK32 companion: AtlasEdit button, designer and immutable copy bridge."""
import argparse,base64,hashlib,zipfile
from pathlib import Path
from build_atlas_resource_designer import ROOT,build
SDK_SHA="49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a"
PREFIX="Atlas-Native-App-SDK-0.32/"
RUNTIME="Atlas16-Desktop-Runtime-0.38.html"
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw,designer):
    base=ROOT/'Software/simulator'
    def once(a,b):
        nonlocal raw
        assert raw.count(a)==1,(a[:70],raw.count(a));raw=raw.replace(a,b,1)
    once(b'<button id="testAppGui" disabled>',b'<button id="resourceDesigner" disabled>Ressourcen-Designer</button><button id="testAppGui" disabled>')
    once(b'$("appPreviewFullscreen").disabled=!appPreviewJob||!appPreviewJob.controller;',b'$("appPreviewFullscreen").disabled=!appPreviewJob||!appPreviewJob.controller;if(typeof updateDesignerControls==="function")updateDesignerControls();')
    script=(base/'atlas_resource_editor_bridge.js').read_bytes()
    engine=(base/'atlas_resource_designer.js').read_bytes()
    assert b'</script' not in script.lower() and b'</script' not in engine.lower()
    extra=b'''<dialog id="resourceDialog" style="width:95vw;max-width:1800px;height:93vh;padding:8px;border:2px solid #39616c"><div style="display:flex;justify-content:space-between"><strong>AtlasEdit: Ressourcen-Designer (PC-Vorschau)</strong><button id="resourceClose">Schlie\xc3\x9fen</button></div><iframe id="resourceFrame" sandbox="allow-scripts allow-downloads allow-modals" title="Atlas16 Resource Designer" style="width:100%;height:calc(100% - 38px);border:0"></iframe></dialog>'''
    extra+=b'<script>\n'+engine+b'\nconst RESOURCE_DESIGNER_HTML="'+base64.b64encode(designer)+b'";\n'+script+b'\n</script>'
    once(b'</body>',extra+b'</body>')
    return raw
def package(sdk,designer,output):
    assert sha(sdk.read_bytes())==SDK_SHA
    with zipfile.ZipFile(sdk) as z:
        old=z.read(PREFIX+RUNTIME);disk=z.read(PREFIX+'APPS32.IMG')
    html=patch(old,designer.read_bytes())
    files={"Atlas16-Desktop-Runtime-Designer.html":html,"Atlas16-Resource-Designer-0.3.html":designer.read_bytes(),
           "APPS32.IMG":disk}
    files["START-HIER.txt"]="""Atlas16 Resource Designer 0.3 – PC-Emulator-Vorschau
1. ZIP entpacken; Atlas16-Desktop-Runtime-Designer.html öffnen, Start.
2. NEW FORM.BAS (oder OPEN COUNTER.BAS) -> AtlasEdit.
3. Ressourcen-Designer anklicken. Die Dateiendung wird aus dem
   Editor-Profil übernommen. Die Zieldatei (z.B. NEWFORM.BAS) ändern.
4. Elemente hinzufügen und per Maus verschieben. Nach Auswahl an den acht
   Eck- oder Kantenziehpunkten die Größe ändern; Eigenschaften bleiben synchron.
   Strg-/Umschalt-Klick markiert mehrere Objekte desselben Containers.
   Die feste Ausrichtungsleiste richtet Kanten und Mittelpunkte aus und
   verteilt mindestens drei Objekte mit gleichmäßigen Abständen.
   Z-Ordnung erfolgt über die Geschwisterreihenfolge im Objektbaum.
   Erlaubte Eltern-Kind-Typen werden geprüft; Menütitel nur im Menü,
   Menüeinträge und Trenner unter einem Menütitel.
   APP-Fläche mit LABEL/BUTTON/TEXTVIEW ist tatsächlich exportierbar.
   Fenster, Menü, Messagebox und weitere Widgets sind Entwurfsfunktionen.
5. Code erzeugen & prüfen -> BASIC-Quelltext / ATX3 herunterladen.
   Oder AtlasEdit-Abbild-Kopie erstellen: neue IMG mit BAS und ATX
   (beide Namen müssen neu sein, keine vorhandenen Dateien überschreiben).
   Designer schließen, neue IMG wählen, Start, OPEN NEWFORM.BAS
   oder RUNGUI NEWFORM.ATX. Das ursprüngliche Abbild bleibt unverändert.
6. .ARS speichert die editierbare Ressource unabhängig vom Quelltext.
Auch die eigenständige Designer-HTML funktioniert offline. C/Python/
Jack/ASM erkannt, aber keine ATX3-GUI-Compiler für diese Sprachen.
Dies ist ein PC-seitiger Designer neben dem nativen AtlasEdit, nicht
das fertige auf AtlasOS laufende RCS oder eine neue FPGA-Version.
""".encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED) as z:
        for name,val in sorted(files.items()):z.writestr(name,val)
    with zipfile.ZipFile(output) as z:assert not z.testzip() and all(z.read(k)==v for k,v in files.items())
    print("PASS exact SDK32 source disk unchanged; host-only designer patch",sha(output.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('designer',type=Path);p.add_argument('output',type=Path);a=p.parse_args();package(a.sdk,a.designer,a.output)
