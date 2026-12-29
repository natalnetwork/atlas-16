"""Reproducible PC-only SDK 0.13 from pinned delivered SDK0.12 + tested guest."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
SDK12_SHA="6dca0064944a55fcf30bc36bc2f0830f54a790fdd93fcbd153786757743766ee"
def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK12_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        for i in z.infolist():
            name=i.filename.split("/",1)[1]
            if name in {"SHA256SUMS.txt","APPS12.IMG","Atlas16-Desktop-Runtime-0.18.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS13.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert report["native_basic_arrays"] and report["native_basic_strings"] and report["editor_test"]
    assert report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS13.IMG"]=img
    files["Atlas16-Desktop-Runtime-0.19.html"]=(candidate/"Overlay-Candidate.html").read_bytes()
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS13.IMG\nAUTO_MOUNT=1\n"
    for name in ("ARRAY.BAS","ARRERR.BAS","STRINGS.BAS","STRERR.BAS"):
        files["examples/"+name]=resources[name]
        assert resources[name]==(ROOT/"Software/sdk"/name).read_bytes()
    files["atlas_edit_languages.json"]=(ROOT/"Software/apps/atlas_edit_languages.json").read_bytes()
    for name in ("BASIC.ASP","L1.ASP"):files["editor-setup/"+name]=resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK13.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_native_arrays_strings_v1.md"]=(ROOT/"Spec/atlas_basic_native_arrays_strings_v1.md").read_bytes()
    files["Handbuch/atlas_instruction_overlay_v1.md"]=(ROOT/"Spec/atlas_instruction_overlay_v1.md").read_bytes()
    for name in ("editor-basic-test.png","desktop.png","writer.png","writer.pdf"):
        files["Handbuch/SDK13-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.13 / Runtime 0.19
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

SCHNELLSTART:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.19.html öffnen.
2. Start: APPS13.IMG und ATLAS.FNT werden automatisch geladen.
3. NEW WELT.BAS eingeben, im Bildschirm schreiben:
      PRINT "Hello World"
      EXIT 0
4. Unter dem Bildschirm "BASIC testen" anklicken.
   Erwartet: Hello World und BASIC OK 0. Kein Compiler, kein Export,
   kein Remount nötig. Der Editor bleibt geöffnet und unverändert.
   Für dauerhafte Dateien weiterhin "Quelltext exportieren" oder
   "Abbild-Kopie herunterladen". Die Testkopie wird nicht gespeichert.
5. OPEN ARRAY.BAS oder OPEN STRINGS.BAS: Quelltext ansehen, ändern,
   direkt testen. Alternativ in der Konsole BASIC ARRAY.BAS
   (Summe 55) bzw. BASIC STRINGS.BAS (Hello World, Atlas16, 11, 42,
   BASIC OK 7). ARRERR.BAS und STRERR.BAS zeigen Fehler 10 / 4.
6. DESKTOP: Editor, Writer, Calc anklicken. ESC kehrt zum Desktop
   zurück, Terminal zur Textkonsole. Pfeil hoch/runter: History.
7. Writer Sans/Mono/Serif direkt im GUI wählen; A4-PDF exportieren.
   ATLAS.FNT standardmäßig, WRITER.CONF weiterhin geplant.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf (15 Seiten, Kapitel 11–14:
Arrays, Stringvariablen, LEN, direkte Tests, native Grammatik).
Handbuch/Atlas16-Lehrbuch.pdf: aktualisiertes technisches Systembuch.
TESTCHECKLISTE.md: aktuelle Tests zuerst, ältere Stände im Anhang.
SDK0.11 bleibt die getrennte flache Hardwarebasis. SDK0.13 ist
ausschließlich Emulatorvorschau, Hardware-ROM-Banken, reale SD-
Schreibzugriffe und physische Abnahme sind offen.

--- Bedienung aus SDK0.12 (weiterhin gültig, Dateinamen aktualisiert) ---
"""
    notes="""# SDK 0.13 – selbst programmieren und direkt testen

PC-Emulator, keine FPGA-Datei. Neue native BASIC-Funktionen: DIM A(n)
mit 1–32 Elementen je Array (Index 0..n-1), A(Index)=Ausdruck und
A(Index) als Ausdruck, A$="Text", B$=A$, PRINT A$, LEN(A$).
Stringwerte sind unveränderliche Literal-Referenzen; kein INPUT,
keine dynamische Verkettung, keine native APP-Kompilierung.

## Aktuelle Testliste

1. Neue HTML öffnen, Start -> DIR ohne manuelles MOUNT.
2. NEW WELT.BAS; PRINT "Hello World" / EXIT 0. BASIC testen.
   Ausgabe Hello World und BASIC OK 0; Puffer/Cursor bleiben erhalten.
   Ändere 0 in 42, erneut testen. F1, wieder testen; GUI bleibt offen.
   Bei Bedarf Test abbrechen. Für Python/Writer ist die Taste gesperrt.
3. OPEN ARRAY.BAS, BASIC testen: 0,1,4,9,16,25, Sum: 55, BASIC OK 55.
   OPEN STRINGS.BAS: Hello World, Atlas16, 11, 42, BASIC OK 7.
   Änderungen nur im Puffer, bis ausdrücklich exportiert wird.
4. In der Konsole BASIC ARRERR.BAS -> BASIC ERROR 10 LINE 3;
   BASIC STRERR.BAS -> BASIC ERROR 4 LINE 3; kein Teilergebnis.
5. OPEN STRINGS.BAS; LEN als eingebautes Wort hervorgehoben.
   Textausgabe, F1 Grafik, Pfeile, automatische Einrückung prüfen.
6. DESKTOP -> Editor/Writer/Calc; ESC zurück; Terminal -> Text.
   VERSION, HELP, Pfeil ↑/↓: letzte acht Befehle editierbar.
7. Writer WOPEN LETTER.TXT. Schrift im Menü wechseln: Sans, Mono, Serif.
   Text und Cursor bleiben; A4-PDF, Quelltext und Abbild-Kopie laden.
8. ATLAS.CONF mit AUTO_MOUNT=0 wählen, neu Start, manuell MOUNT.
   Ungültiger Pfad bleibt ohne Zugriff und ohne Änderung.
9. Quelltext und Abbild-Kopie explizit speichern; neue IMG laden;
   BASIC DATEI.BAS und OPEN DATEI.BAS prüfen.
10. Monitor: PUT @EXIT, PUT 0;JMP, LABEL EXIT, LIST 0, exportiere
    .hack. Erwartet: @2 und 0;JMP. CLR leeren, wenn gewünscht.

## Fehlerprotokoll
Für jede Abweichung: Nummer, verwendete HTML-Datei und IMG, Befehl,
Soll/Ist, optional Bildschirmfoto. Die PC-Testliste ist unabhängig von
der noch ausstehenden echten DE10-Nano-Abnahme. Kein Flashen.
"""
    files["START-HIER.txt"]=(start+files["START-HIER.txt"].decode().replace("APPS12","APPS13").replace("Atlas16-Desktop-Runtime-0.18.html","Atlas16-Desktop-Runtime-0.19.html")).encode()
    files["WAS-IST-NEU-0.13.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=notes.encode()+b"\n---\n\n"+files["TESTCHECKLISTE.md"]
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.13/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.13/"+k)==v
    print(f"PASS SDK0.13 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
