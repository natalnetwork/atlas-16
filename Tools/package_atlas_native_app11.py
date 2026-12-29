"""SDK 0.11: native Writer, verified WOPEN, offline A4 PDF/copy export."""
import argparse,hashlib,zipfile,tempfile,sys,subprocess
from pathlib import Path
from package_atlas_native_app10 import package as base_package
from build_atlas_basic_manual import build as basic_manual
from build_atlas_writer_manual import build as writer_manual
from atlas_edit_app import editor_image
from atlas_writer_print import pdf
from PIL import Image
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
        data.pop("Atlas16-Native-Editor-Runtime-0.16.html");old=data.pop("APPS10.IMG")
        resources={e.name:e.data for e in parse_image(old).entries}
        resources["WRITER.ATX"]=editor_image(writer=True,seeded=True)
        resources["LETTER.TXT"]=(ROOT/"Software/sdk/LETTER.TXT").read_bytes()
        resources["BAD.TXT"]=b"bad\x00"
        data["examples/LETTER.TXT"]=resources["LETTER.TXT"];data["programs/WRITER.ATX"]=resources["WRITER.ATX"]
        disk=build_image(resources);assert {e.name:e.data for e in parse_image(disk).entries}==resources
        data["APPS11.IMG"]=disk;(p/"APPS11.IMG").write_bytes(disk)
        page=p/"Atlas16-Native-Editor-Runtime-0.17.html"
        runtime(font,page,p/"APPS11.IMG",license_file,True,True,True,native_editor_export=True,
                native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,native_editor_copy=True,
                rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True)
        page.write_text(page.read_text().replace("Runtime 0.12.1 Preview","Runtime 0.17 Preview").replace("APPS06","APPS11"))
        data[page.name]=page.read_bytes()
        # Real guest from exact packaged page generates the reference
        # screenshot and print PDF. No host guess at screen layout.
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_writer_ui.cjs"),str(page),str(p/"APPS11.IMG"),
                        str(p/"letter.pdf"),str(p/"letter.txt"),str(p/"copy.img"),str(p/"writer.ppm")],check=True)
        Image.open(p/"writer.ppm").save(p/"writer.png")
        text=(p/"letter.txt").read_bytes()
        assert text==b"Dear Reader,\nA letter from Atlas16.\nRegards"
        assert (p/"letter.pdf").read_bytes()==pdf(text.decode(),resources["ATLAS.FNT"])
        assert (p/"copy.img").read_bytes()==build_image({**resources,"NEW.TXT":text})
        data["Handbuch/AtlasWriter.png"]=(p/"writer.png").read_bytes()
        data["Handbuch/AtlasWriter-Beispiel.pdf"]=(p/"letter.pdf").read_bytes()
        source=ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK11.md"
        basic_manual(source,p/"AtlasBASIC-Programmierhandbuch.pdf")
        data["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(p/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
        data["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=source.read_bytes()
        source=ROOT/"Doc/AtlasWriter-Handbuch-SDK11.md"
        writer_manual(source,p/"writer.png",p/"AtlasWriter-Handbuch.pdf")
        data["Handbuch/AtlasWriter-Handbuch.pdf"]=(p/"AtlasWriter-Handbuch.pdf").read_bytes()
        data["Handbuch/AtlasWriter-Handbuch.md"]=source.read_bytes()
        data["Handbuch/atlas_writer_v1.md"]=(ROOT/"Spec/atlas_writer_v1.md").read_bytes()
    start=data["START-HIER.txt"].decode().replace("SDK 0.10 / Runtime 0.16","SDK 0.11 / Runtime 0.17").replace("Runtime-0.16.html","Runtime-0.17.html").replace("APPS10","APPS11").replace("WAS-IST-NEU-0.10","WAS-IST-NEU-0.11")
    start+="\nSDK 0.11: Erste native Textverarbeitung AtlasWriter. MOUNT,\nFONT ATLAS.FNT, RUNGUI WRITER.ATX (neues Dokument) oder\nWOPEN LETTER.TXT (vorhandener Brief). F1: TEXT/GUI, gleiche Daten.\nQuelltext exportieren: atlas-writer.txt; Abbild-Kopie herunterladen:\nneue IMG; Writer: A4-PDF herunterladen: atlas-writer.pdf aus dem\naktuellen Text und der geladenen AFN1-Schrift. Kein Drucker\nkontaktiert. Siehe Handbuch/AtlasWriter-Handbuch.pdf (2 Seiten)\nund E7. Native BASIC-Funktionen aus SDK 0.10 unverändert.\n"
    data["START-HIER.txt"]=start.encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.10 (experimentell)","SDK 0.11 (experimentell)").replace("Runtime 0.16","Runtime 0.17").replace("Runtime-0.16.html","Runtime-0.17.html").replace("APPS10","APPS11").replace("32.572-Wörter-ROM","32.728-Wörter-ROM")
    anchor="## D. Echte FPGA-Abnahme";assert anchor in checklist
    section="""## E7. AtlasWriter und PDF-Druckvorlage (SDK 0.11)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| W1 | MOUNT, FONT ATLAS.FNT, RUNGUI WRITER.ATX | AtlasWriter, weiße Dokumentfläche, 56 Spalten | |
| W2 | Text schreiben, Enter, Pfeile, Home/End, Del/Backspace, F1 | identischer Text/Cursor in TEXT/GUI; keine Code-Einrückung | |
| W3 | ESC, WOPEN LETTER.TXT, F1 | vorhandener Brief, gleicher Quelltext | |
| W4 | Text ändern, Quelltext exportieren | atlas-writer.txt mit exaktem Text | |
| W5 | Writer: A4-PDF herunterladen | atlas-writer.pdf, A4, nur PC-Download; kein Drucker | |
| W6 | BRIEF.TXT im Dateinamenfeld, Abbild-Kopie herunterladen; neue IMG laden, Start, MOUNT, WOPEN BRIEF.TXT | geänderter Text wieder vorhanden, Original-IMG unverändert | |
| W7 | WOPEN MISSING.TXT, WOPEN BAD.TXT | fehlend bzw. Lesefehler, kein Schein-Erfolg | |
| W8 | NEW TEST.BAS, FOR A=1 TO 3, Enter | normaler AtlasEdit, Syntax und Einrückung erhalten; Writer-PDF gesperrt | |

Der Writer verwendet aktuell druckbares ASCII, max. 1024 Eingabebytes.
Die PDF-Vorlage entspricht dem 56-Spalten-Zeichenraster und den
geladenen AFN1-Glyphen. Eine vollständige native Seitendarstellung,
reiches Formatlayout, UTF-8 und echte USB/IPP-Ausgabe sind offen.
"""
    data["TESTCHECKLISTE.md"]=checklist.replace(anchor,section+"\n"+anchor,1).encode()
    data["WAS-IST-NEU-0.11.md"]="""# SDK 0.11 – AtlasWriter 0.1
Native TEXT/GUI-Anwendung mit identischem Textkern wie AtlasEdit.
RUNGUI WRITER.ATX oder WOPEN LETTER.TXT; 56-Spalten-Dokumentfläche,
gemeinsamer Cursor, bewusst keine Code-Einrückung/Syntaxfarben.
Explizite Text-/IMG-Kopie und A4-PDF aus tatsächlichem Gasttext und
aktiver AFN1-Bitmap-Schrift, keine Host-Schriftersetzung. Keine
Drucker- oder Gastdateischreibaktion. Native BASIC 0.10 beibehalten.
ROM 32728 Wörter, 40 frei. Kein vollständiger WYSIWYG-/FPGA-Release.
""".encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.11/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.11/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.11 candidate {n} entries SHA256 {sha}")
