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
