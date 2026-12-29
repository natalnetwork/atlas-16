"""Reproducible PC-only SDK 0.26: native preview error reporting, same SDK25 payload."""
import argparse,hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SDK25_SHA="16fbf1ef907bc641b74757e9ee58cbc661593e871183c05d648fc101e9448a90"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
DISK_SHA="42fde4ee06cbe603501806b11f41c4f6f8b1b327429c505f28ebd1d5c7155a9b"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK25_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.25/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            assert name and not name.startswith("/") and ".." not in name.split("/")
            assert name not in files
            files[name]=z.read(i)
    for line in files.pop("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1);assert sha(files[name])==digest
    prior_html=files.pop("Atlas16-Desktop-Runtime-0.31.html")
    disk=(candidate/"APPS25.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["browser_app_diagnostics"] and report["physical_access_allowed"] is False
    assert sha(disk)==DISK_SHA==report["sdk_disk_sha256"] and files["APPS25.IMG"]==disk
    assert sha((candidate/"instruction_store.rom16le").read_bytes())==ROM_SHA
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    old=(ROOT/"Software/simulator/atlas_basic_app_preview_sdk25.js").read_bytes()
    new=(ROOT/"Software/simulator/atlas_basic_app_preview.js").read_bytes()
    # Stronger than checking a version string: only the reviewed preview
    # script and visible runtime label may differ from the pinned SDK25.
    assert prior_html.count(old)==1
    expected=prior_html.replace(old,new,1).replace(b"0.31 (SDK 0.25 banked emulator preview)",b"0.32 (SDK 0.26 banked emulator preview)")
    assert runtime==expected
    files["Atlas16-Desktop-Runtime-0.32.html"]=runtime
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK26.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["sdk/atlas_basic_app_preview.js"]=new
    files["Handbuch/SDK25-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK25-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    start=files["START-HIER.txt"].decode().replace("SDK 0.25 / Runtime 0.31","SDK 0.26 / Runtime 0.32").replace("Atlas16-Desktop-Runtime-0.31.html","Atlas16-Desktop-Runtime-0.32.html").replace("Kapitel 28–30","Kapitel 28–31")
    start=start.replace("6. Weitere Beispiele", "6. Bei APP-Laufzeitfehlern zeigt Runtime 0.32 den nativen\n   VM-Status statt einer normalen Schließung. Siehe Kapitel 31.\n7. Weitere Beispiele")
    files["START-HIER.txt"]=start.encode()
    notes="""# SDK 0.26 – APP-Laufzeitdiagnose

Öffne Atlas16-Desktop-Runtime-0.32.html. APPS25.IMG, ROM und die
vorhandenen APP-Beispiele sind unverändert. Kein FPGA-Flash.

1. OPEN TEXTIN.BAS, APP testen (TEXT), Zeichen und Backspace,
   F1 in GUI, Clear, F1 zurück. Normal schließen.
2. NEW FAIL.BAS, tippe (oder schreibe im Editor):

       APP TEXT
       DIM S$(1)
       ON START
       S$="A"
       ENDON
       ON KEY
       S$=S$+"B"
       ENDON
       DRAW TEXT
       LABEL 0,0,S$
       ENDDRAW

   APP testen (TEXT) zeigt A. Ein Tastendruck versucht den
   String zu vergrößern. Erwartet: Nativer APP-Fehler
   APP_MEMORY (6), Haupteditor und Originalabbild unverändert.
   Erneut starten und ohne Taste schließen: APP geschlossen.
3. Im Quelltext die Kapazität erhöhen oder LEN prüfen, erneut testen.
   Andere Fehlerkategorien siehe BASIC-Handbuch Kapitel 31.
4. Die bisherige Checkliste gilt weiterhin mit Runtime 0.32.

Technische Abnahme: echte native Gast-VM im Offline-Chromium
mit fehlerhafter START-/KEY-Transaktion, normaler Schließung,
unverändertem Haupteditor/Abbild, SDK24- und SDK25-APP-Regression.
Die Gast-ROM- und Abbild-Prüfsummen wurden nicht verändert.
Kein nativer Quelltextcompiler, kein neuer FPGA-Fit.
"""
    files["WAS-IST-NEU-0.26.md"]=notes.encode()
    prior=files["TESTCHECKLISTE.md"].decode().replace("Atlas16-Desktop-Runtime-0.31.html","Atlas16-Desktop-Runtime-0.32.html").replace("Runtime 0.31 verwenden","Runtime 0.32 verwenden")
    files["TESTCHECKLISTE.md"]=(notes+"\n## Bisherige Tests\n"+prior).encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.26/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.26/"+k)==v
    print(f"PASS SDK0.26 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
