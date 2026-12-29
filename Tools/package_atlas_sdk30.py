"""Reproducible PC-only SDK 0.30: APP two-span concatenation, native greeting demo."""
import argparse,base64,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_basic_app import compile_app
SDK29_SHA="208c9609f30181a2074578100f0200eb300406e599b2bf7deb41ca28d662fd27"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
OLD_DISK_SHA="9b93a8db4f03dd8a35326954a88398c72668c31fbbe2fdbbd5311f70748ccf51"
DISK_SHA="41c7eea0697d137740936b81749150c20151351f5811b8f08018957ba8a7564c"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK29_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.29/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.35.html")
    prior_disk=files.pop("APPS29.IMG")
    assert sha(prior_disk)==OLD_DISK_SHA
    disk=(candidate/"APPS30.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_concat"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"]
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    oldfiles={e.name:e.data for e in parse_image(prior_disk).entries}
    newfiles={e.name:e.data for e in parse_image(disk).entries}
    assert len(oldfiles)==78 and all(newfiles[n]==v for n,v in oldfiles.items())
    assert set(newfiles)-set(oldfiles)=={"GREET.BAS","GREET.ATX"}
    assert newfiles["GREET.BAS"]==(ROOT/"Software/sdk/GREET.BAS").read_bytes()
    assert newfiles["GREET.ATX"]==compile_app(newfiles["GREET.BAS"].decode("ascii"))
    for name in ("GREET.BAS","GREET.ATX"):files["examples/"+name]=newfiles[name]
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk29.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    assert prior_html.count(old)==1 and prior_html.count(base64.b64encode(prior_disk))==1
    expected=(prior_html.replace(old,new,1).replace(base64.b64encode(prior_disk),base64.b64encode(disk),1)
              .replace(b"APPS29",b"APPS30").replace(b"0.35 (SDK 0.29 banked emulator preview)",b"0.36 (SDK 0.30 banked emulator preview)"))
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.36.html"]=runtime
    files["APPS30.IMG"]=disk
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS30.IMG\nAUTO_MOUNT=1\n"
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK30.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_concat_v1.md"]=(ROOT/"Spec/atlas_basic_app_concat_v1.md").read_bytes()
    files["Handbuch/atlas_basic_app_09_reference.md"]=(ROOT/"Spec/atlas_basic_app_09_reference.md").read_bytes()
    for name in ("greet-text.png","greet-gui.png"):
        files["Handbuch/SDK30-"+name]=(candidate/name).read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=new
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["Handbuch/SDK29-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK29-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start="""ATLAS16 — Native App SDK 0.30 / Runtime 0.36
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.36.html öffnen.
   Start -> APPS30.IMG und ATLAS.FNT automatisch geladen.
2. OPEN GREET.BAS -> APP testen (TEXT): Hello, Atlas!
   X tippen, Backspace; F1 in GUI, ! tippen: Hello, Atlas!!
   Clear klicken -> Hello, !; F1 zurück, leerer Name bleibt.
   Vorschau schließen: Haupteditor und Originalabbild unverändert.
3. Eigene Quelle ändern, APP testen, ATX herunterladen oder
   IMG-Kopie speichern. Alternativ Esc -> RUN GREET.ATX
   (oder RUNGUI GREET.ATX).
4. OPEN MATCH.BAS: Zeichenkettenvergleich und Check.
   OPEN NUMFIELD.BAS: numerisches Formular und STR$/VAL.
   OPEN LINEEDIT.BAS: Cursor, Einfügen/Backspace, F1.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 28–35.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Handbuch/atlas_basic_app_09_reference.md: aktuelle APP-Sprachreferenz.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer APP-Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    notes="""# SDK 0.30 – Zeichenketten in eigenen APPs verketten
1. ZIP neu entpacken, Atlas16-Desktop-Runtime-0.36.html öffnen,
   Start; automatisch APPS30.IMG. Kein FPGA-Flash.
2. OPEN GREET.BAS -> APP testen (TEXT): Hello, Atlas!
   X tippen, Backspace; F1 in GUI, ! tippen: Hello, Atlas!!
   Clear klicken -> Hello, !; F1 zurück, leerer Name bleibt.
3. Eigene Begrüßung ändern, APP testen oder ATX herunterladen.
   A$=B$+C$ mit zwei Literalen oder ganzen Stringvariablen,
   auch mit aliasiertem Ziel; jede Gesamtlänge wird geprüft.
4. Esc -> RUN GREET.ATX bzw. RUNGUI GREET.ATX.
5. MATCH, NUMFIELD, LINEEDIT und ältere Beispiele wie bisher prüfen.

Technischer Beleg: 468 ältere Compilerfälle byteidentisch,
70 neue gültige Quellprogramme, 4 ungültige, 156 native
Ereignisse und realer CPU-RTL-Test, echter Browser-Gast mit
TEXT/RGB332-Oracle. Alle 78 vorherigen Dateiressourcen identisch;
GREET.BAS/ATX hinzugefügt. Gast-ROM unverändert.
Vollständiger nativer System-RTL-Test: 75.409.747 Prüfungen,
19.351.774 CPU-Instruktionen. Kein physischer Hardware-Fit.
"""
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.30.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.35.html","Atlas16-Desktop-Runtime-0.36.html").replace("Runtime 0.35 verwenden","Runtime 0.36 verwenden").replace("APPS29.IMG","APPS30.IMG")
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.30/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.30/"+k)==v
    print(f"PASS SDK0.30 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
