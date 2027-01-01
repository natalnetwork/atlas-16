# Geschützter nativer Desktop: Versuchsauswertung

Stand 1. Januar 2027. Die folgenden Resultate betreffen ausschließlich explizit aktivierte experimentelle ROM-Varianten und Simulationen. Unveränderte Freigabepins des Document-ROMs; keine FPGA-Programmierung, keine tatsächlichen USB-/SD-Schreibzugriffe.

## Terminal-Meldung und Rückkehr

Verilator 5.032, randomisierter Zweizustandslauf (Seed 6), exakte ROM-Variante `2f467f51871262982719a17804e30245952f9515744da46b2920400c78e63e43`: native Tastatur- und Mausereignisse, 139 RTL-Prüfungen, 20.683.241 retirierte Instruktionen. Drei vollständige 1280×720-Frames mit je 921.600 aktiven Pixeln und null fehlenden Pixeln stimmten bytegenau mit unabhängigen Sollbildern überein. Terminal öffnet eine Meldung statt TEXT-Modus, frisches Escape schließt, ursprünglicher Desktop wird wiederhergestellt. Keine TEXT-Modus-Anforderung.

* Desktop und wiederhergestellter Desktop (PPM SHA-256): `49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b`
* Terminal-Dialog: `8bd80c109b9f772219d8de0a0cedbea2beb39de43ddc1e443b4396196190ddb2`

Reproduktion: `python Tools/test_atlas_native_desktop_verilator.py --verilator-root /path/to/verilator/usr --output /tmp/atlas-terminal-6 --case terminal --seed 6`. Dies ersetzt keine Vierzustandsprüfung, Timing- oder Hardwareabnahme. Die optionale Unterdrückung des 128-Instruktions-Ringprotokolls im Icarus-Test lässt sämtliche Assertions einschließlich Prüfung auf unbekannten PC aktiv.

## Direktstart aus dem Desktop

`PYTHONPATH=Tools:Software/tools python Tools/test_atlas_protected_direct_launch.py` führt tatsächliche native ROM-Instruktionen im funktionalen CPU-Modell aus. Eine unabhängige unveränderliche AtlasFS-Testdisk liefert 512-Byte-Sektoren; native Dateisuche, Prüfsummen, Loader, Scheduler und GUI-Zeichenbefehle bleiben aktiv. Editor, Writer (exakte geschützte Identität) und Calc starten über native Mausereignisse ohne TEXT-Umschaltung. Calc testet zusätzlich ein noch nicht eingehängtes Medium und Font-Nachladen. Die App-Frames stimmen pixelgenau mit dem unabhängigen App-/Rastermodell überein; Escape schließt und stellt den Desktop exakt wieder her.

| Anwendung | Gelesene HAL-Wörter | Modus-Anforderungen |
|---|---:|---|
| Editor | 1536 | 1, 1, 1 |
| Writer | 1792 | 1, 1, 1 |
| Calc | 4352 | 1, 1, 1 |

Die vorherige Variante ohne Direktstart scheitert an der unerwünschten TEXT-Anforderung. Fehlermeldungen für fehlende/fehlerhafte Dateien und weitere App-/F1-Lebenszyklusfälle werden separat geprüft. Noch kein Release-Kandidat.

## Fehlerdialoge und gemeinsame F1-Anwendungszustände

Die aufbauende Versuchsfassung `d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e` verwendet 23.746 von 24.576 gemeinsamen ROM-Wörtern; Seite 7 nutzt 6.950 von 8.192 Wörtern. Die älteren und die für die Hardwareabnahme vorgesehenen ROM-Fingerprints bleiben unverändert.

`PYTHONPATH=Tools:Software/tools python Tools/test_atlas_protected_app_errors.py` prüft zwölf echte native Dialog-Lebenszyklen mit pixelgenauem Sollbild und Rückkehr: fehlender Editor, Writer und Calc; falsche Dateikennung; fehlerhafte Dateiprüfsumme; fehlender Font; ungültiger ATX3-Header; Lese- und Mountfehler; Files über Menü oder Symbol sowie Terminal. Die Meldungen unterscheiden fehlende Anwendung, Lese-/Ladefehler und noch nicht verfügbare Funktion. Kein Fehlerfall fordert TEXT an. Elf absichtlich ungültige Dialog-Metadatensätze werden vor dem ersten Schreibzugriff auf den gemeinsamen Szenenbereich abgewiesen. Ungewisse Besitzverhältnisse bleiben Fail-Stop und werden nicht als normaler Dialog kaschiert.

