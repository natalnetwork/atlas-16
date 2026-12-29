"""Reproducible PC-only SDK 0.27: APP substring operations, native line editor demo."""
import argparse,base64,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Software/sdk")]
from atlasfs import parse_image
from atlas_basic_app import compile_app
SDK26_SHA="93acd617802e7b8c4f7f7edd598115400d0bc6577919fb0571123e077c9fc684"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
OLD_DISK_SHA="42fde4ee06cbe603501806b11f41c4f6f8b1b327429c505f28ebd1d5c7155a9b"
DISK_SHA="076730a495f74a0aa12155520e12b9e7b65d8bf7464b3b1d5249b4bd891b9bfa"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK26_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.26/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.32.html")
    prior_disk=files.pop("APPS25.IMG")
    assert sha(prior_disk)==OLD_DISK_SHA
    disk=(candidate/"APPS27.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_slices"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"]
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    oldfiles={e.name:e.data for e in parse_image(prior_disk).entries}
    newfiles={e.name:e.data for e in parse_image(disk).entries}
    assert len(oldfiles)==72 and all(newfiles[n]==v for n,v in oldfiles.items())
    assert set(newfiles)-set(oldfiles)=={"LINEEDIT.BAS","LINEEDIT.ATX"}
    assert newfiles["LINEEDIT.BAS"]==(ROOT/"Software/sdk/LINEEDIT.BAS").read_bytes()
    assert newfiles["LINEEDIT.ATX"]==compile_app(newfiles["LINEEDIT.BAS"].decode("ascii"))
    for name in ("LINEEDIT.BAS","LINEEDIT.ATX"):files["examples/"+name]=newfiles[name]
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_compiler_sdk26.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_compiler.js").read_bytes()
    assert prior_html.count(old)==1 and prior_html.count(base64.b64encode(prior_disk))==1
    expected=(prior_html.replace(old,new,1).replace(base64.b64encode(prior_disk),base64.b64encode(disk),1)
              .replace(b"APPS25",b"APPS27").replace(b"0.32 (SDK 0.26 banked emulator preview)",b"0.33 (SDK 0.27 banked emulator preview)"))
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.33.html"]=runtime
    files["APPS27.IMG"]=disk
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS27.IMG\nAUTO_MOUNT=1\n"
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK27.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_app_slices_v1.md"]=(ROOT/"Spec/atlas_basic_app_slices_v1.md").read_bytes()
    for name in ("lineedit-text.png","lineedit-gui.png"):
        files["Handbuch/SDK27-"+name]=(candidate/name).read_bytes()
    files["sdk/atlas_basic_app_compiler.js"]=new
    for name in ("atlas_basic.py","atlas_basic_app.py"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["Handbuch/SDK26-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK26-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start="""ATLAS16 — Native App SDK 0.27 / Runtime 0.33
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

DIREKT LOSLEGEN:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.33.html öffnen.
   Start -> APPS27.IMG und ATLAS.FNT automatisch geladen.
2. OPEN LINEEDIT.BAS -> APP testen (TEXT). Atlas16, Cursor am Ende.
   Zweimal Pfeil links, X -> AtlasX16. Backspace -> Atlas16.
   F1 in GUI, einmal Pfeil rechts, ! -> Atlas1!6. F1 zurück:
   Text und Cursor bleiben erhalten. Vorschau schließen: Haupteditor
   und Originalabbild unverändert.
3. Eigene Quelle ändern, APP testen, ATX herunterladen oder
   neue IMG-Kopie speichern. Alternativ Esc im Editor ->
   RUN LINEEDIT.ATX (oder RUNGUI LINEEDIT.ATX).
4. OPEN TEXTIN.BAS -> APP testen (TEXT). Zeichen, Backspace,
   F1, grafischer Clear-Button. OPEN COUNTER.BAS für Zähler.
5. Herkömmliches BASIC: NEW WELT.BAS, schreiben:
       PRINT "Hello World"
       EXIT 0
   BASIC testen; Ausgabe Hello World und BASIC OK 0.
6. Weitere Beispiele, Editor/Writer, Automount, Befehlshistorie:
   TESTCHECKLISTE.md enthält sämtliche bisherigen Tests.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: Kapitel 28–32.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
Der Browser kompiliert APP-Quellen zu ATX3, der zweite echte
Hack+-Gast führt sie aus. Kein neuer nativer Compiler. Die
Hardware-Freigabe/Quartus/Boardtest bleiben offen. Kein SOF/RBF.
"""
    notes="""# SDK 0.27 – native APP-Teilstrings und Cursor

1. ZIP neu entpacken, Atlas16-Desktop-Runtime-0.33.html öffnen,
   Start; automatisch APPS27.IMG. Kein FPGA-Flash.
2. OPEN LINEEDIT.BAS -> APP testen (TEXT), zweimal Pfeil
   links, X: AtlasX16; Backspace: Atlas16. F1, einmal rechts,
   !: Atlas1!6; F1 zurück, Vorschau schließen.
3. Im Quelltext die Start-Zeichenkette verändern. Testen,
   ATX herunterladen; alternativ Bildkopie mit neuem Namen,
   ursprüngliches Abbild bleibt unverändert.
4. Esc -> RUN LINEEDIT.ATX bzw. RUNGUI LINEEDIT.ATX.
5. BASIC-Handbuch Kapitel 32: RIGHT$ und MID$, Positionen ab 1,
   Cursor ab 0. Bei ungültigem Ausschnitt erscheint APP_MEMORY (6).
   SDK26-Fehlerdiagnose und SDK25-Eingabetest gelten weiterhin.
6. Die bisherigen Tests weiter unten sind unverändert gültig.

Technische Belege: alter Compiler 190 Fälle byteidentisch,
66 neue Quellprogramme, 7 ungültige Fälle, 150 native Ereignisse
inklusive maximaler 1024-Zeichen-Teilstring, realer CPU-RTL-Test,
tatsächlicher Offline-Browser mit TEXT/RGB332-Oracle. Alle 72
vorherigen Dateiressourcen identisch; LINEEDIT.BAS/ATX hinzugefügt.
Gast-ROM unverändert. Vollständiger nativer System-RTL-Test:
79.837.282 Prüfungen, 20.598.365 CPU-Instruktionen.
Kein physischer Hardware-Fit.
"""
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.27.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.32.html","Atlas16-Desktop-Runtime-0.33.html").replace("Runtime 0.32 verwenden","Runtime 0.33 verwenden").replace("APPS25.IMG","APPS27.IMG")
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.27/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.27/"+k)==v
    print(f"PASS SDK0.27 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
