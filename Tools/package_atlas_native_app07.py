"""SDK 0.7: native editor source export, BASIC App 0.4, native division."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app06 import package as base_package
from build_atlas_app_disk import files
from atlasfs import build_image,parse_image
from build_atlas_basic_manual import build as manual
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
from atlas_basic_app import compile_app
def package(output,font,license_file,book):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"base.zip",font,license_file,book)
        with zipfile.ZipFile(p/"base.zip") as z:
            data={n.split("/",1)[1]:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
        data.pop("Atlas16-Native-Editor-Runtime-0.12.html");data.pop("APPS06.IMG");data.pop("WAS-IST-NEU-0.6.md")
        resources=files(font,True,True)
        sdk=ROOT/"Software/sdk"
        for name in ("CALC.BAS","DIVDEMO.BAS","DIVZERO.BAS"):
            data["examples/"+name]=(sdk/name).read_bytes()
        resources["CALC.ATX"]=compile_app((sdk/"CALC.BAS").read_text())
        resources["DIVDEMO.BAS"]=data["examples/DIVDEMO.BAS"];resources["DIVZERO.BAS"]=data["examples/DIVZERO.BAS"]
        data["programs/CALC.ATX"]=resources["CALC.ATX"];data["programs/CALC.ATX3"]=resources["CALC.ATX"]
        disk=build_image(resources);assert {e.name:e.data for e in parse_image(disk).entries}==resources
        (p/"APPS07.IMG").write_bytes(disk)
        runtime(font,p/"Atlas16-Native-Editor-Runtime-0.13.html",p/"APPS07.IMG",license_file,True,True,True,
                native_editor_export=True,native_basic_division=True)
        page=(p/"Atlas16-Native-Editor-Runtime-0.13.html").read_text().replace("Runtime 0.12.1 Preview","Runtime 0.13 Preview").replace("APPS06","APPS07")
        data["Atlas16-Native-Editor-Runtime-0.13.html"]=page.encode();data["APPS07.IMG"]=disk
        source=ROOT/"Doc/AtlasBASIC-Programmierhandbuch.md";manual(source,p/"AtlasBASIC-Programmierhandbuch.pdf")
        data["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(p/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
        data["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=source.read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.6 / Runtime 0.12","SDK 0.7 / Runtime 0.13").replace("Runtime-0.12.html","Runtime-0.13.html").replace("APPS06","APPS07")
    start=start.replace("NEW TEST.BAS startet AtlasEdit mit BASIC-Profil.","NEW TEST.BAS startet AtlasEdit mit BASIC-Profil; Quelltext exportieren lädt die PC-Kopie herunter.")
    start=start.replace("Der Puffer ist noch ungespeichert; kein Laden oder Speichern einer\nvorhandenen Datei. Für eigene Apps weiter die Programmiereditor-\nVorschau mit Export und den Crosscompiler verwenden.",
        "Der Puffer ist im Gast weiterhin ungespeichert; Quelltext exportieren\nlädt eine geprüfte PC-Kopie mit passender Erweiterung herunter.\nFür eigene Apps die Datei mit dem Crosscompiler übersetzen.")
    start=start.replace("F1 zeigt dieselbe\nText","F1 zeigt denselben\nText").replace("signed Vergleiche, LET/PRINT/EXIT","signed Vergleiche, / (ganzzahlige Division), LET/PRINT/EXIT")
    start=start.replace("Weitere Hinweise in WAS-IST-NEU-0.6.md und der kumulativen Testliste.","Weitere Hinweise in WAS-IST-NEU-0.7.md und der kumulativen Testliste.")
    start+="\nHANDBUCH: Handbuch/AtlasBASIC-Programmierhandbuch.pdf (9 Seiten).\nNative Division: BASIC DIVDEMO.BAS -> 4, -4, 9; BASIC OK 42.\nBASIC DIVZERO.BAS -> BASIC ERROR 8 LINE 3, keine Ausgabe 99.\nApp-Dialekt 0.4: RUN CALC.ATX -> 9/N, N=3, Wert 3. +/- und F1.\nFOR STEP (auch negativ) und / sind im App-Crosscompiler verfügbar.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.6 (experimentell)","SDK 0.7 (experimentell)").replace("Runtime 0.12","Runtime 0.13").replace("Runtime-0.12.html","Runtime-0.13.html").replace("APPS06","APPS07").replace("32.626-Wörter-ROM","32.723-Wörter-ROM")
    checklist=checklist.replace("der native OS-Editor bearbeitet Text, noch ohne Datei-Schreibdienst\nund Syntaxhilfe.","der native OS-Editor hat eigene ROM-residente Syntaxhilfe und den\nPC-Quelltextexport (E2/E3), aber noch keinen Datei-Schreibdienst.")
    checklist=checklist.replace("Native BASIC 0.2 ist ein begrenzter numerischer Quelltextinterpreter.","Native BASIC ist ein begrenzter numerischer Quelltextinterpreter (jetzt auch /).")
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    section="""## E3. Quelltext exportieren und App-Dialekt 0.4

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| X1 | MOUNT, FONT ATLAS.FNT, NEW TEST.BAS, PRINT 42, Enter, Quelltext exportieren | atlas-edit.bas enthält exakt PRINT 42 + LF; Puffer bleibt offen | |
| X2 | F1, nochmals Quelltext exportieren | identischer Inhalt, GUI und TEXT stimmen überein | |
| X3 | ESC, Exportknopf | deaktiviert außerhalb des Editors | |
| X4 | NEW TEST.PY, Quelltext exportieren | atlas-edit.py, unveränderter Inhalt | |
| X5 | exportierte BASIC-Quelle via sdk/atlasfs.py pack MINE.IMG MINE.BAS=atlas-edit.bas, Abbild laden, MOUNT, BASIC MINE.BAS | PRINT 42 direkt im Gast, BASIC OK 0 | |
| X6 | NEW MYAPP.BAS, APP TEXT / DRAW TEXT / LABEL 0,0,42 / ENDDRAW, exportieren, mit --app kompilieren, in eigenes IMG packen | RUN MYAPP.ATX zeigt 42 | |
| X7 | APPS07 laden, MOUNT, BASIC DIVDEMO.BAS | 4, -4, 9, BASIC OK 42 | |
| X8 | BASIC DIVZERO.BAS | BASIC ERROR 8 LINE 3, keine vorherige Ausgabe 99 | |
| X9 | FONT ATLAS.FNT, RUN CALC.ATX, +, F1, - | N=3 und Ergebnis 3; + ergibt N=4/2, GUI unverändert, - ergibt 3/3 | |
| X10 | eigene App mit FOR STEP -2 und geteilter Zahl, siehe Handbuch | korrekte Werte in DRAW TEXT/GUI; STEP 0 oder /0 verwirft Event | |

