"""Reproducible PC-only SDK 0.25: bounded APP strings, same SDK23/24 ROM."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_instruction_image import verify_image
from atlas_basic_app import compile_app
SDK24_SHA="58d5e552222d810484e45b6b56fec160b56316256031b586a9fa32078283e2a3"
ROM_PIN="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
DISK_PIN="42fde4ee06cbe603501806b11f41c4f6f8b1b327429c505f28ebd1d5c7155a9b"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK24_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.24/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            if name in {"SHA256SUMS.txt","APPS24.IMG","Atlas16-Desktop-Runtime-0.30.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS25.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_preview"] and report["browser_app_strings"] and report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]==DISK_PIN
    verify_image((candidate/"instruction_store.rom16le").read_bytes(),json.loads((candidate/"manifest.json").read_text()),ROM_PIN)
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS25.IMG"]=img
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    assert b"SDK 0.25 banked emulator preview" in runtime and b"APPS25.IMG" in runtime
    files["Atlas16-Desktop-Runtime-0.31.html"]=runtime
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS25.IMG\nAUTO_MOUNT=1\n"
    assert resources["TEXTIN.BAS"]==(ROOT/"Software/sdk/TEXTIN.BAS").read_bytes()
    assert resources["TEXTIN.ATX"]==compile_app(resources["TEXTIN.BAS"].decode("ascii"))
    for name in ("TEXTIN.BAS","TEXTIN.ATX"):files["examples/"+name]=resources[name]
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        assert files[name]==resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK25.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_strings_v1.md"]=(ROOT/"Spec/atlas_basic_app_strings_v1.md").read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    for name in ("app-strings-gui.png","app-strings-text.png"):
        files["Handbuch/SDK25-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.25 / Runtime 0.31
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.31.html öffnen.
   Start -> APPS25.IMG und ATLAS.FNT automatisch geladen.
2. OPEN TEXTIN.BAS -> unter Bildschirm APP testen (TEXT).
   Im Vorschaufenster eine Ziffer oder einen Buchstaben eingeben,
   Backspace, F1 zur GUI. Der Text bleibt erhalten, die Cursorposition
   folgt der Eingabe. Clear anklicken, F1 zurück: leer / Länge 0.
   Vorschau schließen: Haupteditor und Originalabbild unverändert.
3. Alternativ Esc im Editor -> RUN TEXTIN.ATX (oder RUNGUI TEXTIN.ATX).
   Das ist die vorkompilierte native APP. Eigene Quelle ändern,
   APP testen, ATX herunterladen oder neue IMG-Kopie speichern.
   Der Originalname wird nicht überschrieben.
4. OPEN COUNTER.BAS -> APP testen (TEXT). +, F1, grafisches +,
   F1 zurück; 0 -> 1 -> 2. Die alten APPs bleiben kompatibel.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 28–30.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    prior=files["TESTCHECKLISTE.md"].decode()
    notes="""# SDK 0.25 – ergänzende Testcheckliste

Nur in einem neu entpackten PC-Verzeichnis starten. Kein FPGA-Flash.
Runtime 0.31 verwenden; APPS25.IMG wird automatisch gemountet.

1. OPEN TEXTIN.BAS -> APP testen (TEXT). Atlas erscheint.
   ! tippen -> Atlas!, Backspace -> Atlas, 1 -> Atlas1.
   F1 -> GUI, 2 tippen -> Atlas12. Clear klicken: leer, F1 -> TEXT
   Länge 0. Vorschau schließen; ursprünglicher Editorpuffer unverändert.
2. TEXTIN.BAS ändern, erneut testen. ATX-Export oder IMG-Kopie
   speichern; gleicher Name im Originalabbild wird abgelehnt.
3. Esc -> RUN TEXTIN.ATX: identische APP ohne Browser-Compiler.
   Im GUI-Modus RUNGUI TEXTIN.ATX. Esc zurück zur Konsole.
4. NEW FIELD.BAS: in den Editor vollständige APP TEXT schreiben,
   mit DIM S$(4), ON START / S$=CHR$(65) / ENDON,
   DRAW TEXT / LABEL 0,0,S$ / ENDDRAW. APP testen (TEXT)
   zeigt A. Ein APP-Programm wird nicht als Batch-BASIC interpretiert.
5. Die bisherigen SDK24- und SDK23-Tests weiter unten gelten
   mit der neuen HTML/IMG.

Technische Belege: 148 frühere APP-Programme byteidentisch,
41 neue Browser/Python-Fälle, 14 ungültige Quellen abgelehnt.
Echte native APP-VM mit Zeicheneingabe, Kopieren, LEN, ASC,
CHR$, LEFT$, atomaren Kapazitätsgrenzen, 68 isolierte native
CPU-RTL-Ereignisse und tatsächlicher Browser-Gast mit unabhängigem
TEXT/RGB332-Oracle. Finaler nativer System-RTL-Test: 63.677.573
Prüfungen, 16.875.214 CPU-Instruktionen, echter TEXT/GUI-Wechsel.
Unveränderter ROM-Pin; kein Hardware-Fit.

"""
    files["Handbuch/SDK24-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK24-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.25.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior.replace("Atlas16-Desktop-Runtime-0.30.html","Atlas16-Desktop-Runtime-0.31.html").replace("APPS24.IMG","APPS25.IMG").replace("Runtime 0.30 verwenden","Runtime 0.31 verwenden")).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.25/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.25/"+k)==v
    print(f"PASS SDK0.25 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
