"""SDK 0.9: safe immutable image-copy export and remount."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app08 import package as base_package
from build_atlas_basic_manual import build as manual
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def package(output,font,license_file,book):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"base.zip",font,license_file,book)
        with zipfile.ZipFile(p/"base.zip") as z:
            data={n.split("/",1)[1]:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
        data.pop("Atlas16-Native-Editor-Runtime-0.14.html");disk=data.pop("APPS08.IMG")
        data["APPS09.IMG"]=disk;(p/"APPS09.IMG").write_bytes(disk)
        page=p/"Atlas16-Native-Editor-Runtime-0.15.html"
        runtime(font,page,p/"APPS09.IMG",license_file,True,True,True,native_editor_export=True,
                native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,native_editor_copy=True)
        data[page.name]=page.read_text().replace("Runtime 0.12.1 Preview","Runtime 0.15 Preview").replace("APPS06","APPS09").encode()
        source=ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK09.md"
        manual(source,p/"AtlasBASIC-Programmierhandbuch.pdf")
        data["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(p/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
        data["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=source.read_bytes()
    data["sdk/atlasfs.py"]=(ROOT/"Software/tools/atlasfs.py").read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.8 / Runtime 0.14","SDK 0.9 / Runtime 0.15").replace("Runtime-0.14.html","Runtime-0.15.html").replace("APPS08","APPS09").replace("WAS-IST-NEU-0.8","WAS-IST-NEU-0.9").replace("(9 Seiten)","(10 Seiten)")
    start+="\nSDK 0.9: Speichere eigene BASIC-Quellen ohne PC-Compiler in einer\nneuen Abbild-Kopie. Im geöffneten Editor den Dateinamen MEIN.BAS\neintragen und Abbild-Kopie herunterladen klicken. Vorhandene\nDatei nur mit expliziter Checkbox ersetzen; Original unverändert.\nNeue atlas-edited.img im Browser auswählen, Start, MOUNT und\nBASIC MEIN.BAS. Siehe Programmierhandbuch Kapitel 9 und E5.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.8 (experimentell)","SDK 0.9 (experimentell)").replace("Runtime 0.14","Runtime 0.15").replace("Runtime-0.14.html","Runtime-0.15.html").replace("APPS08","APPS09")
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    section="""## E5. Eigene BASIC-Datei in einer sicheren Abbild-Kopie (SDK 0.9)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| S1 | MOUNT, FONT ATLAS.FNT, NEW MEIN.BAS, PRINT 42 eingeben | aktiver Editor, BASIC-Profil | |
| S2 | MEIN.BAS als Dateiname in der Kopie, Abbild-Kopie herunterladen | atlas-edited.img; ursprüngliches APPS09.IMG unangetastet | |
| S3 | Dateiname COUNT.BAS ohne Checkbox, erneut herunterladen | Duplikat abgewiesen, keine neue Datei | |
| S4 | Checkbox gezielt wählen und herunterladen | neue Kopie mit COUNT.BAS, Checkbox zurückgesetzt | |
| S5 | ESC, neue Kopie aus S2 im Browser auswählen, Start, MOUNT, BASIC MEIN.BAS | Ausgabe 42, BASIC OK 0 | |
| S6 | OPEN MEIN.BAS | exakt gespeicherter Quelltext | |
| S7 | APPS09.IMG wieder auswählen, Start, MOUNT, OPEN MEIN.BAS | fehlt; ursprüngliches Abbild unverändert | |
| S8 | ungültiger Dateiname ../X.BAS | kein Download | |

Alternativ auf dem PC: `python3 sdk/atlasfs.py copy APPS09.IMG MEIN.IMG MEIN.BAS=MEIN.BAS`.
Ausgabe darf noch nicht existieren; kein direktes SD-/Gast-Schreiben.
"""
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+"\n"+anchor,1).encode()
    data["WAS-IST-NEU-0.9.md"]="""# SDK 0.9 – Sichere Abbild-Kopie
Der native AtlasEdit-Text kann in eine neue vollständige AtlasFS-IMG
auf den PC exportiert werden. Die Original-IMG bleibt unverändert;
keine Gast-Schreib-API. Neue Kopie im Browser laden und MOUNT,
BASIC NAME.BAS oder OPEN NAME.BAS ausführen. Bestehende Textdatei
nur ausdrücklich in der neuen Kopie ersetzen.
Das ausführliche BASIC-Handbuch enthält jetzt Kapitel 9.
ROM und Beispiel-IMG wie in SDK0.8, bisherige OPEN-, lange BASIC-,
Compiler- und GUI-Funktionen unverändert. Noch kein physischer
FPGA-/SD-Schreibtest; großes Systembuch-PDF voriger Stand.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.9/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.9/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.9 candidate {n} entries SHA256 {sha}")