Der native Editor-Export schreibt ausschließlich nach bewusstem Klick
eine PC-Kopie. Die neue Datei im Gast zu speichern oder eine vorhandene
Gastdatei in AtlasEdit zu öffnen ist noch nicht möglich. Die Dateinamen-
Erweiterung wird automatisch vorgeschlagen, der Name ist atlas-edit.

"""
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+anchor,1).encode()
    data["WAS-IST-NEU-0.7.md"]="""# SDK 0.7 – Atlas BASIC und PC-Quelltextexport

Der native Editor kann jetzt den tatsächlich veröffentlichten Gasttext
nach bewusstem Klick herunterladen, mit der passenden Dateierweiterung.
TEXT und GUI sind identisch; der Export ist keine SD-/AtlasFS-Schreib-API.

Der App-Crosscompiler 0.4 unterstützt / (signed, gegen null abgeschnitten)
und explizites FOR ... TO ... STEP ... NEXT mit eingefrorenem, auch
negativem Schritt und sicheren 16-Bit-Grenzen. Division oder STEP null
bricht das Event mit APP_MEMORY ab. Der native numerische Interpreter
unterstützt jetzt ebenfalls signed /, aber noch kein FOR/NEXT.

Das neue 9-seitige BASIC-Programmierhandbuch in Handbuch/ enthält Syntax,
Befehle, Grenzen, zwei ausführbare Abläufe und den gemeinsamen Widget-API-
Pfad. Es ist ein technischer PDF-Nachtrag; das große Systembuch-PDF
bleibt der vorige Stand. Keine FPGA-Abnahme oder schreibender SD-Test.
32.723 Wörter im neuen Gast-ROM, 45 freie Wörter.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.7/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.7/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.7 candidate {n} entries SHA256 {sha}")
