"""Reproducible PC-only SDK 0.29: APP lexical comparison, native input check demo."""
import argparse,base64,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_basic_app import compile_app
SDK28_SHA="6482e6f67d18b2a3c89594dee5ea85112cc5ff4043ef56b35b2d21659de53e77"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
OLD_DISK_SHA="954485aecb55eaabc8d972a90e4546d77d0fd87ca9dcede06ebeab200003441b"
DISK_SHA="9b93a8db4f03dd8a35326954a88398c72668c31fbbe2fdbbd5311f70748ccf51"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK28_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.28/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.34.html")
    prior_disk=files.pop("APPS28.IMG")
    assert sha(prior_disk)==OLD_DISK_SHA
    disk=(candidate/"APPS29.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_compare"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"]
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    oldfiles={e.name:e.data for e in parse_image(prior_disk).entries}
    newfiles={e.name:e.data for e in parse_image(disk).entries}
    assert len(oldfiles)==76 and all(newfiles[n]==v for n,v in oldfiles.items())
    assert set(newfiles)-set(oldfiles)=={"MATCH.BAS","MATCH.ATX"}
    assert newfiles["MATCH.BAS"]==(ROOT/"Software/sdk/MATCH.BAS").read_bytes()
    assert newfiles["MATCH.ATX"]==compile_app(newfiles["MATCH.BAS"].decode("ascii"))
    for name in ("MATCH.BAS","MATCH.ATX"):files["examples/"+name]=newfiles[name]
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk28.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    assert prior_html.count(old)==1 and prior_html.count(base64.b64encode(prior_disk))==1
    expected=(prior_html.replace(old,new,1).replace(base64.b64encode(prior_disk),base64.b64encode(disk),1)
              .replace(b"APPS28",b"APPS29").replace(b"0.34 (SDK 0.28 banked emulator preview)",b"0.35 (SDK 0.29 banked emulator preview)"))
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.35.html"]=runtime
    files["APPS29.IMG"]=disk
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS29.IMG\nAUTO_MOUNT=1\n"
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK29.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_string_compare_v1.md"]=(ROOT/"Spec/atlas_basic_app_string_compare_v1.md").read_bytes()
    files["Handbuch/atlas_basic_app_08_reference.md"]=(ROOT/"Spec/atlas_basic_app_08_reference.md").read_bytes()
    for name in ("match-text.png","match-gui.png"):
        files["Handbuch/SDK29-"+name]=(candidate/name).read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=new
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["Handbuch/SDK28-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK28-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start="""ATLAS16 — Native App SDK 0.29 / Runtime 0.35
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.35.html öffnen.
   Start -> APPS29.IMG und ATLAS.FNT automatisch geladen.
2. OPEN MATCH.BAS -> APP testen (TEXT). Enter: YES -> Accepted.
   F1 in GUI, Backspace, kleines s, Check: YEs -> Type YES.
   F1 zurück, Backspace, großes S, Enter: wieder Accepted.
   Vorschau schließen: Haupteditor und Originalabbild unverändert.
3. Eigene Quelle ändern, APP testen, ATX herunterladen oder
   IMG-Kopie speichern. Alternativ Esc -> RUN MATCH.ATX
   (oder RUNGUI MATCH.ATX).
4. OPEN NUMFIELD.BAS: numerisches Formular und STR$/VAL.
   OPEN LINEEDIT.BAS: Cursor, Einfügen/Backspace, F1.
   OPEN TEXTIN.BAS: gemeinsam genutztes Textfeld, Clear.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 28–34.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Handbuch/atlas_basic_app_08_reference.md: aktuelle APP-Sprachreferenz.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    notes="""# SDK 0.29 – Zeichenkettenbedingungen in eigenen APPS
1. ZIP neu entpacken, Atlas16-Desktop-Runtime-0.35.html öffnen,
   Start; automatisch APPS29.IMG. Kein FPGA-Flash.
2. OPEN MATCH.BAS -> APP testen (TEXT); Enter ergibt Accepted.
   F1, Backspace, kleines s, Check -> Type YES. F1, Backspace,
   großes S, Enter -> Accepted. Der ursprüngliche Editor bleibt.
3. Eigene Bedingung ändern, APP testen oder ATX herunterladen.
   IF/WHILE mit sechs Relationen, Stringvariablen oder Literalen.
   Vergleiche sind ASCII und case-sensitiv, nicht numerisch.
4. Esc -> RUN MATCH.ATX bzw. RUNGUI MATCH.ATX.
5. NUMFIELD, LINEEDIT und ältere Beispiele wie bisher prüfen.

Technischer Beleg: 321 ältere Compilerfälle byteidentisch,
147 neue gültige Quellprogramme, 5 ungültige, 312 native
Ereignisse und realer CPU-RTL-Test, echter Browser-Gast mit
TEXT/RGB332-Oracle. Alle 76 vorherigen Dateiressourcen identisch;
MATCH.BAS/ATX hinzugefügt. Gast-ROM unverändert.
Vollständiger nativer System-RTL-Test: 87.106.651 Prüfungen,
21.854.196 CPU-Instruktionen. Kein physischer Hardware-Fit.
"""
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.29.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.34.html","Atlas16-Desktop-Runtime-0.35.html").replace("Runtime 0.34 verwenden","Runtime 0.35 verwenden").replace("APPS28.IMG","APPS29.IMG")
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.29/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.29/"+k)==v
    print(f"PASS SDK0.29 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
