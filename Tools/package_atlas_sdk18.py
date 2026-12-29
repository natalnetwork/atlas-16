"""Reproducible PC-only SDK 0.18 from pinned SDK 0.17 and tested guest."""
import argparse,hashlib,zipfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
from atlas_instruction_image import verify_image
SDK17_SHA="44435edf1625e5df83e8434b31babe4bcc3bc078ec988d235a1bd179bc012e78"
PIN="bebbf8d6b162ec027ebb1bb9c84e7f3754de160bd18775f9d8ae8ee8fd069bc5"
DISK_PIN="5eb7addfd786d17c4ce782365759f0710c006f729a44d29563575234f2d12088"
def sha(b):return hashlib.sha256(b).hexdigest()

def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK17_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        prefix="Atlas-Native-App-SDK-0.17/"
        for i in z.infolist():
            assert i.filename.startswith(prefix)
            name=i.filename[len(prefix):]
            if name in {"SHA256SUMS.txt","APPS17.IMG","Atlas16-Desktop-Runtime-0.23.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS18.IMG").read_bytes()
    report=json.loads((candidate/"partition.json").read_text())
    assert all(report[k] for k in ("native_basic_arrays","native_basic_strings","native_basic_slices","native_basic_string_compare","native_basic_input","native_basic_input_prompt","native_basic_mod","editor_test"))
    assert report["published_pages"]==3 and report["physical_access_allowed"] is False
    assert sha(img)==report["sdk_disk_sha256"]==DISK_PIN
    verify_image((candidate/"instruction_store.rom16le").read_bytes(),json.loads((candidate/"manifest.json").read_text()),PIN)
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS18.IMG"]=img
    runtime=(candidate/"Overlay-Candidate.html").read_bytes()
    assert b"SDK 0.18 banked emulator preview" in runtime and b"APPS18.IMG" in runtime
    files["Atlas16-Desktop-Runtime-0.24.html"]=runtime
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS18.IMG\nAUTO_MOUNT=1\n"
    for name in ("MOD.BAS","MODERR.BAS"):
        files["examples/"+name]=resources[name]
        assert resources[name]==(ROOT/"Software/sdk"/name).read_bytes()
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        assert files[name]==resources[name]
    files["atlas_edit_languages.json"]=(ROOT/"Software/apps/atlas_edit_languages_sdk18.json").read_bytes()
    for name in ("BASIC.ASP","L1.ASP"):files["editor-setup/"+name]=resources[name]
    files["Handbuch/Atlas16-Lehrbuch.pdf"]=(ROOT/"Doc/Atlas16-Lehrbuch.pdf").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.md"]=(ROOT/"Doc/AtlasBASIC-Programmierhandbuch-SDK18.md").read_bytes()
    files["Handbuch/AtlasBASIC-Programmierhandbuch.pdf"]=(candidate/"AtlasBASIC-Programmierhandbuch.pdf").read_bytes()
    files["Handbuch/atlas_basic_native_mod_v1.md"]=(ROOT/"Spec/atlas_basic_native_mod_v1.md").read_bytes()
    for name in ("editor-basic-test.png","editor-slices-test.png","editor-compare-test.png","editor-input-prompt.png","editor-input-test.png","editor-prompt-test.png","editor-mod-test.png","desktop.png","writer.png","writer.pdf"):
        files["Handbuch/SDK18-"+name]=(candidate/name).read_bytes()
    start="""ATLAS16 — Native App SDK 0.18 / Runtime 0.24
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

SCHNELLSTART:
1. ZIP neu entpacken; Atlas16-Desktop-Runtime-0.24.html öffnen.
2. Start: APPS18.IMG und ATLAS.FNT werden automatisch geladen.
3. NEW WELT.BAS eingeben, im Bildschirm schreiben:
      PRINT "Hello World"
      EXIT 0
4. Unter dem Bildschirm "BASIC testen" anklicken.
   Erwartet: Hello World und BASIC OK 0. Kein Compiler, kein Export,
   kein Remount nötig. Der Editor bleibt geöffnet und unverändert.
5. Esc; OPEN MOD.BAS -> BASIC testen. Erwartet: 1, -1, 1, 4, 6,
   BASIC OK 42. MOD ist vorzeichenbehaftete Restberechnung.
   OPEN PROMPT.BAS -> BASIC testen. First value ? A: 20,
   He said "yes" ? B: 22. Erwartet: 20, 22 und BASIC OK 42.
   OPEN INPUT.BAS -> BASIC testen. Eingabe 20, Enter, 22,
   Enter. Erwartet: Before, 20, 22 und BASIC OK 42.
   Ungültige Eingaben werden erneut abgefragt. F1 im Editor wechselt
   TEXT/GUI. Der normale Konsolenbefehl BASIC INPUT.BAS funktioniert
   ebenfalls; dann in den Bildschirm klicken und Zahlen eingeben.
6. OPEN CMP.BAS -> BASIC testen: Same, Case, Quote, Order,
   Loop und BASIC OK 15. OPEN SLICE.BAS: Atlas, 16, tla, 65, 5,
   "b", BASIC OK 65. ASC, LEFT$, RIGHT$, MID$ bereits nativ.
7. Esc; DESKTOP -> Editor/Writer/Calc. Esc zurück; Terminal -> Text.
   Pfeil hoch/runter: Befehlshistorie. Writer Sans/Mono/Serif auswählen.
8. Dauerhaft speichern: "Quelltext exportieren" oder
   "Abbild-Kopie herunterladen". Das Original bleibt unverändert.

HANDBUCH UND TESTS
Handbuch/AtlasBASIC-Programmierhandbuch.pdf: aktuelle Syntax und INPUT.
Handbuch/Atlas16-Lehrbuch.pdf: aktuelles technisches Systembuch.
TESTCHECKLISTE.md: aktuelle zusammenhängende Testliste mit Soll/Ist.
SDK0.11 bleibt die getrennte flache Hardwarebasis. SDK0.18 ist
ausschließlich Emulatorvorschau. Physischer FPGA-Fit, HPS-Bridge/CDC
und Boardtest bleiben offen. Keine neue Hardware-Programmierdatei.
"""
    notes="""# SDK 0.18 – zusammenhängende Testcheckliste

Nur in einem neu entpackten PC-Verzeichnis starten. Kein FPGA-Flash.

1. Atlas16-Desktop-Runtime-0.24.html öffnen, Start -> DIR ohne manuelles
   MOUNT. APPS18.IMG und ATLAS.FNT sollen automatisch aktiv sein.
2. NEW WELT.BAS; PRINT "Hello World" / EXIT 0. BASIC testen.
   Ausgabe Hello World und BASIC OK 0, Quelltext und Cursor unverändert.
   Wert auf 42 ändern, erneut testen. F1, wieder testen; GUI bleibt offen.
   Bei Bedarf Test abbrechen; in Python und Writer ist die Taste gesperrt.
3. OPEN INPUT.BAS -> BASIC testen; ? A: erwartet. 32768 eingeben,
   Enter: erneut ? A:, kein Wert übernommen. 20 und 22 eingeben.
   Erwartet: Before / 20 / 22 / BASIC OK 42, unveränderter Editor.
   F1, erneut testen, -32768 und 32767 -> BASIC OK -1.
   Programm abbrechen (Esc) bei ? A: -> BASIC ERROR 11 LINE 2,
   "Before" darf nicht veröffentlicht werden.
4. Esc; BASIC INPUT.BAS in der Konsole, Bildschirm anklicken.
   1234567 und Enter -> erneute Eingabe. 21, Rücktaste, 0,
   Enter, dann 22, Enter -> BASIC OK 42. Eine Zahl ist auf
   -32768..32767 und sechs Zeichen einschließlich Vorzeichen begrenzt.
   BASIC INERR.BAS, Wert 1 -> BASIC ERROR 8 LINE 3; "Withheld"
   darf nicht erscheinen. Nur Prompt und Echo sind sofort sichtbar.
5. OPEN CMP.BAS -> Same, Case, Quote, Order, Loop, BASIC OK 15;
   in TEXT und GUI prüfen. OPEN CMPERR.BAS -> Fehler 2 Zeile 3,
   "Withheld" darf nicht erscheinen. Alle sechs Stringvergleiche.
6. OPEN SLICE.BAS -> Atlas, 16, tla, 65, 5, "b", BASIC OK 65.
   ASC, LEFT$, RIGHT$, MID$ und INPUT sind hervorgehoben.
   OPEN SLERR.BAS -> Fehler 10 Zeile 3 ohne Teilausgabe.
7. OPEN ARRAY.BAS -> 0,1,4,9,16,25, Sum: 55, BASIC OK 55.
   OPEN STRINGS.BAS -> Hello World, Atlas16, 11, 42, BASIC OK 7.
   BASIC ARRERR.BAS -> Fehler 10 Zeile 3; STRERR.BAS -> Fehler 4.
8. DESKTOP -> Editor/Writer/Calc anklicken. ESC zurück; Terminal -> Text.
   VERSION, HELP, Pfeil ↑/↓: letzte acht Befehle editierbar.
9. Writer WOPEN LETTER.TXT. Im Menü Sans, Mono, Serif wechseln.
   Text/Cursor bleiben erhalten; A4-PDF, Quelltext und Abbild-Kopie speichern.
   ATLAS.FNT default; dauerhafte WRITER.CONF weiterhin geplant.
10. ATLAS.CONF mit AUTO_MOUNT=0 wählen, neu Start, manuell MOUNT.
    Ungültiger Pfad bleibt ohne Zugriff und ohne Änderung.
11. Quelltext und Abbild-Kopie explizit speichern; neue IMG laden;
    BASIC DATEI.BAS und OPEN DATEI.BAS prüfen.
12. OPEN PROMPT.BAS -> BASIC testen: vollständige eigene Beschriftung,
    bei 32768 wird sie wiederholt; 20 und22 -> BASIC OK 42.
    F1 und erneut testen; PRMERR.BAS -> Fehler 2 Zeile 2.
13. OPEN MOD.BAS -> BASIC testen: 1, -1, 1, 4, 6, BASIC OK 42.
    F1, erneut testen. OPEN MODERR.BAS -> BASIC ERROR 8 LINE 2,
    Withheld darf nicht veröffentlicht werden. MOD ist hervorgehoben.
14. Monitor: PUT @EXIT, PUT 0;JMP, LABEL EXIT, LIST 0, .hack exportieren.
    Erwartet: @2 und 0;JMP. CLR leeren, wenn gewünscht.

## Fehlerprotokoll
Nummer, verwendete HTML-Datei und IMG, Befehl, Soll/Ist, optional Foto.
PC-Testliste unabhängig von der noch ausstehenden echten DE10-Nano-Abnahme.
SDK18 liefert kein SOF/RBF; keine Änderung an der bisherigen Hardware.

## Technische Belege
799 tatsächliche CPU-/Overlay-RTL-BASIC-Regressionsprogramme; 12.105.416
native Instruktionsabschlüsse. 277 native Dezimaltests, isolierte echte
CPU-RTL Eingabeprüfung, 57.899.175 fokussierte Prüfungen des
logischen TEXT-Tops mit ATO1 und tatsächlicher Chromium-Test.
Der vorherige SDK16-Gesamt-RTL-Test bestand 82.435.934 Prüfungen. Die Quelltextsprache
kennt Zahlen, Variablen, Schleifen, Arrays, immutable Stringwerte,
Slices, Stringbedingungen, signed MOD und numerisches INPUT mit optionaler
statischer Beschriftung. String-INPUT, dynamische
Verkettung und native APP-Kompilierung sind weiterhin offen. PC-Compiler
für ATX3-Apps sind davon getrennt. Keine physische FPGA-Freigabe.
"""
    files["Handbuch/SDK17-START-HIER.txt"]=files["START-HIER.txt"]
    files["Handbuch/SDK17-Testcheckliste.md"]=files["TESTCHECKLISTE.md"]
    files["START-HIER.txt"]=start.encode()
    files["WAS-IST-NEU-0.18.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=notes.encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.18/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.18/"+k)==v
    print(f"PASS SDK0.18 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