`PYTHONPATH=Tools:Software/tools python Tools/test_atlas_protected_app_f1.py` prüft ein gemeinsames Editor-Dokument über GUI → F1-Text → GUI bzw. Escape: „A“ im Grafikmodus, „B“ im Textmodus, identisches Dokument „AB“. Genau eine ausdrücklich veranlasste TEXT-Anforderung. Escape aus beiden Frontends stellt den grafischen Desktop wieder her und widerruft den App-Besitzer. Die drei direkten App-Starts wurden mit `--errors` erneut geprüft. Die 45-MHz-Quell- und ROM-Regressionsprüfungen sowie die vorherigen Terminal-/Writer-Tests blieben grün. Files ist noch kein Dateimanager, Terminal noch kein natives SSH-Programm.

## RTL-Ende-zu-Ende: AtlasEdit vom kalten Dateisystem

Verilator 5.032, randomisierter Zweizustandslauf Seed 7. Der exakte 45-MHz-Versuchs-ROM-Fingerprint lautet `47106483e61c383392fb6187692ad678d90a07353ead6f9d54f3bdc1bf0dbc9d`. Anders als das frühere funktionale Sektormodell benutzt dieser Test die wirklichen HPS-Sektor-MMIO-Ports des RTL-Top-Level, einschließlich Session, Request-ID, Claim, Index, Daten und Abschluss. Ein unabhängiger unveränderlicher 15-Sektor-AtlasFS-Datenträger liefert Editor und Font. Keine echten Medien oder Schreibanfragen.

210 RTL-Prüfungen, 22.003.636 retirierte Instruktionen, 17 Sektortransfers mit 4.352 16-Bit-Wörtern. Alle 15 Sektoren wurden tatsächlich übertragen, der native Gast mountet selbstständig und lädt Font und Editor. Die App-Besitzerkennung wird gesetzt und beim Schließen widerrufen. Kein Wechsel in TEXT. Drei vollständige 1280×720-Frames, insgesamt 2.764.800 aktive Pixel, ohne Aussetzer, bytegenau gegen unabhängige Referenzbilder geprüft. Editor-Pixelbild: `1fdca937b1e9a44bdf0b8709a7635cc54fd258c42ef75c7be1d211a90f6b6839`; beide Desktop-Bilder wie oben. Reproduktion:

```bash
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_native_desktop_verilator.py \
  --verilator-root /path/to/verilator/usr --output /tmp/atlas-editor-7 \
  --case editor --seed 7
```

Zusätzlich `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_protected_direct_guards.py`: neun ungültige Startzustände, fünf ungültige ausführbare Dateien und zehn unsichere Besitz-/Fehlerzustände werden abgefangen; der Schutzpfad lässt offene Zustände erhalten statt sie zu verschleiern.

## Instruktionsbudget als Optimierungsbasis

Reproduzierbar mit `PYTHONPATH=Tools:Software/tools python Tools/profile_atlas_protected_gui_launch.py`. Funktionales CPU-Modell, echte retirierte Gast-Instruktionen, idealisierte Speicher- und Blitterlatenz, keine physischen Zeitmessungen.

| App | Start warm | Start kalt (Mount + Font) | Ein Buchstabe | Schließen (nach Buchstabe, falls vorhanden) |
|---|---:|---:|---:|---:|
| Editor | 1.394.623 | 2.440.163 | 663.636 | 1.416.307 |
| Writer | 1.462.669 | 2.508.333 | 621.480 | 1.416.307 |
| Calc | 969.425 | 2.014.965 | — | 1.419.691 |

