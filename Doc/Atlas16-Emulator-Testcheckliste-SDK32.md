# Atlas16 – Abnahmeliste für SDK 0.32

**PC-Emulator (Runtime 0.38), nicht FPGA.** Die Liste ist in kurze Praxistests und optionale Vertiefung geteilt. Nichts muss in einer Sitzung getestet werden. Die mitgelieferten Beispiele/Originalabbilder bleiben lesbar und unverändert. Neue Dateien bitte explizit exportieren oder in ein neues IMG kopieren.

## A. Erststart, Editor und Alltag

| Nr. | Aktion | Erwartet |
|---|---|---|
| A1 | ZIP in neues Verzeichnis entpacken; `Atlas16-Desktop-Runtime-0.38.html` öffnen; Start; `DIR` | `APPS32.IMG` automatisch eingebunden, `ATLAS.FNT` aktiv, keine manuelle MOUNT-Eingabe |
| A2 | `HELP`, `VERSION`, Pfeil ↑ und ↓ in der Konsole | Befehle erscheinen wieder (bis zu acht), editierbar |
| A3 | `OPEN COUNT.BAS`; Bildschirm anklicken; Cursor/Pfeile; F1; Esc | Quelldatei öffnet in AtlasEdit, Fokus/Pfeile funktionieren, F1 wechselt Darstellung |
| A4 | `NEW WELT.BAS`; Programm unten tippen | BASIC-Schlüsselwörter farbig; bei IF/FOR automatisch eingerückt, ENDIF/NEXT ausgerückt |
| A5 | `BASIC testen` klicken, im Text-/Grafikeditor wiederholen | Hello World und BASIC OK 0; Editorinhalt bleibt erhalten |
| A6 | Quelltext exportieren; IMG-Kopie unter neuem Namen und mit `WELT.BAS` speichern; Kopie laden und Start, `OPEN WELT.BAS` | Neue Datei wieder lesbar, Original-IMG bleibt unverändert |
| A7 | Esc zur Konsole, `RUN LOOPDEMO.ATX`, `RUN NUMDEMO.ATX`, `RUN JACK.ATX` | 12345; -32768/32768; 12345; jeweils RUN OK 0x002A |
| A8 | `MODE GRAPHICS`, danach `MODE TEXT` | unterstützte Videoansicht wechselt, Rückkehr zur Konsole |

```basic
PRINT "Hello World"
EXIT 0
```

Für die Einrückung zusätzlich `IF 1 THEN`, Enter, `PRINT "OK"`, Enter, `ENDIF` ausprobieren. Für Dateityperkennung `NEW TEST.PY`, `NEW TEST.C`, `NEW TEST.JACK`, `NEW TEST.ASM` verwenden. Die Editor-Profile sind in `atlas_edit_languages.json` und `editor-setup/` dokumentiert. Das native APP-Testen ist auf `.BAS` mit `APP`-Deklaration beschränkt; der Batch-Interpreter behandelt keine APP-Dateien.

## B. Desktop und Writer

| Nr. | Aktion | Erwartet |
|---|---|---|
| B1 | `DESKTOP`; Editor, Writer, Calc, Terminal über die jeweiligen Symbole öffnen | Native Launcher-Navigation; Esc zur Konsole, F1 wechselt unterstützte Ansichten |
| B2 | `WOPEN LETTER.TXT`; tippen, Cursor bewegen, Schrift über Menü Sans/Mono/Serif wechseln | Schneller lokaler Textaufbau, Cursor und Dokument bleiben beim Fontwechsel erhalten |
| B3 | Writer als Text, A4-PDF und Abbild-Kopie exportieren | Neue PC-Dateien; ATLAS.FNT standardmäßig, dauerhafte WRITER.CONF noch geplant |
| B4 | Kopie von ATLAS.CONF mit AUTO_MOUNT=0 wählen, neu Start, MOUNT; anschließend auf Standard zurückstellen | Manueller Mount nur bei deaktivierter Automatik; ungültiger Pfad verändert kein Abbild |

## C. Eigene Anwendungen, ein Quelltext für beide Modi

