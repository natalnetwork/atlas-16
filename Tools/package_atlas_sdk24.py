"""Reproducible PC-only SDK 0.24; direct APP preview, unchanged SDK23 guest ROM."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
from atlas_instruction_image import verify_image
SDK23_SHA="08cf2bb61e428837b217e7dd1b930216596e218c08de9ed7ef8bfb7a697f21eb"
ROM_PIN="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
DISK_PIN="68f810b7cb131cab857d4b607464e7bf33eb6463f69852767148c9b6f444bf05"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK23_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.23/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            if name in {"SHA256SUMS.txt","APPS23.IMG","Atlas16-Desktop-Runtime-0.29.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS24.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_preview"] and report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]==DISK_PIN
    verify_image((candidate/"instruction_store.rom16le").read_bytes(),json.loads((candidate/"manifest.json").read_text()),ROM_PIN)
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS24.IMG"]=img
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    assert b"SDK 0.24 banked emulator preview" in runtime and b"APPS24.IMG" in runtime
    files["Atlas16-Desktop-Runtime-0.30.html"]=runtime
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS24.IMG\nAUTO_MOUNT=1\n"
    for name in ("COUNTER.BAS","ARITH.BAS","BUFFER.BAS","GUIHELLO.BAS","APPBAD.BAS"):
        files["examples/"+name]=resources[name]
        assert resources[name]==(ROOT/"Software/sdk"/name).read_bytes()
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        assert files[name]==resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK24.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_browser_app_preview_v1.md"]=(ROOT/"Spec/atlas_basic_browser_app_preview_v1.md").read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk24.js").read_bytes()
    for name in ("app-preview-gui.png","app-preview-text.png"):
        files["Handbuch/SDK24-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.24 / Runtime 0.30
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.30.html öffnen.
   Start -> APPS24.IMG und ATLAS.FNT automatisch geladen.
2. OPEN COUNTER.BAS -> unter Bildschirm APP testen (TEXT).
   Im Vorschaufenster + oder - drücken, F1 wechselt zur GUI.
   Im Grafikfenster + und - anklicken; F1 zurück zu TEXT.
   Gleicher Zähler in beiden Modi. Vorschau schließen:
   Der Editor bleibt geöffnet und unverändert.
3. Quelltext ändern und nochmals testen. ATX herunterladen oder
   eine neue IMG-Kopie mit USERAPP.ATX speichern. Kein Überschreiben.
4. Esc -> OPEN ARITH.BAS: nur TEXT; OPEN GUIHELLO.BAS: nur GUI;
   OPEN APPBAD.BAS: Fehler, weil DRAW GUI fehlt.
5. Herkömmliche BASIC-Programme: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 26/27.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    prior=files["TESTCHECKLISTE.md"].decode()
    notes="""# SDK 0.24 – ergänzende Testcheckliste

Nur in einem neu entpackten PC-Verzeichnis starten. Kein FPGA-Flash.
Runtime 0.30 verwenden; APPS24.IMG wird automatisch gemountet.

1. OPEN COUNTER.BAS -> APP testen (TEXT). '+' erhöht den Zähler.
   F1 -> GUI, Plus anklicken, F1 -> TEXT. Erwartet: 0, 1, 2.
   Vorschau schließen; ursprünglicher Editorpuffer unverändert.
2. APP testen (GUI) aus TEXT- oder GUI-Editor. Abbrechen während
   des Bootens; erneut testen. ATX-Download und neue IMG-Kopie
   speichern; gleicher Name in Originalabbild wird abgelehnt.
3. OPEN ARITH.BAS: nur TEXT; OPEN GUIHELLO.BAS: nur GUI.
   OPEN APPBAD.BAS: aussagekräftiger Compilerfehler.
4. NEW WELT.BAS -> PRINT "Hello World", EXIT 0; BASIC testen:
   unverändert echte native BASIC-Interpretation (kein APP-Compiler).
5. Alle SDK23-Tests weiter unten gelten mit der neuen HTML/IMG.

Technische Belege: 148 byteidentische Browser/Python-Compilerfälle,
18 ungültige Quellen abgelehnt. Tatsächlicher Browser-Gast gegen
unabhängigen Oracle (TEXT und RGB332, Tastatur, Maus, Wechsel).
Der ROM-Pin ist unverändert. Kein physischer Hardware-Fit.

"""
    files["Handbuch/SDK23-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK23-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.24.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior.replace("Atlas16-Desktop-Runtime-0.29.html","Atlas16-Desktop-Runtime-0.30.html").replace("APPS23.IMG","APPS24.IMG")).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.24/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.24/"+k)==v
    print(f"PASS SDK0.24 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
