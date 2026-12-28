"""SDK 0.5.1: same public language/backend, corrected foreground RAM ownership."""
import argparse,hashlib,tempfile,zipfile
from pathlib import Path
from package_atlas_native_app05 import package as base_package
def package(output,font,license_file,book):
    with tempfile.TemporaryDirectory() as td:
        zpath=Path(td)/"base.zip";base_package(zpath,font,license_file,book)
        with zipfile.ZipFile(zpath) as z:
            data={n.split("/",1)[1]:z.read(n) for n in z.namelist() if not n.endswith("SHA256SUMS.txt")}
    runtime=data.pop("Atlas16-Native-App-Runtime-0.11.html").decode()
    data["Atlas16-Native-App-Runtime-0.11.1.html"]=runtime.replace("AtlasOS Native App Runtime 0.11 Preview","AtlasOS Native App Runtime 0.11.1 Preview").encode()
    for name in ("START-HIER.txt","TESTCHECKLISTE.md"):
        t=data[name].decode().replace("SDK 0.5","SDK 0.5.1").replace("Runtime 0.11","Runtime 0.11.1").replace("Runtime-0.11.html","Runtime-0.11.1.html")
        t=t.replace("32.079-Wörter-ROM","28.282-Wörter-ROM")
        if name=="START-HIER.txt":
            t+="\nVersion 0.5.1: BASIC bewahrt jetzt den eingebundenen Verzeichnis-Cache\nund die zuvor geladene GUI-Schrift, auch bei langen Programmen.\nROM-Verkleinerung ohne Funktionsverlust. Siehe A22/A23 der Checkliste.\n"
        else:
            t=t.replace("| A21 | anschließend FONT ATLAS.FNT, RUNGUI COUNTER.ATX | GUI, F1, ESC funktionieren in derselben ROM | |",
                        "| A21 | anschließend FONT ATLAS.FNT, RUNGUI COUNTER.ATX | GUI, F1, ESC funktionieren in derselben ROM | |\n| A22 | MOUNT, DIR, BASIC COUNT.BAS, DIR | gleiche Dateinamen, kein erneutes MOUNT nötig | |\n| A23 | FONT ATLAS.FNT, BASIC (auch langes Programm), RUNGUI COUNTER.ATX | Schrift bleibt geladen, GUI startet ohne erneutes FONT | |")
        data[name]=t.encode()
    data["WAS-IST-NEU-0.5.1.md"]="""# SDK 0.5.1 – Korrektur des BASIC-Arbeitsbereichs

Die Sprache bleibt unverändert. Der Quelltextinterpreter nutzt jetzt
RAM 256–2303 für die ASCII-Quelle und 2304–4095 für den Zeilenindex.
Das überlappt den Verzeichnis-Cache nicht mehr. Die vier persistenten
AFN1-Schriftfelder werden vor und nach dem Interpreter bewahrt.
Bei geschlossenem Programm darf das OS die temporären App- und
Sektorpuffer wiederverwenden. Eine neue App wird ohnehin aus ihrer
verifizierten Datei geladen.

Die gemeinsame ROM wurde auf 28.282 Wörter verkleinert (4.486 frei).
Der native Monitor akzeptiert und disassembliert dieselben kanonischen
Hack-Instruktionen, die Shell behält ihre Ausgabe, der Desktop sein
exaktes Raster. Die native Syntax-/Einrückungseinbindung ist noch
nicht enthalten. Das mitgelieferte Lehrbuch ist der bisherige
technische PDF-Stand; die aktuelle Sachkorrektur steht in diesem
Nachtrag und der Markdown-Spezifikation. Keine neue FPGA-Abnahme.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.5.1/"+n,date_time=(1980,1,1,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.5.1/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.5.1 {n} entries SHA256 {sha}")
