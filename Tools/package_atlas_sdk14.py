"""Reproducible PC-only SDK 0.14 from pinned SDK 0.13 and exact candidate."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
from atlas_instruction_image import verify_image
SDK13_SHA="2c22612fb8d3ef849a175a3c536803e210f899006b86fdfb692881603c6d330e"
PIN="708547e9267f6a5ff798426ad46ccbb410b3d5b368bb5d1dcd0f1de34d91f055"
def sha(b):return hashlib.sha256(b).hexdigest()

def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK13_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.13/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            if name in {"SHA256SUMS.txt","APPS13.IMG","Atlas16-Desktop-Runtime-0.19.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS14.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert all(report[k] for k in ("native_basic_arrays","native_basic_strings","native_basic_slices","editor_test"))
    assert report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]
    raw=(candidate/"instruction_store.rom16le").read_bytes()
    manifest=json.loads((candidate/"manifest.json").read_text())
    verify_image(raw,manifest,PIN)
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS14.IMG"]=img
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    assert b"SDK 0.14 banked emulator preview" in runtime and b"APPS14.IMG" in runtime
    files["Atlas16-Desktop-Runtime-0.20.html"]=runtime
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS14.IMG\nAUTO_MOUNT=1\n"
    for name in ("SLICE.BAS","SLERR.BAS"):
        files["examples/"+name]=resources[name]
        assert resources[name]==(ROOT/"Software/sdk"/name).read_bytes()
    files["atlas_edit_languages.json"]=(ROOT/"Software/apps/atlas_edit_languages_sdk14.json").read_bytes()
    for name in ("BASIC.ASP","L1.ASP"):files["editor-setup/"+name]=resources[name]
    # The pinned former PC kit is the base; unrelated tools/fonts/apps
    # remain unchanged. Current source, book, manual and actual captures replace
    # the current paths, while historical materials retain their labels.
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        assert files[name]==resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK14.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    for name in ("atlas_basic_native_slices_v1.md","atlas_instruction_overlay_v1.md","atlas_overlay_transport_v1.md","atlas_overlay_register_bridge_v1.md"):
        files["Handbuch/"+name]=(ROOT/"Spec"/name).read_bytes()
    for name in ("editor-basic-test.png","editor-slices-test.png","desktop.png","writer.png","writer.pdf"):
        files["Handbuch/SDK14-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.14 / Runtime 0.20
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

SCHNELLSTART:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.20.html öffnen.
2. Start: APPS14.IMG und ATLAS.FNT werden automatisch geladen.
3. NEW WELT.BAS eingeben, im Bildschirm schreiben:
      PRINT "Hello World"
      EXIT 0
4. Unter dem Bildschirm "BASIC testen" anklicken.
   Erwartet: Hello World und BASIC OK 0. Kein Compiler, kein Export,
   kein Remount nötig. Der Editor bleibt geöffnet und unverändert.
5. Esc; OPEN SLICE.BAS -> BASIC testen. Erwartet: Atlas, 16, tla,
   65, 5, "b" und BASIC OK 65. ASC, LEFT$, RIGHT$, MID$ sind jetzt
   native BASIC-Funktionen; F1 wechselt TEXT/GUI.
6. OPEN SLERR.BAS -> BASIC testen: BASIC ERROR 10 LINE 3.
   "Withheld" darf nicht ausgegeben werden.
7. Esc; DESKTOP -> Editor/Writer/Calc. Esc zurück; Terminal -> Text.
   Pfeil hoch/runter: Befehlshistorie. Writer Sans/Mono/Serif auswählen.
8. Dauerhaft speichern: "Quelltext exportieren" oder
   "Abbild-Kopie herunterladen". Das Original bleibt unverändert.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf (17 Seiten, neue Kapitel 15–16).
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
TESTCHECKLISTE.md: aktuelle zusammenhängende Testliste, inkl. Soll/Ist.
Die separate ältere SDK0.11 ist die flache Hardwarebasis.
SDK0.14 ist ausschließlich PC-Emulator. Die bankgeschaltete native RTL,
der logische HPS-DDR-Pfad, ROM-Loader/Schutz und GUI/PCM sind logisch
geprüft, der physische FPGA-Fit, HPS-Bridge/CDC und Boardtest nicht.
Keine neue Hardware-Programmierdatei.
"""
    notes="""# SDK 0.14 – Testcheckliste

Nur in einem neu entpackten PC-Verzeichnis starten. Kein FPGA-Flash.

1. Atlas16-Desktop-Runtime-0.20.html öffnen, Start -> DIR ohne manuelles
   MOUNT. APPS14.IMG und ATLAS.FNT sollen automatisch aktiv sein.
2. NEW WELT.BAS; PRINT "Hello World" / EXIT 0. BASIC testen.
   Ausgabe Hello World und BASIC OK 0, Quelltext und Cursor unverändert.
   Wert auf 42 ändern, erneut testen. F1, wieder testen; GUI bleibt offen.
   Bei Bedarf Test abbrechen; in Python und Writer ist die Taste gesperrt.
3. OPEN SLICE.BAS, BASIC testen: Atlas, 16, tla, 65, 5, "b", BASIC OK 65.
   LEFT$, RIGHT$, MID$, ASC werden als eingebaute Wörter hervorgehoben.
   F1 in Grafik, erneut testen; Quelltext und Modus bleiben unverändert.
   MID$ zählt Zeichen ab 1, Arrays zählen ab 0; Bereichsfehler sind exakt.
4. Esc; BASIC SLICE.BAS in der normalen Konsole -> gleiche Ausgabe.
   OPEN SLERR.BAS -> BASIC testen -> BASIC ERROR 10 LINE 3.
   "Withheld" darf nicht im Transcript erscheinen. ASC eines leeren
   Strings ist ebenfalls Fehler 10. Stringverkettung und INPUT sind offen.
5. OPEN ARRAY.BAS -> 0,1,4,9,16,25, Sum: 55, BASIC OK 55.
   OPEN STRINGS.BAS -> Hello World, Atlas16, 11, 42, BASIC OK 7.
   BASIC ARRERR.BAS -> BASIC ERROR 10 LINE 3; STRERR.BAS -> Fehler 4.
6. DESKTOP -> Editor/Writer/Calc anklicken. ESC zurück; Terminal -> Text.
   VERSION, HELP, Pfeil ↑/↓: letzte acht Befehle editierbar.
7. Writer WOPEN LETTER.TXT. Im Menü Sans, Mono, Serif wechseln.
   Text/Cursor bleiben erhalten; A4-PDF, Quelltext und Abbild-Kopie speichern.
   ATLAS.FNT default; dauerhafte WRITER.CONF weiterhin geplant.
8. ATLAS.CONF mit AUTO_MOUNT=0 wählen, neu Start, manuell MOUNT.
   Ungültiger Pfad bleibt ohne Zugriff und ohne Änderung.
9. Quelltext und Abbild-Kopie explizit speichern; neue IMG laden;
   BASIC DATEI.BAS und OPEN DATEI.BAS prüfen.
10. Monitor: PUT @EXIT, PUT 0;JMP, LABEL EXIT, LIST 0, .hack exportieren.
    Erwartet: @2 und 0;JMP. CLR leeren, wenn gewünscht.

## Fehlerprotokoll
Nummer, verwendete HTML-Datei und IMG, Befehl, Soll/Ist, optional Foto.
PC-Testliste unabhängig von der noch ausstehenden echten DE10-Nano-Abnahme.
SDK14 liefert kein SOF/RBF; keine Änderung an der bisherigen Hardware.

## Technische Belege
543 tatsächliche CPU-/Overlay-RTL-BASIC-Programme; 9.558.382 native
Instruktionsabschlüsse. Exakter SDK14-Textgast auf logischem ATO1-Top:
35.932.799 Prüfungen, inklusive nativer Schrift, Slice/ASC, Fehlerfällen,
Monitor und geschützten synthetischen DDR/Sektortransfers.
Das ist keine physische FPGA-Freigabe.
"""
    files["Handbuch/SDK13-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK13-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.14.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=notes.encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.14/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.14/"+k)==v
    print(f"PASS SDK0.14 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
