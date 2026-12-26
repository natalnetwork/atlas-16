# Testbericht
## 2026-12-25 M0 — Host-Baseline
Ausgangscommit b9b0691738ced7fb15be28039f76f7418383c522.
Reproduktion aus Repo: python3 Tools/m0_smoke.py
- PASS: sechs erwartete Maschinenwörter (2, EC10, 3, E090, 0, E308), Binärdatei 12 Byte.
- PASS: VM-Übersetzer erzeugt 26 ASM-Instruktionen; begrenztes Referenzfixture bestätigt 7+8 in RAM[5]=15, SP=256. Nicht RTL.
- PASS: numerisches @32768 wird mit Exit 1 verworfen.
- KNOWN FAIL: @PAD_CONNECTED löst Symbol zu 32768 auf und erzeugt 1000000000000000 statt A-Instruktion; Fehler in Python reproduziert. Java Symboltabelle enthält gleichen Wert; Java nicht ausgeführt.
- PASS: Linux-Host-Kompilierung hps_load.c und input_daemon.c. Keine Ausführung der hardwarezugreifenden Programme. input_daemon Warnungen Format-/String-Trunkierung in Zeile 466/480.
- NOT RUN: RTL-Testbench, Quartus, FPGA-Hardware, Java-Compiler. iverilog/vvp/verilator/quartus_sh/javac/mvn fehlen. Java Runtime 21 vorhanden.
- Source review: Hack-Screen CPU-readback fehlt sowohl in hack_ram_a.sv als auch in hack_ram.sv; Stage A keyboard=0 fest verdrahtet. Testbench endet auch bei fail via $finish (kein sicherer Nonzero-Exit). Keine RTL-PASS-Aussage.
- Manual referenzierte Datei identisch mit Repo (SHA256 d04eebe56a3a8996d547271ca8bd2c0eb23c676eabb4e30fd900eed7ab31fae7).

## 2026-12-25 M1a — Host-Referenz
Reproduktion: `python3 Tools/test_hack_ref.py` (12/12 PASS), dann `python3 Tools/m0_smoke.py` (Exit 0, bekannte Abweichungen unten).
- 18 dokumentierte ALU-Funktionen gegen unabhängige arithmetische Ausdrücke, 25 x 25 Wertepaaren (Grenzen und Seed 16): 11.250 Vergleiche. Separate Rohsteuerwort-Wahrheitstabelle für 64 x 4 Paare: 256 Vergleiche.
- 8 Destinations x 8 Sprungmasken x 5 Vorzeichen-/Grenzfälle: 320 CPU-Fälle; gesondert geprüft Schreibfreigabe, gekoppelte A/D/M-Ziele mit altem A, 15-Bit-PC-Wrap, vollbreites A als ALU-Operand, Adresse A[14:0], Screen-Bit RMW an Grenzen, KBD RO, reservierte Adressen und ungültige Instruktionswörter.
- Reproduzierbarer Host-PC-Neustart und begrenzter ROM-Lauf. Kein Test echter Reset-Flanken.
- M0 erneut: 6 Assemblerwörter, VM-Stack über neues Referenzmodell, numeric out-of-range, beide C-Builds PASS; PAD_CONNECTED weiterhin KNOWN FAIL, C-Trunkierungswarnungen unverändert.
- NOT RUN: FPGA-Simulator, Quartus, physische Hardware, Java-Build. Keine M1-Gesamtabnahme.

## 2026-12-25 M1b — Assembler
- `python3 Tools/test_assembler_bounds.py`: vor Fix 29 erwartete Teilfehlschläge, danach 10/10 Tests PASS mit 25 CLI-Fixtures je Backend, 50 CLI-Ausführungen. Prüft erlaubte Literale, vorausdefinierte Symbole, wiederverwendete Variablen und Forward-Labels, symbolische/numerische Überläufe, Syntax, doppelte und unadressierbare Labels, 32.768-ROM-Wörter, Variablen bis 16383, sowie übereinstimmende .hack- und Big-Endian-.bin-Ausgaben. Fehlerfälle erzeugen keine neuen Ausgabedateien. Maskensequenz erzeugt in der Referenz 0x8000.
- Java: vorhandene Java-21-Runtime enthält `jdk.compiler`; Fallback `java -m jdk.compiler/com.sun.tools.javac.Main` kompiliert sämtliche Toolchain-Quellen (aktuelles Runtime-Target); echte `Main asm`-CLI durchlaufen. `--release 17` nicht unterstützt, Maven/JAR-Build noch NOT RUN. Nicht als Java-17-Plattformtest werten.
- `python3 Tools/test_hack_ref.py`: 12/12 PASS. `python3 Tools/m0_smoke.py`: Exit 0, ursprünglicher PAD_CONNECTED-KNOWN-FAIL jetzt harte PASS-Regression; C-Warnungen unverändert.
- NOT RUN: RTL, Quartus, FPGA. Assembler-Fix ist keine Hardwareabnahme.

