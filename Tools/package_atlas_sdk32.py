"""Reproducible PC-only SDK 0.32: APP ASCII case conversion, dual-mode input demo."""
import argparse,base64,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_basic_app import compile_app
SDK31_SHA="a4c177d90e31fccc949c9f5b18c3269b89e467c8020cd581b7c036c16daf27c2"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
OLD_DISK_SHA="d9c47db155c9cdbd418ba71686ef2aee052e0a416d6c83d651c30d82f465c825"
DISK_SHA="3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK31_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.31/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.37.html")
    prior_disk=files.pop("APPS31.IMG")
    assert sha(prior_disk)==OLD_DISK_SHA
    disk=(candidate/"APPS32.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_case"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"]
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    oldfiles={e.name:e.data for e in parse_image(prior_disk).entries}
    newfiles={e.name:e.data for e in parse_image(disk).entries}
    assert len(oldfiles)==82 and all(newfiles[n]==v for n,v in oldfiles.items())
    assert set(newfiles)-set(oldfiles)=={"CASECHK.BAS","CASECHK.ATX"}
    assert newfiles["CASECHK.BAS"]==(ROOT/"Software/sdk/CASECHK.BAS").read_bytes()
    assert newfiles["CASECHK.ATX"]==compile_app(newfiles["CASECHK.BAS"].decode("ascii"))
    for name in ("CASECHK.BAS","CASECHK.ATX"):files["examples/"+name]=newfiles[name]
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk31.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    assert prior_html.count(old)==1 and prior_html.count(base64.b64encode(prior_disk))==1
    expected=(prior_html.replace(old,new,1).replace(base64.b64encode(prior_disk),base64.b64encode(disk),1)
              .replace(b"APPS31",b"APPS32").replace(b"0.37 (SDK 0.31 banked emulator preview)",b"0.38 (SDK 0.32 banked emulator preview)"))
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.38.html"]=runtime
    files["APPS32.IMG"]=disk
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS32.IMG\nAUTO_MOUNT=1\n"
    files["Handbuch/Atlas16-Release-Gates.md"]=(ROOT/"Doc/Atlas16-Release-Gates-SDK32.md").read_bytes()
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK32.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_case_v1.md"]=(ROOT/"Spec/atlas_basic_app_case_v1.md").read_bytes()
    files["Handbuch/atlas_basic_app_11_reference.md"]=(ROOT/"Spec/atlas_basic_app_11_reference.md").read_bytes()
    for name in ("case-text.png","case-gui.png"):
        files["Handbuch/SDK32-"+name]=(candidate/name).read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=new
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["Handbuch/SDK31-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK31-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start="""ATLAS16 — Native App SDK 0.32 / Runtime 0.38
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.38.html öffnen.
   Start -> APPS32.IMG und ATLAS.FNT automatisch geladen.
2. OPEN CASECHK.BAS -> APP testen (TEXT): yes, Enter -> Accepted.
   F1 in GUI, Backspace, großes S, Check -> yeS, Accepted.
   X eingeben, Check -> Type YES. F1 zurück erhält den Zustand.
3. Eigene Quelle ändern, APP testen, ATX herunterladen oder
   IMG-Kopie speichern. Alternativ Esc -> RUN CASECHK.ATX.
4. OPEN CYCLE.BAS: zyklischer Zähler; GREET.BAS: Begrüßung;
   MATCH.BAS: exakter Vergleich; NUMFIELD.BAS: Zahlen;
   LINEEDIT.BAS: Cursor, Einfügen/Backspace.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. TESTCHECKLISTE.md: kurze zusammenhängende Abnahmeliste;
   TESTCHECKLISTE-DETAIL.md: sämtliche bisherigen Einzeltests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 37.
Handbuch/Atlas16-Lehrbuch.pdf: technisches Systembuch.
Handbuch/atlas_basic_app_11_reference.md: aktuelle APP-Sprachreferenz.
Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein nativer APP-Quelltextcompiler.
Die Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    notes="""# SDK 0.32 – ASCII-Groß-/Kleinschreibung in eigenen APPs
1. ZIP neu entpacken, Atlas16-Desktop-Runtime-0.38.html öffnen,
   Start; automatisch APPS32.IMG. Kein FPGA-Flash.
2. OPEN CASECHK.BAS -> APP testen (TEXT): yes, Enter -> Accepted.
   F1 GUI, Backspace, großes S, Check -> Accepted. X, Check -> Type YES.
3. UCASE$ und LCASE$ als vollständige Zuweisung verwenden.
   Originaltext bleibt erhalten bei Zuweisung an andere Variable.
4. Esc -> RUN CASECHK.ATX bzw. RUNGUI CASECHK.ATX.
5. CYCLE, GREET, MATCH, NUMFIELD, LINEEDIT und ältere Beispiele prüfen.

Technischer Beleg: 638 ältere Compilerfälle byteidentisch,
94 neue gültige Quellprogramme, 5 ungültige, 206 native Ereignisse;
45.882.392 reale CPU-RTL-Instruktionen incl. Laden/Trampoline.
Alle 82 vorherigen Dateiressourcen identisch; CASECHK.BAS/ATX
hinzugefügt. Gast-ROM unverändert. Vollständiges natives System-RTL:
87.061.273 Prüfungen, 22.077.916 CPU-Instruktionen, 849 IRQs.
Kein physischer Hardware-Fit.
"""
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.32.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.37.html","Atlas16-Desktop-Runtime-0.38.html").replace("Runtime 0.37 verwenden","Runtime 0.38 verwenden").replace("APPS31.IMG","APPS32.IMG")
    files["TESTCHECKLISTE-DETAIL.md"]=(notes+"\n## Bisherige Tests\n"+prior+"\n## Frühere Einzeltests\n"+files["TESTCHECKLISTE-DETAIL.md"].decode()).encode()
    files["TESTCHECKLISTE.md"]=(ROOT/"Doc/Atlas16-Emulator-Testcheckliste-SDK32.md").read_bytes()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.32/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.32/"+k)==v
    print(f"PASS SDK0.32 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
