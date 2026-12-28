"""Experimental native editor SDK candidate; preserve prior stable 0.5.1."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app051 import package as base_package
from build_atlas_app_disk import files
from atlasfs import build_image,parse_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def package(output,font,license_file,book):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"base.zip",font,license_file,book)
        with zipfile.ZipFile(p/"base.zip") as z:
            data={n.split("/",1)[1]:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
        data.pop("Atlas16-Native-App-Runtime-0.11.1.html")
        data.pop("APPS05.IMG")
        data.pop("WAS-IST-NEU-0.5.1.md")
        resources=files(font,True,True)
        disk=build_image(resources);assert {e.name:e.data for e in parse_image(disk).entries}==resources
        (p/"APPS06.IMG").write_bytes(disk)
        runtime(font,p/"Atlas16-Native-Editor-Runtime-0.12.html",p/"APPS06.IMG",license_file,True,True,True)
        data["Atlas16-Native-Editor-Runtime-0.12.html"]=(p/"Atlas16-Native-Editor-Runtime-0.12.html").read_bytes()
        data["APPS06.IMG"]=disk
    for name,value in resources.items():
        if name.endswith((".ASP",".ASE")):data["editor-setup/"+name]=value
    data["programs/EDIT.ATX"]=resources["EDIT.ATX"]
    for name in ("atlas_editor_setup_pack","atlas_lex_setup","atlas_indent_setup","atlas_native_edit_colors","atlas_extension_setup","atlas_word_setup"):
        data["editor-tools/"+name+".py"]=(ROOT/"Tools"/(name+".py")).read_bytes()
    data["Handbuch/atlas_edit_native_setup_v1.md"]=(ROOT/"Spec/atlas_edit_native_setup_v1.md").read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.5.1 / Runtime 0.11.1","SDK 0.6 / Runtime 0.12 (experimentell)").replace("Runtime-0.11.1.html","Editor-Runtime-0.12.html").replace("Atlas16-Native-App-Editor-Runtime","Atlas16-Native-Editor-Runtime").replace("APPS05","APPS06")
    start=start.replace("(experimentell) (PC)","(experimentell, PC)").replace("Version 0.4 bleibt unverändert.","SDK 0.5.1 bleibt unverändert.").replace("RUN EDIT.ATX startet AtlasEdit.","NEW TEST.BAS startet AtlasEdit mit BASIC-Profil.").replace("Syntaxfarben und Einrückung sind weiterhin in der separaten\nProgrammiereditor-Vorschau konfigurierbar, noch nicht im Gasteditor.","Syntaxfarben und Einrückung sind jetzt auch im nativen Gasteditor\nenthalten. NEW NAME.BAS / NEW NAME.PY usw. wählt das Profil automatisch.\nDer Puffer ist noch ungespeichert; kein Laden oder Speichern einer\nvorhandenen Datei. Für eigene Apps weiter die Programmiereditor-\nVorschau mit Export und den Crosscompiler verwenden.")
    start+="\nNEU: Nach MOUNT und optional FONT ATLAS.FNT: NEW TEST.BAS, dann\nIF A=1 THEN und Enter. Die Eingabe wird eingerückt; F1 zeigt dieselbe\nText als GUI, ESC verwirft den ungespeicherten Puffer. NEW TEST.PY\nwählt Python. SETUP BASIC.ASP wählt alternativ manuell.\nWeitere Hinweise in WAS-IST-NEU-0.6.md und der kumulativen Testliste.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.5.1","SDK 0.6 (experimentell)").replace("Runtime 0.11.1","Runtime 0.12").replace("Atlas16-Native-App-Runtime-0.11.1","Atlas16-Native-Editor-Runtime-0.12").replace("APPS05","APPS06").replace("28.282-Wörter-ROM","32.626-Wörter-ROM").replace("Datei-Schreiben im Gast und\nSyntaxhilfe im Gasteditor noch offen.","Datei-Schreiben im Gast noch offen. Syntaxhilfe siehe Abschnitt E2.")
    section="""## E2. Tatsächlicher nativer Editor (neuer Kandidat)
