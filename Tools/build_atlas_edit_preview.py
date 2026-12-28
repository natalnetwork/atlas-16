#!/usr/bin/env python3
"""Bundle genuine ATX3 app profiles with host VM or isolated native Hack ROM."""
from pathlib import Path
import argparse,base64,json,html
from atlas_app import TEXT,GUI,BOTH
from atlas_edit_app import editor_image
ROOT=Path(__file__).resolve().parents[1]
def build(output,*,native=False):
    source=ROOT/"Software/apps"
    text=(source/"atlas_edit_preview_template.html").read_text()
    bits=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(bits)==8192
    images={name:base64.b64encode(editor_image(flag)).decode("ascii") for name,flag in (("text",TEXT),("gui",GUI),("both",BOTH))}
    vm=(source/"atlas_app_reference.js").read_text()
    if native:
        from build_atx3_native import payload
        vm=(source/"atlas_app_native.js").read_text()+"\nAtlasAppReference.configure("+json.dumps(payload(),separators=(",",":"))+");"
        text=text.replace("AtlasEdit | ATX3 App-Referenz","AtlasEdit | nativer Hack+-ROM-Test")
        text=text.replace("ATX3 · ausführbare App-Referenz · noch nicht Hack+-ROM","ATX3 · echter Hack+-Maschinencode · isolierter ROM-Test")
        text=text.replace("Der Browser führt den echten ATX3-Anwendungsbytecode in einer Referenz-VM aus; der native AtlasOS-Interpreter und die Datei-/Fensterdienste sind noch nicht implementiert.","Der Browser emuliert die Hack-CPU und führt den echten assemblierten ATX3-Loader und Event-Interpreter aus. Alle UI-Daten stammen aus dem vom Gast veröffentlichten RAM-Frame. Canvas stellt diesen Frame dar; der ROM-residente Pixelrenderer, die Integration in das normale AtlasOS und Datei-Schreibdienste sind noch offen.")
        text=text.replace('$("event").textContent=last;', '$("event").textContent=last+" · "+app.instructions.toLocaleString("de-DE")+" Hack-Instruktionen";')
    for key,value in {"@@VM@@":vm,
                      "@@IMAGES@@":json.dumps(images,separators=(",",":")),
                      "@@FONT@@":json.dumps(bits,separators=(",",":")),
                      "@@FONT_LICENSE@@":html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text())}.items():
        assert text.count(key)==1;text=text.replace(key,value)
    Path(output).write_text(text)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--native",action="store_true");a=p.parse_args();build(a.output,native=a.native)
