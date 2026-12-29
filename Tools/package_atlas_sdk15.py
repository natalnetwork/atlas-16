"""Reproducible PC-only SDK 0.15 from pinned SDK 0.14 and tested guest."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
from atlas_instruction_image import verify_image
SDK14_SHA="34bc2898a0b1af768312f7e722268a38626476c1920079192638033db8effa2b"
PIN="e32419f14192efee0aa0c60cb2241cbf0f21d90750bb5bb7a9c2e0c5f516d789"
def sha(b):return hashlib.sha256(b).hexdigest()

def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK14_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.14/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            if name in {"SHA256SUMS.txt","APPS14.IMG","Atlas16-Desktop-Runtime-0.20.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS15.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert all(report[k] for k in ("native_basic_arrays","native_basic_strings","native_basic_slices","native_basic_string_compare","editor_test"))
    assert report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]
    verify_image((candidate/"instruction_store.rom16le").read_bytes(),json.loads((candidate/"manifest.json").read_text()),PIN)
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS15.IMG"]=img
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    assert b"SDK 0.15 banked emulator preview" in runtime and b"APPS15.IMG" in runtime
    files["Atlas16-Desktop-Runtime-0.21.html"]=runtime
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS15.IMG\nAUTO_MOUNT=1\n"
    for name in ("CMP.BAS","CMPERR.BAS"):
        files["examples/"+name]=resources[name]
        assert resources[name]==(ROOT/"Software/sdk"/name).read_bytes()
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        assert files[name]==resources[name]
    for name in ("BASIC.ASP","L1.ASP"):
        assert files["editor-setup/"+name]==resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK15.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_native_string_compare_v1.md"]=(ROOT/"Spec/atlas_basic_native_string_compare_v1.md").read_bytes()
    for name in ("editor-basic-test.png","editor-slices-test.png","editor-compare-test.png","desktop.png","writer.png","writer.pdf"):
        files["Handbuch/SDK15-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.15 / Runtime 0.21
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

SCHNELLSTART:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.21.html öffnen.
2. Start: APPS15.IMG und ATLAS.FNT werden automatisch geladen.
3. NEW WELT.BAS eingeben, im Bildschirm schreiben:
      PRINT "Hello World"
      EXIT 0
4. Unter dem Bildschirm "BASIC testen" anklicken.
   Erwartet: Hello World und BASIC OK 0. Kein Compiler, kein Export,
   kein Remount nötig. Der Editor bleibt geöffnet und unverändert.
5. Esc; OPEN SLICE.BAS -> BASIC testen. Erwartet: Atlas, 16, tla,
   65, 5, "b" und BASIC OK 65. ASC, LEFT$, RIGHT$, MID$ sind nativ.
6. Esc; OPEN CMP.BAS -> BASIC testen: Same, Case, Quote, Order,
   Loop und BASIC OK 15. IF und WHILE vergleichen jetzt auch
   Stringvariablen und Literale. F1 wechselt TEXT/GUI.
7. OPEN CMPERR.BAS -> BASIC testen: BASIC ERROR 2 LINE 3.
   "Withheld" darf nicht ausgegeben werden.
8. Esc; DESKTOP -> Editor/Writer/Calc. Esc zurück; Terminal -> Text.
   Pfeil hoch/runter: Befehlshistorie. Writer Sans/Mono/Serif auswählen.
9. Dauerhaft speichern: "Quelltext exportieren" oder
   "Abbild-Kopie herunterladen". Das Original bleibt unverändert.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf (18 Seiten, Kapitel 17 neu).
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
TESTCHECKLISTE.md: aktuelle zusammenhängende Testliste mit Soll/Ist.
SDK0.11 bleibt die getrennte flache Hardwarebasis. SDK0.15 ist
ausschließlich Emulatorvorschau. Die bankgeschaltete native RTL,
der logische HPS-DDR-Pfad, ROM-Loader/Schutz und GUI/PCM sind logisch
geprüft, der physische FPGA-Fit, HPS-Bridge/CDC und Boardtest nicht.
Keine neue Hardware-Programmierdatei.
"""
    notes="""# SDK 0.15 – zusammenhängende Testcheckliste

Nur in einem neu entpackten PC-Verzeichnis starten. Kein FPGA-Flash.

1. Atlas16-Desktop-Runtime-0.21.html öffnen, Start -> DIR ohne manuelles
   MOUNT. APPS15.IMG und ATLAS.FNT sollen automatisch aktiv sein.
2. NEW WELT.BAS; PRINT "Hello World" / EXIT 0. BASIC testen.
   Ausgabe Hello World und BASIC OK 0, Quelltext und Cursor unverändert.
   Wert auf 42 ändern, erneut testen. F1, wieder testen; GUI bleibt offen.
   Bei Bedarf Test abbrechen; in Python und Writer ist die Taste gesperrt.
3. OPEN CMP.BAS, BASIC testen: Same, Case, Quote, Order, Loop,
   BASIC OK 15. IF/WHILE, = <> < <= > >= für Stringvariable oder Literal.
   F1 in Grafik, erneut testen; Quelltext und Modus bleiben unverändert.
   Esc; BASIC CMP.BAS in der Konsole -> gleiche Ausgabe.
4. OPEN CMPERR.BAS -> BASIC testen -> BASIC ERROR 2 LINE 3.
   "Withheld" darf nicht im Transcript erscheinen. Gemischte Typen
   (A$=1) oder nackte String-Wahrheitswerte sind nicht erlaubt.
5. OPEN SLICE.BAS, BASIC testen: Atlas, 16, tla, 65, 5, "b", BASIC OK 65.
   LEFT$, RIGHT$, MID$, ASC werden als eingebaute Wörter hervorgehoben.
   MID$ zählt Zeichen ab 1, Arrays zählen ab 0; Bereichsfehler sind exakt.
   OPEN SLERR.BAS -> Fehler 10 Zeile 3 ohne Teilausgabe.
6. OPEN ARRAY.BAS -> 0,1,4,9,16,25, Sum: 55, BASIC OK 55.
   OPEN STRINGS.BAS -> Hello World, Atlas16, 11, 42, BASIC OK 7.
   BASIC ARRERR.BAS -> Fehler 10 Zeile 3; STRERR.BAS -> Fehler 4.
7. DESKTOP -> Editor/Writer/Calc anklicken. ESC zurück; Terminal -> Text.
   VERSION, HELP, Pfeil ↑/↓: letzte acht Befehle editierbar.
8. Writer WOPEN LETTER.TXT. Im Menü Sans, Mono, Serif wechseln.
   Text/Cursor bleiben erhalten; A4-PDF, Quelltext und Abbild-Kopie speichern.
   ATLAS.FNT default; dauerhafte WRITER.CONF weiterhin geplant.
9. ATLAS.CONF mit AUTO_MOUNT=0 wählen, neu Start, manuell MOUNT.
   Ungültiger Pfad bleibt ohne Zugriff und ohne Änderung.
10. Quelltext und Abbild-Kopie explizit speichern; neue IMG laden;
    BASIC DATEI.BAS und OPEN DATEI.BAS prüfen.
11. Monitor: PUT @EXIT, PUT 0;JMP, LABEL EXIT, LIST 0, .hack exportieren.
    Erwartet: @2 und 0;JMP. CLR leeren, wenn gewünscht.

## Fehlerprotokoll
Nummer, verwendete HTML-Datei und IMG, Befehl, Soll/Ist, optional Foto.
PC-Testliste unabhängig von der noch ausstehenden echten DE10-Nano-Abnahme.
SDK15 liefert kein SOF/RBF; keine Änderung an der bisherigen Hardware.

## Technische Belege
647 tatsächliche CPU-/Overlay-RTL-BASIC-Programme; 11.124.961 native
Instruktionsabschlüsse. Die neue native BASIC-Sprache kennt Zahlen,
Variablen, Schleifen, Arrays, immutable Stringwerte, Slices und
Stringbedingungen. Interaktive INPUT-Anweisung, Verkettung und
native APP-Kompilierung sind weiterhin offen. Die PC-Compiler für
ATX3-Apps sind davon getrennt. Dies ist keine physische FPGA-Freigabe.
"""
    files["Handbuch/SDK14-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK14-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.15.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=notes.encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.15/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.15/"+k)==v
    print(f"PASS SDK0.15 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