Der Editor zeichnet beim Buchstaben 472 Blitterbefehle, Writer 464. Hier liegt die nächste Optimierung: bei einem einfachen Text-/Caret-Update nur die veränderten Regionen mit geprüfter Frame-/Font-Identität rendern. Die Messung belegt den Aufwand, nicht die schon erreichte Beschleunigung. Die bestehenden Sicherheitsgates und die unabhängigen Pixelorakel bleiben die verbindlichen Vergleichsbedingungen.

## Writer: erster messbarer Weg zum Teilbild (noch nicht in das ROM integriert)

Bei unverändertem Plain-Writer-Fenster, identischem Font, gleichem Besitzer und bestätigter alternierender Bildspeicher-Generation kann für eine einzelne Einfüge-/Löschoperation am Zeilenende nur der tatsächlich veränderte Teil neu geschrieben werden. Das isolierte Referenzverfahren rekonstruiert alte und neue Zellen einschließlich Cursor aus verifizierter Schrift und Hintergrund; es liest den sichtbaren Frontbuffer nicht. Bei Scrollen, anderer Schrift, Moduswechsel, nicht qualifiziertem Besitzer, Überhang eines Glyphen oder unbekanntem Zustand fällt es auf den vollständigen Renderer zurück.

- 7 deterministische und 151 weitere akzeptierte Zufallsschritte unter alternierenden Bildspeichern: jeweils vollständiger pixelgenauer Vergleich, höchstens 123 maskierte Wortoperationen; 13 absichtlich ungültige Fälle abgewiesen. 49 Zufallsschritte benutzten bewusst den Vollbild-Fallback.
- 7 tatsächliche native vollständige Writer-Frames derselben geschützten ROM-Versuchsfassung: die vorgeschlagene Reparatur stimmt jeweils exakt mit dem Vollbild überein. Maximal 107 Wortoperationen (ein Fall benötigt nur ein Present); der native Vollbild-Renderer benötigt 618.950–651.963 Instruktionen und 465–496 Blitterbefehle für diese Ereignisse.
- 593 einzelne geplante Wortoperationen wurden zusätzlich mit dem isolierten synchronen Hack-CPU/Bank-RTL-Helfer ausgeführt. Maximal 38.423 gemessene Helfer-Takte pro Ereignis, rechnerisch 0,854 ms bei 45 MHz. Das ist **nicht** die komplette Key-to-Screen-Latenz: Planung, Besitz-/Receipt-Prüfung, Pufferdrain, Present und die tatsächliche DDR-Latenz des DE10-Nano sind nicht enthalten. Die separate native Integration bleibt offen.

Reproduktion: `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_append_damage.py` und `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_append_word_rtl.py --verilator-root /path/to/verilator/usr --output /tmp/atlas-append-word-rtl`. Die maschinenlesbare Messliste `Spec/atlas_writer_append_word_rtl_v1.json` konserviert die exakten Modellwerte. Der Vorgang selbst ist kein freigegebener SYS-Befehl, keine FPGA-Programmierung und keine Autorisierung für reale DDR-Zugriffe.

## Gemeinsames SDK-Medium: alle drei Apps im clocked RTL

Die drei reproduzierbaren Starts verwenden jetzt dieselbe exakte, 27 Sektoren große AtlasFS-Referenz (`ebb108814826a43e98e0f4a53a97bc6eca4a485b0838c3bdabb761e42a9a1321`), echten nativen CPU-/Sektor-/Video-/HID-Pfad des Versuchs-ROM `47106483e61c383392fb6187692ad678d90a07353ead6f9d54f3bdc1bf0dbc9d` und den unabhängigen App-/Render-Oracle. Verilator 5.032 mit zufälliger Zweizustandsinitialisierung:

| Anwendung | Seed | Prüfungen | Retirements | Sektortransfers / Wörter | Exakt aktive Pixel (Start / App / Rückkehr) |
|---|---:|---:|---:|---:|---:|
| Editor | 10 | 210 | 22.004.076 | 17 / 4.352 | 2.764.800 |
| Writer 0.1 | 8 | 214 | 21.993.670 | 18 / 4.608 | 2.764.800 |
| Calc-Rechenprobe | 9 | 210 | 19.056.900 | 17 / 4.352 | 2.764.800 |

