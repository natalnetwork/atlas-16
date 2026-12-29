"""SDK 0.10: native BASIC FOR/NEXT/STEP and PRINT literals."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app09 import package as base_package
from build_atlas_basic_manual import build as manual
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def package(output,font,license_file,book):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"base.zip",font,license_file,book)
        with zipfile.ZipFile(p/"base.zip") as z:
            data={n.split("/",1)[1]:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
        data.pop("Atlas16-Native-Editor-Runtime-0.15.html");old=data.pop("APPS09.IMG")
        resources={e.name:e.data for e in parse_image(old).entries}
        for name in ("FORDEMO.BAS","FORZERO.BAS","LITERAL.BAS","STRBAD.BAS","LASTEMPTY.BAS"):
            resources[name]=(ROOT/"Software/sdk"/name).read_bytes();data["examples/"+name]=resources[name]
        disk=build_image(resources);assert {e.name:e.data for e in parse_image(disk).entries}==resources
        data["APPS10.IMG"]=disk;(p/"APPS10.IMG").write_bytes(disk)
        page=p/"Atlas16-Native-Editor-Runtime-0.16.html"
        runtime(font,page,p/"APPS10.IMG",license_file,True,True,True,native_editor_export=True,
                native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,native_editor_copy=True,
                rom_tail_merge=True,native_basic_for=True,native_basic_text=True)
        data[page.name]=page.read_text().replace("Runtime 0.12.1 Preview","Runtime 0.16 Preview").replace("APPS06","APPS10").encode()
        source=ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK10.md"
        manual(source,p/"AtlasBASIC-Programmierhandbuch.pdf")
        data["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(p/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
        data["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=source.read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.9 / Runtime 0.15","SDK 0.10 / Runtime 0.16").replace("Runtime-0.15.html","Runtime-0.16.html").replace("APPS09","APPS10").replace("WAS-IST-NEU-0.9","WAS-IST-NEU-0.10").replace("(10 Seiten)","(11 Seiten)")
    start=start.replace("Der native numerische BASIC-Interpreter","Der native BASIC-Interpreter").replace("IF/ELSE/ENDIF und WHILE/WEND.","IF/ELSE/ENDIF, WHILE/WEND, FOR/TO/STEP/NEXT und PRINT-Textliterale.").replace("64 numerische Ausgaben.","64 Ausgabeoperationen (Zahlen oder Literale).").replace("Kein GFA BASIC vollständig, noch keine Strings/FOR/APP-Anweisungen","Kein GFA BASIC vollständig, noch keine dynamischen Strings/APP-Anweisungen")
    start+="\nSDK 0.10: BASIC FORDEMO.BAS gibt Atlas BASIC, 1, 3, 5, DONE\nund BASIC OK 5 aus. BASIC LITERAL.BAS testet Text, Leerzeile und\nZahl. BASIC FORZERO.BAS meldet BASIC ERROR 9 LINE 2, kein NEVER.\nSchleifen und Textliterale sind jetzt im native BASIC-Befehl verfügbar.\nEigene kleine TEXT-Programme: siehe Handbuch Kapitel 10 und E6,\nkein PC-Compiler nötig; APP-Programme weiterhin mit Crosscompiler.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.9 (experimentell)","SDK 0.10 (experimentell)").replace("Runtime 0.15","Runtime 0.16").replace("Runtime-0.15.html","Runtime-0.16.html").replace("APPS09","APPS10").replace("32.623-Wörter-ROM","32.572-Wörter-ROM")
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    section="""## E6. Native BASIC-Zählschleifen und Textliterale (SDK 0.10)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| B1 | MOUNT, BASIC FORDEMO.BAS | Atlas BASIC, 1, 3, 5, DONE, BASIC OK 5 | |
| B2 | BASIC LITERAL.BAS | aBc "Hello" !, leere Zeile, -32768, Finished, BASIC OK 0 | |
| B3 | BASIC FORZERO.BAS | BASIC ERROR 9 LINE 2, kein NEVER | |
| B4 | BASIC STRBAD.BAS | BASIC ERROR 2 LINE 2, kein NEVER | |
| B5 | BASIC LASTEMPTY.BAS | leere Zeile, BASIC OK 0 | |
| B6 | OPEN FORDEMO.BAS, F1 | Quelltext unverändert in TEXT/GUI, FOR/NEXT hervorgehoben | |
| B7 | NEW MEIN.BAS; folgendes Programm selbst schreiben | Einrückung nach FOR, Ausrückung bei NEXT | |
| B8 | Abbild-Kopie als MEIN.BAS erzeugen, neue IMG einbinden, MOUNT, BASIC MEIN.BAS | HELLO ATLAS16, 2, 4, 6, BASIC OK 3 | |

```basic
PRINT "HELLO ATLAS16"
FOR A=1 TO 3
  PRINT A*2
NEXT A
EXIT A
```

Die Einrückung übernimmt AtlasEdit; PRINT-Textliterale und FOR werden
direkt als Quelltext auf der Gast-CPU ausgeführt. APP-Code bleibt
ATX3/Crosscompiler; keine dynamischen Strings.
"""
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+"\n"+anchor,1).encode()
    data["WAS-IST-NEU-0.10.md"]="""# SDK 0.10 – Native BASIC-Schleifen und Textliterale
FOR A=Start TO Ende [STEP Schritt], NEXT A. Schritt und Endwert
werden einmal ausgewertet, implizit STEP 1; negative Schritte möglich,
kein signed Überlauf, STEP 0 Status 9. PRINT "Text" und doppelte
Anführungen; leere Literale. Atomare Ausgabe auch bei Fehlern.
Eigener Quelltext → AtlasEdit → neue IMG → BASIC NAME.BAS.
ROM-Kompaktierung ohne neue Hardware: 32.572 Wörter, 196 frei.
Alle vorherigen SDK-Funktionen beibehalten, elfseitiges
Programmierhandbuch und kumulative Testcheckliste. Kein FPGA-Release.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.10/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.10/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.10 candidate {n} entries SHA256 {sha}")
