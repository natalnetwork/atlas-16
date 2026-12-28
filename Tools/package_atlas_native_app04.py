"""Consolidated offline native-app SDK, no FPGA programming file."""
import argparse,hashlib,zipfile,tempfile,sys,json
from pathlib import Path
from package_atlas_basic_app03 import package as base_package
from build_atlas_app_disk import build,files
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def package(output,font,license_file,book):
    data={}
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"sdk03.zip",book)
        with zipfile.ZipFile(p/"sdk03.zip") as z:
            for n in z.namelist():
                key=n.split("/",1)[1]
                if key not in ("START-HIER.txt","TESTCHECKLISTE.md","SHA256SUMS.txt"):
                    data[key]=z.read(n)
        disk=build(font);(p/"APPS04.IMG").write_bytes(disk)
        runtime(font,p/"Atlas16-Native-App-Runtime-0.10.html",p/"APPS04.IMG",license_file,True)
        data["Atlas16-Native-App-Runtime-0.10.html"]=(p/"Atlas16-Native-App-Runtime-0.10.html").read_bytes()
        data["APPS04.IMG"]=disk
        for n,b in files(font).items():data["programs/"+n]=b
        data["ATLAS.FNT"]=files(font)["ATLAS.FNT"]
    for n in ("atlas_python.py","atlas_c.py","atlas_jack.py","atlasos.h","atlasos_graphics_draft.h","requirements-c.txt"):
        data["sdk/"+n]=(ROOT/"Software/sdk"/n).read_bytes()
    data["sdk/atlasfs.py"]=(ROOT/"Software/tools/atlasfs.py").read_bytes()
    for stem in ("HELLO","LOOPDEMO","NUMDEMO"):
        for ext in (".BAS",".py",".c",".jack"):
            n=stem+ext;data["examples/"+n]=(ROOT/"Software/sdk"/n).read_bytes()
    for n in ("atlas_atx3_banked_profile.md","atlas_atx3_gui_candidate.md","atlas_languages_02.md"):
        data["Handbuch/"+n]=(ROOT/"Spec"/n).read_bytes()
    for n in ("atlas_atx3_gui_font.py","atlas_graphics_font.py"):
        data["font-tools/"+n]=(ROOT/"Tools"/n).read_bytes()
    data["FONT-LICENSE.txt"]=Path(license_file).read_bytes()
    data["FONT-HERKUNFT.txt"]=(f"AFN1 aus lokaler Schrift {Path(font).name}, SHA256 {hashlib.sha256(Path(font).read_bytes()).hexdigest()}\n"
      "GNU FreeFont, https://savannah.gnu.org/projects/freefont/\n"
      "Die verwendeten Glyphenmasken stammen aus FreeSans Regular, 14 Pixel.\n"
      "Quellfont-Herkunft: Debian-Paket fonts-freefont-ttf_20120503-10_all.deb.\n"
      "Lizenzhinweise in FONT-LICENSE.txt; GPL-3-Text unter https://www.gnu.org/licenses/gpl-3.0.txt.\n"
      "Mit dem lokalen Quellfont und Pillow/fontTools kann die Datei reproduziert werden:\n"
      "  python3 font-tools/atlas_atx3_gui_font.py /pfad/FreeSans.ttf NEUFONT.FNT\n"
      "Die Schriftdatei selbst wird nicht mitgeliefert.\n").encode()
    data["START-HIER.txt"]="""ATLAS16 — Native App SDK 0.4 / Runtime 0.10 (PC)

1. ZIP in ein neues Verzeichnis entpacken. Keine alte Installation überschreiben.
2. Atlas16-Native-App-Runtime-0.10.html im Browser öffnen; Start drücken.
   APPS04.IMG ist bereits eingebaut. Kein manuelles Einlegen erforderlich.
3. Nacheinander MOUNT, FONT ATLAS.FNT, RUNGUI COUNTER.ATX eingeben
   (jeweils Tippen & Enter; auf die nächste Bereitschaft warten).
4. Mit der Maus + / - klicken. F1 wechselt TEXT/GUI, die Zahl bleibt erhalten.
   Escape schließt die Anwendung. RUN EDIT.ATX öffnet AtlasEdit; F1 wählt GUI.
   Bei Up/Down etc. den Bildschirm fokussieren. Vollbild ist optional.
5. TESTCHECKLISTE.md enthält alle Tests und das Fehlerprotokoll.
6. Als Programmiereditor AtlasEdit-Programming-Preview.html öffnen.
   Syntaxfarben und Einrückung stehen in atlas_edit_languages.json.
   Quelle auf den PC exportieren und mit dem BASIC-Crosscompiler übersetzen:
      python3 sdk/atlas_basic.py --app examples/COUNTER.BAS MEINPROG.ATX3
   Windows: py -3 statt python3. Python 3.10+; keine Zusatzpakete für BASIC.
   Ein eigenes, unveränderliches AtlasFS-Abbild anlegen:
      python3 sdk/atlasfs.py pack MEIN.IMG MEINPROG.ATX=MEINPROG.ATX3 ATLAS.FNT=ATLAS.FNT
   MEIN.IMG im Native App Runtime wählen, Start, MOUNT, FONT ATLAS.FNT,
   RUNGUI MEINPROG.ATX (BOTH/GUI) oder RUN MEINPROG.ATX (TEXT).
   APPS04 laden setzt das mitgelieferte Abbild wieder ein.

Wichtig: Die neue Runtime führt die tatsächliche, verknüpfte Gast-ROM
einschließlich der nativen GUI-Widgets und Eingabe aus. Die Hardware ist
ein funktionales PC-Gerätemodell, keine DE10-Nano-Abnahme. Kein SOF/RBF
in diesem Paket, nichts auf den FPGA flashen. Audio/Netz/SD-Schreiben
und FPGA-Timing sind nicht modelliert. Die separate Programmiereditor-
Vorschau enthält hostseitige Syntax- und Einrückhilfe; BASIC ist ein
vollständig spezifizierter, aber bewusst begrenzter 0.3-Dialekt mit
PC-Crosscompiler, kein nativer Interpreter und kein volles GFA BASIC.
Die Handbuchabschnitte 17.10 und 17.11 erläutern beides.

Tests erst durchführen, wenn es zeitlich passt. Die Testliste ist
kumulativ, bereits bestandene Hardwaretests müssen nicht wiederholt
werden. Nur die tatsächlich beobachteten Abweichungen notieren.
""".encode("utf-8")
    data["TESTCHECKLISTE.md"]="""# Atlas16 Native App SDK 0.4 — konsolidierte Testliste

Datum / PC / Browser / Paketversion: ____________________

**PC-Tests** zuerst. Keine neue Hardware-Konfiguration in dieser ZIP,
kein automatisches Flashen, kein schreibender SD- oder DDR-Test.
Native ROM im PC-Gerätemodell ≠ Hardwareabnahme.

## A. Native OS-Runtime 0.10 (Atlas16-Native-App-Runtime-0.10.html)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| A1 | ZIP entpacken, Start-HIER lesen, Prüfsummen prüfen | alle Dateien intakt | |
| A2 | HTML lokal öffnen, Start | ATLAS16, gelb/blauer Text, ATLAS> | |
| A3 | MOUNT, DIR | MOUNT OK, EDIT.ATX, COUNTER.ATX, ATLAS.FNT usw. | |
| A4 | FONT ATLAS.FNT | FONT LOADED | |
| A5 | RUNGUI COUNTER.ATX, zweimal +, einmal - | echtes GUI, Wert 1 | |
| A6 | F1, +, F1 | TEXT und GUI zeigen denselben Wert 2 | |
| A7 | Maus-Drag von + nach - und loslassen | keine Aktion, Wert bleibt 2 | |
| A8 | Esc | APP CLOSED, altes Konsolenbild und Prompt | |
| A9 | RUN EDIT.ATX; A, Enter, B; Links, Delete | Text und Caret plausibel (B gelöscht) | |
| A10 | F1, Home- und End-Button, weitere Buchstaben, F1 | derselbe Text in beiden Modi | |
| A11 | Esc, RUN LOOPDEMO.ATX | 12345, RUN OK 0x002A | |
| A12 | RUN NUMDEMO.ATX, RUN JACK.ATX | -32768/32768 bzw. 12345, jeweils 0x002A | |
| A13 | DESKTOP, Maus bewegen, Disk, X oder Esc | Cursor, Disk-Ereignis, Rückkehr TEXT | |
| A14 | Vollbild ein/aus | 1280×720 Ausgabe, lesbare Schrift, kein Fokusverlust | |
| A15 | BEEP | SOUND TEST DONE als Gaststatus, **kein Audio** im PC-Modell | |
| A16 | CLR, PUTHEX 002A, LIST 0, .hack exportieren | 002A, gültige .hack-Datei; PUTHEX 8000 abgelehnt | |
| A17 | RUN ARITH.ATX, F1 | Werte -32768, 65535, 5, -5, 1, 10; TEXT-only bleibt TEXT | |
| A18 | RUNGUI BUFFER.ATX, Z, F1 | AZCD in beiden Modi | |

Bei jeder Eingabe auf ATLAS> bzw. „App bereit“ im Status warten; den
Canvas für Tasten fokussieren. F1 und ESC sind Gast-Tasten. Der
Browser kann bei kompletter GUI-Neuzeichnung kurz beschäftigt sein.
Wenn F1 im Browser-Hilfe-Menü landet, erst den Canvas anklicken.
A15 ist eine logische Registerprobe, kein Test der HDMI-Audioqualität.

## B. Programmiereditor-Vorschau (AtlasEdit-Programming-Preview.html)

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| E1 | examples/COUNTER.BAS laden | BASIC-Regeln, farbige Schlüsselwörter | |
| E2 | Neue Datei .BAS, APP TEXT, DRAW TEXT, Enter | 2 Leerzeichen Einrückung | |
| E3 | LABEL, Enter; ENDDRAW, Enter | ENDDRAW automatisch ausrücken | |
| E4 | Vier Pfeiltasten, Delete, Backspace; GUI/TEXT wechseln | derselbe Text/Caret | |
| E5 | MEINPROG.BAS exportieren | PC-Datei MEINPROG.BAS | |
| E6 | Setup exportieren, Farbwert #RRGGBB ändern und zurück laden | Farbe ändert sich, Text bleibt | |
| E7 | Dateiname .PY / .C / .JACK / .ASM | passende Syntaxprofile | |

Die Syntax- und Einrückhilfe ist in dieser Vorschau hostseitig;
der native OS-Editor bearbeitet Text, noch ohne Datei-Schreibdienst
und Syntaxhilfe.

## C. Eigene BASIC-App (PC-Crosscompiler)

Neue Datei MEINPROG.BAS in entpacktem Hauptordner:

```basic
APP BOTH
DRAW TEXT
  LABEL 0, 0, "Hallo Atlas16"
ENDDRAW
DRAW GUI
  LABEL 12, 12, "Hallo Atlas16"
ENDDRAW
```

```bash
python3 sdk/atlas_basic.py --app MEINPROG.BAS MEINPROG.ATX3
python3 sdk/atlasfs.py pack MEIN.IMG MEINPROG.ATX=MEINPROG.ATX3 ATLAS.FNT=ATLAS.FNT
```

Unter Windows py -3 statt python3. Die Ausgabe-Dateien dürfen noch
nicht existieren.

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| K1 | PC-Compilerbefehl ausführen | neue ATX3-Datei | |
| K2 | MEIN.IMG packen, im Native App Runtime öffnen, Start, MOUNT, FONT ATLAS.FNT | FONT LOADED | |
| K3 | RUNGUI MEINPROG.ATX, F1, Esc | Hallo Atlas16 in GUI und TEXT; Prompt zurück | |
| K4 | Compiler erneut mit existierender Ausgabe starten | Fehler, alte Datei unverändert | |
| K5 | Syntaxfehler in anderer Quellkopie | Diagnose, kein Output | |

Optional: bisherige PC-Crosscompiler für AtlasPython, Atlas C, Jack
mit examples/LOOPDEMO.py/.c/.jack:
python3 sdk/atlas_python.py examples/LOOPDEMO.py PY.ATX
python3 -m pip install -r sdk/requirements-c.txt
python3 sdk/atlas_c.py examples/LOOPDEMO.c C.ATX
python3 sdk/atlas_jack.py examples/LOOPDEMO.jack JACKNEW.ATX
Diese Sprachen erzeugen ATX2, nicht das neue interaktive GUI-ATX3.
Installation nur für den C-Compiler nötig; vorhandene Programme sind
bereits im Abbild enthalten. Kein Internetzugriff durch die Runtime.

## D. Echte FPGA-Abnahme (separat; in dieser ZIP noch nicht freigegeben)

Bekannte frühere physische Befunde: HPS-DDR3 128 MiB / vier Muster
ohne Fehler; HDL/Quartus-Textstand erfolgreich programmiert bzw.
getestet; HDMI-Audio wurde gehört. Das sind keine Abnahmen dieser
31k-Wörter-ROM. Das externe XS-D-Modul bleibt verdächtig und wird
für diesen HPS-DDR-Build nicht vorausgesetzt.

| Nr. | Nach Freigabe des passenden neuen Fit-Pakets | Soll | Ist |
|---|---|---|---|
| H1 | Quartus 25.1 Lite, DE10-Nano 5CSEBA6U23I7, neuer Quellstand | 0 Fehler; positive Timingreserve, korrekte Pins | offen |
| H2 | neue passende SOF über USB-Blaster II / JTAG (temporär) | Atlas16 startet; keine Änderungen an Original-SD | offen |
| H3 | Atlas16-native 1280×720 TEXT, MODE GRAPHICS/TEXT | klares Bild, bestätigte Umschaltung | offen |
| H4 | HPS-DDR, RGB332, Blitter/Sprites und HDMI-Sound gleichzeitig | kein sichtbarer Fehler, keine FIFO/Timing-Fehler | offen |
| H5 | FONT, RUNGUI, Tastatur, Maus, F1/ESC auf echtem Gerät | wie A4–A10 | offen |
| H6 | tatsächlicher Datenaustausch SD/Netzwerk | nur freigegebene Lese-/Schreibpfade; Netzwerk noch nicht abgenommen | offen |

Keine dieser offenen Prüfungen jetzt mit alten SOFs oder ungeprüften
Images kombinieren. Die eigentliche Version 1.0 ist noch nicht freigegeben.

## Fehlerliste

| Nr. | Erwartet | Tatsächlich gesehen / Eingabe | Wiederholbar? | Screenshot / Änderungswunsch |
|---|---|---|---|---|
| | | | | |
| | | | | |

Am Ende einfach die aufgefallenen Fehler und Änderungswünsche senden.
""".encode("utf-8")
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.4/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16
            z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.4/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.4 {n} entries SHA256 {sha}")