| Nr. | Aktion | Erwartet |
|---|---|---|
| C0 | `OPEN CASECHK.BAS`; APP testen (TEXT); Enter; F1; Backspace; großes S; Check; X; Check | yes und yeS ergeben Accepted, yeSX ergibt Type YES; F1 erhält Zustand |
| C1 | `OPEN CYCLE.BAS`; APP testen (TEXT); +; F1; Next; F1; + | 58 → 59 → 0 → 1; derselbe Zustand in beiden Darstellungen |
| C2 | `OPEN GREET.BAS`; APP testen (TEXT); X; Backspace; F1; !; Clear | Hello, AtlasX! → Hello, Atlas! → Hello, Atlas!! → Hello, ! |
| C3 | `OPEN MATCH.BAS`; Enter; F1; Backspace; kleines s; Check | YES ergibt Accepted; YEs ergibt Type YES |
| C4 | `OPEN NUMFIELD.BAS`; Enter; F1; Backspace; 5; Double | 21 → 42, 25 → 50; gemeinsame numerische Eingabe |
| C5 | `OPEN LINEEDIT.BAS`; Cursor bewegen, Zeichen einfügen, Backspace, F1 | Text und Caret konsistent; ROM-TextView in beiden Modi |
| C6 | `OPEN CYCLE.BAS`; Grenze 60 auf 10 ändern (ebenfalls N auf 8 initialisieren); erneut testen | 8 → 9 → 0; eigene APP wirklich neu kompiliert |
| C7 | ATX herunterladen; APP-Abbild-Kopie mit neuem Namen `MYCYCLE.ATX` speichern; laden und `RUN MYCYCLE.ATX` oder `RUNGUI MYCYCLE.ATX` | Kompilierter ATX3-Code läuft im Gast; keine separate HTML-App |

Nach jeder Vorschau auf „Vorschau schließen“ klicken; der ursprüngliche Editor und sein Abbild bleiben unverändert. Die Widgets sind im Gast-ROM, der APP-Quelltextcompiler ist auf dem PC (Browser/CLI). `BASIC` ist dagegen ein nativer Interpreter für Konsolenprogramme. Eine vollständige native APP-Kompilierung ist noch nicht verfügbar.

## D. Sprach- und Fehlertests (optional)

- `OPEN INPUT.BAS` → BASIC testen; 20 und 22 eingeben: BASIC OK 42. Bei 32768 wird nochmals gefragt.
- `OPEN ARRAY.BAS` → BASIC testen: 0,1,4,9,16,25, Sum: 55, BASIC OK 55.
- `OPEN SLICE.BAS` → BASIC testen: Atlas, 16, tla, 65, 5, "b", BASIC OK 65.
- `OPEN MOD.BAS` → BASIC testen: 1, -1, 1, 4, 6 und BASIC OK 42.
- `OPEN MODERR.BAS` → BASIC testen: BASIC ERROR 8 LINE 2, vorher vorbereitete Ausgabe Withheld bleibt verborgen.
- `OPEN APPBAD.BAS` → APP testen: Compilerdiagnose, keine laufende App.
- Detaillierte Einzelabnahmen für alle früheren Funktionen: `TESTCHECKLISTE-DETAIL.md`.

## E. Physische FPGA-Abnahme (separate spätere Sitzung)

Dieses ZIP enthält **keine SOF/RBF**. Es ist nicht zum Programmieren des DE10-Nano bestimmt. Für die spätere hardwareseitige M10-Abnahme wird ein getrenntes, passendes Quartus-Projekt benötigt. Dort sind Synthese/Fitter/Timing, HPS-DDR-Reservierung, 128 MiB Speicher, native HDMI-Ausgabe 720p, Tastatur/Maus, Grafik- und Audio-DMA unter Buslast, IRQs, ROM/OS, SD-/Netzwerkzugriff und Reboot getrennt zu prüfen. Simulierte System-RTL-Tests sind keine physische Freigabe. Bitte mit vorhandener Hardware nichts ändern, bis die passende Abnahmeversion bereitsteht.

## Fehlerprotokoll

Ein Eintrag pro beobachtetem Fehler genügt: `A3 | Runtime 0.38 | APPS32.IMG | Pfeil hoch im geöffneten Editor | erwartet: Cursor bewegt | tatsächlich: ...`. Falls hilfreich, Bildschirmfoto. Positive Tests können mit A1 OK, A2 OK usw. notiert werden. Für Fragen zu Syntax/Anwendungsentwicklung: `Handbuch/AtlasBASIC-Programmierhandbuch.pdf` und `Handbuch/atlas_basic_app_11_reference.md`.
