"""SDK 0.8: native read-only OPEN; corrected unpack and editor export."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app07 import package as base_package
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
        data.pop("Atlas16-Native-Editor-Runtime-0.13.html");data.pop("APPS07.IMG");data.pop("WAS-IST-NEU-0.7.md")
        resources=files(font,True,True,True)
        sdk=ROOT/"Software/sdk"
        for name in ("CALC.BAS","DIVDEMO.BAS","DIVZERO.BAS"):
            resources[name]=(sdk/name).read_bytes()
        resources["CALC.ATX"]=compile_app((sdk/"CALC.BAS").read_text())
        resources["LONG.BAS"]=(b"REM "+b"X"*100+b"\n")*19+b"PRINT 42\nEXIT 42"
        assert len(resources["LONG.BAS"])==2011
        resources["EXAMPLE.PY"]=b"if n:\r\n    pass\r\n"
        data["examples/LONG.BAS"]=resources["LONG.BAS"];data["examples/EXAMPLE.PY"]=resources["EXAMPLE.PY"]
        data["programs/EDIT.ATX"]=resources["EDIT.ATX"]
        disk=build_image(resources);assert {e.name:e.data for e in parse_image(disk).entries}==resources
        (p/"APPS08.IMG").write_bytes(disk)
        runtime(font,p/"Atlas16-Native-Editor-Runtime-0.14.html",p/"APPS08.IMG",license_file,True,True,True,
            native_editor_export=True,native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True)
        page=(p/"Atlas16-Native-Editor-Runtime-0.14.html").read_text().replace("Runtime 0.12.1 Preview","Runtime 0.14 Preview").replace("APPS06","APPS08")
        data["Atlas16-Native-Editor-Runtime-0.14.html"]=page.encode();data["APPS08.IMG"]=disk
        source=ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK08.md";manual(source,p/"AtlasBASIC-Programmierhandbuch.pdf")
        data["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(p/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
        data["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=source.read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.7 / Runtime 0.13","SDK 0.8 / Runtime 0.14").replace("Runtime-0.13.html","Runtime-0.14.html").replace("APPS07","APPS08").replace("WAS-IST-NEU-0.7","WAS-IST-NEU-0.8")
    start+="\nSDK 0.8: Vorhandene Quelle mit OPEN COUNT.BAS oder OPEN CALC.BAS\nals editierbare, ungespeicherte Kopie öffnen. OPEN EXAMPLE.PY\nnormalisiert Windows-CRLF. Max. 1024 Eingabebytes; ASCII/LF/CRLF,\nkeine Tabs/sonstigen Steuerzeichen. Export ist eine PC-Kopie,\ndie ursprüngliche Gastdatei bleibt unverändert.\nLanger BASIC-Quelltext: BASIC LONG.BAS (2011 Bytes) -> 42, BASIC OK 42.\nKorrigiert den Auspackfehler ab ca. 770 Bytes in SDK 0.7.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.7 (experimentell)","SDK 0.8 (experimentell)").replace("Runtime 0.13","Runtime 0.14").replace("Runtime-0.13.html","Runtime-0.14.html").replace("APPS07","APPS08").replace("32.723-Wörter-ROM","32.623-Wörter-ROM")
    checklist=checklist.replace("Die neue Datei im Gast zu speichern oder eine vorhandene\nGastdatei in AtlasEdit zu öffnen ist noch nicht möglich.","OPEN liest eine vorhandene Gastdatei als editierbare Kopie.\nSpeichern im Gast ist noch nicht möglich.")
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    section="""## E4. Native OPEN und lange BASIC-Dateien (SDK 0.8)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| O1 | MOUNT, FONT ATLAS.FNT, OPEN COUNT.BAS | Vorhandener BASIC-Quelltext, Cursor am Anfang, automatische BASIC-Farben | |
| O2 | Tippen oder löschen, F1, Quelltext exportieren | editierte PC-Kopie, TEXT und GUI identisch; ursprüngliche Datei unverändert | |
| O3 | ESC, OPEN COUNT.BAS | unveränderte Originaldatei erneut geöffnet | |
| O4 | ESC, OPEN EXAMPLE.PY | Python-Profil, CRLF als LF normalisiert, 4 Leerzeichen erhalten | |
| O5 | ESC, OPEN FEHLT.BAS | Datei nicht gefunden, kein leerer Schein-Erfolg | |
| O6 | NEW TEST.BAS | leeres Dokument, kein alter Quelltext | |
| O7 | ESC, BASIC LONG.BAS | 2011 Byte BASIC-Quelle, Ausgabe 42 und BASIC OK 42 | |
| O8 | OPEN LONG.BAS | zu groß für AtlasEdit (max. 1024 Eingabebytes); BASIC LONG.BAS bleibt möglich | |

OPEN ist nur lesend. Der Export ist eine PC-Kopie, kein Gast-Dateischreibzugriff.
"""
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+"\n"+anchor,1).encode()
    data["WAS-IST-NEU-0.8.md"]="""# SDK 0.8 – OPEN und längere BASIC-Dateien
Vorhandene AtlasFS-Dateien können jetzt mit OPEN NAME in AtlasEdit
geöffnet, geändert und als PC-Text kopiert werden. Originaldaten
bleiben schreibgeschützt. Maximal 1024 Eingabebytes, druckbares ASCII,
LF oder CRLF. Win-CRLF wird als LF in den Editor geladen; Tabs und
einzelnes CR werden abgewiesen. Die bisherige NEW-Funktion bleibt.

Der Fehler in SDK0.7 bei längeren nativen BASIC-Dateien ist korrigiert:
die gepackten Quelldaten bleiben bis zur vollständigen Auspackung
unverändert. LONG.BAS (2011 Bytes) testet das. Bitte für längere
BASIC-Quellen auf SDK0.8 wechseln.

ROM 32623 Wörter, 145 frei. CPU-RTL- und Gast-Tests für OPEN, Parser
und Bankfehler; keine physische FPGA-/SD-Schreibfreigabe. Die
Programmierhandbuch-PDF ist aktualisiert; das große Systembuch-PDF
bleibt der vorige Stand.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.8/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.8/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.8 candidate {n} entries SHA256 {sha}")