## 2026-12-25 M1c — CPU-RTL-Simulation
- Reproduktion: `python3 Tools/test_hack_rtl.py` (System-Icarus oder lokal entpacktes `usr` per `--iverilog-root`). Lokal verwendet: Debian amd64 `iverilog_12.0-2+b1_amd64.deb`, offiziell unter https://deb.debian.org/debian/pool/main/i/iverilog/iverilog_12.0-2+b1_amd64.deb , SHA256 der heruntergeladenen Datei `febe027d2d3f5a7e570844d55758339ab5490acc09f404f214a8719d89d07056`. `dpkg-deb -x` in Arbeitskopien-Toolverzeichnis, keine Systeminstallation; Ausführung mit expliziten Icarus-Library-Pfaden. Binärpaket nicht im Git-Bundle.
- Original-CPU und bestehende Testbench: 16/16 Checks PASS. Deren nicht-fehlschlagender Exit bei Fehler/Timeout durch `$fatal(1,...)` abgesichert.
- Neuer `tb_hack_vectors`: 8192 getestete C-Steuerkombinationen (a × 64 comp × 8 dest × 8 jump; vier Setup-Instruktionen je Kombination), zusätzliche 48 direkte Vorzeichen/Sprung/AMD-Fälle je vier Instruktionen, PC-Grenze (drei Instruktionen). Insgesamt 41.155 deterministische Instruktionsvektoren. Testet vor Flanke Speicheradresse, Schreibfreigabe und bei C-Instruktionen ALU-Ausgabe, danach A, D und PC. M-Port wird von Testvektoren gespeist, keine Speicher-DUT-Simulation.
- RED auf unverändertem CPU-RTL: 8.226 Gruppen fehlerhaft, konkret obere Adressleitung bei A[15]=1 und Schreibfreigabe während Reset. Exit 1. GREEN nach RTL-Korrektur: 16/16 bisherige Checks + 41.155 Vektoren + Reset PASS, Exit 0. Simulatorspezifischer Hinweis zu constant selects in always_comb (alle Bits in Sensitivität) mehrfach, bestehend; kein Syntheseergebnis.
- NOT RUN: ROM/RAM-Integration, Screen/KBD-Readback, Mode/Clock-Domain, Quartus und reale FPGA-Hardware. Kein M1-Gesamt-PASS.

## 2026-12-25 M1d — RAM/Screen/KBD RTL
- `python3 Tools/test_hack_rtl.py` führt jetzt zusätzlich `tb_hack_memory` aus. Icarus 12.0, SV-2005; MLAB per `-DATLAS_BEHAVIORAL_RAM` mit synchronem Schreiben und kombinatorischem Lesen. Normale Vendor-Instanz unverändert. Der Test benutzt alle 24.576 RAM-/Screen-Wörter über echte Decoder, schreibt/liest beide Decoder, prüft unabhängige Display-Leseadresse (alle Wörter, ohne Annahme zum Power-up), KBD-Schreibschutz und wechselnden Eingang, MMIO-Weiterleitung, physisch ungültige 16-Bit-Adresse, Reset ohne Datenverlust. CPU-Instruktionsfolge testet altes/high-bit A, Screen-RMW, letztes Screen-Wort und KBD. CPU-Port nutzt Stage A; zweiter Decoder erhält denselben Bus.
- RED mit unverändertem RAM-Decoder: 16.397/73.769 Checks fehlgeschlagen, primär beide Screen-Readback-Pfade (0), plus Reset-Write. Exit 1. GREEN nach Fix: 73.769/73.769 Checks PASS. Das ist **logische RTL-Simulation mit Verhaltensmodell**, nicht Intel-MLAB-Charakterisierung.
- CPU-Ergebnisse (M1c) und Host-/Assembler-Smokes erneut bestanden; vorhandene Simulator-Hinweise zu always_comb und C-Trunkierungswarnungen bleiben. Kein Quartus-/Hardware-PASS.
- Nicht geprüft: MLAB-Primitiven (Adressregister, Read-during-write, Fitter-Ressourcen und Display-CDC); zwei Stage A Screen-Kopien benötigen zusätzlich 131.072 Speicherbits. KBD-Signal am Stage A Top bleibt konstant, Top-End-to-End-Eingabe offen. Erweiterte Screen-Schreibnotifications sind noch nicht DMA-/VGA-kohärent.