Alle 52 Transfers enthalten die tatsächlich für die App und den Font benötigten LBA-Bereiche; kein TEXT-Wechsel zwischen Start und Rückkehr; jeder App-Besitzer wird beim Schließen widerrufen. Kein Pixelunterlauf. Erste zwei Writer-/Calc-Tests schlugen zunächst wegen einer Testbench-Annahme fehl: Der vor dem Ausbau nur für Editor vorgesehene Test erwartete für jede App die Origin-Ordinalzahl 1, während die exakte ROM-Definition Writer=2, Calc=3 vorgibt. Der Test wurde auf die jeweilige erwartete Ordinalzahl korrigiert, nicht der ROM-Inhalt. Dieselben Seeds und unveränderte ROM-/Datenträgerfingerprints wurden anschließend erneut vollständig geprüft.

Die Testbilder zeigen die bisherige native Writer-0.1-Oberfläche und die einfache Calc-Rechenprobe. Vollständige Office-Funktionen, Dateien auf realem Medium und physischer Fenster-/Desktopbetrieb sind damit ausdrücklich nicht freigegeben.

### Tatsächliche native Writer-Tastatureingabe und Zeitbedarf

Seed 11: ein echtes `A` über den HID-Registerpfad vom interaktiven Writer aus, anschließend tatsächliche bestätigte neue Back/Front-Fläche, unveränderter Besitzer, vier vollständige 720p-Raster und anschließend Rückkehr zum Desktop: 221 Prüfungen, 28.651.191 CPU-Retirements, 18 Sektortransfers, 3.686.400 exakte Pixel. Das edierte Bild hat SHA-256 `856438c6321a8ed2ca44d24288b3592599beca25ab2ad289916d69a4206606eb`. Zwischen Tastensample und bestätigtem neuen Frontbild vergehen im 45-MHz-RTL-Modell **266.689.384 ns (ca. 267 ms)** bzw. 5.907.149 retirierte Gastinstruktionen, einschließlich der Schleifen zum Warten auf die Grafikübertragung. Das ist eine einzelne volle native Renderoperation, keine physische Cortex-A9-/DDR-Leistungsmessung und nicht nur die frühere reine Instruktionsmodell-Messung. Die gemessene Vollbild-Latenz begründet unmittelbar die geplante Teilbildoptimierung. Das isolierte Wort-Helfer-Maximum von 38.423 Takten ist noch kein Ende-zu-Ende-Ergebnis.

Reproduktion: `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_native_desktop_verilator.py --verilator-root /path/to/verilator/usr --output /tmp/atlas-case --case writer-key --seed 11` (weitere Fälle `shared-editor` Seed10, `writer` Seed8, `calc` Seed9). Der separate Icarus-Vierzustands-Test-Einstieg `Tools/test_atlas_native_desktop_iverilog.py --iverilog-root /path/to/iverilog/usr --output /tmp/atlas-writer-X --case writer` elaboriert; der lange vollständige Vierzustandslauf ist **noch nicht bestätigt**. Keine Änderung des physischen ROM-Fingerprints oder der Produktionsquelle.

Ergänzung: derselbe Seed 11 mit zwei echten HID-Tasten `A`, `T` statt nur `A` verifiziert identische erste Messung und eine warme Folgetaste (beide Writer-Flächen wurden zuvor vollständig bestätigt): 228 RTL-Prüfungen, 35.307.157 gesamte Retirements, fünf exakte 720p-Raster = 4.608.000 Pixel, keine TEXT-Anforderung. Erster Tastendruck 266.689.384 ns/5.907.149 Retirements, zweiter Tastendruck 266.689.017 ns/5.906.747 Retirements, also ca. 267 ms in beiden Fällen im 45-MHz-Modell. Das bestätigte `AT`-Bild hat SHA-256 `2ab570878bc57dff1953916f332fc0410d9f69346eca6f69f908e3a1aa66dfeb`. `--case writer-two-key --seed 11` ist nun der wiederholbare warme Vergleichspunkt für die spätere Teilbildintegration; keine physische Messung.
