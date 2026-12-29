"""Reproducible PC-only SDK 0.28: APP signed decimal conversion, native number input demo."""
import argparse,base64,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_basic_app import compile_app
SDK27_SHA="3c3a6d8f2f47084cd151b7be81cdbb115d65fe6f42306324e46ae28845194351"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
OLD_DISK_SHA="076730a495f74a0aa12155520e12b9e7b65d8bf7464b3b1d5249b4bd891b9bfa"
DISK_SHA="954485aecb55eaabc8d972a90e4546d77d0fd87ca9dcede06ebeab200003441b"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK27_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.27/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.33.html")
    prior_disk=files.pop("APPS27.IMG")
    assert sha(prior_disk)==OLD_DISK_SHA
    disk=(candidate/"APPS28.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_conversion"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"]
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    oldfiles={e.name:e.data for e in parse_image(prior_disk).entries}
    newfiles={e.name:e.data for e in parse_image(disk).entries}
    assert len(oldfiles)==74 and all(newfiles[n]==v for n,v in oldfiles.items())
    assert set(newfiles)-set(oldfiles)=={"NUMFIELD.BAS","NUMFIELD.ATX"}
    assert newfiles["NUMFIELD.BAS"]==(ROOT/"Software/sdk/NUMFIELD.BAS").read_bytes()
    assert newfiles["NUMFIELD.ATX"]==compile_app(newfiles["NUMFIELD.BAS"].decode("ascii"))
    for name in ("NUMFIELD.BAS","NUMFIELD.ATX"):files["examples/"+name]=newfiles[name]
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk27.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    assert prior_html.count(old)==1 and prior_html.count(base64.b64encode(prior_disk))==1
    expected=(prior_html.replace(old,new,1).replace(base64.b64encode(prior_disk),base64.b64encode(disk),1)
              .replace(b"APPS27",b"APPS28").replace(b"0.33 (SDK 0.27 banked emulator preview)",b"0.34 (SDK 0.28 banked emulator preview)"))
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.34.html"]=runtime
    files["APPS28.IMG"]=disk
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS28.IMG\nAUTO_MOUNT=1\n"
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK28.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_conversion_v1.md"]=(ROOT/"Spec/atlas_basic_app_conversion_v1.md").read_bytes()
    files["Handbuch/atlas_basic_app_07_reference.md"]=(ROOT/"Spec/atlas_basic_app_07_reference.md").read_bytes()
    for name in ("numfield-text.png","numfield-gui.png"):
        files["Handbuch/SDK28-"+name]=(candidate/name).read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=new
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["Handbuch/SDK27-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK27-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start="""ATLAS16 — Native App SDK 0.28 / Runtime 0.34
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.34.html öffnen.
   Start -> APPS28.IMG und ATLAS.FNT automatisch geladen.
2. OPEN NUMFIELD.BAS -> APP testen (TEXT). Enter: 21 wird 42.
   F1 in GUI, Backspace, 5 -> 25; Double klicken -> 50.
   F1 zurück, zweimal Backspace, -1, Enter -> -2.
   Vorschau schließen: Haupteditor und Originalabbild unverändert.
3. Eigene Quelle ändern, APP testen, ATX herunterladen oder
   IMG-Kopie speichern. Alternativ Esc -> RUN NUMFIELD.ATX
   (oder RUNGUI NUMFIELD.ATX).
4. OPEN LINEEDIT.BAS: Cursor, Einfügen/Backspace, F1.
   OPEN TEXTIN.BAS: gemeinsam genutztes Textfeld, Clear.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 28–33.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Handbuch/atlas_basic_app_07_reference.md: aktuelle APP-Sprachreferenz.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    notes="""# SDK 0.28 – numerische APP-Eingabe und Konvertierung
1. ZIP neu entpacken, Atlas16-Desktop-Runtime-0.34.html öffnen,
   Start; automatisch APPS28.IMG. Kein FPGA-Flash.
2. OPEN NUMFIELD.BAS -> APP testen (TEXT); Enter ergibt 42.
   F1, Backspace, 5, Double klicken -> 50. F1, Backspace zweimal,
   -1 eingeben, Enter -> -2. Im Haupteditor bleibt die Quelle.
3. Leere Eingabe und Enter: nativer APP_MEMORY (6); Original
   unverändert. STR$(Ausdruck) und VAL(A$) siehe Kapitel 33.
4. Esc -> RUN NUMFIELD.ATX bzw. RUNGUI NUMFIELD.ATX.
5. LINEEDIT und ältere Beispiele wie in bisheriger Checkliste.

Technische Belege: 256 ältere Compilerfälle byteidentisch,
65 neue gültige Quellprogramme, 5 ungültige, 139 native
Ereignisse und realer CPU-RTL-Test, echter Browser-Gast mit
TEXT/RGB332-Oracle. Alle 74 vorherigen Dateiressourcen identisch;
NUMFIELD.BAS/ATX hinzugefügt. Gast-ROM unverändert.
Vollständiger nativer System-RTL-Test: 88.368.662 Prüfungen,
22.257.633 CPU-Instruktionen. Kein physischer Hardware-Fit.
"""
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.28.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.33.html","Atlas16-Desktop-Runtime-0.34.html").replace("Runtime 0.33 verwenden","Runtime 0.34 verwenden").replace("APPS27.IMG","APPS28.IMG")
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.28/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.28/"+k)==v
    print(f"PASS SDK0.28 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