Nach MOUNT, optional FONT ATLAS.FNT (für GUI). Im Bildschirm klicken,
damit die App die Tastatur erhält. Jeder NEW-Befehl startet einen
leeren, nicht gespeicherten Puffer. ESC verwirft diesen Puffer.

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| NE1 | NEW TEST.BAS, IF A=1 THEN, Enter | Schlüsselwörter farbig, nächster Einzug 2 Leerzeichen | |
| NE2 | PRINT 42, Enter, ELSE, Enter, PRINT 7, Enter, ENDIF | ELSE/ENDIF werden bei Enter zurückgesetzt, innere Zeilen 2 Leerzeichen | |
| NE3 | F1, F1 | gleiche Zeichen/Farben und Cursor in GUI und TEXT | |
| NE4 | ESC, NEW test.py, if n:, Enter | Python-Profil, 4 Leerzeichen; kein manuelles SETUP | |
| NE5 | ESC, NEW TEST.C, int main(){, Enter | C-Profil und 4 Leerzeichen | |
| NE6 | ESC, NEW TEST.JACK, class Main {, Enter | Jack-Profil und 4 Leerzeichen | |
| NE7 | ESC, NEW TEST.ASM, zwei Leerzeichen+D=M, Enter | Hack-Assembler-Profil, 2 Leerzeichen übernommen | |
| NE8 | ESC, NEW NOTES.TXT, if n:, Enter | Standardprofil, keine automatische Blockeinrückung | |
| NE9 | ESC, SETUP BASIC.ASP, RUN EDIT.ATX | manuelle Profilauswahl weiterhin möglich | |
| NE10 | ESC, DIR, BASIC COUNT.BAS, RUNGUI COUNTER.ATX | reguläre ROM-Dienste weiterhin verfügbar | |

Kein nativer Dateispeicherbefehl in dieser Version. Die separate
AtlasEdit-Programming-Preview.html erlaubt weiterhin Datei-Export
auf dem PC, damit Programme unabhängig vom Gast gespeichert werden.

"""
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+anchor,1).encode()
    data["WAS-IST-NEU-0.6.md"]="""# SDK 0.6 – Experimenteller nativer Editor
32.626 von 32.768 ROM-Worten. Die bisherige SDK0.5.1 bleibt der
konservative Vergleichsstand. In dieser Version sind die Syntaxfarben
und die atomare Einrückung in der tatsächlichen Gast-ROM. NEW NAME
verwendet das geprüfte EDITOR.ASE und L0.ASP bis L5.ASP; diese Dateien
sind aus atlas_edit_languages.json generiert. Unbekannte Erweiterung
wählt das Standardprofil. Die vorhandenen LANG.ASP-Dateien erlauben
die manuelle SETUP-Auswahl. Fehlerhafte oder fehlende Setup-Ressourcen
starten keinen Editor. Der Editor lädt und speichert noch keine
Dokumentdateien; NEW ist ein ungespeicherter Puffer.

## Setup ändern und eigenes Abbild erstellen
Die JSON-Datei bearbeiten und die Datenpakete neu erzeugen:
```bash
python3 editor-tools/atlas_editor_setup_pack.py atlas_edit_languages.json MEIN-SETUP --resident
python3 sdk/atlasfs.py pack TEST.IMG EDIT.ATX=programs/EDIT.ATX ATLAS.FNT=ATLAS.FNT EDITOR.ASE=MEIN-SETUP/EDITOR.ASE L0.ASP=MEIN-SETUP/L0.ASP L1.ASP=MEIN-SETUP/L1.ASP L2.ASP=MEIN-SETUP/L2.ASP L3.ASP=MEIN-SETUP/L3.ASP L4.ASP=MEIN-SETUP/L4.ASP L5.ASP=MEIN-SETUP/L5.ASP
```
In der Runtime TEST.IMG auswählen, Start, MOUNT, NEW TEST.PY.
Die Testdatei wird ausschließlich gelesen. Keine FPGA-Programmierung.
Die technischen Markdown-Nachträge enthalten den neuen Stand, das
mitgelieferte Lehrbuch-PDF bleibt der vorherige Stand, bis der
PDF-Build wieder verfügbar ist.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.6/"+n,date_time=(1980,1,1,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.6/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.6 candidate {n} entries SHA256 {sha}")