## 2026-12-26 M1e — Synchrones ROM und Loader
- `python3 Tools/test_hack_rtl.py` generiert 16 ROM-Wörter (inkl. Adresse 32767) und 34 Instruktionszustände über `Tools/test_hack_fetch.py` mittels Host-Referenz. `tb_hack_fetch` simuliert realen `hack_rom`-Speicher, `hps_rom_loader`, CPU und Stage-A-Speicherdecoder mit `ATLAS_BEHAVIORAL_RAM`. Schreibt contiguous ROM-Wörter über echte Loaderregister, Auto-Inkrement und Adressüberlauf; prüft nach FETCH gehaltene Register/PC und keine Speicherwrites, nach EXECUTE exakt einen architektonischen Übergang, alte Speicheradresse/Write-Wert. Tests umfassen aufeinanderfolgende Datenwrites/RMW, bedingte Sprünge (genommen/nicht genommen), PC-Wrap, Reset bei fetch-bereitem Schreibbefehl, RAM-Erhalt und Reload/Restart mit neuem Wort.
- RED ursprünglicher CPU ohne FETCH-Stall mit finaler Fixture: 307/541 Checks fehlgeschlagen; Exit 1. GREEN `SYNC_ROM=1`: 541/541 Checks bestanden, 34 Trace-Instruktionen (plus Restart), Exit 0.
- Regression: ursprünglicher direkter CPU-Modus 16 Legacy-Checks, 41.155 Vektoren und 73.769 Speicherprüfungen unverändert PASS. Python/Java Assembler, Host-Referenz, M0 erneut ausgeführt.
- Nicht geprüft: Qsys/HPS-Platform-Bridge, kompletter Board-Top, UART-Loader, VGA-Takt/CDC, Intel-MLAB-Timing/Fit, Quartus-Synthese und FPGA-Hardware. Simulationshinweise zu constant selects und C-Warnungen bleiben. Zwei Board-CPU-Takte je Instruktion, nominell 25 Mio. Instruktionen/s bei tatsächlich 50 MHz ohne weitere Wartezyklen; keine gemessene Hardware-Performance.

## 2026-12-26 M1f — Tastatur
- `python3 Tools/test_hack_rtl.py` enthält `tb_hps_keyboard`: echter Stage-A-Avalon-Loader, CPU, RAM-Decoder (logisches MLAB-Modell). Testet HPS-Schreiben/Lesen des KBD-Werts, reservierte obere 16 Bits, Änderung/Release/Sondertaste, CPU-Lesen und ignorierten CPU-Write, KBD-Reset, kein unerwünschtes ROM-Schreiben/CPU-Reset/Loaderadress-Inkrement. RED bei altem Null-KBD-Pfad 12/34 Fehler, GREEN 34/34 PASS. Kein Platform-Designer-/HPS-Bus-Hardwaretest.
- `python3 Tools/test_input_daemon.py`: XML-Quelle `hack_hps_sys.qsys` und gespeicherte `sopcinfo` stimmen bei 0x8000 relativ bzw. 0xFF208000 absolut, Span 16 Byte überein; vorhandener ungenutzter vierter Registerslot 0x800C. Prüft C-Konstante, Komponenten-Conduit in TCL, Top-Verbindungsabsicht. Neue Conduit-Ausgänge müssen in Qsys neu generiert werden; alte generierte Metadaten nicht als Portprüfung gewertet.
- `Tools/test_input_daemon.c`: ursprüngliche sieben Fehlschläge bei Caps/Shift/Mehrfachtasten, nach Fix PASS. Getrennte Shift-Tasten, Caps nur Buchstaben, letzte gehaltene erkannte Taste, Release-Fallback, Auto-Repeat, unbelegte Tasten, Pfeiltaste, verlorenes Event; Fake-MMIO-Array prüft alle Offsets für beide expliziten Maps (Stage A ausschließlich 0x800C, extended ausschließlich 0x14..0x30). Fehlende/falsche CLI-Map beendet sich vor Hardwarezugriff; Hilfe getestet. Keine echten Geräte geöffnet.
- M1c/d/e, Assembler, Host-Referenz und M0 erneut ausgeführt. Linux-US-Layout und logischer Keycode-Pfad, keine vollständige evdev-Resynchronisation, Gerätekollisionen oder Hotplug; deutsche/brasilianische Layouts und USB/HPS-Hardware ungetestet. Quartus/Fit/Timing nicht geprüft.
