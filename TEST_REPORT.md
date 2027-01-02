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

## 2026-12-26 M1g — Video Clock und Reset
- `python3 Tools/test_hack_rtl.py` ergänzt um `tb_video_clock` mit 50 MHz Stimulus, neuem gemeinsamen Clockmodul und beiden tatsächlichen VGA-Controllern. RED mit Wrapper der ursprünglichen uninitialisierten Teilerlogik: Exit 1 bei Check 1 (X / fehlender Reset beim Konfigurationsstart). Separater RED mit neuem Teiler, ursprünglichem erweiterten Controller: Exit 1 bei Check 4 (extended blank reset).
- GREEN 3.671.267 Checks, null Fehler, Exit 0. Ein vollständiger 800×525-Rasterumlauf (420.000 Pixelflanken), 20-ns-Halbtaktabstand, beide Zähler/Sync/DE; Stage A testet jeden Rahmenpixel gegen 0x8001-Wortfixture für LSB/MSB, Rand/Bild/Blanking und alle gültigen FB-Adresspositionen. Pixeltakt startet ohne Tastendruck, bleibt während Reset aktiv; zwei Resetflanken vor Release, kurzer asynchroner Resetpuls mitten im Bild, gehaltener Reset und Wiederanlauf. Keine 3,67 Mio. unabhängigen Szenarien: viele wiederholte Takt-/Rasterprüfungen. Erweiterter Controller nur Raster/Sync/DE/Reset, kein SDRAM-Pixel-Funktionstest.
- Statische Prüfung beider Top-Quellen: Clockmodul wird ausschließlich vom Boardreset gespeist, VGA erhält Pixelreset, keine alten lokalen Teiler; Stage-A-QSF führt neue Datei, SDC zielt auf hierarchischen Teiler und entfernt pauschale asynchrone Gruppierung. Kein vollständiges Qsys-Elaborat, keine wirksam aufgelöste Timing-Constraint.
- Alle früheren vollständigen RTL-, Host-Eingabe-, Assembler-, Referenz- und M0-Regressionen erneut Exit 0. Bekannte HDL-Constant-select- und C-Trunkierungswarnungen bleiben. Icarus meldet zusätzlich vorhandenen Fehler 4'd16 in 4-Bit-Shiftcount des erweiterten SDRAM-VGA (auf 0 abgeschnitten); als M3-Blocker festgehalten, bewusst nicht als Grafik-PASS gewertet.
- NOT RUN: Quartus/Fit/TimeQuest, physische Reset-/Clock-/HDMI-Validierung, Vendor-Memory, Sprite-/DMA/SDRAM-Pixelpfad. SDC-Zielauflösung, Startup-Initialwerte und Reset-/Clock-Netz-Führung vor Bring-up prüfen.

## 2026-12-26 M1h — Mode-Isolation und logisches M1-Gate
- RED `tb_atlas_mode` gegen alten erweiterten Top mit `OLD_MODE_TOP`: Exit 1, Mouse-MMIO 0x6440 ist im vorgesehenen Classic-Modus sichtbar. GREEN mit neuem Modus und Decoder: 16.404 Checks, null Fehler, Exit 0.
- `python3 Tools/test_hack_rtl.py` elaboriert nun den tatsächlichen erweiterten Top mit allen vorhandenen Submodulen (keine Qsys- oder Intel-Primitiven) für diese Fixture. Prüft Power-on ohne Tastendruck für beide DIP-Werte (separates Mode-Modul für HIGH), planmäßiges Resethalten, beide Modi, laufende DIP-Änderung und HPS-CPU-Reset ohne Modusänderung, KBD-Read, RAM/Screen read/write/Erhalt, 8191 klassisch reservierte Adressen je Read/Write- und Select-Prüfung, Audio-/UART-Idle und VGA-DMA-Request, Hack+ VGA-Registerwrite und HPS-Mouse-Read. Busstimulus verwendet synthetisch gesetzte CPU-Busleitungen; für einen repräsentativen VGA-Pixel setzt Fixture Scanposition (Vollrahmen in M1g separat).
- Zusätzlich echte HPS-Mailbox-ROM-Writes, anschließend ohne Busforce CPU-Ausführung sechs originaler Hack-Wörter: @0x6001/M=1, @0x1234/M=1, @4/0;JMP. Geprüft RAM[0x1234]=1 und klassisches VGA-Mode-Register unverändert. Keine vollständige Originalsoftware-Suite oder HPS-Hardwarevalidierung.
- Alle früheren RTL-Regressionen PASS: 16 Legacy, 41.155 CPU-Vektoren, 73.769 RAM-/Screen/KBD, 541 ROM/Loader, 34 Stage-A-KBD, 3.671.267 Video-Raster-Checks. Eingabe-Host-Fake-MMIO, 50 Assembler-CLI-Fixtures und 12 Referenztests, M0-Smoke PASS. Vorhandene Icarus-/C-Warnungen und erweiterter Video-Shiftcountfehler bleiben dokumentiert.
- Logische Meilenstein-Abnahme M1, nicht Quartus-/Fitter-/Timing-/FPGA-Abnahme. Keine verifizierte Stage-A-Platform-Designer-Elaboration, kein Quartus-Projekt des vollständigen erweiterten Boards, keine physische Switch-/HDMI-/Vendor-/Speicherkontrolle. M2a kann unabhängig begonnen werden.

## 2026-12-26 M2a — Memory-Map und generierte Bindungen
- RED: neue Map-Tests vor Schema/Generator Exit 1 (fehlendes Modul). GREEN: `python3 Tools/test_memory_map.py` 9/9 PASS: 32768 Wortpositionen lückenlos/disjunkt, Classic-Grenzen, exklusives Bankfenster, 128-MiB-Geometrie, M1h-Fingerprint aller 102 Symbolwerte, Generator-Idempotenz; negative Mutationen OPL-Kollision, Register außerhalb Apertur/doppelt, Classic-Erweiterung, falsche Geometrie/Einheiten. `python3 Tools/memory_map.py --check` PASS.
- Beide CLI-Assembler zusätzlich 101 A-kodierbare Symbole in je einer Fixture (.hack/.bin), PAD_CONNECTED=0x8000 separat abgewiesen. 11 Tests/52 CLI-Fixtures PASS.
- Elaborierter Top vergleicht tatsächliche generierte Selects gegen unabhängigen festen Erwartungsdecoder über sämtliche 65536 physischen Portwerte pro Modus; 131.072 zusätzliche Checks, Mode-Fixture 147.476 PASS. Keine Bank-Transfers. Alle vorherigen RTL-/Host-/Referenz-/M0-Tests erneut Exit 0.
- NOT RUN: Bankregister/Handshake (M2b), tatsächliche Geräte-Rechte/Resetabnahme, SDRAM/Arbiter/DMA/Refresh, Quartus/FPGA. Bekannte Video-/Blitter-Trunkierung, MIDI-RO derzeit schreibbar, UART-RX-Resetlücke bleiben. Physischer Modulaufbau unbekannt.

## 2026-12-26 M2b — Bankadapter/Handshake (isolierte RTL-Simulation)
- RED: neue tb_bank_window vor atlas_bank_window fehlendes Modul bei Elaborierung, Exit 2. GREEN: `python3 Tools/test_hack_rtl.py` neue Bank-Fixture 418.000 Checks, 16.391 angenommene Backend-Requests, Exit 0. Alle 16.384 Banken je Registerwrite/Readback und je übersetztem Read oder Write mit variierendem Offset (alle 4096 Offsetwerte abgedeckt, nicht alle 67 Mio. Wortadressen); Grenzadressen 0 und 0x3FFFFFF, Bit15 ignoriert, WP-Writes ohne Backend, WP-Read, beide Modi, ungültiges Fehlrouting.
- Test treibt Backend-Antworten deterministisch (keine physische oder vollständige Speicherarray-Inhaltsprüfung). Prüft stabile 26-Bit-Adresse/Wdata/Direction bei variabler Request-Backpressure, genau eine Backend-Annahme, verzögerte Completion, früh gültige Response gehalten bis Ready, stabilen CPU-Response bei Stau und konkurrierendem Front-Request, Read/Write-Fehler. CPU-Antworten für lokale Register/No-ops/Fehler. Boardreset vor Backend-Annahme, nach Annahme mit gleichzeitig resettiertem Testpartner, bei gehaltener CPU-Response; erneuter Zugriff danach, Bank/WP Reset 0. Keine Aussage über bereits physisch erfolgten Write bei Reset.
- Map-Generator/9 Tests, vollständige Mode-/Adress-, CPU-/ROM-/RAM-/KBD-/VGA-RTL-Regression, Eingabe-Fake-MMIO, 52 Assembler-CLI-Fixtures, 12 Referenztests, M0-Smoke Exit 0. Schema-Status BANK_CTRL/Bankfenster auf standalone_adapter_not_cpu_integrated.
- NOT RUN: CPU-Wait/Bank-Top/RMW/Loaderreset-Drain, Arbiter, speicherinhaltliches SDRAM-Modell/Refresh, Vendor/Synthese/Timing/FPGA. Standalone RTL keine Hardware- oder End-to-End-Abnahme.

## 2026-12-26 M2c — Optionaler CPU-Hold / Memory-Intent
- RED neuer Test gegen alten Core: STALLABLE-Parameter fehlt, Exit 2. Zweiter RED mit neuer Schnittstelle, aber absichtlich auf 0 festgelegtem effective_hold (temporäre Mutation): Row 1 scheitert bei Stalled-Intent/Retirement, Exit 1.
- `python3 Tools/test_hack_rtl.py` führt beide vorhandene Differential-Benches ohne und mit +stall aus. Direktmodus: 41.155 Referenzinstruktionsvektoren unverändert PASS, nochmals alle 41.155 mit 82.259 gehaltenen Flanken PASS. Prüfungen: A/D/PC unverändert, gültiger Read-/Write-Intent bleibt vom Hold unabhängig, altes A, ALU-Wert bei stabilem M, keine mem_write-/Retire-Strobes während Hold. Wechselnder unbestätigter M-Eingang während Hold darf keinen Zustand schreiben; bestätigter M-Wert wird vor Retirement wiederhergestellt. Genau 41.155 tatsächliche Retirement-Flanken. Reset hat Vorrang auch bei Hold.
- Tatsächliches synchrones ROM/Loader/Stage-A-RAM-Verhaltensmodell: 677 Checks ohne Stall und 1.726 mit 137 gehaltenen FETCH-/EXECUTE-Flanken sowie 34 Retirement-Trace-Instruktionen PASS (gleiches Masterprogramm). Prüfung gehaltenes PC/A/D und ROM-Wort, Intent-/Strobe-Qualifikation, altes A, Sprung, RAM-RMW, Reset vor wartendem Schreibbefehl, Neustart aus umgeladenem ROM. Kein Bankadapter/SDRAM-DUT in dieser Fixture.
- Beide Board-Tops und übrige Legacy-Benches hold=0, STALLABLE Default 0; alle früheren RTL-Regressionsprüfungen, Map-/Generator-/Host-/52 CLI-Fixtures-/12 Referenz-/M0-Tests Exit 0. Bestehende Warnungen bleiben.
- NOT RUN: Bankadapter-Topintegration, CPU/Backend-Fehlerbehandlung, Read-ALU-Write-Completion und Loaderreset-Drain (M2d), Arbiter, SDRAM, Quartus/FPGA.

## 2026-12-26 M2d1 — CPU–Bank-Bridge
- RED: neue tb_cpu_bank ohne atlas_cpu_bank, fehlendes Modul (Exit 2). Zusätzlicher Mutationstest entfernt cancelled-Check aus beiden Response-Pfaden: Fixture scheitert bei „old read discarded“ (Exit 1), nach unverändertem Original PASS.
- GREEN: echte synchrone hack_rom (Loader-Writes), hack_cpu (SYNC_ROM=1, STALLABLE=1), atlas_cpu_bank und atlas_bank_window plus verzögertes Zweiwort-Speicherfixture. 202 Checks, 7 Reads/5 Writes angenommen (inkl. Reset/Fehlerfälle). Banknummer-Write/Readback, nur M-Intents, altes A bei AMD=M+1;JMP, Readback, normaler RAM-Write und kein Legacy-Doppelwrite, WP-RMW mit korrektem ALU-Wert trotz unterdrücktem Store, Classic-Bypass. Request-Backpressure, CPU-Reset bei angebotenem noch nicht akzeptiertem Backend-Read und bei wartendem Read/Write, neuer ROM-Inhalt nach Drain und keine stale Read→Write-Folge. Fehler bei Read/Write führen zum Fail-stop, Reset ermöglicht Neustart; gemeinsamer Boardreset cancelt wartenden Testpartner. Keine vollständige Zustands-/Arbiter-/Refresh-Abdeckung.
- Vollständige bisherige RTL-/Map-/Host-Regression (Tools/test_hack_rtl.py, memory_map.py --check, test_memory_map.py, test_input_daemon.py, test_assembler_bounds.py, test_hack_ref.py, m0_smoke.py) PASS.
- NOT RUN: Board-Top-Mux und echte physische Speicherbindung, konkurrierende DMA, Quartus/Board. Bankfenster bleibt dort noch inaktiv.

## 2026-12-26 M2d2 — Bank-Top-Integration ohne physisches Backend
- RED: neues tb_atlas_bank_top gegen alten Top, 14 Elaborationsfehler wegen fehlender Bank-/CPU-Signale. Zweiter RED mit absichtlich entfernter Legacy-Write-Sperre: Fatal „no legacy bank store“, PC 0x0003 bei BANK_CTRL-Write (Exit 1).
- GREEN: echte erweiterte Top-Elaborierung, tatsächliche ROM-Ladevorgänge über HPS-Mailbox, Bankregister-WP und 0x4123 Readback in Standard-RAM, geschützter Store ohne Backend, danach fehlgeschlagener Read (kein Retirement, kein späterer RAM-Write), Write-Error, keine Legacy-MMIO-Doppelwrites. Sticky Fault, CPU-only Loaderreset mit erhaltenem Bankzustand, Boardreset mit Bankreset, gleicher Ablauf classic ohne Backend-Zugriff. 773 Checks inkl. unveränderter inaktiver logischer SDRAM-Platzhalter und ungetriebenem DQ. Fixture verwendet keine SDRAM-Simulation, keine echte SDRAM-Interaktion.
- Alle bisherigen Tests PASS, inkl. 147.476 Checks für Modus/Adressgrenzen, 202 CPU–Bank-Checks, Bankadapter-, ROM-/CPU-/RAM-/VGA-/Host-Regression, Map/Generator/9 Tests, 52 CLI-Fixtures/12 Referenztests/M0-Smoke. Bekannte Warnungen unverändert.
- NOT RUN: Arbiter, externe Speicherinhalte/Refresh, DMA, Quartus/Board/elektrisches Timing. CPU-Fault derzeit nur internes Diagnosesignal ohne neues ABI-Register.

## 2026-12-26 M2e1 — Mehrmaster-Arbiter
- RED: neue tb_mem_arbiter ohne DUT, fehlendes Modul Exit 2. Zweiter RED mit auf Master 0 fixiertem Round-Robin-Zeiger: zweiter Transfer bei N=5 scheitert „round-robin grant“, Exit 1.
- GREEN: `Tools/test_hack_rtl.py` fügt drei tatsächliche Icarus SV-2005 Elaborierungen mit MASTERS=1/3/5 hinzu. 4.443/14.217/29.227 Checks, 107/333/691 abgeschlossene Transfers (zusätzliche Reset-cancel-Fälle). Je 100 Grants je dauerhaft anstehendem Master mit unabhängigen variablen Stalls; anschließend jede nichtleere Anforderungsmaske, Zeiger-Wrap und übergangene inaktive Master. Unabhängiges Scoreboard prüft gewählten Master/Adresse/Schreibdaten, One-hot/Single-outstanding, Request-Payload trotz veränderter nächster Anfrage, frühe Backend-Antwort und verzögerte Antwort, Weiterleitung nur an Owner, Error und Write-/Error-Rdata-Null, Owner-Backpressure bei anderen ready, später hinzukommender Master, Wortadressgrenzen 0/0x3FFFFFF, Idle, Boardreset während SEND, WAIT_RSP und RETURN_RSP. Keine absolute Zeit-/Durchsatzgarantie.
- Vollständige frühere RTL-/Map-/Host-Regression PASS. Not run: Speicherinhalts- und Refresh-Modell, echte DMA-/CDC-Topintegration, Quartus/FPGA/physische SDRAM-Messung.

## 2026-12-26 M2e2 — Speicherinhalt über gemeinsamen Bus
- RED: tb_shared_memory ohne atlas_sparse_memory, fehlendes Modul Exit 2. Zweiter RED Modellmutation vergleicht nur low-12-Bit-Adressen: DMA-Result-Fatal bei separaten Banken, Exit 1.
- GREEN: 720 Prüfungen mit echtem synchronem ROM, stallbarer CPU, CPU–Bank-Bridge, Bankadapter, Zwei-Master-Arbiter und sim-only sparse Backend (6 Tags, LATENCY=3, künstliche Perioden 11/3). 5 CPU-, 28 DMA- und 33 Backend-Requests angenommen (inkl. Reset/Fehler), 54 Refresh-artige Request-Stalls. Getrennte Tags bei gleichem Offset, Adressgrenzen 0 und 0x3FFFFFF inkl. CPU-Maximaladresse, persistente CPU/DMA-Lese-/Schreibdaten, DMA-Schreiboperation zwischen CPU-RMW-Read/Write (CPU nutzt bestätigtes altes M, kein Atomizitätsversprechen), konkurrierender Master während CPU-only Reset-Drain, keine stale Write-Folge. Boardreset cancelt noch nicht abgearbeiteten Write; bereits generierte Completion/Write-Daten bleiben gespeichert, alte Antwort verschwindet. Injected Error ohne Mutation, erschöpfte Testtags melden Fehler statt Alias, bestehender Tag überschreibbar; Owner-Response unter Stau geprüft.
- Vollständige bisherige RTL-/Map-/Host-Regression PASS. Keine physische SDRAM-Simulation/Timingmessung, keine echte DMA-Geräteanbindung, CDC oder Quartus-Abnahme.

## 2026-12-26 M2f1 — DMA-Worttransport
- RED: tb_dma_word_bridge ohne atlas_dma_word_bridge, fehlendes Modul Exit 2. Mutation deaktiviert Prüfung von Bit26: Fatal am ersten Overflow („upper boundary rejected“), Exit 1.
- GREEN: zwei SV-2005 Elaborierungen LEVEL_REQUEST=0 / 1, 3.227 / 4.626 Checks, je 174 Device-Requests angenommen, 92 Backend-Requests, 169 Device-Completions (inkl. lokale Fehler; fünf Reset-Cancel-Fälle). Prüft 26-Bit-Grenzadressen, 80 legal/illegal korrespondierende Wortadressen, Read/Write, Fehlerdaten Null, keine Backend-Annahme bei Overflow. Stabile erfasste Nutzlast trotz geänderter Pulse-Quelle, verzögerte Backend-Readiness/Completion, früh gültige Antwort gehalten bis ready, genau ein Done, nachfolgend gehaltene Read-Daten, Level-Rearm auch bei über Done hinaus gehaltenem Request. Device-only Reset während SEND/WAIT_RSP, gleichzeitig anstehender Response, Done vor Consumer-Flanke; stale Completion verworfen und nachfolgender Request funktioniert. Shared Reset bei wartender Operation setzt Handshakes zurück.
- Vollständige frühere RTL-/Map-/Host-Regression PASS. Not run: echte DMA-Geräte-Anbindung/Fehlerreaktion, CDC/FIFO, physischer Controller-/Quartus-/Boardtest.

## 2026-12-26 M2f2 — Blitter-FILL/COPY DMA
- RED: tb_blitter_dma gegen altes Modul fehlende sdram_ready/error-Ports, Exit 2 und alte HEIGHT-Trunkierungswarnung. Mutation ohne Ziel-Endadressprüfung scheitert bei out-of-range Rechteck („invalid rectangle never touches memory“), Exit 1.
- GREEN: 6.351 Checks tatsächlicher Blitter mit DMA-Bridge, Zwei-Master-Arbiter und sim-only Speicher (1.024 Tags), 5 Blitter-Reads/267 Writes/282 Testmaster-Requests. Busy-FILL/COPY und 256-Wort-Stride über mehrere Zeilen, Nachbarworte unverändert, stabile Request-Nutzlast vor Device-Ready, Busy-Konfigurationswrite ignoriert, konkurrierender Master, Adressmaximum, 256 Zeilen exakt, fehlerhafte Dimensionen/ungültiger Opcode/odd-width/STAMP/Overflow vor Transfer abgewiesen; Fehler bei Backend-Read/Write abortiert ohne weitere Operation, erneuter gültiger Start löscht Error. Keine physische Latenzbehauptung.
- GREEN erweiterter Top mit CPU/Blitter-Arbiter und Unavailable-Responder, echte HPS-ROM-Programme: 1.327 Checks (Bankzugriff/Reset wie M2d2 plus FILL über CPU-MMIO, Fehlerbit in CPU-Readback, CPU nicht bank-faulted; Classic keine Blitter-Annahme). 147.476 Mode-Checks und sämtliche vorherigen Regressionen PASS. Keine alte BLIT_HEIGHT-Trunkierungswarnung.
- NOT RUN: odd-width/STAMP Ziel-RMW, Sprite/Audio/VGA-DMA, physischer SDRAM und Quartus/Board.

## 2026-12-26 M2f3/M3a — STAMP und Pixel-Masking
- RED: erweiterte tb_blitter_dma gegen M2f2: odd FILL unerwarteter Fehlerstatus (Exit 1); Mutation hält falsches Byte im Tail: Fatal bei Nachbarpixel-Readback (Exit 1).
- GREEN: echte Blitter-/Bridge-/Arbiter-/Speicherfixture 13.158 Checks, 36 Blitter-Reads/797 Writes/324 Testmaster-Requests. FILL/COPY odd3 über zwei Zeilen mit unterschiedlichen Nachbarbytes, STAMP high/low/both transparent und beide opaque, zwei unterschiedlich maskierte odd STAMP-Fälle einschließlich width1; echte zusätzliche Ziel-Reads, gleicher Quell-/Zieltag, Maximalwort mit width1, width3 am Maximalwort vorab Fehler. Width511 und 512 beide 256 Worte, bei 511 genau ein zusätzlicher Ziel-Read und erhaltenes rechtes Pixel, 256-Zeilen-Regression. Error bei Quelle/Ziel/Write abortiert, kein unzulässiger Folge-Write; alte Rechteck-/Stride-/Busy-/Adressen-/Konkurrenztests erhalten.
- Vollständige frühere Tests PASS, inkl. 1.327 Top-HPS-/Bank-/Blitter-Checks und 147.476 Modechecks. NOT RUN: echte Display-/Sprite-/Audio-Byteordnung, VGA-Unterlauf/CDC/Bandbreite, physischer SDRAM und Quartus/Board. Keine Timinggarantie.

## 2026-12-26 M3b — positionsgetaggter Scanout
- RED: tb_scanout gegen alten vga_controller fehlende 16 Puffer-/Tag-/Frame-Ports (Exit 16). Mutation vertauscht bei 8bpp High-/Low-Byte: erster Bildpixel scheitert RGB-Koordinatenvergleich (Exit 1).
- GREEN: 11.072.147 Checks, echte Renderer-Raster/Sync/DE/RGB zwei vollständige Frames (8bpp und 1bpp, 262.144 Bildpixel), unabhängige Adress-/Datenscoreboard-Quelle (kein Feedback aus DUT-Lookup), Maximalwort 0x3FFFFFF für beide Modi, Palette-/Mode-/Base-Änderung mitten im Frame wird erst nächstes Frame aktiv. 6 injizierte Misses (Word invalid/Adresse falsch/Frame alt), Schwarz bzw. exakt getaggtes Sprite, Unterlaufdiagnose, sofortige richtige Folgepixel ohne Shift. Sprite-Falschkoordinate/-Frame/außerhalb Bild ignoriert; zwei ungültige Frame-Konfigurationen (Endadressüberlauf, Bit26 gesetzt) blockieren alle Lookups und RGB; Reset im aktiven Bild. Keine physischen Speicheranforderungen, Wortquelle nur logisches Pufferfixture.
- Vorheriger Vollraster-/Resettest ergänzt: leere erweiterte Wortquelle durchgängig schwarz. Alle vorherigen Mode-/Top-/Blitter-/CPU-/Memory-/Host-Regressionen PASS.
- NOT RUN: Frame-Commit-CDC, Linebuffer/Prefetch, tatsächliche Sprite-Daten, Bandbreite/Deadline, HDMI/SDRAM/Quartus/Board. Top-Shadow-VGA noch ohne Commit, keine aktive erweiterte Bilddatenquelle.

## 2026-12-26 M3c — Frame-Commit
- RED tb_vga_commit ohne DUT: Unknown module atlas_vga_commit, Exit 2. Mutation mit pending<=shadow statt pending<=held scheitert bei erstem Frame-Snapshot, Exit 1.
- GREEN 89 Checks bei 10 ns System- und 26 ns Pixelperiode: Anfrage noch während Pixelreset bleibt erhalten; Busy-Commit abgewiesen, Live-Shadow vom Snapshot getrennt, kein vorzeitiges Ack oder Apply, gleichzeitige Capture-/Frame-Grenze deferriert bis Folgeframe; 20 wiederholte Toggle-Wechsel, Fehlergrenze für 8bpp/1bpp, Status erst nach Ack, Reset einer Pending-Operation bei gemeinsamem Boardreset, danach erneute erfolgreiche Übergabe. Keine Metastabilität modelliert.
- GREEN erweiterter Top 147.484 Mode/MMIO-Checks, darunter neue Registersituation über vorhandenes synthetisches CPU-Busfixture: reservierte Commitbits, Status RO, Busy/Reject, Shadow-Änderungen, CPU-Loaderreset, Renderer übernimmt Snapshot an derselben erzwungenen Raster-Frame-Grenze, Invalid-Status bei Adresse mit Bit26, Classic kompletter Adressraum. Kein zusätzliches echtes CPU-ROM-Commit-Programm in diesem Schritt.
- Schema und beide Assembler: 152 Register, 104 Symbole; Legacy-Fingerprint unverändert nach Ausschluss der zwei neuen Symbole. Vollständige frühere Regression siehe Ergebnis unten. NOT RUN: Quartus CDC-Timing-/Skew-/Placement, physischer Display-/SDRAM-Test, Linebuffer/Prefetch/DMA/Deadline.
- Gesamter Regressionslauf Exit 0: test_hack_rtl.py, memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py; bekannte Warnungen unverändert. Alle simulierten Tests sind keine FPGA-Hardware-Abnahme.

## 2026-12-26 M3d1 — Dual-Clock-Linebuffer-Slot
- RED tb_vga_line_slot ohne DUT, Unknown module atlas_vga_line_slot, Exit 2. Mutation Start-Ready ohne Ownership-Ack-Bedingung meldet Fatal „published while pixel reset“ (Exit 1).
- GREEN 2.764 Checks mit Systemperiode 10 ns und Pixelperiode 26 ns: vollständige 32-Wort-Mono- und 256-Wort-Color-Zeilen bis 0x3FFFFFF, korrespondierende Überlaufgrenzen abgewiesen. Lücken zwischen Put-Worten, vorzeitig nicht sichtbar, abschließender Put publiziert, während Pixelreset gefüllter Slot wird nach Freigabe sichtbar, Descriptor gegenüber Live-Eingaben stabil. Erneute Start-/Storeversuche während Pixelownership blockiert; Daten/absolute Tags/Frames exakt in rückwärts einzeln und vorwärts lückenlos registrierten Reads; Index 32 bei Mono und Read ohne Ownership ungültig/Null. Release und Read gleichzeitig: Release gewinnt. Abort beim letzten möglichen Put einer 256-Wort-Zeile, Reset in angefülltem und publiziertem Zustand, keine alten Reads nach Reset (auch gleiche Tag-Wiederverwendung nach Neufill). Epochwechsel 0xFFFF→0 mit explizitem Release; kein vollständiger Scheduler-Wrap-Nachweis.
- NOT RUN: mehrere Slots und Scanout-Lookahead, SDRAM-Prefetch, physische BRAM-/CDC-/Board-/HDMI-Prüfung, Echtzeitbandbreite. Test ist rein RTL-logisch, simuliert keine Metastabilität.
- Vollständige Regression Exit 0: test_hack_rtl.py einschließlich aller bisherigen CPU/ROM/RAM/DMA/Video-Fixtures, memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Simulator/C-Warnungen unverändert.

## 2026-12-26 M3d2 — Dual-Clock-Pool/Renderer
- RED tb_vga_line_pool ohne DUT, unbekanntes Modul Exit 2. Mutation Lookahead h-64 statt h-63: RGB/Miss-Vergleich scheitert beim ersten Bildpixel (h=65 nach Flanke). Mutation ohne Auswahl-Lock scheitert bei später eintreffendem Duplikat, h=204 nach Flanke. Beide Exit 1.
- GREEN 11.921 Checks, 4.608 Bildpixel, echte zwei unabhängige Line-Slots und vga_controller bei 10/26 ns. Scoreboard prüft kanonisch erzeugte Wortdaten und RGB pro Rasterpixel, nicht DUT-Lookup als Datenquelle. 8bpp: falsche Frame-ID (alt und zukünftig), Mode, Base werden verworfen; Zeile 1 vor 0 angeboten, beide gehalten, Slot 0 nach Zeile 0 während Zeile 1 für Zeile 2 neu gefüllt. Fehlende Zeile 3 schwarz, verspätete Zeile hinter Raster entsorgt. Zeile 4 später konkurrierendes Duplikat mit anderem Inhalt aus Slot 0 wird freigegeben und zuvor Slot 1 bleibt Quelle. Zeile 5 während Anzeige publiziert, erste Pixel schwarz und nach gültiger vorheriger Lookahead-Flanke richtige Folgepixel (Miss und Hit beide vorhanden). Nächste Frame-Grenze im Fixture über Renderer-Counter erzwungen, alter Slot entlassen; Mono-Zeilen 0/1 und fehlende 2 korrekt, Invalid-Konfiguration verwirft Slot. Linker/rechter Bildrand schwarz, keine Miss-Diagnose im Rand; Unterlauf sticky bis Framebeginn. Kein neuer physischer oder kompletter Frame-Wrap-Nachweis.
- NOT RUN: System-Prefetch, produktive Top-Wortquelle/SDRAM-Bus, physische RAM-Inferenz/CDC/Quartus/HDMI. Die künstlichen 10/26 ns und direkt befüllten Slots belegen keine Speicherbandbreite.
- Vollständige Regression Exit 0: test_hack_rtl.py, memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Warnungen unverändert.

## 2026-12-26 M3e1 — Frame-Descriptor-Mailbox
- RED tb_vga_frame_mailbox ohne DUT, unbekanntes Modul Exit 2. Mutation Aufnahme direkt auf frame_start statt verzögertem capture erfasst vorherigen Rendererzustand: Fatal „held exact descriptor“ beim ersten realen Frame, Exit 1.
- GREEN zwei Elaborierungen mit unabhängigen Takten 10 ns Sys/26 ns Pixel und 34 ns Sys/14 ns Pixel, jeweils 133 Checks und 22 angenommene Descriptoren. Tatsächlicher vga_controller (natürlicher erster Frame, weitere Grenzen kontrolliert durch Counter-Forcing in Fixture) aktualisiert aktive Mode/Base/Frame-ID/Error; Snapshot stimmt nach Frame-Flanke, Live-Input-Änderung ohne Framewechsel bleibt unsichtbar. Pixelstart vor Sysreset-Freigabe, Sysvalid/Descriptor stabil unter Backpressure. Ein in-flight plus eine wartende Version bleibt verlustfrei (Overrun 0), weitere wartende Frames werden durch jüngste ersetzt (Overrun sticky, In-flight unverändert), nach Annahme ältester In-flight und jüngster Wartender keine veralteten Zwischenversionen. 12 wiederholte gesunde Übergaben, Color-Maximalbasis gültig/1 Wort darüber ungültig, Bit26-Fehler mit abgeschnittener Base und gesetztem Invalid, tatsächlicher 16-Bit Frame-ID-Wrap FFFF→0000 erzwungen. Shared Reset held+queued cancelt, andere Freigabereihenfolge, sauberer Neuempfang und Overrun-Clear. Keine Metastabilitätsmodellierung.
- NOT RUN: produktive Top-Verbindung, Prefetch-State-Machine/Frame-Drain über echten Bus, Zeit-/Wrap-Garantie, Quartus/FPGA/CDC-Placement/HDMI.
- Vollständige Regression Exit 0: test_hack_rtl.py (beide Frame-Mailbox-Clockgeometrien), memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Warnungen unverändert.

## 2026-12-26 M3e2 — System-Prefetch
- RED tb_vga_prefetch ohne DUT, Unknown module atlas_vga_prefetch, Exit 2. Mutation mem_req_valid bei cancelled zurücknehmen: Fatal „held old request despite cancel“, Exit 1.
- GREEN 74.670 Checks, 74.504 angenommene Reads, 74.503 Completions (eine gemeinsame Reset-Cancel), 74.497 Slot-Stores, 527 Starts, 5 Aborts, echte zwei Line-Slots (10/26 ns Clock) und deterministisches Fixture mit künstlicher Read-Funktion der 26-Bit-Adresse (keine SDRAM-Simulation). Vollständige Mono-Fläche 8192 Worte und Color-Fläche 65536 Worte je 256 Zeilen bis 0x3FFFFFF; unabhängiges Scoreboard prüft jedes Slot-Wort, absolute Adresse, Frame-ID, Zeilenbasis/Mode. Beide Slots voll: keine weiteren Reads bis Release. Adressüberlauf/Invalid ohne Buszugriff, neuer gültiger Descriptor löscht Frame-Error. Framewechsel bei angebotener noch nicht angenommener Read-Anfrage mit mehreren neuen Descriptoren, unveränderte Anfrage durch Backpressure, danach alte Error-Completion drainen und jüngsten Frame starten. Framewechsel bei wartender Completion, keine stale Put; neuer Descriptor gleichzeitig mit final möglichem Put gewinnt (31 bestätigte Stores, alte Zeile nicht publiziert). Backendfehler abortiert Teilzeile/Frame, neuer Frame erholt sich. Overrun bei gestalltem Angebot setzt Fault, draint letzte Antwort ohne Store, weitere Frames blockiert bis Shared Reset. Reset bei ausstehender Completion cancelt Backend/Slots gemeinsam, neuer Frame-ID 0 anschließend korrekt. Keine physische Timing-/Wrap-Garantie.
- NOT RUN: Renderer/Mailbox/Pool/Arbiter-End-to-End, reale SDRAM-/HDMI-/BRAM-/CDC-Implementierung, Bandbreiten-/Deadline-Abnahme.
- Vollständige Regression Exit 0: test_hack_rtl.py inklusive 74.670 Prefetch-Checks, memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Warnungen unverändert.

## 2026-12-26 M3e3 — Video-End-to-End
- RED tb_vga_pipeline ohne Wrapper, Unbekanntes Modul Exit 2. Mutation invertiert geliefertes Wort: Fatal RGB-/Adressvergleich erster Bildpixel (Raster h=65 nach Flanke), Exit 1.
- GREEN 6.300.026 Checks, fünf vollständige natürliche 800×525-Rasterframes bei nominal 50/25 MHz, echte vga_controller/Frame-Mailbox/Prefetch/2-Slot-Pool/2-Master-Arbiter. Sim-only read pattern aus voller 26-Bit-Adresse, unabhängiger erwarteter Pixelwert aus Rasterposition, Mode und Basis, Prüfung jedes RGB/Sync/DE, exakte Rasterfortschritte, Miss schwarz/kein Nachshift, Underflow sticky pro Frame, kein Mailbox-Fault. Zweiter Master prüft eigene Read-Responses. Base/Mode zwischen Frames geändert, alter in-flight Read über Boundary gedraint, Error-Recovery.
- Modellmessung (ca. 839.999 gemessene Sys-Takte je Frame, ~16,8 ms):
| Frame | Modus/Backend/Last | Hits | Misses | Video Requests / Responses | Competitor Responses |
|---|---|---:|---:|---:|---:|
| 1 | Mono, frühestmögliche registrierte Antwort, Dauerkonkurrenz | 131072 | 0 | 8192 / 8192 | 163072 |
| 2 | Color, schnelle Antwort, keine neue Konkurrenz | 131072 | 0 | 65536 / 65536 | 1 (auslaufend) |
| 3 | Color, 3 zusätzliche Sys-Takte/periodischer Stau, Dauerkonkurrenz | 1024 | 130048 | 47630 / 47629 | 68836 |
| 4 | Color, schnelle Antwort, injizierter Fehler | 0 | 131072 | 2 / 3 (inkl. alter Drain) | 1 |
| 5 | Mono, schnelle Antwort, nach Fehler | 131072 | 0 | 8192 / 8192 | 0 |
- FRAME 3 ist ausdrücklich kein Deadline-PASS: 2,835 M Video-Worte/s im Modell über Frame gemittelt, weniger als 3,901 M Bedarf (Zeilenmittel 8 Mword/s). Zwei Zeilenäquivalente korrekter Treffer, verfehlte Deadlines durch zu langsames sequenzielles Nachholen. Alle vorhandenen Hits korrekt; alle fehlenden Rasterpositionen schwarz. Frame 4 eine Fehler-Completion (Video und Backend getrennt gezählt), kein falscher Pixelerfolg; Frame 5 vollständig erholt.
- NOT RUN: produktive Top-Anbindung, konkrete SDRAM-Initialisierung/Refresh/Throughput, Hardware-Synthese oder physische BRAM-/CDC-/HDMI-Freigabe.
- Vollständige Regression Exit 0: test_hack_rtl.py einschließlich 5-Frame-Pipeline-Messung, memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Simulator/C-Warnungen unverändert.

## 2026-12-26 M3e4 — Erweiterter Top / Video-Master
- RED tb_atlas_video_top gegen alten Top: Elaborierung fehlende Video-Bus-/Prefetch-/Config-Signale. Mutation setzt Arbiter-Slice video req_write=1: Fatal „video request read-only at arbiter backend“, Exit 1.
- GREEN 1.450 Checks im tatsächlichen erweiterten Top: ROM über HPS geladen, CPU setzt VGA-Mode und Base=0x10001, schreibt Commit und pollt VGA_STATUS. Default-Mono-Frame versucht Adresse 0; nach Frame-Commit Color-Frame versucht 0x10001. Beide echte Bus-Error-Responses, Daten 0 mit Error=1, keine Word-Valid und keine weiteren Reads dieses Frames; CPU sieht gültigen Commit und setzt RAM-Sentinel trotz Video-Error. Kontrolliert erzwungene Frame-Grenze (keine doppelte Grenze) und sichtbarer Pixel h64/v112 im Fixture: schwarzer Hintergrund mit Underflow. CPU-only Reset lässt Video-Prefetch-Error erhalten und startet keinen zusätzlichen Read im selben Frame. Ungültige Base Bit26=1 per echtem ROM-Programm: aktives Invalid/Prefetch-Error, keine weitere Memory-Anforderung. Gestallte Backend-Annahme (force shared_req_ready=0) und gemeinsamer Boardreset in Classic: keine stale Anfrage/Antwort, Prefetch-Status zurückgesetzt. 4 Video-Master-Annahmen, 3 tatsächliche Error-Completions (eine Shared-Reset-Cancel vor Backend-Annahme). Classic-Isolation und Read-only-Backend-Nutzlast geprüft; keine Hardware-/physische Pinbehauptung.
- NOT RUN: Top mit physischem SDRAM, BRAM/CDC/Quartus/HDMI, eindeutige 8bpp-Deadline unter Buslast. Vollständige natürliche Raster im sim-only Backend M3e3, hier verkürzte Rastergrenzen/echte Top-Verdrahtung.
- Vollständige Regression Exit 0: test_hack_rtl.py (147.484 Modechecks, 1.327 Bank-/Blitter-Topchecks, 1.450 Video-Topchecks, unveränderte M3e3-Fünf-Frame-Messwerte), memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Simulator/C-Warnungen unverändert.

## 2026-12-26 M3e5 — Rasterprogress / Stale-Line-Skip
- RED tb_vga_progress fehlendes Modul Exit 2, tb_vga_prefetch neue Progress-Ports fehlen Exit 3. Mutation Frame_Start nicht ausschließen: Fatal bei Rückwärts-Floor im alten Frame FFFF. Mutation stale_line immer 0: Fatal beim erwarteten Abort unter angebotener gestallter Anfrage. Beide Mutationen Exit 1.
- GREEN Watermark 17 Checks je zwei Taktraten 10/26 ns und 34/14 ns: frühes Pixel vs. Sysreset, coalescing schneller Sprünge, Floor0 vor Bild bis h575 in Zeile0, ab h576 nächster Floor, Floor255→256 letzte Zeile, Wrap FFFF→0 unter Ausschluss des alten Frame_Start, gemeinsamer Reset und gestaffelte Freigabe. Logisches CDC, keine Metastabilitätsmodellierung.
- GREEN Prefetch 74.744 Checks, 74.633 angenommene Reads / 74.632 Completions (eine Shared Reset-Cancel), 74.623 Stores / 532 Starts / 7 Aborts. Frühere vollständige Mono-/Color-Frames und Fehler-/Reset-Regression. Neue Tests fremdes Epoch-Watermark ignoriert, passender Floor5 abortiert alte Teilzeile trotz unangenommenem Request, hält alte Adresse durch Drain; Floor9 während Drain ergibt Recovery-Zeile11, richtige Daten/Tags; Floor256 stoppt Arbeit, Shared Reset mit gleicher Frame-ID beginnt neue Zeile0.
- GREEN fünf natürliche vollständige Rasterframes im selben 50/25-MHz-Backendmodell wie M3e3, 6.300.026 Prüfungen / 655.360 Bildpixel. Mono schnell+Konkurrenz: 131072/0 Treffer/Miss. Color schnell ohne neue Konkurrenz: 131072/0. Color-Stress (3 Unterbrechungs-/Latenztakte plus periodischer Stau und konkurrierender Master): 33280/97792 (vorher 1024/130048), 29656 Video-Requests/Responses, 81674 konkurrierende Responses in 839999 Sys-Takten. Keine Rasterverschiebung, jeder Treffer RGB-korrekt und Miss schwarz. Fehlerframe 0/131072 mit genau einer Video-Error-Completion, folgender Mono-Frame 131072/0. Modellverbesserung 32,5× Treffer, aber klar noch kein Last-Deadline-PASS. Keine physische Speicherbandbreite abgeleitet.
- Vollständige Regression Exit 0: test_hack_rtl.py inklusive 74.744 Prefetch-Checks, 2×17 Watermark-Checks, 6.300.026 Pipeline-Prüfungen und unveränderte Top-Integration; memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py. Bekannte Warnungen unverändert. NOT RUN: physische SDRAM-/BRAM-/CDC-/Quartus-/HDMI-Abnahme.

## 2026-12-26 R0.1 — Browser-Classic-Runtime
- `python3 Software/simulator/test_runtime.py` Exit 0. Generiertes HTML entspricht kanonischen Assembler-Funktionstabellen. JavaScript-CPU: 41.155 bereits vorhandene unabhängige Python-Oracle-Vektoren (A,D,PC sowie tatsächlicher M-Write verglichen); 1.800 Instruktionswörter identisch zum Python-Assembler inkl. sämtlicher comp-/dest-/jump-Kombinationen.
- ASM-/HACK-/BIN-Parser-Grenzfälle, Classic RO-KBD, reservierte Adressen in Anlehnung an Top inert, CPU-/Kaltreset getestet. Drei eigens erstellte Demos: 21+21=42, RAM-Zähler, 8192 Screen-Worte und Key-Echo RAM[0]/SCREEN. UI-Ereignisse (Init, Run/Step/Pause, Breakpoint, RAM schreiben, Reset, Screen, Keydown/up, Invert) im DOM-Hostfixture geprüft.
- NOT RUN: echte Browser-Visual-/Interaktionsabnahme, echte Originalprogramme in voller Breite, Hack+ oder physisches FPGA-/Timing-Verhalten. Kein neuer Hardware-Milestone-PASS.

## 2026-12-26 M3e6 — bounded Read-Burst-Arbiter
- RED tb_mem_burst_arbiter ohne DUT, unbekanntes Modul Exit 2. Mutation mem_rsp_ready immer bei STREAM statt Elastic-Buffer-Backpressure: Fatal „backend blocked by owner stall“, Exit 1.
- GREEN zwei Elaborierungen MASTERS=1 und =3, MAX_BURST32: 11.724/17.556 Checks, 58/74 Grants, 54/70 Backend-Kommandos, 682/698 Response-Beats, je vier lokale ungültige Requests. Alle Wortzahlen 1..32 mit exakt maximalem Endwort 0x3FFFFFF, Single Read/Write, unzulässiges Write mit len2, len0, len33, Adressüberlauf, frühe/mittlere/letzte gültige Error+Last, Error-/Write-Daten Null. Commander-Payload an Eingängen nach Annahme verändert, gespeicherter Backend-Request trotz Ready-Stalls stabil. Alle anderen Master ready/valid während Owner-Stall ohne fremde Daten oder Grants; RR-Wahl bei konkurrierenden Masken und begrenztem Quantum. Backend hält zweiten Beat bis Owner des ersten annimmt, gleichzeitiger Consume/Refill getestet; 32 aufeinanderfolgende erfolgreiche Beats ohne Blase bei bereiten Endpunkten. Frühes Backend-Valid vor Command-Handshake nicht angenommen bis STREAM. Early Last, missing Last, Error ohne Last führen zu terminalem Error/Last und Fail-stop bis Shared Reset. Reset mit gebufferter nichtterminaler Antwort; neuer Einzeltransfer nach Reset sauber. Keine echte Latenz-/SDRAM-Implementierung, Backend-Daten/Framing vom Testfixture getrieben.
- NOT RUN: Video-Burst-Prefetch/Legacy-Integration, SDRAM-Burst-Controller, tatsächliche Farbmodus-Deadline unter Last mit Burst, physische FPGA/Timing-/RAM/CDC-Abnahme. Alter Top-Bus unverändert.
- Vollständige Regression Exit 0: test_hack_rtl.py (einschließlich N1/N3 Burst-Arbiter 11.724/17.556 Checks und unveränderte M3e5-Rastermessung), memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py, Software/simulator/test_runtime.py (41.155 CPU-Vektoren, 1.800 Assemblerwörter, Demo/UI-Fixture). Bekannte Simulator-/C-Warnungen unverändert.

## 2026-12-26 M3e7 — Burst-Prefetch
- RED tb_vga_burst_prefetch ohne DUT, unbekanntes Modul Exit 2. Mutation beendet alte Operation auf erstem Beat statt tatsächlich letztem Beat beim Cancel: Fatal „old burst drains, no stale put“, Exit 1.
- GREEN zwei Elaborierungen QUANTUM32 und QUANTUM7: 278.650/304.062 Checks, 2.322/10.814 Kommandos, 74.213/74.113 Response-Beats, 74.112/74.087 Slot-Stores, je 530 Line-Starts und 7 Aborts. Tatsächliche zwei Dual-Clock-Slots, deterministisches addr-Pattern-Backend, keine physische SDRAM-Simulation. Vollständige 256 Zeilen 1bpp/8bpp bis 0x3FFFFFF (8.192/65.536 Worte) mit unabhängiger Prüfung jedes Wortes/Descriptors und jedes Chunk-Starts/Restlängen, Quantum7 erzwingt kürzere letzte Chunks; beide Slots voll blockieren zusätzliche Commands. Ungültige Frame-Endadresse ohne Buszugriff. Slot-Ready blockiert Backend-Beat; neuer Frame abortiert Slot, alter Batch vollständig bis Last gedraint, jüngster Frame startet korrekt. Framewechsel bei noch unangenommenem Kommando hält Adresse+Len; stale Watermark beim finalen Beat verhindert Veröffentlichung. Gültiger mittlerer Error+Last abortiert Frame, Folgeframe erholt sich. Frühes Last/missing Last führen Fault, bei missing Last weiter drain bis explizitem Terminal, keine Put-Reassign. Arbiter-Protocol-Fault während Burst und gemeinsame Resets verifiziert.
- Burst-Pipeline QUANTUM32 elaboriert (separate Source-Compile), Legacy-Pipeline bleibt Default1; neue Length/Last/Protocol-Fault-Ports explizit am Legacy-Top verbunden. NOT RUN: vollständige Burst-Raster-Lastmessung, neuer Arbiter im Top, konkrete SDRAM-/BRAM-/CDC-/Quartus-/HDMI-Abnahme.
- M4a Hack+ Interrupt-Plan in Doc/HACK_PLUS_IRQ_PLAN.md dokumentiert; noch keine IRQ-RTL-/ABI-Tests.
- Vollständige Regression Exit 0: test_hack_rtl.py (Burst-Prefetch Q32/Q7, Burst-Arbiter, unveränderte Legacy-Raster- und Top-Ergebnisse), memory_map.py --check, test_memory_map.py (9), test_input_daemon.py, test_assembler_bounds.py (11), test_hack_ref.py (12), m0_smoke.py, Software/simulator/test_runtime.py. Keine Hardwareabnahme.

## 2026-12-26 M3e8 — End-to-End Burst-Rasterlast
- GREEN 6.300.030 Prüfungen / 655.360 sichtbare Bildpixel bei 50/25 MHz, tatsächlicher Renderer, M3e7 Q16 Pipeline und M3e6 Drei-Master-Arbiter. Zwei saturierte Single-Word-Konkurrenten prüfen alle eigenen Daten und Last; sim-only Backend mit 3 weiteren First-Word-Takten plus periodischen Request-/Interbeat-Lücken im Stress. Kein physisches SDRAM-Modell.
| Frame | Modus / Last | Treffer | Misses | Video Commands / Beats | Konkurrenten / Responses |
|---|---|---:|---:|---:|---:|
| 1 | Mono schnell + zwei Konkurrenten | 131072 | 0 | 512 / 8192 | 103784 / 103784 |
| 2 | Color schnell | 131072 | 0 | 4096 / 65536 | 1 / 1 |
| 3 | Color Stress + zwei Konkurrenten | 131072 | 0 | 4096 / 65536 | 43854 / 43853 |
| 4 | Color injizierter Fehler | 0 | 131072 | 1 / 1 | 1 / 1 |
| 5 | Mono, Erholung | 131072 | 0 | 512 / 8192 | 0 / 0 |
- Unabhängiger Raster-/RGB-/DE-/Sync-Vergleich; jeder Frame 839.999 beobachtete Sys-Takte (~16,8ms), korrekte Datenfolge und exakte Command-/Beat-Anzahl in erfolgreichen Frames. Stress ist mit Q16 in diesem abstrakten Modell missfrei und beide Konkurrenten machen Fortschritt. Error=1/Last=1 beendet fehlerhaftes Frame mit schwarzem Bild, Folgeframe erfolgreich. Kein Fault oder Rasterstall. Nicht direkt eine physische Geschwindigkeitsmessung oder Worst-Case-Garantie.
- NOT RUN: produktiver Q16 Top-Burst-Bus und physischer SDRAM-Controller/DMA/Refresh/Timing, Quartus, Board-/HDMI-/BRAM-/CDC.

## 2026-12-26 M3e9 — Q16 im eigentlichen Top
- Mutation Top BURST_WORDS=1 statt16 bei neuem Top-Test: Fatal „video Q16 master only in Hack+“, Exit 1.
- GREEN tatsächlicher HPS-ROM-Video-Top 1.450 Checks/4 Video-Kommandos/3 terminale Error-Responses (eine gemeinsame Reset-Cancel), Q16 read-only Command am Backend, Error+Last und 0 Daten, kein Protokollfault, CPU-Programm/Fortschritt/Invalid-Config/Classic/Reset gemäß M3e4. Bank-/Blitter-Top 1.935 Checks, terminale Legacy-Einzelwortantworten und kein Protokollfehler, bestehendes korrektes Fail-stop/busy/error erhalten. Mode-Top 147.484 Checks unverändert. Kein echter farbiger SDRAM-Read im tatsächlichen Top vor Controller-Anbindung.
- Full regression after M3e8/M3e9 Exit 0: test_hack_rtl.py including legacy and Q16 five-frame raster tests, Top-/CPU-/DMA-/Burst tests, memory_map.py --check, test_memory_map.py, test_input_daemon.py, test_assembler_bounds.py, test_hack_ref.py, m0_smoke.py, Software/simulator/test_runtime.py. Known warnings unchanged; no physical hardware test.

## 2026-12-26 — M3e10 — Grafikdiagnose
python3 Tools/test_video_diag.py: PASS Board-Diagnose-Core 1.260.001 Checks/131.072 Farbpixel unter künstlicher Konkurrenz; PASS HDMI-I2C-Init 66 Checks (alle 31 Transaktionen, NACK, blockierter SCL); PASS Board-Top-Elaboration. Unbenutzte Pins im QSF ausdrücklich hochohmig vorgesehen. RTL-Icarus-Hinweise zu constant selects wie zuvor. Kein Quartus-/Fitter-/TimeQuest-/ADV7513- oder GPIO-SDRAM-Hardwaretest, keine .sof.

- Auch separat aus geliefertem ZIP entpackt und erneut getestet: dieselben drei PASS-Ergebnisse.

## 2026-12-26 — M3e11 XSD-Pinvertragsprüfung
- Original rev 2.5 Schaltplan (P1) visuell geprüft; 36 GPIO0 FPGA-Pins mit
  DE10-Handbuch Fig. 3-20 und unabhängig MemTest Pin-Set abgeglichen.
  DQ-Nummern gegenüber MemTest innerhalb Byte-Lanes teils permutiert.
  4 Pins nicht FPGA-GPIO: 11 NC auf 5V Header, 12/30 GND, 29 VCC 3,3 V.
- `python3 Tools/test_xsd_pins.py` PASS 36 eindeutige Pads gegen PDF,
  Richtungen und Signalabdeckung. Kein physischer Anschluss-/IO-Timingtest.
- Controller-Entwurfsvertrag für 50MHz, 2 Chips, Adresssplit,
  getrennte Init/Refresh, DQM-Alias und Burst-/Backpressure offen zur
  RTL-Implementierung. Keine Speichercontroller-Funktionsbehauptung.

## 2026-12-26 — M3e10 Quartus-Hotfix 1
Erster realer Quartus Prime Lite 25.1std.0 Build 1129: Analysis & Synthesis fehlgeschlagen, Fehler 10170/10112 an beiden Prefetch-Recovery-Ternaries; QSF-Braces führten zu ungültigen Knotennamen (136021). Kein Fitter-/Timing-Report. Korrektur: Leerzeichen zwischen Zahl-Literal und Fragezeichen; QSF -to ohne Braces wie Stage A. Static Regression reproduziert und verhindert diese Fälle; isolierter Video-/I2C-Hosttest danach wieder PASS, kein zweiter Quartus-Lauf bestätigt. Warnung async_reg nicht erkannt; vor Loading physische Synchronizer-/Timing-Prüfung notwendig.

## 2026-12-26 — M3e12 XSD maintenance
`python3 Tools/test_xsd_rtl.py`: 56.121 Checks PASS, 50 MHz logische
Kommandotakte, beide Chips PRE/REF/REF/MRS, 200-us-Startwartezeit,
periodischer Refresh ≤350 Zyklen je Chip unter 96-Takt-Workerlast,
letzter zulässiger Grant, absichtlich zu lange Belegung sticky fault,
kein Wartungsbefehl beim Worker, Reset komplett neu. Mutation
Refresh trotz Busy am Cutoff: FAIL bei 10249 Takt (unerwarteter Fault).
Pinmanifestcheck PASS. Kein SDRAM-Datenmodell, kein PHY/Fitter/Hardware.

Gesamte vorhandene Hack-/Memory-Map-/Input-/Assembler-/Host-Runtime-/Video-Diagnose-Regression im M3e12-Stand Exit 0.

## 2026-12-26 — M3e13 XSD Transferworker
`python3 Tools/test_xsd_rtl.py`: M3e12 56.121 PASS, M3e13 59.678
Checks PASS. 256 Länge/Offset-Kombinationen, Row-/Bank-/Chipwechsel,
Range bis 0x3FFFFFF, 3 physische WRITE+Readback, 4 ungültige Requests,
stalled grant/Reply, Reset während READ, kein extra Reply. Fixture
überwacht exakte ACT/Column/Chip/Bank, BL8-Alignment, DQM=00 beim
Datentransfer, WRITE-Daten/-Adresse, NOP ohne Ownership, zurückgepufferte
Ergebnisworte, tRCD/RAS/RP/WR. 780 ACT, 776 READ, 3 WRITE, 779 PRE,
ein ACT durch Reset abgeschnitten, maximal 80 Busy-Takte. Mutation
READ nicht BL8-aligned FAIL bei Offset1. Kein reales SDRAM oder
PHY-Modell, keine Quartus-/Board-Freigabe.

## 2026-12-26 — M3e14 kombinierter XSD-Backend-Test
`python3 Tools/test_xsd_rtl.py`: alle drei Benches PASS. Backend
101.093 Checks, unabhängiges Kommandomodell 74.766; 264 Requests und
4.263 Responses, beide Chips 189 periodische Refreshes, max Abstand
314/350 Takte und max Busy 80/96. 256 Länge/Offset-Kombinationen
über Chipgrenze, Write/Readback beider Chips, gesperrte Antworten
bis 700/750 Takte pro Beat, illegale Requests ohne Speicherzugriff.
Modell prüft power wait, Init, aktiven Row, tRCD/tRAS/tWR/tRP/tRFC,
BL8/DQM und DQ-Ownership. Mutation Worker-Addr DQM=11 FAIL beim
ersten READ. Kein herstellerkalibriertes elektrisches Modell und
keine Quartus-/FPGA-Freigabe.

## 2026-12-26 — M3e15 VGA-XSD-Kommandolast
`python3 Tools/test_xsd_rtl.py --graphics`: auch isolierte und
kombinierte XSD-Benches PASS. Q16, 50/25 MHz, vier physisch
unabhängige logische Rasterframes: Mono mit Konkurrenz, Farbe ohne
neue Konkurrenz, Farbe mit zwei gesättigten Lesemastern, Mono mit
Konkurrenz. Je 131.072 Hits, 0 Misses, 0 Backend-Errors. Farb-Stress
4.096 Befehle/65.536 Videoworte, Konkurrenz 14.750/14.749,
839.999 sys Takte. Insgesamt 5.040.026 Raster-/6.184.000
SDRAM-Kommando-Checks, je Chip 14.175 periodische REF, höchster
Refresh-Abstand 259 von 350. Keine reale PHY-/TimeQuest-/SDRAM-
Messung; ältere synthetische Last-/Fehler-Recovery-Bench unverändert.

## 2026-12-26 — M3e16 Halbtakt-PHY logische Prüfung
`python3 Tools/test_xsd_rtl.py`: alle vier Benches PASS. PHY-Bench
102k Buschecks (exakt 101.093), 74.766 Modellchecks, 264 Requests,
4263 Responses, REF 189/189 max Abstand 314, max worker80.
Behavioral-Clock ideal, SDRAM tAC/tHZ als pauschale 5,4 ns
simuliert, DQ physisch modelliert als Tri-State-Leitung.
Falsche Phase mutiert: Readback beim 1. Request FAIL. Kein
ALTDDIO-Quartus-Fit und keine PCB-/FPGA-IO-Verzögerungen gemessen.

## 2026-12-26 — M3e17 XSD-RAM-Diagnoseprojekt
`python3 Tools/test_xsd_pins.py`: PASS 36 exakte SDRAM + 8 Board IOs,
keine Duplikate. `python3 Tools/test_xsd_rtl.py`: alle fünf Benches
sowie Board-Top-Elaboration PASS. Testcore 16.080 Checks /23.420
unabhängige Modellchecks, 372 Write-Kommandos/121 Reads, erster
vollständiger Zwei-Polaritäten-Pass, gezielter DQ-Bitfehler wird
anschließend als Adressgruppenfehler erkannt und gelatcht; Refresh
läuft weiter. Alle schnellen XSD- und Video-Hosttests nochmals aus
entpacktem kombinierten ZIP PASS. HDL-Top mit Behavioral PHY nur
elaboriert; echte Quartus-/Fit-/TimeQuest-/Board-Prüfung fehlt.

## 2026-12-26 — M3e18 opt-in XSD-Gesamttop
`tb_atlas_xsd_top`: 22.972 Checks PASS, HPS-Loader installiert
70 echte Instruktionsworte. CPU schreibt 0x1234 und 0x5678 über
Bankfenster in verschiedene physische Chips, liest beide
fehlerfrei und getrennt zurück; Blitter-FILL an 0x100 ergibt A5A5
in CPU-Readback; Video erhält Daten zugleich. Classic-Traffic=0,
CPU-only Reset behält XSD-Init. Injizierter Deadline-Fault hält
terminal error/data/last 12 Zyklen stabil unter Backpressure,
anschließend CPU Bank-Failstop ohne malformed framing. Kein analoger
PHY oder realer Speicher, kein Synthese-/Timing-Run. Kanonische
Map weiter 152 Register/104 Symbole, Adressen unverändert.

Gesamte bisherige Hack-/Default-/Classic-/Bus-/Memory-Map-/Input-/
Assembler-/Runtime-/Video-/XSD-/Vier-Frame-Grafikregression Exit 0;
der nachträglich erweiterte Fault-Stall-Test separat 22.972 PASS.

## 2026-12-26 — M4a1 IRQ-Controller isoliert
131.422 Checks PASS: sämtliche 65.536 Kombinationen aus pending/
enable-mask, Priorität/Vektor, Pending trotz Maskierung, global
enable, Set-Wins bei gleichzeitigem ACK, nichtverschachtelte
Entry/Return-Handshake, unquittierte Ereignisse retriggern,
Control-Write unterdrückt gleichzeitigen Accept, Classic löscht/
sperrt Controller. Mutation ACK gewinnt FAIL bei Check46.
Test in Tools/test_hack_rtl.py aufgenommen; neue Bench separat
ausgeführt, vollständige Regression vorheriger M3e18 PASS.
Kein CPU-Kontext oder physischer IRQ-Pfad implementiert.

## 2026-12-26 — M4a2 präziser IRQ-CPU-Kontext
`tb_hack_irq_cpu` SYNC=0 und SYNC=1 je 59 Checks PASS.
Held simultaneous AMD+M-Write and taken jump, old-A store,
post-retire A/D/nextPC, handler overwrite then restore, no nesting,
IRQ on A-instruction at PC wrap, Classic gate, reset midhandler,
held M+1 RMW with resolved late data and taken jump. Mutation
sichert vor statt nach Retire: FAIL beim ersten Return.
`python3 Tools/test_hack_rtl.py` full regression including IRQ,
41.155 classic vector checks, XSD-Top, graphics old fixture PASS.
MemoryMap/Input/Assembler/Runtime/Video-Diagnose/XSD fast tests PASS.
Keine CPU-IRQ-Top-Anbindung oder physische FPGA-Abnahme.

## 2026-12-26 — M4a3 tatsächlicher CPU-/MMIO-/IRQ-Top
- `tb_atlas_irq_top` Default XSD=0 und opt-in XSD=1 je 1.005 Checks
  PASS, tatsächliches HPS-Loader-Programm, 3 Entries/3 Returns.
  Timer nach echtem Countdown, VBlank über erzwungene repräsentative
  tatsächliche Rastergrenze und echte CDC, Blitter Error im
  Unavailable-Modus bzw. Done im XSD-Modell. Handler schreibt ACK
  und IRQ_RETURN; A/D/PC vollständig wiederhergestellt, kein
  doppelter IRQ, CPU-only reset löscht Controller und Kontext.
- VBlank CDC 10/26 und 34/14 ns Halbperioden: 515/234 Checks und je
  26 Ereignisse, Reset bei ungeradem Toggle kein Phantom.
- Device event Bench 65.595 Checks: Timer Ablauf zweimal obwohl
  sticky Overflow gehalten, Disable/W1C; Blitter Done einmal,
  Transferfehler einmal und zweimal invalid start jeweils Error.
- Kanonische IRQ-MMIO Map: 166 Register/118 Symbole, 14 neue IRQ-
  Symbole, Legacy-Fingerprint unverändert, 0x6476/77 Löcher.
- NOT RUN: reale FPGA-IRQ-Ausführung/CDC-Placement oder Quartus
  Gesamttop, Audio-/UART-/Input-I/O-Quellen verborgen/inaktiv.

Full existing Hack-/XSD-/IRQ-/MemoryMap-/Input-/Assembler-/Runtime-/Video-/SDRAM-Diag regression Exit 0.

## 2026-12-26 — M4b1 Audio/PCM/MIDI/HDMI transport
- PCM voice 1.107 Checks PASS (32 requests, 52 sample strobes,
  high/low byte order tested via marker bytes, odd length, max range,
  FIFO depth 4, exact sample period/loop, stalled offer and accepted
  response drain on stop, underrun silence/resume, DMA error,
  status clear). Byte-swap mutation FAIL.
- I2S serializer 520 checks /256 serialized bits, sample pairs,
  MSB delay, 32-slot, BCLK ratio, underrun; shifted-bit mutant FAIL.
  Audio mailbox 295 checks each for 10/41 and 34/14 clock ratios,
  coherent pairs/stalls/reset. Bridge 535 checks/512 bits plus
  exactly one injected transport fault after startup.
- MIDI RX standalone valid stop/overrun/framing/clear 6 Checks;
  sound core 18.114 checks four voice ownership, signed volume mix,
  PSG period/volume, nominal 31.25k MIDI byte/ready read-clear.
- Actual Hack+ top XSD=1 574 checks: CPU writes two SDRAM words,
  4 correct PCM bytes at rate1000, entry/return refill IRQ1;
  XSD=0 479 checks terminal DMA error IRQ0, no fabricated sample.
- VGA/XSD+Audio: 5.040.027 raster / 6.217.550 model checks,
  four 131.072-pixel frames with 0 misses, 6444 audio-word replies,
  3215 samples ×4=12860 checks and zero PCM faults, rate1042
  (50MHz/1042≈47.98k samples/s), two saturated competing readers.
  Stress-Color competitors 13.922/13.921 replies, video 65.536 words,
  max REF gap267/350. Logic command model only, no physical bandwidth.
- Full Hack/XSD/IRQ/Audio/MemoryMap/Input/Assembler/Runtime/
  Video-/XSD-RAM diagnostic host regression Exit 0. Canonical
  183 registers,135 symbols, legacy fingerprint unchanged.
- NOT RUN: real audio PLL generation, ADV7513 audio-I2C, timing
  placement, actual output to HDMI, analog/digital audio quality.

## 2026-12-26 — M3f1 Sprite-Compositor
`tb_atlas_sprite_compositor`: 3.102 Checks PASS inklusive 16x16
Koordinaten in allen vier Flipkombinationen, Wortindex und Byte,
Transparenz, alle 16 Prioritäten, behind-opaque, Bildclip,
fehlender/alter Frame und Farb-/Enable-Gates. Priority-Mutation
"letzter gewählter Sprite" FAIL. Kein Tilecache, DMA, CDC oder
physischer Renderpfad im Top. Zusätzlich M4b1
`python3 Tools/test_xsd_rtl.py --audio-graphics` reproduziert
4 missfreie Rasterframes und 12860 korrekte PCM-Samples Exit 0.

## 2026-12-26 — M3f2 Sprite-Tileloader
`tb_atlas_sprite_tile_loader`: 4.573 Checks PASS. Alle 16
Tiles 128 Bursts/2048 exakte Wortadressen und Daten, Snapshot
unabhängig von späteren CPU-Änderungen, invalid range/ein Error
transparent, stabile stalled publish, newer-frame cancel sowohl
vor Req-Handshake als auch mitten in Response (drain, no stale
writes), malformed early-last sticky fault und shared-reset
recovery. 141 req/2193 Writes, 8 Starts/3 Aborts/5 Commits.
Mutation stale Writes bei Cancel erzeugt FAIL. Nur isolierter
Systemdomain-Loader, keine Bankownership/CDC oder Synthese.

## 2026-12-26 — M3e10 real Quartus build HF1 / timing profile HF2
Real build Quartus 25.1std.0 Lite: Analysis & Synthesis,
Fitter and Assembler successful, actual .sof produced.
695/41910 ALMs (2%), 741 registers, 8192 block-memory bits
(two RAM blocks), 41 IOs, 1 DSP. All 41 fitted pin names,
package-pin assignments, 3.3V LVTTL checked against QSF.
All XSD GPIO0 pads unused input with WEAK_PULLUP (not requested
pure tristate), so do not load yet. TimeQuest clocks clk_50/clk_25,
worst setup +2.866/+12.847 ns; hold clk_50 fast -40°C
-0.079 ns, TNS -0.459; other listed corners positive.
6 async/external input ports and 36 output ports unconstrained.
Fitter All Paths hold optimization already default, Auto Fit
seed1. HF2 requests Standard Fit, MAXIMUM router optimization,
seed2, explicitly RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP
AS INPUT TRI-STATED (also XSD diagnostic), forwarded HDMI
generated inverted clock and ADV7513 video tSU1.8/tH1.3
plus provisional 2ns external skew budget. No fake SDC exceptions
or timing pass claim. Rebuild/report requested, no physical load.

## 2026-12-26 — M3f3 Sprite Cache/CDC/Lookahead
`tb_atlas_sprite_cache`: 77 Checks je 10/26 und 34/14 ns
Halbperioden PASS, pausierter Pixelclock beide Bankreservierungen,
matching-first metadata, duplicate/stale release, all 16 read
words, tag mismatch, partial abort, illegal write and shared reset.
Bank-selection-mutant FAIL. `tb_atlas_sprite_pipeline` zwei
natürliche 800x525-Frames mit 16 Sprites, 1.686.048 Checks, 6049
exakte Spritepixel, 256 Q16 read bursts/4096 Worte, CPU Änderung
während Fill wirkt erst ab Folgeframe. No deadline miss, fault or
stale tile. Dedicated synthetic memory, not five-master XSD
stress nor actual Quartus inference.

No-lookahead mutation: FAIL at first image coordinate (64,112),
confirming the raster scoreboard detects a one-pixel/lost-tag error.

## 2026-12-26 — M3f4 actual top / five-master graphics and PCM
Actual XSD top (`tb_atlas_sprite_top`), 571 checks: HPS-loaded
Hack program writes actual MMIO, Classic isolated, 8 Q16 sprite
reads/128 words, independent first-pixel RGB after color commit,
no underflow, mode reset clears sprite cache. One accelerated frame
boundary, natural first visible raster position, behavioral PHY.
`tb_vga_xsd_audio_sprite_pipeline` Q16 actual logical backend and
independent command chip model: 5,568,435 raster and 6,221,676 chip
checks; 4 natural 800x525 frames: mono, color, saturated color, mono.
524,288 valid image pixels, none missed; exactly 128/2048 sprite burst/
word counts each color frame and 2056 visible sprite pixels each;
zero sprite/PCM/video/protocol faults, 6444 audio reads, 12,860 exact
sample bytes (3215/voice, period 1042), stress competitors 13765/13764,
max refresh gap 267 clocks; 14174 refreshes per chip. This fixture is
reproducible with `python3 Tools/test_xsd_rtl.py --sprite-graphics`.
Physical 32 RAM-bank inference, CDC, time closure and board test open.

Renderer opacity scoreboard: 12,153,147 checks, independent
background before sprite overlay, 262144 pixels and 6 deliberate misses.

## 2026-12-26 — M4b2a qualified digital HDMI audio link
`tb_atlas_hdmi_audio_link` 6708/6807 checks at 10/41 and 34/14 ns
half periods: MCLK forwarding, zero BCLK/data and idle LRCLK during
unqualified lock/reset, decode coherent fresh left/right 16-bit
samples, one fault on lock loss with MCLK stopped, no readiness before
actual MCLK activity on relock, no repeated fault or stale audio after
restart, board reset no fault. Mutating ready to depend solely on the
system reset fails the stopped-MCLK relock check. Actual PLL/sink not
tested; this is board-facing digital logic only.

M4b2a-HF: lock-ready loss sampled via an additional two-stage
system synchronizer and registered pulse (no raw async event).
Added off-edge fault assertion: previous code FAIL, revised PASS
6709/6808 checks. Full M4b2a RTL suite 61 PASS summaries, prior
revision; revised isolated link tests passed both ratios.

## 2026-12-26 — M3e10-HF3 precise cross-clock hold investigation
HF2 real Quartus fit/assembler PASS, 695 ALMs, 743 registers, 2 RAM
blocks, all 41 assigned ports/pins match. All 36 unused XSD pins are
reserved high-Z, no weak pullups. HDMI output setup/hold positive.
Fast 1100mV −40C hold −0.060ns/TNS −0.294ns. Per-clock TimeQuest
report restricted to clk50→clk50 returned worst +0.157ns; unrestricted
20 hold paths reported seven violated, all clk25→clk50: four progress
bundle bits, two frame descriptor bits, first progress request sync
stage. No intra-system hold violation in the detailed report. Related
clocks previously shared coincident edges; HF3 opt-in diagnostic
pixel divider toggles on the *physical reference falling edge*, SDC
-edges {2 4 6} describes the 10ns phase offset. This replaces coincident
rising-edge transfers by nominal 10ns half-cycle setup/hold budgets
in both directions. No false paths, multicycle exceptions or altered
external delay profile; actual setup/hold/clock routing must be checked
in new Quartus report. Original Stage A/full top keep default phase.
New bench `tb_video_diag_top_phase`: old clock fails phase check;
new actual diagnostic top passes 3,360,040 checks, all 131072 image
pixels with stress+slow, exact forwarded inverse and period, 31 I2C
writes and expected LED outputs. Existing diagnostic core and ACK/NACK/
stretch I2C tests pass. Exact independently packaged HF3 (only clock,
board top, SDC changed from HF2 tested source) full-frame PASS.
No physical timing sign-off or FPGA programming yet.

### HF3 actual Quartus check (26.12.2026 14:05, Natal)
Revision video_diag_hf3, Quartus 25.1std.0 Lite, device 5CSEBA6U23I7,
flow/map/fitter/assembler successful. 695 ALMs / 41910 (2%), 747
registers, 8192 block bits / 2 M10K, 41 pins, 1 DSP. TimeQuest all
reported corner TNS 0.000; worst setup +4.071ns (clk50), worst hold
+0.130ns (clk25 Fast −40C), HDMI setup +11.502ns, HDMI hold +14.844ns,
recovery/removal and pulse width positive. Generated clk25 waveform
10/30ns and forwarded hdmi clock 30/50ns verified, no unconstrained
clocks. Exact 41 QSF signals/pins LVTTL and 36 SDRAM pins pure reserved
input, no weak pullups, all match. No critical warnings. 6 asynchronous
inputs and 8 I2C/LED outputs still not externally constrained;
HDMI external skew only provisional; this is diagnostic acceptance,
not full hardware/CDC/board SI sign-off. User may perform temporary
JTAG .sof video test, no flash. Real image/LED verification pending.
Full local RTL regression 61 PASS summaries.

## 2026-12-26 — M4b2b1 stereo I2C configuration and audio diagnostic
`tb_diag_hdmi_init` default 66 checks/31 writes PASS (unchanged);
audio profile 98 checks/47 writes PASS, including packet mute first,
explicit I2S settings/InfoFrame and unmute last, NACK and stuck SCL.
`tb_audio_diag_core`: 89,209 checks, 157 actual decoded I2S slots,
95 observed I2C transactions (47 initial + 47 after relock + NACK).
Independent tone periods, signed amplitude, silence until configuration,
manual mute, lock loss while MCLK stopped, sticky mute after relock,
manual reset, NACK bus release and mute. Early-enable mutation FAIL.
All existing video diagnostic tests (including actual HF3 phase/top,
131072 colored pixels) PASS. This is logic-only; generated PLL,
physical pin and TimeQuest/HDMI-sink outputs not yet verified.

## 2026-12-26 — M4b2b2 separate AV board wrapper / host fixture
Actual board-facing top plus abstract PLL fixture, single real I2C
writer, full HF3-phase natural frame: 3,377,219 checks, 131072 image
pixels under slow/stress, 47 I2C writes and 51,865 I2S bits, both output
clock/config status LEDs good and live SW3 mute preserves config.
QSF exact 46 unique board pins (41 HF3 + 4 audio + SW3), pure unused
input and vendor QIP reference, host PLL fixture excluded. Actual
vendor IP not generated; SDC only preliminary for audio output paths,
real PLL/pin/timing/sink acceptance remains open. `test_audio_diag.py`
includes core and board top fixture; no real hardware claim.

## 2026-12-26 — M4c1 UART and IRQ6
Legacy UART cleared RX on idle and address-only access, not precise
CPU retirement. Reuse verified 8N1 RX mailbox and explicit read strobe.
`tb_atlas_uart`: 40 checks each 16/434 clocks per bit; false start,
RX retention without retired read, unread-byte overrun and invalid stop,
read/error clearing, bit order/stop, busy TX drop and completion event,
reset deterministic. Actual `tb_atlas_uart_top`: 5,029 checks at real
115200-baud bit period, Classic input isolated, real HPS-loaded Hack+
program configures IRQ6 vector/mask; 2 IRQ entries/returns, precisely
2 retired data reads and exact RAM values, A/D/PC context restored,
IRQ_ACK clears pending. Canonical 183 registers / 140 symbols, original
legacy map hash unchanged; 9 map and 11 assembler bounds tests PASS.
No physical UART/IRQ board test implied.

Mutation restoring address-only RX consumption failed status persistence
check, demonstrating the retirement-side-effect test detects old bug.

## 2026-12-26 — M4c2 RTC calendar and atomic HPS time/date
`tb_atlas_rtc`: 104 checks accelerated reference tick; exact subsecond
reset/rollover, Gregorian Feb leap 2028/2000 vs 1900, Apr30, Dec31,
year 9999 wrap, invalid date/time rejected without partial update,
legacy time-only update, reset and reserved reads. Real HPS mailbox
word offset13 date staging + CMD5 commit (CMD3 retains legacy time),
registered one pulse per actual write not stuck command combinatorics.
`tb_atlas_rtc_top`: 13 checks, 5 update pulses, HPS date readback,
actual CPU reads six MMIO words, Classic isolated, invalid rejected,
back-to-back staging write after command does not mutate/repeat
committed snapshot. No battery RTC or physical SoC transfer claim.

### HF3 actual first board graphics diagnostic (26.12.2026 14:31–14:32 Natal)
User completed the volatile JTAG configuration of the timing-reviewed
HF3 SOF on the actual DE10-Nano. User provided a monitor photo showing
the centered 16×16 RGB332 tile matrix (black initial tile merges with
border), consistent with the pattern; user confirmed the requested
LED check under stress/slow switches: heartbeat 0, last good 1,
competitors 4 and I2C done 5, no underflow 2 or error 3. Physical
HDMI video and independent on-FPGA synthetic backend contention
acceptance PASS. Not a real XSD framebuffer or complete Hack+ core
board test; the diagnostic intentionally uses an internal pattern
and simulated bus traffic. External XSD RAM diagnostic next; no
XSD bitstream load before connector, new real fit/pin/timing review.

## 2026-12-26 — M4c3a sector transport
`tb_atlas_sector_transport`: 2383 checks. Single 256x16 sector, explicit
CPU/host ownership, synchronous indexed reads, exact all 256 words in
both directions; duplicate cannot fill missing index, stale claim/data/
complete ignored, host early success fails closed, backend code retained,
partial read invisible, queued/claimed read cancel vs claimed write
OUTCOME_UNCERTAIN, reset disarms and new session rejects old messages.
One-byte pattern equations independent of RTL memory. Mutation omitting
host action ID match FAIL. No CPU top/MMIO decoder, actual HPS bridge,
filesystem, real SD block-device access or physical RAM inference.

## 2026-12-26 — R2 first SDRAM timing gate

Independent Quartus compile; physical module-specific QSF and exact
44 IO/pins verified, including 16 bidirectional data bits. Assembler/
Fitter PASS. Worst setup/hold across four timing corners +0.787 /
+0.165 ns respectively, all TNS zero. 0 unconstrained clocks, only the
async key and LED outputs lack external delay. Optional OE packing
ignored; actual fitted timing analysis remains valid under the SDC
budget. Limited volatile diagnostic approved, not yet hardware PASS.

### M4c3c1 disk image host tests
`python3 Tools/test_disk_image.py`: strict C11 production compilation
and deterministic syscall interposition fixture, 77 checks PASS.
Scratch regular file only, including sparse 2 TiB logical boundary
fixture without full allocation. Missing LBA bounds mutant FAIL;
no hardware or real user files used.

### M4c3c2 host request service

`python3 Tools/test_sector_service.py`: strict host build, synthetic
ordered bridge with actual scratch image, 7104 checks PASS. Exact
word/byte order, delayed validity, timeout, media errors, duplicate/
stale IDs and cancellation/link loss around media transfer.
Replay mutation FAIL. `test_disk_image.py` 77 checks PASS.

### M3e17d complete SDRAM scanner and independent HDMI monitor
`Tools/test_xsd_full_diag.py --package <portable ZIP>`: 2451 scanner
checks (reduced 67 words with partial tail, four patterns, exact full
coverage, data errors and bus-error stop); 400 snapshot CDC checks;
952815 full-raster/hex/glyph/progress checks; both current and exact
portable R2 controller top pass two scans, 14 explicit checks and
1,647,706 model checks each, including every read word corrupted.
74 unique source pin locations and 1 root/3 generated clock
constraints checked. Physical raw output report still required.

### M4c3c3
`python3 Tools/test_sector_service_cosim.py` actual C/RTL
co-simulation: 15325 checks, 11664 HPS reads, 1050 HPS writes.
Full 256-word guest staging/host media roundtrip and exact byte order,
bounds/host error, cancellation just before host SUCCESS following
durable write, no replay, reset/fresh session. Host-only scratch file.

### M3e17d-HF1 actual Quartus
Full scanner/HDMI R2-based diagnostic map/fitter/assembler successful.
1,129 ALMs, 1,078 registers, 74/74 reviewed pins, four related clocks;
56 positive timing summaries and no negative TNS. Pixel snapshot
registers retained by synthesis despite source warning 10036.
Physical display/SDRAM data test pending.

### M4c3d1
`python3 Tools/test_hps_extended.py` PASS: source derivation,
1274 bus agent assertions, 15329 C/Avalon/sector RTL co-sim checks
and 15325 raw co-sim checks. No Platform Designer generated system,
pin/timing or actual HPS proof.

### M3e17e
Actual 50 MHz monitor: DONE-ERRORS; all four patterns, full word
counts, 0x0B800034 comparisons mismatch. 25 MHz derivative: exact
R2 PHY/worker/scanner preserved, two PHY simulations 102890 checks
each, max refresh gap 168 cycles / 6.72us, max busy 85 cycles;
768028 top/forwarded clock assertions, 917222 model checks. Actual
25 MHz timing/board report not yet received.

### M4c3d2 ordered HPS ROM loader

Direct raw mailbox regression red for transient HALT, fixed 11
checks and precise paired ROM write pulses. `Tools/test_hps_loader.py`
strict C host fixture 98374 checks (32768-word full image) and
actual C/Avalon/CPU co-simulation 131 checks; partial failed
image did not execute, explicit RUN after full replacement.
Actual storage top 50 checks including persistent hold throughout
36 ROM writes. No generated HPS physical access.

### M4c3d3
`python3 Tools/test_verify_extended_hps.py`: 10 good/bad metadata
and Verilog port checks PASS. Synthetic derivative of existing
Stage A schema only, not generated hardware proof.

### M3e17f
`python3 Tools/test_xsd_report_audit.py`: 15 synthetic fixture cases
PASS (wrong project, clock, pin, direction, voltage, missing evidence,
negative slack/TNS, ambiguity/mixed directory). Actual repeat FULL-HF1
Quartus archive checked: 74 pins, 56 timing checks, +0.582 ns setup,
+0.164 ns hold, zero TNS; rejected when 25 MHz requested. Report audit
is pre-JTAG review evidence, not proof of bitstream build provenance,
actual electrical correctness, or physical SDRAM success.

### M3h1
`python3 Tools/test_hps_ddr_backend.py`: existing Stage A source and
real generated `.sopcinfo` interface settings PASS; independent sparse
DDR model 48,557 checks, 1,012 native read commands, 17 masked writes;
all 16 start lanes × burst lengths 1–32, last address, invalid/disabled
requests, variable Avalon wait/readdata latency, same-edge read and
stable response backpressure. No generated new HPS system or actual
DDR connection; reset assumes matching Avalon peer reset.

### M3h2a
`python3 Tools/test_hps_ddr_reservation.py`: 20 synthetic fixture cases
PASS (32/64-bit cells, missing no-map, reusable/CMA, wrong or unaligned
span, outside DDR, wrong declared memory, translation, sibling overlap,
dynamic sibling, owner/phandle errors, disabled and malformed data).
`python3 Tools/test_hps_ddr_backend.py` 48,557 assertions rerun PASS.
No DT actually deployed or hardware accessed.

### M3h2b
`python3 Tools/test_hps_ddr_backend.py`: original 48,557 assertions
and guard 37 assertions PASS. Includes enable without certificate/ready,
invalid capability, active reconfiguration rejection, stalled write
drain at original end-of-window address, ready loss during two-line
read and stalled terminal response, no automatic re-enable, matching
peer reset. DT reservation 20 fixtures still PASS. No physical access.

### M3h2c
`python3 Tools/test_prepare_hps_ddr.py`: derived source topology and
component interface contract PASS; sole dedicated DDR guarded path,
raw JTAG masters absent, indirect HPS path unconnected, 256-bit
Avalon width/word-addressing, HPS peer reset, copied RTL and no
overwrite/Stage A modifications. Real Qsys generation not run.
Backend 48,557 and guard 37 assertions and DT 20 fixtures rerun PASS.

### M3h2d
`python3 Tools/test_verify_hps_ddr_generated.py`: 16 synthetic cases
PASS, including raw debug/second master, indirect path, wrong clock/
reset/base/units/width/port direction, raw and surplus conduit exports.
`python3 Tools/test_verify_extended_hps.py`: original 10 checks PASS.
No physical access, generated source or timing proof claimed.

### M3h2c-R2
Actual Platform Designer run reached validation but did not generate.
Regression reproduced old export/order/project-discovery source issues;
`test_prepare_hps_ddr.py` now checks ordered elements, local project,
component folders, reset conduit. Existing 48,557 backend, 37 guard,
16 generated-metadata synthetic and 10 old mailbox checks rerun PASS.
Real generation retry needed, no fit/physical test yet.

### M3h3a
`python3 Tools/test_atlas_ddr_top.py`: reset bridge 27 assertions (five
accepted requests/six consumed response beats), real top with independent
sparse 256-bit line model 1,917 assertions (13 CPU bank accepts, two
blitter accepts, 128 video response beats, 16 native reads/seven writes).
Classic isolation, widely separated bank values, blitter readback,
KEY reset during stalled native command and fresh client generation.
Existing simulator warnings for constant selects/unique case are
behavioral simulator limitations, not Quartus hardware validation.

### M3h2c-R2-HF1
Real R2 catalog discovery succeeds; XML order and double reset export
warnings gone. Generator error explicitly names unsupported legacy
ANALYZE_HDL property. Removed it from both hand-declared components;
source regression rejects recurrence. Actual Qsys retry pending.

M3h3a complete legacy/full host RTL regression rerun:
`python3 Tools/test_hack_rtl.py` exit 0, 70 PASS summaries. The top's
reset source assertion now requires the optional HPS peer-reset term;
Classic and XSD fixtures continue passing. Separate DDR top test is not
physical FPGA proof.

### M3h3b — four complete DDR-model frames with mixed masters

`tb_vga_ddr_audio_sprite_pipeline` at Q16 / synthetic READ_DELAY=4
(with native waitrequest and deterministic 0–6 cycle added jitter):
5,568,435 raster checks; four frames 524,288 image pixels, all correct,
0 misses, 179,621 protected native line reads. Color frame under load:
65,536 video word responses, 2,048 sprite tile words (16 sprites),
24,599/24,598 competing master responses; four PCM voices each 3,225
samples at exact period, 12,900 audio checks, no underrun. Independent
native memory data pattern and pixel/PCM/sprite scores. This establishes
simulated scheduling at the stated artificial latency only. Real HPS
DDR QoS, contention under Linux, and physical timing remain unmeasured.

### M3h2c-R2-HF2
Real HF1 generation elaborated DDR guard correctly, mailbox Tcl aborted
at unsupported `minimumResponseLatency`. Remove that optional property
and the optional default-zero `waitrequestAllowance`; explicit RTL still
controls the response latency and acceptance. Source discovery checks,
ordered Avalon agent 1274 checks, 15329 C/Avalon/RTL and 15325 raw co-sim
PASS. Actual generator rerun pending.

### M3h3c actual Qsys output and increased model latency

Real `qsys-generate` completed 42 modules/108 files. Protected generated
review PASS with metadata SHA-256
`269819ddf9e0ae412e715e480b8ab9a04c8034675301f754274615aed637a39d`
and top HDL SHA-256
`27ccbe77c58b83ea3b318e690b77da69400a463d6eb894eea4681e30b1a3dc57`.
Confirmed direct nine native Avalon signals guard↔HPS, matching word
address and byte-enable widths, reset controller driven by HPS h2f_rst_n
and same clock, raw JTAG masters absent, indirect HPS slave unconnected,
actual mailbox candidate 0xFF209000 (not DDR data base). Three generated
copies of the project-owned guard/backend/mailbox RTL are byte-identical.
Legacy HPS IRQ mapper clock/reset warnings and bridge simulation warning
remain for review; no physical access authorized. Generated vendor files
and user archive are not committed.

`python3 Tools/test_atlas_ddr_load.py --read-delay 12`: PASS, 5,568,435
raster checks, 524,288 pixels and zero misses, four PCM voices x3,225,
12,900 audio checks, 110,699 native line commands, 13,828/13,827 competing
read responses in stressed color frame (stronger synthetic delay, not
physical guarantee). Default delay 4 and 70 previous RTL regressions pass.

### M3h4a
`python3 Tools/test_hps_ddr_board.py ACTUAL_GENERATED_TOP.v`: 99
actual generated port names, 64 reused physical HPS bindings and
width/direction, 38 exact FPGA pins and 304 Stage A HPS assignments;
37 host-control assertions (two arm pulses, six ordinary legacy writes),
554 independent native-model diagnostic assertions, 256 write/verify
words over four passes, 16 native read lines; no writes before START,
explicit diagnostic and drain. Board wrapper elaborated against exact
actual-port stub, not vendor IP simulation or physical fitting.
Original XSD screen default 952,815 raster/glyph checks PASS unchanged.
Portable QIP reference paths checked (127 present) and package creation
successful. Actual DDR boot/reservation/fit/test remains gated.

### M3h4b
`python3 Tools/test_ddr_diag_host.py`: strict C11 host fixture 80 checks
PASS and C/actual Avalon agent/guard/diagnostic native model 52 checks
PASS (31 HPS reads, four writes). No pre-START memory access; intentional
64-word mock completed with 256 writes/verifies and zero errors but
host rejects it as full 128 MiB PASS. Explicit revoke only releases
session after both drain flags. Wrong proof/base/ABI, uncertain stage,
ARM/START or revoke and false completion rejected. No hardware opened.

### M3h4c
`python3 Tools/test_collect_hps_boot_evidence.py`: POSIX shell syntax,
synthetic DT extraction, privacy filtering of unrelated MAC/cmdline
and resource data, board identity rejection, no-overwrite PASS.
No physical board boot or OS reservation yet confirmed.

### M3h4d
Real compile log: map, fitter, assembler, Timing Analyzer all successful,
full flow 0 errors/371 warnings. 21 clocks including 50 MHz system,
25 MHz pixel/HDMI and HPS memory clocks. HPS P0 margins positive at
all four corners, reference board manual Table 3-18 matches all 72
HPS DDR locations in Stage A `.pin`. Current 72 unassigned location
warnings and RZQ warning need actual fitted comparison; Altera AN796
§3.2.2 says HPS locations are managed automatically, but verify physical
placement and applicable electrical settings. No JTAG authorization.
`python3 Tools/test_hps_ddr_fit_audit.py` 13 synthetic cases PASS for
158 named pins, exact board/reference standards/directions, PVT margins,
clock/compile/assembler checks, catches missing or wrong report. Actual
output_files and HPS timing CSV pending. This is report-review only.

M3h4e: actual completed Quartus Lite build, 158 exact fitted pins, 92
positive numerical fabric timing rows, all zero TNS, 32 positive
HPS DDR PVT rows; minimum HPS setup/hold 0.165/0.076 ns, minimum
fabric setup/hold 5.047/0.107 ns. Same-build STA table parser verified
on actual report and 19 synthetic fixtures. Unconstrained peripheral
I/O/clock, asynchronous indicators/KEY and HDMI-I2C remain documented;
no full-board/HPS runtime signoff.
M3h5a: legacy/core 70 RTL tests PASS; 27 client bridge, 1917 actual
Atlas DDR top, 11 initial boot-hold assertions and 99 generated-port
elaboration of each board wrapper. No full-board Quartus fit.

## 2026-12-27 M6p1 — ATX1 reference model
`python3 Tools/test_atlas_program.py`: RED missing reference, eight
test methods fail; GREEN nine test methods PASS. Exact little-endian
fixture, 20 malformed format cases (including unreachable errors),
all 18 operations, 266 numeric oracle comparisons, max 4096-byte
file, target 1019, signed/wrapping math, stack/local bounds, loops
and exact budget, output limits, discarded output on any fault,
repeat determinism and PC-before-budget precedence.
Host model only; no new MMIO, native execution or hardware proof.

Regression: 10 AtlasFS host tests, 15 directory-cache/page oracle
scenarios and both native shell ROM functional boots PASS.

## 2026-12-27 M6p2 — actual ATX guest assembly
RED prior build rejects program profile. GREEN
`python3 Tools/test_atlas_program_guest.py` 196 cases PASS on the
actual assembled 10511-word ROM, including all operations, signed and
wrapping math, repeat local isolation, malformed unreachable code,
max image/stack/output/budget, precondition and fault publication,
guarded reads and writes. Prior 9385-word shell-dir ROM byte-identical.
`python3 Tools/test_atlas_program_rtl.py` same 196 cases PASS on
actual hack_cpu RTL, 1,005,902 retired instructions with behavioral
ROM/RAM, test-only reset trampoline and address assertions.
No vendor-memory or full-top physical timing claim; no live I/O.

Regression: nine ATX host-model tests, 15 directory-cache/page oracle
scenarios and both native shell ROM functional boots PASS.

## 2026-12-27 M6p3 — Native RUN and Runtime 0.3
RED no shell-run build profile; GREEN
`python3 Tools/test_atlas_shell_run_oracle.py` 16 native guest
shell scenarios PASS. `python3 Tools/test_atlas_os_boot.py --shell-run`
**87,002 actual full-top RTL checks PASS**, 11512-word ROM, both
Classic and Hack+ cold boot plus injected boot failure, real HPS
keyboard and indexed sector mailbox. Exact screen pixels for
RUN success (AB / 0xFACE), ATX OUTPUT fault (no partial output),
ATX FORMAT, TYPE, missing file, invalid name, corrupt file
checksum prevents execution, workspace sentinel, timer IRQ.
Actual CPU, RAM decoder, shared backend RTL with synthetic memory
only; no FPGA hardware or timing guarantee.

`python3 Software/simulator/build_plus.py --run --check` and
`node Software/simulator/test_plus_run_dom.cjs` PASS exact HTML
0.3 embedded scripts/ROM/demo: MOUNT, HELLO.ATX return42,
COUNT.ATX loop, exact output and return pixels, invalid program
and TYPE, HELP, Classic fallback. Deterministic DOM harness, not
actual browser performance. Prior 0.2 HTML reproducible byte-for-byte;
prior 196 ATX native oracle, 15 directory oracle, 11 FS shell
oracle, two functional boots and previous DOM smoke PASS.

## 2026-12-27 M3h4k — dedicated image-specific diagnostic runner
`python3 Tools/test_ddr_mmio_cli.py`: RED missing alternate CLI
label, GREEN read-only, default R1 and separately built R2 variant
deny non-ARM targets; R2 rejects the old run label. Host C build
-Wall -Wextra -Werror PASS. `python3 Tools/test_ddr_diag_host.py`:
195 host control checks, 11 closed-probe checks, 120 C/Avalon/DDR
guard/diagnostic co-sim checks (88 reads, 8 writes) PASS.
`python3 Tools/test_review_hps_boot_evidence.py`: 9 synthetic
fixtures PASS. ARMv7 EABI5 static cross-build GCC14 with new pinned
configuration digest, no live execution. Kernel release and repeated
digest checks fail closed. No physical DDR scan.

### Atlas16 HPS branding (offline)
`python3 Tools/test_atlas_boot_branding.py`: RED missing function,
GREEN known banner/hosts/os-release mapping, base version preserved,
idempotence and rejection of unexpected metadata PASS.
`python3 Tools/test_prepare_atlas_boot.py` PASS.
Applied mapping to a copy of the actual dedicated ext filesystem.
Readback confirms Welcome to Atlas16, atlas16 hosts/hostname and
Atlas16 HPS (Buildroot 2021.02.4) OS display. Compared original
shadow, SSH host private/public key, exact boot marker and inittab
byte-for-byte, all unchanged. e2fsck read-only PASS. No live boot or
credential/firmware changes.

## 2026-12-27 M7a1 — bounded graphics geometry model
`python3 Tools/test_atlas_graphics.py`: RED missing graphics planner
five tests fail; GREEN five test methods PASS. 22 concrete edge
and 100 seeded random cases (122 complete packed-word raster
comparisons against per-pixel independent oracle), exact pixel-word,
bank boundary, RGB332 quantization, odd-left stripe plan, right
tail preservation, invalid surfaces/dimensions and no-op clipping.
No hardware execution, MMIO, timing or physical DDR writes.

## 2026-12-27 M3h4l — physical standalone DDR3 PASS
Live guarded R2 full four-pattern DDR scan: 268,435,456 16-bit
words written and verified, zero errors (terminal_result 9).
Revoke result 0, boot-profile reservation retained. Real HDMI,
FPGA manager operating, all bridges enabled and fresh verified
128 MiB no-map reservation outside Linux RAM. This verifies the
dedicated physical memory path; no full-board timing/OS/AV claims.

## M3h5e — full profile transport/ROM boot staging
RED missing full read-only probe and full CLI. GREEN 53 host
lifecycle/fault checks, 66 profile mux checks, 433 actual
C/Avalon/CPU/guard/synthetic DDR checks (380 reads, 36 writes).
Both probe and optional fixed-ROM command-line builds reject
non-ARM targets and wrong scopes; diagnostic CLI regression PASS.
Native ROM header exact deterministic 11512 words, little-endian
SHA256 d2f971d9cefcc09330e8787f4a212597f4c382e756e516eb79847835e355604b;
ARMv7 static unpinned builds -Wall -Wextra -Werror PASS. No live
MMIO attempted by these binaries. Quartus Standard reported a
sound_chip genvar syntax error; separate declarations were
applied, actual sound RTL regression 18,114 checks PASS. Actual
Quartus recompile still pending.

### Real Quartus full-fit compatibility follow-up
Actual map errors for inline genvar in sprite cache, compositor and
pipeline, then Error 10166 for IRQ always_comb. Separate sprite
genvar declarations and explicit IRQ priority encoder avoid
conditional module-scope loop assignment. Icarus sprite cache
77 checks, compositor 3102, frame pipeline 1,686,048 checks
(6049 sprite pixels), IRQ controller 131,422 checks PASS.
Full C/Avalon/CPU/guard co-sim 433 checks repeated PASS.
Await actual Quartus recompile; async_reg warnings must be audited
with actual synchronizer locations and TimeQuest output.

### M3h5f — synchronous local memory for Cyclone V
Physical Quartus Analysis & Synthesis failed with Error 276003.
The incomplete map report stops during elaboration; no specific
uninferred-memory list was emitted. Source inspection identifies
393,216 local data and mono-screen bits with asynchronous reads.
Replace these full-top read ports with clocked M10K-style reads.
CPU A has settled before FETCH; EXECUTE uses the registered word,
so instruction cycle count and ISA are unchanged. The Classic
scanout requests the next pixel address and aligns data at the
existing RGB/sync output edge. No memory reset or relaxed
Quartus register-limit setting; mixed-clock framebuffer collisions
are not specified. Standalone legacy async decoder remains available.
RED new synchronous contract unavailable; GREEN all 24,576 words
and all 420,000 actual raster pixels plus sync, 864,581 checks.
Full C/Avalon/CPU/guard co-sim 433 checks PASS, and actual mode,
bank, video, XSD, IRQ, UART and storage top regressions PASS.
Quartus memory inference, Fitter and timing still require actual
device reports. Full native ROM and broad regression rerun pending.

### M3h5g — actual full fit and sector RAM inference cleanup
Actual Quartus 25.1 Standard Lite full fit completed: 9,410/41,910
ALMs (22%), 13,780 registers, 992,512/5,662,720 embedded bits (18%),
149/553 RAM blocks, 3/112 DSP blocks, 172 pins. Pin manifest and
frequency checks passed before the numeric timing gate rejected setup.
System worst -4.627 ns at slow -40 C; pixel worst -1.752 ns; HDMI
setup +1.909 ns and hold +4.046 ns; native hard DDR 32 PVT rows
min setup +0.165 ns and hold +0.076 ns. No full SOF release.
Actual mapping confirms CPU RAM and framebuffer inferred; remaining
uninferred sector RAM (4,096 bits) has multiple indexed read/write
branches; Fitter lists 515-fanout address signals. Pre-mux the
mutually exclusive CPU and HPS operations into exactly one
synchronous RAM address, data and read register, without an extra
protocol clock. RED inference-shape gate; GREEN gate and 6,612
sector checks incl. back-to-back reads and invalid data isolation,
1,320 indexed MMIO checks, 15,329 C-to-actual-Avalon co-sim checks.
Quartus inference/performance benefit remains to be demonstrated.
The 25 MHz divider was not promoted to a global clock (1191 sinks);
further targeted path report is needed before timing-specific changes.

### M6n1a — NE2000 offline reference
Primary National Semiconductor DP8390/AT-LANTIC references and
independent driver probe behavior; original host model, no network
connector or real MMIO. RED missing reference model; separate RED
busy remote-DMA reissue accepted. GREEN 8 tests, all 16,384 byte
addresses written/read as 8,192 words each, 32 duplicated PROM
bytes, byte mode, reset/page isolation, W1C/mask/RDC, abort,
consecutive and rejected DMA, descriptor boundaries and no alias.
9 memory-map and 12 Hack reference tests PASS. Genuine TX/RX rings,
CRC/collision behavior, RTL and full ISA-compatibility are absent,
explicitly not a NIC hardware pass.

### M6n1b — bounded offline packet ownership
RED missing frame extension. GREEN 9 frame tests (1,000 ring
position/length combinations, complete 16 KiB SRAM comparison on
every RX attempt; independent bitwise FCS fixture), 8 existing
probe/DMA tests. RX wrap/filter/length/overflow/remote-DMA exclusion;
TX partition, snapshot, duplicate/stale/reset/stop completion and
interrupt checks. Atomic host model only, no RTL/eth0.

### Lehrbuch-Labor 1 — NAND, ALU und Register (2026-12-27)
Separate `Doc/labs/nand_to_alu.sv` and `tb_nand_to_alu.sv`;
not in any Board project. RED missing lab modules; GREEN Icarus
12.0: 9,238 complete comparisons (16 gate/full-adder tuples,
9,216 actual hack_alu versus structural NAND ALU vectors,
6 register load/hold/reset checks). Isolated XOR NAND→AND
mutation detected by the truth test, original source PASS.
Six instruction trace rows and simultaneous AM/JMP checked
against independent Hack reference. Prior 12 Hack reference and
9 canonical memory-map tests PASS. Chapter links/TOC anchors
and code fences checked. No physical gate count, NAND netlist
or board timing claim.

### M6n1c1 — standalone NIC RTL probe
RED missing standalone RTL. GREEN Icarus: 75,799 generated
independent-model transactions plus 33 directed operations,
75,832 transactions and 268,969 checks. Full 16KiB byte/word
read/write, mirrored PROM, page isolation, mask/W1C/error,
widened descriptor bounds, active mutation rejection, held
responses, canceled pending SRAM read, reset-inhibited write
and memory retention. Wrong high-lane mutation detected.
8 probe + 9 frame + 9 map + 12 Hack reference tests PASS.
No Quartus inference, frame controller, CPU mapping, physical
NIC or network assertion.
Generic Yosys 0.52 collection also PASS (two uninitialized
8,192x8 memories, one clocked read and one clocked write each,
check -assert clean). Additional async read mutation rejected
by shape; late-address mutation rejected by functional test.
Quartus technology mapping/timing still unverified.

## 2026-12-27 — Lehrbuch Block 2

Dokumentationsänderung, kein neuer RTL-Stand. 9 Memory-Map-Tests PASS;
Bankrechenbeispiele an 32.768 Bankgrenzen und 16 Byteenable-Masken
geprüft, Assemblerlisting mit sechs Instruktionen übersetzt
(BANK_CTRL=0x6430, Fensteradresse=0x7123). Kapitelinterne
Dateilinks und Code-Fences geprüft. Direkte Icarus-Simulation:
HPS-DDR-Backend 48.557 Checks/1.012 Reads/17 Writes,
DDR-Guard 37 Checks/vier native Kommandos, PASS.
Keine neue Hardwareabnahme.

## 2026-12-27 — M6n1c2 NE2000 frame ownership and RX planner

Icarus PASS: frame lease 172,145 checks; whole 16 KiB cross-port
read/write; active DMA exclusion, CPU collision, bounds, held
responses, release priority, reset cancellation, retained RAM.
RX layout 129,944 independent page-walk comparisons, including
invalid geometry/count, every CURR/BNRY combination of five
ring sizes, page-edge lengths, wrap and protected next page.
Allow-CPU-while-owned and greater-than-not-greater-or-equal
overflow mutants rejected at actual assertions. Previous probe
75,832 transactions / 268,969 checks PASS (frame disabled with
asserted frame request). 8 probe, 9 frame, 9 map, 12 Hack reference
tests PASS. Generic Yosys memory collection PASS with and without
frame enable; planner proc/opt/check -assert 0 problems, only
combinatorial cells. Existing Icarus constant-select sensitivity
warning on planner; no failure. No Quartus or network assertion.

## 2026-12-27 — Systembuch Block 3

Dokumentation, kein neues RTL. Drei Buch-Assembly-Beispiele
mit 32/4/44 Instruktionen übersetzt; Classic-Beispiel im
unabhängigen Hack-Orakel setzt ausschließlich SCREEN-Wort 0
auf 0xffff. 114 Registereinträge (7 VGA, 96 Sprite, 11 Blitter)
und alle neuen relativen Links/Fences, Pixel-/Bank-/Tile-
und Rechteckformeln geprüft. Python-Grafiktests 5 PASS (122
differenzielle Pixel-Flächenfälle). Gezielte reale RTL-Benches
Icarus PASS: frame commit 89, line pool 11.921, tagged scanout
12.153.147, sprite compositor 3.102, blitter 13.158,
Q16 burst pipeline 6.300.030 Checks/655.360 Bildpixel.
Gestresstes Frame: 131.072 Hits, 0 Misses; 4.096 Video-Requests,
65.536 Video-Wörter, 43.854/43.853 konkurrierende Antworten.
Absichtlich injizierter Backendfehler schwarze 131.072 Pixel,
nachfolgend missfreier Mono-Frame. Keine neue physische Abnahme,
keine native Jack-/BASIC-/C-API behauptet.

## 2026-12-27 — M6n1c3a RX staging

`python3 Tools/test_ne2000_rx_stage.py` (Icarus 12.0): 432
independent offline frame cases / 521,385 checks PASS. CRC32 from
Python zlib, station/group/broadcast/monitor filter, invalid short/long
descriptor, early/missing LAST, explicit abort, accepted bytes read
back, out-of-range indices, config snapshot, retained result and
release priority; reset cancels midstream and pending result/read.
CRC polynomial and bypass-LAST mutants fail actual assertions.
Generic Yosys memory -nomap / opt / check -assert PASS, 1514x8
uninitialized memory with one clocked read and one clocked write;
existing probe shape PASS in both modes. Initial manual
memory_dff/memory_collect without final opt left stale undriven
intermediate wires; standard memory -nomap; opt flow reports zero
problems. This is not a Quartus fit or timing check.
Regression: 8 probe, 9 frame model, 129,944 layout vectors, 172,145
frame lease checks, 75,832 port transactions / 268,969 checks, 9
map and 12 Hack reference tests PASS. No live frames or board test.

Full existing `Tools/test_hack_rtl.py --iverilog-root ...` also
completed exit 0; existing Icarus constant-select sensitivity warnings
remain. No new top-level integration is claimed.

## 2026-12-27 — Systembuch Block 4

Kapitel 9: 35 kanonische Soundregister mit Reset 0 geprüft;
relative Links, Codefences, PCM-/PSG-/I²S-Arithmetik geprüft.
`python3 Doc/labs/check_audio_examples.py --jack`: zwei Assembly-
Beispiele (24/45 Instruktionen), exakte Schreibfolgen, synthetische
PCM-Erfolgs-/Fehlerfixture mit unabhängigem Hack-Orakel PASS;
Host-Jack-Compiler erzeugt erwartete 26 VM-Zeilen PASS
(JDK21-Modulcompiler mit -source/-target 17; ct.sym für
--release 17 hier nicht verfügbar, keine JDK17-API-Abnahme).
Kein native Memory.poke Link-/Laufzeittest oder Boardzugriff.
9 MemoryMap-Tests PASS. Gezielte Icarus-Benches erneut PASS:
PCM 1.107, MIDI 6, Sound 18.114, I²S 520, Audio-CDC 295,
Bridge 535, Link 6.709, AV-Transport 2.485, tatsächliche Audio-
IRQ-Top XSD-Modell 574 und Backend-unavailable 479, PCM-Port
324; Audio-Diagnose 89.209 und AV-Board-Wrapper 3.377.219
Checks (131.072 Pixel, 47 I²C-Schreibvorgänge, 51.865
I²S-Bits, abstrakte PLL). Vorbestehende Icarus-Warnungen
zu constant-select sensitivity und unhandled unique-case im
unbenutzten Timer-Pfad; keine Abnahme echter PLL, Pins, Timing,
HDMI-Sink oder Audioqualität. Kein Produktions-RTL geändert.

## 2026-12-27 — M6n1c3b receive ring writer

`python3 Tools/test_ne2000_rx_writer.py` with Icarus 12.0:
37 offline frames / 1,054,463 checks PASS. Actual stage, layout,
probe SRAM and CPU remote DMA; separate Python page-walk and
zlib oracle. 606,208 bytes (all 16,384 per case) read via CPU.
Test includes wrap to PSTART at page and physical RAM end,
TX/boundary protection, invalid geometry/overflow and exact
boundary, filtered/stale/malformed, pre-claim cancel, injected
response/read errors, accepted request stalls and response stalls,
held commit with response drained, reset during write and while
commit held, restart. No-wrap mutant fails wrong ring address;
early-commit mutant fails before all bytes acknowledged. Yosys
proc/opt/check -assert 0 problems, no added RAM/latches. Register
commit consumer is a fixture, no real NIC publishing/IRQ or network.
Regression: 8 probe, 9 frame model tests; 129,944 layout vectors;
172,145 exclusive SRAM checks; 75,832 port transactions/268,969
checks; 432 staging cases/521,385 checks; 9 map and 12 Hack
reference tests PASS. Existing Icarus constant-select sensitivity
warning on combinatorial planner; no physical fit or timing claim.

Full existing `Tools/test_hack_rtl.py --iverilog-root ...` completed
exit 0; existing Icarus constant-select sensitivity warnings remain.

## Systembuch Block 5 / Jack-Aufrufregression

2026-12-27. Kapitel 10/16.4 mit 34 Registerzeilen einschließlich
KBD gegen canonical map, relativen Links, Codefences und
Baud-/Timerarithmetik verifiziert. `Doc/labs/check_peripheral_examples.py --jack`:
UART 24 / Timer 21 ASM-Wörter; synthetische UART-Werte 0,65,255
und status sequence, exakte Timer-MMIO-Stores, 65.536 vollständige
Stick-Maskenkombinationen; 12 ISR-Wörter identisch mit tatsächlich
im tb_atlas_irq_top an PC 128–139 geladenem Code. RED: Jack erzeugt
call ..peek, call ..seconds, call ..readKey und verliert
Objektargument; Ursache Peek verändert aktuellen Token vor dem
Aufruf. GREEN: first identifier explizit weiterreichen, 68 exakte
VM-Zeilen einschließlich nested/static/object/implicit calls.
Kein nativer Link-/Laufzeitnachweis. Sound-Jack 26 VM-Zeilen und
Audio-MMIO-Fixtures unverändert PASS. Java 21 jdk.compiler
-source/-target 17 mit bestehender System-Module-Warnung.
`Tools/test_assembler_bounds.py` 11 Testmethoden in Python und Java
PASS; 9 memory-map und 12 Classic-Oracle PASS, Input-daemon echte
Host-Fixtures PASS, Stage-A 34 Checks. Full `Tools/test_hack_rtl.py`
exit 0; UART 40/40 (16/434 clocks per bit), top 5029 checks mit
2 ISR-Eintritten/Rückkehr; RTC 104, top 13; IRQ-Controller 131422,
CPU 59/59 synchron/async ROM, VBlank CDC 515/234, device events
65595, actual IRQ top XSD=0/1 jeweils 1005 (je 3 entries/returns),
mailbox loader 11. Bestehende Icarus Sensitivity/unique-case
Warnungen bleiben; RTL-Simulation ersetzt keine Boardabnahme.

## M6n1c3c1 — actual probe register publication (offline)

`Tools/test_ne2000_rx_writer.py --publish --iverilog-root ...`
37 frames / 1,058,353 checks PASS. CPU writes actual page0/page1
registers and reads CURR/RSR/ISR after release; actual stage,
writer and probe SRAM; 606,208 bytes independently read via
remote DMA, masks and W1C, stopped-only writes, real filter
change before claim, geometry sampled after claim, invalid/filtered/
overflow/cancel/fault/reset all no publication. Held commit and
atomic CURR/RSR/PRX checked at handshake; masked IRQ preserved.
85 further guard checks PASS: invalid page/status/count, no lease,
byte response drained, no duplicate commit or further byte
acceptance, independent RDC/PRX, RSR survives W1C, release wins,
reset. Mutants removing CURR update, PRX update or one-commit
latch rejected by actual assertions. Legacy disabled publication
writer 37/1,054,463 checks, frame SRAM172145, port75832/268969,
layout129944, stage432/521385, Python probe8 and frame9,
map9 and classic12 PASS. All generic Yosys memory shapes
(default, frame-only, RX-commit and staging) PASS, check -assert.
Existing Icarus planner constant-select message persists.
Trusted test scheduler remains; RXE/OVW status, physical network
and main MMIO/IRQ unimplemented.

Full existing `Tools/test_hack_rtl.py --iverilog-root ...`
also completed exit 0. No new top-level integration; previously
noted Icarus sensitivity warnings remain. Chapter 18 links/fences
verified.

## Systembuch Block 6 — Boot/Storage/OS/NIC

2026-12-27. Kapitel 11, 17, 18 erweitert und 7 kanonische
Storage-Register (Adresswert, Zugriff, Reset), 32 HPS-Wort-
und 32 NIC-Portoffsets, 18 ATX-Opcodes, relative Links und
Codefences geprüft. Primärquellen der Hersteller/Originalarbeiten
zu SoC, 765 FDC, Disk/FAT, CP/M/UNIX, Ethernet/DP8390 und ARP/IP.
`Doc/labs/check_storage_examples.py --jack`: 18 ASM-Wörter,
4 serialized HAL mailbox cases, exakte Post-Reihenfolge;
23 Jack-VM-Zeilen (nur Host-Compiler); 2048 Byte AtlasFS
(Binärheader/Directory-Literale, beide vollständigen Sektoren,
geändertes Payload abgewiesen), 32-Byte SUM.ATX als Python-
Reference und tatsächliche assemblierte Hack-Interpreter-
Ausführung via unabhängigem CPU-Oracle, Result 42 / 4 Schritte.
Reale Produktionstests erneut ausgeführt: Host-ROM-Loader 98374,
CPU/Avalon C loader 131, Avalon agent 1274, HPS/C RTL sector
co-sim 15329 und 15325, C regular image 77, host service 7104,
AtlasFS 10, ATX host 9, 196 real guest assembly, 196 real CPU RTL
mit 1,005,902 retired instructions, 16 RUN oracle, actual
shell-run cold boot 87002 Checks (11512 ROM-Wörter).
DDR full lifecycle53, profile66, C/full/guard cosim433,
DDR backend48557, guard37, synthetic fit audits6; 9 memory
map und 9 NE2000 frame tests PASS. Verwendet nur Offline-
Fixtures, kein physischer DDR-/SD-/Netz-Zugriff. Bestehende
Icarus sensitivity / unique-case und Java source/target
Warnungen bleiben. Native Jack/BASIC/C Runtime nicht behauptet.

## M6n1c3c2a — bounded actual RX composition

Tools/test_ne2000_rx_frontend.py: 49 offline frame cases /
1,350,147 checks PASS, actual synthesizable module source path
stage/writer/probe, independent planner and Python zlib FCS,
802,816 CPU remote-DMA bytes compared after all cases including
partial writes on shared reset. Source/claim limits 64/16
for tests; min/max and boundaries/wrap, malformed lengths/LAST,
stopped/busy/invalid ring precedence, simultaneous CPU request
wins, exact final allowed idle byte, source timeout, DMA blocks
claim and timeout/recovery, real MAC mutation, current BNRY
at lease, STOP/restart cancels, abort wins source byte but
does not interrupt lease, shared reset midwrite and held
completion, result held and no replacement descriptor, consecutive unicast/broadcast in one ring without reset.
Four mutants removing source timeout, claim timeout, filter
compare, or stop latch rejected by assertions. Generic Yosys
check -assert / memory collection default, frame, RX publish,
stage and full composed front end pass; three large payload
memories retain one clocked read/write each, no latch (small
page registers/PROM separately collected). Existing Icarus
constant-select warnings. No actual pin, timing or live
network test; wrapper error results not yet RXE/OVW ISR bits.

Earlier RX publication 37/1,058,353 + 85 guard, writer
37/1,054,463, frame SRAM172145, port75832/268969,
plan129944, stage432/521385, Python probe8 / frames9,
map9 / Hack12, full Tools/test_hack_rtl.py exit 0.
Actual shell-run boot again PASS 87,002 checks (11,512 words)
with the new uninstantiated front-end source in RTL collection;
no guest integration or physical claim.

## 2026-12-27 — Systembuch Block 7: Konsistenz und Jack-Durchstich

- Reale End-to-end-Ausgabe der Host-Toolchain: 24 Token (realer
  Java-Tokenizer), 7 VM-Zeilen, 134 Maschinenwörter und genau
  132 retirierte Instruktionen in je zwei klassischen CPU-
  Referenzläufen, RAM[16]=42, SP=257, PC=51 beim ersten echten
  Return, alle vier Basisregister restauriert, exakte
  Stackzwischenstände und ausgewählte Maschinenwort-Literale.
  Kein natives Jack-Bootimage, keine Bibliotheks-/VM-Konformität
  behauptet. JDK-Quell-/Zielversionswarnung wie zuvor.
- Assembler-Miniprogramm: 8 exakte Maschinenwörter, big-endian
  Binärbytes, RAM[0]=42 nach sechs Instruktionen PASS.
- Reproduzierbar bestehende VM-Lücken: push local 0 führt zu
  nicht akzeptiertem M+D; neg mit Stackwert 21 und D=2 ergibt
  0xFFFE statt 0xFFEB; Vergleich 32767 > -1 ergibt falsch.
  Dokumentiert, Produktionswerkzeuge in diesem Buchblock nicht geändert.
- Struktur-Audit: 216 Überschriftenanker, 217 lokale Links
  (existieren inkl. referenzierte Anker), 72 externe Linkvorkommen
  (nicht alle erneut abgerufen), 131 balancierte Codefences,
  81 Tabellen/696 Zeilen, 37 Mermaid-Grundstrukturen und
  alle 20 nummerierten Kapitel in Reihenfolge. Keine Zusage
  vollständiger grafischer Mermaid-Renderingprüfung.
- Frisch erneut ausgeführt: Gatterlabor 9238 Vergleiche,
  Audio ASM 24/45 und Jack 26 VM-Zeilen, Peripherie ASM
  24/21/12, 65.536 Stickmasken und Jack 68 VM-Zeilen,
  Storage ASM 18, exaktes 2048-Byte-Volume, ATX1 42/4 Schritte,
  Jack 23 VM-Zeilen; Hack-Referenz 12, Map 9, beide Assembler 11,
  Grafik 5 und NE2000 8/9 Testmethoden PASS. Keine physische
  Hardwareaktion oder Produktions-RTL-Änderung.

## 2026-12-27 — M6n1c3c2b1 standalone receive fault guard

RED: no-op new interface shim failed conflicting-publication
assertion; additional monitor-overflow acceptance test failed
before monitor permission guard. GREEN: 65,748 checks, actual
CPU port and complete 16,384-byte packet SRAM written and
reread unchanged after fault/reset sequence. Both fault kinds,
invalid 0/3, stopped/unowned, invalid geometry, monitor
precedence, response drain, release/reset priority, fault/commit
and fault/byte conflict, duplicate/late byte/publication guard,
mask/unmask and independent W1C. RXE zeroes RSR, OVW retains
prior RSR, both preserve CURR and unrelated sticky bits.
Five mutated probes rejected by actual assertions: no one-fault
latch, no RSR clear on RXE, OVW clears RSR, simultaneous fault/
commit, monitor-overflow bypass.

Fresh legacy/default and frame tests with asserted disabled
fault input, 75,832 / 268,969 and 172,145 checks. Planner
129,944; stage 432 / 521,385; writer 37 / 1,054,463;
actual success publication 37 / 1,058,353 + 85 success guard;
composed frontend 49 / 1,350,147 checks full SRAM after every
frame: PASS. Yosys generic memory shape and check -assert,
probe default/frame/RX-enabled, stage and frontend PASS, three
payload memories unchanged; no latches. Python NIC 8/9,
Hack reference 12 and canonical map 9 PASS, full
Tools/test_hack_rtl.py exit 0. Existing Icarus constant-select
and timer unique-case warnings; no Quartus, physical board
or endpoint run. Book structure 219 local links, 37 Mermaid
basic structures retained. Frontend still ties fault input
inactive; no claim that real ingress rejection already updates
ISR. Next c2b2 integration.

## 2026-12-27 — M6n1c3c2b2a opt-in writer fault integration fixture

RED no-op writer interface failed expected OVW at frame 22.
GREEN ENABLE_FAULT=1 actual stage/writer/probe 51 frames /
1,406,373 checks, 835,584 SRAM bytes read through guest port
across all 51 complete 16-KiB observations. Actual CURR,
ISR, RSR and IRQ observed and sticky W1C checked.
Unicast/broadcast, overflow including equality, malformed
length/LAST, invalid geometry before malformed/filtered,
actual invalid BNRY mutation before lease, stale filter
including rejected stage, malformed before stale, suppressed
actual explicit abort (wins simultaneous byte), suppression
ignored on valid input, cancellation before claim on malformed
and filtered, internal I/O error, reset midwrite/held success
and held RXE/OVW. Held fault descriptor stable, no early event,
no packet reads/writes before publication, release before done.
Five mutants failed assertions (no OVW, no RXE, ignore suppress,
ignore rejected-stage geometry, ignore ready barrier).
Legacy writer 37/1,054,463, actual publication with fault
disabled 37/1,058,388 checks plus 85 success guard and 65,748
fault guard, production frontend disabled 49/1,350,147 PASS.
Generic Yosys fault-enabled writer check -assert, no latches;
default/frame/RX-enabled probe, stage and frontend memory
shape PASS. Python NIC 8/9, Hack12 and map9, full
Tools/test_hack_rtl.py exit 0. Existing Icarus constant-select
and timer unique-case warnings; no physical networking/Quartus.
Book audit 220 local links, 37 Mermaid basic structures.
Real frontend still uses default-disabled writer and fault ties
pending the bounded claim and source suppression integration.

## 2026-12-27 — M6n1c3c2b2b production local receive fault composition

RED actual prior frontend failed CPU ISR expectation for OVW,
port 07 expected 0x10 returned 0. GREEN 72 frames /
1,921,619 checks, 1,179,648 packet SRAM bytes via actual CPU
remote-DMA (full 16KiB per frame). All earlier success, wrap,
full data, initial admission and reset fixtures retained.
New malformed/filtered claim timeout/recovery, idle timeout
and explicit abort with active DMA (no fault), STOP after
staging, stale-filter/invalid current geometry precedence,
monitor filter vs malformed, abort coincident descriptor
ignored before source active, reset held error result, and
back-to-back unicast/broadcast/OVW/RXE with actual cumulative
ISR/RSR/CURR, masked IRQ and independent W1C. No packet
mutation on wire rejection, source completion held/exclusive.
Five RTL mutants rejected by actual assertions: disable
fault writer, omit abort suppression, omit timeout suppression,
only accepted stage claims counted (bounded completion fails),
and remove sticky STOP latch.

Fresh prior probe 75,832/268,969, frame172145, planner129944,
stage432/521385, default writer37/1054463, actual success
publication37/1058388 plus 85 success guard and 65,748
fault guard, optional writer51/1406373 PASS. Generic Yosys
default/frame/RX-enabled probe, stage and production composed
frontend: check -assert, two 8192x8 lanes and 1514x8 stage
unchanged, each one clocked read/write; no latches. Python
NIC 8/9, Hack12 and map9, full Tools/test_hack_rtl.py exit0.
Existing Icarus constant-select/unique-case warnings. Book
structure 223 local links, 37 Mermaid basic structures.
Local offline RX subset verified, not a physical network,
TX implementation, HPS endpoint, Atlas MMIO/global IRQ
or full-system timing release.

## 2026-12-27 — M6n1c4a TX partition planner and isolated snapshot

RED no-op planner failed valid TX descriptor case 1795; inert
snapshot failed bounded completion. GREEN 512,126 pure
descriptor comparisons, independent packet-last-byte page
oracle across every partition size/TPSR encoding and exact end
boundaries, every 16-bit length in a max-frame-capable partition,
invalid/mixed geometries. Four planner mutants rejected: exclusive
end off by one, allow below NIC SRAM, ignore BNRY geometry,
allow short frames. Yosys generic combinational planner no
state or RAM, check -assert.

Actual probe/frame lease/guest DMA + private snapshot fixture:
42 descriptors/frames, 1,350,088 checks, 688,128 bytes of full
16KiB packet SRAM readback after all cases. Frozen TPSR/TBCR
even if inputs subsequently changed, current ring revalidation,
exact first through final byte, byte request/response stalls,
claim hold/cancellation, invalid range, injected read error,
reset midcopy/held read response/held complete result, late
preclaim-cancel ignored once leased, restart. On success
CPU rewrites all source bytes after snapshot lease release
then reads every original byte from immutable private stage;
invalid 16-bit indices rejected, read pulse and result release
priority checked. Failed/reset copies inaccessible; no NIC SRAM
write by helper. Five snapshot mutants rejected: live descriptor,
skipped last byte, ignore response error, truncated index alias,
cancel while owned. No actual TXP acceptance or status/IRQ
yet; command-time reservation must be verified separately.

Generic Yosys snapshot 1514x8 one clocked read/write, no latch
or reset payload. Previous default/frame/RX-enabled probe,
RX stage/composed frontend memory check PASS. Fresh
composed RX72/1,921,619, writer enabled51/1,406,373 plus
85 success and 65,748 fault guard, Python NIC8/9,
Hack12/map9, full Tools/test_hack_rtl.py exit0.
Existing Icarus constant-select/unique-case warnings. Book
226 local links/38 basic Mermaid structures checked.
No board/network/Quartus action or global address/IRQ change.

## 2026-12-27 — M6n1c4b1 optional actual TX reservation

`python3 Tools/test_ne2000_tx_reserve.py --iverilog-root <Icarus-root>`:
51,282 PASS checks using actual guest command/register path and
real NIC SRAM. Full 16 KiB initialized and subsequently read
via guest word-DMA. Exact boundary 0x4500..0x45ff accepted,
invalid below/at end/0xffff gives zero/error, no mutation.
Reject active guest DMA, stopped, short, over-partition and
duplicate TXP; accepted edge freezes descriptor, reserves even
with concurrent RX valid and command response held, drains
CPU response then claims despite a continuously held guest
request. RX request/commit/fault and response-ready cannot
interfere; response stable until TX ready; end cannot race
a new read or held response. TXP remains pending after
release, no IRQ or fake send status, survives page selects and
RX lease/read, STOP clears pending. Shared reset in-flight
and during held command response clears reservation/owner.
Inert interface RED fails at actual acceptance; five mutants
rejected: missing CPU/RX reservation exclusion, wrong response
consumer, inclusive end alias, premature pending clear.
Generic Yosys check/assert TX-enabled probe: 2 × 8192x8
collected RAMs, one clocked read/write per bank, no latches.
Default probe, frame, RX-enabled probe, composed RX and TX
snapshot shapes also PASS.

Fresh regressions: probe 75,832/268,969, frame owner 172,145,
RX planner129,944, RX stage432/521,385, writer37/1,054,463,
publish37/1,058,388 and fault51/1,406,373 plus 85 success and
65,748 fault guard checks, composed RX72/1,921,619, TX
planner512,126 and snapshot42/1,350,088 all PASS. Python NIC
8/9, Hack12 and canonical map9 PASS, full
Tools/test_hack_rtl.py exit0 (existing Icarus constant-select
and unique-case warnings). Book structure 228 local links,
39 basic Mermaid structures, 20 chapters checked. No
Quartus/physical FPGA/network action. Production RX frontend
TX-disabled pending actual snapshot/ticket/status integration.

## 2026-12-27 — M6n1c4b2 actual guest TX snapshot frontend

`python3 Tools/test_ne2000_tx_frontend.py --iverilog-root <Icarus-root>`:
10 complete offline copy cases, 286,948 actual guest-port and
snapshot checks. Eight sizes 60,61,255,256,257,1024,1513,1514:
bounded copy after held guest response, continuously competing
CPU/RX requests excluded until drain; immutable private result
after guest overwrites all original source words, full 16-KiB
SRAM reread per primary case. Actual RX lease can resume while
result held. Indexed reads exact, invalid full-width indices
zero/error, read release priority. Invalid STOP cannot cancel,
accepted STOP/reset-port wins same-edge consumer/read and
discards even without result-ready. Pending TX remains after
consumer release, duplicate TXP rejected; shared reset during
copy and held result, retained SRAM and restart checked.
RED inert launch timed out; five mutants rejected: missing
launch, omitted same-edge cancellation, omitted discard,
bypassed stage-idle admission, cancel on rejected command.
Standalone reserve now 51,286 checks including busy stage
reject. Generic Yosys check/assert composed TX frontend:
two 8192x8 packet SRAM banks plus 1514x8 private payload,
one clocked read/write each, no latch. Existing default,
frame/RX/TX probe, RX frontend and TX snapshot shapes PASS.

Fresh actual probe75,832/268,969, frame172,145, RX plan129,944,
stage432/521,385, writer37/1,054,463, publication37/1,058,388
and fault51/1,406,373 plus 85/65,748 guard, production RX
72/1,921,619, TX plan512,126 and snapshot42/1,350,088 all PASS.
Python NIC8/9, Hack12 and map9 PASS, full test_hack_rtl.py
exit0 with existing Icarus constant-select/unique-case warnings.
Book structure 230 local links, 40 basic Mermaid structures,
20 chapters checked. No Quartus, physical board, network,
global address/IRQ or send completion claim.

## 2026-12-27 — M6n1c4c1 actual probe TX tickets and send status

`python3 Tools/test_ne2000_tx_ticket.py --iverilog-root <Icarus-root>`:
49,540 actual guest-port/SRAM checks; direct controlled local
lease peer and trusted report channels, not a physical send.
Small three-bit sequence exhausts tickets 1..7, rejects further
submission and guest reset reuse, permits new session only on
shared reset. Default production width is 64; full-width wrong
ticket including high-bit alias, zero, duplicate, early and
stale offers ignored. Reservation blocks reporting, success
report arms but cannot finish on the same edge, local copy
failure ABT/TXE, actual matching success/failure publishes
TSR/PTX/TXE, pending clears. CPU accepted STOP/reset-port wins
against matching completion, later stale ignored; no mutation
of already-latched CPU response while status proceeds on
non-accept edge even with req_valid held. RX ownership blocks
completion; actual PRX event coexists with PTX/TXE and selective
W1C, mask gates sticky IRQ and W1C leaves TSR unchanged.
Entire 16 KiB NIC SRAM reread after status tests unchanged.
RED inert interface failed on first ticket; seven mutants
rejected: reset reuse, wrap, premature completion, truncated
ticket, omit accepted CPU priority, starvation during polling,
wrong TX failure ISR. Generic Yosys check/assert no latch,
two 8192x8 clocked read/write memories; default/frame/RX/TX
probe, RX/TX frontend and TX snapshot shapes PASS.

Fresh actual probe75,832/268,969, frame172,145, RX plan129,944,
stage432/521,385, writer37/1,054,463, publication37/1,058,388
and fault51/1,406,373 plus 85/65,748 guard, production RX
72/1,921,619, TX plan512,126, snapshot42/1,350,088,
reserve51,286, actual copy frontend10/286,948 all PASS.
Python NIC8/9, Hack12 and map9, full test_hack_rtl.py exit0,
existing Icarus constant-select/unique-case warnings. Book
232 local links, 41 basic Mermaid structures, 20 chapters.
Actual snapshot frontend reports/completion still tied off.
No Quartus, physical board, network or global MMIO/IRQ action.

## 2026-12-27 — M6n1c4c2 local actual TX lifecycle

`python3 Tools/test_ne2000_tx_frontend.py --iverilog-root <Icarus-root>`:
10 complete actual copy cases, 287,409 checks; 8 primary
payload lengths60,61,255,256,257,1024,1513,1514. Every primary
case rewrites original packet via actual guest DMA and checks
all private bytes, invalid full-width indices, and full16KiB
guest SRAM. Held CPU response and pending CPU polls, actual
copy lease drain, matching successful stage report before
ticket/payload visibility; early matching completion on report
edge consumed but not accepted, eager ready cannot discard
unreported stage. Wrong/stale/high-bit tickets ignored,
actual guest status success/failure, mask/IRQ/W1C, result
release prior to matched completion, result/read pulse
invalidated on accepted completion. Same-edge STOP/reset-port
wins over completion (with and without result-ready), rejected
STOP no cancellation; STOP queued before report, reset midcopy
and held result, restart and nonrepeating actual default-width
tickets across guest resets. Shared reset starts coordinated
new session. `--fault` test-only injection at actual stage
response port while real NIC response drains: 49,277 checks,
no payload/ticket exposed, actual ABT/TXE, stale completion
rejected, full SRAM unchanged. RED inert scaffold failed on
premature unarmed exposure. Seven mutants rejected: no report,
premature exposure, eager release, no completion/cancel gating,
failure reported as success, wrong ticket. Yosys generic
composed TX RAM shape two 8192x8 plus 1514x8, one clocked
read/write each, no latch; all legacy shapes PASS.

Fresh actual probe75,832/268,969, frame172,145, RX plan129,944,
stage432/521,385, writer37/1,054,463, publication37/1,058,388
and fault51/1,406,373 plus85/65,748 guard, production RX
72/1,921,619, TX plan512,126, isolated snapshot42/1,350,088,
reserve51,286, ticket49,540 all PASS. Python NIC8/9, Hack12,
map9, full test_hack_rtl.py exit0 with existing Icarus
constant-select/unique-case warnings. Book 235 local links,
42 basic Mermaid structures, 20 chapters checked. Combined
actual RX/TX frontend, offline host endpoint and global
address/IRQ integration not yet implemented; no physical action.

## 2026-12-27 — M6n1d combined actual local RX/TX frontend

`Tools/test_ne2000_full_frontend.py`: 135,359 checked conditions.
Actual guest register and Remote DMA accesses, no direct data
injection into SRAM, independent Python zlib FCS packet oracle.
60-byte RX already staged during maximum 1514-byte TX copy waits
for the real SRAM lease, then actual PRX/CURR/RSR publication;
new RX during reservation rejects busy. RX commits while TX result
held; full original TX bytes checked before and after guest DMA
overwrite; matching success completion and independent PRX/PTX
W1C. A held TXP response delays copy and RX claim expires at
8192..8200 test clocks, no spurious RX event; drain response,
resume copy; actual RX writer blocks matched TX failure completion
until lease frees, PRX/TXE independent. Shared reset midcopy
cancels both stages, retained SRAM checked. Post-reset actual
CPU TXP and RX claim on same edge, CPU wins, RX then commits.
Full 16 KiB guest SRAM readback four times; original and rewritten
TX bytes, RX header/FCS, untouched bytes all compared. RED scaffold
with inert TX ports rejected actual TXP; four mutants rejected:
TX disabled, short 4096-clock claim budget, disconnected completion,
disconnected RX publication. No network or physical hardware access.

Identical actual RX suite in default and opt-in TX modes:
72 offline frames and 1,921,619 checks each, including full 16 KiB
readback per frame; continuous assertions reject any unsolicited
TX result/read/status exposure, default TX ready held zero.
Fresh standalone TX 10/287,409 and injected stage error 49,277.
Probe 75,832/268,969, lease SRAM 172,145, RX plan 129,944,
staging 432/521,385, writer 37/1,054,463; actual publication
37/1,058,388 and fault 51/1,406,373 plus 85/65,748 guard;
TX plan 512,126, isolated snapshot 42/1,350,088, reservation
51,286, ticket 49,540 all PASS.

Generic Yosys check walks hierarchy by instance (not just module
definitions), verifies exactly two 8192x8 packet SRAM lanes plus
two 1514x8 private stages, all one clocked read/write each,
uninitialized SRAM, no latches, all eight prior memory shapes
also PASS. Synthetic duplicate of same NIC module rejected.
Python NIC 8/9, Hack 12 and map 9 PASS. Full test_hack_rtl.py
exit 0 with pre-existing Icarus constant-select/unique-case
warnings. Book 237 local links and 43 basic Mermaid structures,
20 chapters checked. Host endpoint, live transport, canonical
MMIO/global IRQ, Quartus mapping and hardware timing remain open.

## 2026-12-27 — M6n2a host-link functional reference (offline)

`python3 Tools/test_ne2000_host_endpoint.py`: 17 unittest methods,
including ten selected FCS-free frame length subcases (60, 61,
127, 255, 256, 257, 512, 1024, 1513, 1514). Real independent
NE2000FrameModel guest registers and packet SRAM via the fake
trusted port. Full 16 KiB snapshots verify no mutation on invalid,
stale, malformed, incomplete or canceled RX and old TX completion.
Independent CRC and ring header/body comparisons at max RX length;
source overwritten via guest DMA after original TX snapshot, both
immutable payload and actual TX status verified. Combined functional
RX/TX, independent IRQ bits, ordered capture, early completion/release
rejection, read/byte/commit/completion backpressure, held result
acceleration not assumed, no resubmission after definitive sink
outcome. Wrong direction, bool-vs-int, width/range, replay, stale
session with same numerical ticket, malformed index/LAST/byte,
duplicate final and acknowledgement, sequence saturation,
coordinate reset preserving NIC SRAM, host reset invalidates
pending work, link loss leaves NIC state unchanged until fresh
session. Distinct source/claim timeout, not actual elapsed clocks.
Ambiguous sink exception or non-bool outcome quarantines TX; no
guest PTX/TXE fabricated, no repeat sink call, guest STOP alone
does not clear quarantine. RED missing model, then reproduced
ambiguous retry, byte backpressure/phase and link loss cases,
GREEN with fixes. Reproducible
`python3 Tools/test_ne2000_host_endpoint_mutations.py` rejects all
12 deliberate regressions (session RX/TX, early completion/release,
RX duplicate index/ack/replay/partial commit, sink retry,
wrong timeout phase, disconnect changing NIC, discarded pending
completion). Python byte compilation successful.

Fresh Python NIC8/9, Hack12, canonical map9 PASS. Actual existing
RTL combined 135,359, RX default and TX-enabled each 72 frames /
1,921,619 checks, standalone TX 10 frames / 287,409 checks.
Full test_hack_rtl.py exit0 with existing Icarus constant-select
and unique-case warnings. Book 239 local links, 44 basic Mermaid
structures, 20 chapters checked. No new production RTL,
binary wire encoding, real MMIO, HPS/ETH0 networking, live device,
physical mapping or timing test in this functional milestone.

## 2026-12-27 — M6n2b1 standalone synthesizable session fence

`Tools/test_ne2000_session_guard.py` independent Python lifecycle
oracle and actual Icarus RTL: 30,566 cycle vectors, 278,770
assertions, 669 fresh opens, 2,699 invalid opens consumed,
3,675 reset/quiesce edges. Directed 64-bit high-bit/32-bit alias,
maximum ID and lower/reused rejection, exhaustive small ascending
1..15 session histories with all stale IDs and all 4-bit-sized
compare candidates on actual 64-bit ports, 30,000 pseudorandom
cycles. Reset/quiesce masks output session and independent
RX/TX/completion predicates immediately before accepted edge;
fresh open not active on its acceptance edge, both evidence
inputs required, held old open cannot revive after quiesce/reset,
invalid consumed once, new low valid edge arms, no replacement
while active; quiesce retains history while coordinated reset
clears it. RED inert scaffold failed readiness at cycle 8.
Final runner --mutations rejects all 14 deliberate regressions
(non-strict IDs, truncated open/RX/TX/completion compare, missing
drain or peer evidence, unarmed open, late revoke/reset, forgotten
history, stale identity exposure, sticky active, auto-rearm on
reject). One initially considered redundant readiness mutation
(dropping active check alone) had no behavioral effect because
armed is already false while active; not counted as a rejected
mutant. Yosys generic proc/opt/check verifies 64-bit high-water
plus two synchronous state bits; no latch, RAM or asynchronous
FF. Teaching comparator equation separately verified against
unsigned/equality operators for all 256 4-bit pairs and 4096
random 64-bit pairs. This is not a Cyclone V fit/timing test.

Fresh host reference 17 tests / 12 mutants, NIC Python 8/9,
Hack 12, map 9 PASS. Actual existing combined 135,359 checks,
RX default and TX-enabled each 72 frames / 1,921,619 checks;
standalone TX 10 / 287,409 PASS. Full test_hack_rtl.py exit0,
existing Icarus constant-select/unique-case warnings. Book 241
local links,45 basic Mermaid structures,20 chapters checked.
No actual guard/NIC data or completion binding, real proof of
drain/peer reset, HPS/ETH0 activity, canonical MMIO/IRQ allocation,
or physical mapping/timing claim.

## 2026-12-27 — M6n2b2a local host RX envelope fence

`Tools/test_ne2000_host_rx_guard.py` actual session guard and RX
bridge RTL with independent controlled synchronous NIC peer:
31,258 checked conditions, 36 accepted NIC descriptors, 9177
forwarded bytes, 22 LAST, 8 intentional abort edges, 35 terminal
drains plus one coordinated reset cancellation. Exact byte/payload
and LAST order checked at each accepted NIC edge. Frame lengths
including 60,61,63,64,247,248,249,255,256,503,504,505,1024,
1513,1514; continuous-valid bursts with deterministic changing
peer readiness, descriptor/byte/final-commit backpressure.
Strict length, nonzero/replayed/full-width sequence, wrong
session and full-width index/ACK aliases, invalid op, early COMMIT,
duplicate/missing/premature LAST and extra byte before final.
A matching malformed byte intentionally aborts before final
forwarding, a wrong key does not abort. Final byte stored
despite NIC backpressure, forwarded once only upon matching
COMMIT at actual readiness. No retracting postcommit abort.
All actual peer terminal codes 0..10 retained, separate transport
reason, terminal wins simultaneous valid or malformed host input
and quiesce. Result held across unrelated ACK and new descriptor,
open blocked until actual drain, revoke stalled unaccepted BEGIN
without abort, revoke incomplete held final with abort, no abort
postcommit, discard held/old terminal after revoke and continue
internal done_ready. Sequence MAX accepted once, replays denied,
fresh session restarts sequence, shared reset cancels both peers.
RED inert bridge rejected first invalid envelope. --mutations
rejects 16 deliberate regressions (replayed sequence, truncated
sequence/index, ignored index/LAST, forward final early, early
commit, terminal priority, drop drain, no revoke abort,
abort after commit, forget history, fail to reset new session
history, fabricated code, wrong cause, leaked result).
Generic Yosys check 241 synchronous FF bits, including one
8-bit held data byte, three 64-bit key/history registers and
other state/count/status; no latch, RAM or asynchronous FF.

Fresh standalone session 30,566 / 278,770, teaching comparator
4352, host functional17 / 12 mutants, NIC Python8/9, Hack12,
map9 PASS. Existing actual combined 135,359, RX both modes each
72 / 1,921,619, TX10 / 287,409 PASS. Full test_hack_rtl.py
exit0 with pre-existing Icarus constant-select/unique-case
warnings. Book 243 local links,46 basic Mermaid structures,20
chapters checked. Controlled peer only for new bridge: actual
guest register/SRAM/IRQ effects under that bridge still require
M6n2b2b real NIC composition. No new physical timing release,
HPS/ETH0 transaction or canonical MMIO/IRQ allocation.

## M6n2b2b1 — actual host RX-only composition

Tools/test_ne2000_host_rx_frontend.py --mutations:
199,604 conditions, seven complete 16 KiB SRAM through real guest
Remote DMA (114,688 bytes), independent zlib packet/FCS oracle.
Actual stopped/busy descriptor rejects, matching malformed index
and explicit abort, held-final real source timeout (terminal wins
concurrent COMMIT), real DMA-held claim timeout, filtering and
overflow. Wrong keys, replay and wrong ACK cannot release or mutate.
Matching 60-byte packet produces real PRX/RSR/CURR and exact SRAM
contents. Precommit quiesce discards private data; postcommit
quiesce during actual exclusive RX write lease does not roll back
guest PRX. Armed fresh session waits for writer to drain, then
for peer evidence; held result revoked and stale previous session
rejected. Shared reset cancels stage but retains packet SRAM.
Maximum 1514-byte broadcast wraps ring 0x7f into 0x78, next 0x7d,
count 1518, status 0x21, all exact packet and FCS bytes checked.
Six wiring mutations rejected: local drain and peer proof bypass,
abort disconnected, fabricated terminal, lost LAST, truncated
session. New wrapper deliberately RX-only; no combined TX drain
or physical traffic proven, no host/guest MMIO/global IRQ assigned.
Generic Yosys hierarchy/proc/opt/memory_collect/check -assert
PASS: two 8192x8 packet lanes and one 1514x8 private payload;
three 16x8 register/ROM tables, no additional packet RAM or
latches reported. Fresh actual combined RX/TX 135,359 and
RX-only 72 frames/1,921,619 checks PASS; guard 31,258 PASS.
Book structural verification 245 local links, 47 Mermaid blocks,
20 chapters PASS. Not Quartus mapping or physical timing.

## M6n2c1 — standalone TX host transport fence

Tools/test_ne2000_host_tx_guard.py --mutations --yosys: 17,135
conditions, 3,843 peer reads, 12 releases, 7 peer completions.
Actual session guard plus controlled synchronous NIC peer (not
actual guest SRAM). Six full captures 60,61,255,256,1513,1514
bytes, independently checked byte values, hold read offer and
returned byte across stalls, exact index/ticket/session, reject
early release/completion and invalid op. Terminal success/fail
forwarded only after release, and actual ready-but-reject
quarantines without inventing success. Wrong snapshot identity/
length, injected read error, cancel held byte, quiesce in
pre-copy reservation, capture and after release, stale old
session, shared reset. Fresh session waits for true local drain
even when snapshot hidden or released. 14 deliberate mutations
rejected. Generic Yosys check: 171 synchronous bits (64+64
identity, 16+16 length/index, 8 held byte, 3 state), no latch
or RAM. Fresh actual host RX frontend 199,604, combined frontend
135,359 and actual TX frontend 287,409 checks PASS. New TX fence
still controlled peer; no actual guest TX status/sink proof.

## M6n2c2a — actual optional TX lifecycle

Tools/test_ne2000_tx_lifecycle.py --mutations PASS 50,485
conditions. Actual guest register accesses and all 16 KiB of
packet SRAM initialized/read back via Remote DMA. Closed TXP
rejected without advancing ticket; accepted TXP held guest
response blocks abort and copy; consume actual response, copy
drains, exact admin abort wins unarmed report. Invalid/high-bit
ticket and abort while admission open rejected. Snapshot release
leaves actual pending and drain false, closed normal completion
blocked; RX lease excludes local abort until released. Exact
accepted abort masks held read/result, blocks competing normal
completion, publishes ABT/TXE not PTX; W1C. Legal guest STOP
wins same edge. Unrelated held guest read retains frozen data
when status abort occurs, TX drain does not discard it. Fresh
ticket completes normally; old rejected. Full 16 KiB SRAM retained.
Nine mutations rejected: bypass admission, ignore pending in
drain, abort while open, complete while closed, truncated ticket,
reservation and RX lease bypass, missing cancel mask, false PTX.
Generic Yosys check -assert PASS, two 8192x8 packet RAM lanes,
one 1514x8 private payload plus three 16x8 tables; no new
packet RAM or latch. No Quartus timing/actual host sink proof.
Fresh legacy regressions: TX frontend 287,409; ticket 49,540;
reservation 51,286; TX fault 49,277; TX snapshot 1,350,088;
actual host RX 199,604; combined 135,359; RX-only and combined
RX each 1,921,619; probe 268,969; raw frame SRAM 172,145;
RX writer 1,054,463; RX publish fault 1,406,373 plus commit
guard 85 and fault guard 65,748 checks PASS. Memory shape
--tx-frontend --host-control and --full-frontend PASS with one
clocked read/write per lane and stage. Book structure 250 local
links, 49 basic Mermaid blocks and 20 chapters PASS.

## M3h5h — targeted timing correction following real TimeQuest

Actual received reports: 50 violated setup paths each for
sys_clk and clk_25, slow 1100 mV 100 C model. Worst system
-3.643 ns, CPU A[0] -> peripheral read/ALU -> sector transport
cpu_q[7], 20 logic levels, 23.002 ns data delay, 512 fanout
old sector RAM address. Many system paths from extended mailbox
saved_addr -> revoke/reset distribution -> arbitration -> DSP
multiplier -> range carry logic, worst -3.608 ns.
Worst pixel -1.419 ns, mode select -> word hit/background/
sprite composition -> RGB register, 14 levels, 12.087 ns data
delay, 10 ns setup relationship. These are one selected model,
not the complete all-temperature signoff report.
R3 source changes: old sector transport M3h5g one sync port;
fixed one-hot circular arbiter, captured descriptor CHECK then
SEND (one additional command cycle, no beat throughput loss);
two pixel mode FFs and one extra pixel reset edge. No clocks
or constraints altered. Actual report archived privately,
only technical findings recorded here.
- Arbiter N=1/3/5: 11,813 / 18,411 / 31,023 conditions; all
  request masks and round-robin starting points, no speculative
  backend access, malformed framing, full range and reset.
- Generic structural gate five masters: no multiplier,
  variable modulo/division or latch.
- Actual mode isolation both phase profiles 154,636 / 154,634
  checks, local HDMI mux and mode settled on video release.
- Full RTL suite pass (pre-existing Icarus warnings); Q16
  full pipeline 6,300,030 checks, under same configured
  two-competitor load 131,072 correct pixels, 0 misses,
  4,096 requests / 65,536 beats and 39,130 responses each
  competitor; injected failed frame still black and recovery
  mono miss-free. Deliberate one-word video stress remains
  insufficient as previously documented.
- Protected DDR client bridge 27; actual top both pixel phases
  2,543 / 2,541; power-up loader hold 11 checks pass.
- Sector ownership 6,612, indexed MMIO 1,320, actual HPS
  storage top 50, real C/RTL co-simulation 15,325 checks;
  single addressed clocked read/write shape pass.
Full Quartus refit and complete clock/pin/setup/hold audit still
pending. No physical timing claim.

## M6n2c2b — actual TX-only host session composition

Tools/test_ne2000_host_tx_frontend.py --mutations --yosys:
227,565 checked conditions, seven complete 16 KiB guest Remote
DMA SRAM rereads. Six actual lengths 60/61/255/256/1513/1514,
full original source overwritten after snapshot and independent
exact byte values held across backpressure. Early/duplicate
release/terminal, wrong 64-bit ticket/session, high-bit index
alias rejected. Actual guest acceptance blocks host terminal
for one edge; held frozen CPU response survives completion.
Both actual guest PTX/TXE/TSR and IRQ/W1C verified, release alone
leaves real TXP/ticket. STOP masks held byte, quiesce in accepted
TXP response held before copy, old copy drains under actual
ownership, new open blocked independently by drain and peer
proof; wrong local abort key, revoke held byte/after release,
explicit actual ABT, stale previous session and coincident
close/new TXP reject, shared reset retains SRAM, restart new
session with ticket 1 works.
Flattened generic structural gate initially caught 66 reported
logic-loop problems due to combinational priority dependency
on actual result_valid masked by complete_accepted. Refactored
guard independent read/release/terminal offer equations;
flatten/proc/opt/memory -nomap/check -assert/scc -expect 0 pass.
Two 8192x8 packet RAM lanes and one 1514x8 stage with one
clocked read/write each, no latch or additional packet buffer.
Nine wiring mutations rejected plus structural feedback mutant.
Standalone guard 17,135 checks, 14 mutations and 171 bits still
pass. TX-only composition not live transport/combined NIC.
Fresh actual optional lifecycle 50,485, legacy TX 287,409,
actual host RX 199,604 and combined RX/TX 135,359 PASS.
Book structural verification 258 local links, 51 basic Mermaid
structures, 20 chapters. Existing PDF remains prior snapshot.

## M6n2d1 — actual shared host RX/TX session composition

Tools/test_ne2000_host_full_frontend.py --mutations --yosys:
180,621 checked conditions, six complete 16 KiB SRAM scans.
Actual maximum 1514-byte TX copy contends with a previously
admitted RX frame; shared packet SRAM is checked through guest
Remote DMA using independent zlib RX FCS. Actual RX writer
blocks terminal TX status, PRX/PTX and PRX/TXE coexist and W1C
clears only selected IRQ bits. Snapshot release is not drain;
revoke masks both host paths before the edge. Committed RX
drains without rollback or old host result; RX alone blocks
new session and released TX pending alone blocks new session.
Held private RX final byte is aborted before commit. Revoked
pre-copy TX reservation waits for real held guest response,
then actual copy, then exact privileged ABT rather than
fictitious wire result. Separate fresh peer evidence required.
Cross-session message rejected; stale RX ACK and actual TX
terminal may handshake on the same edge with independent
verdicts. Coordinated reset retains packet SRAM and restarts
ticket within a new session. Flattened generic structure:
zero combinational SCCs/latches; exactly 2x8192x8 packet lanes
plus 2x1514x8 private stage, each 1 synchronous read and write.
Legacy RX-only, combined local RX/TX and host TX-only remain
available. Regression: 135,359 legacy combined, 199,604 host
RX, 227,565 host TX, both RX variants 72 frames/1,921,619
checks each, 50,485 actual TX lifecycle PASS. Six deliberate
wiring regressions rejected. Icarus existing constant-select
diagnostics in RX plan are unchanged. No physical network,
timing or canonical IRQ/MMIO acceptance.

## M6n2d2a — bounded synchronous word-command assembly

Tools/test_ne2000_host_word_lane.py --mutations --yosys:
- RX 108-bit payload, 7,152 checks / 1,035 bus operations;
  TX 83-bit payload, 6,534 / 932; aligned 64-bit payload,
  5,910 / 828. Each has 101 actual controlled-peer handshakes.
  Total 19,596 conditions, 2,795 word operations, 303 peer
  handshakes. Actual session guard establishes epoch.
- Exact full session and transport command token (not RX
  sequence or TX ticket), nonzero monotonic tokens, max
  exhaustion, stale aliases, arbitrary word arrival order,
  duplicate writes, incomplete and nonzero-padding SUBMIT,
  local staging CANCEL and immutable complete payload.
- One frozen registered transport response, not message
  acceptance. Actual offer stalls independently, actual
  accepted/rejected verdict held even while bus response
  remains frozen. Exact ACK; wrong/high key rejected;
  invalid/no/multiple peer verdict on ready quarantines
  until revoke. No replay or fabricated success.
- Same-edge revoke wins simultaneous peer ready; masks
  old result/response/data, drains local state, fresh session
  resets token namespace. Coordinated reset cancels staged
  response; unobserved verdict may be ambiguous.
- Eleven injected regressions rejected: wrong session,
  truncated key, BEGIN replay, truncated index, duplicate
  write, incomplete envelope, padding ignore, early ACK,
  ready-as-verdict, response overwrite, offer after revoke.
- Flattened generic Yosys check/SCC PASS at all three widths:
  462 / 429 / 396 synchronous FF bits, no RAM/latches/async
  FF/logic cycles; no duplicate packet RAM.
- Adjacent regression: real session guard 278,770 conditions
  over 30,566 vectors and 4,352 bit-equation checks; combined
  actual host NIC 180,621 checks and six full SRAM scans,
  generic memory shape and no loops PASS; 17 offline endpoint
  tests PASS. New lane is not yet attached to real NIC.

## M6n2d2b — two actual word lanes to one real NIC

Tools/test_ne2000_host_word_frontend.py --mutations --yosys:
143,759 checked conditions, 11,700 word bus operations,
262 real RX / 1,641 real TX message accepted-edge handshakes,
three complete guest DMA 16 KiB SRAM comparisons.
RX invalid high length/index rejects without false RXE,
high sequence and ticket/index aliases, actual LAST/data
binding, independent zlib RX FCS. Existing RX admission
before a 1514-byte actual TX copy, immutable TX bytes
against overwritten guest packet SRAM. A held TX word
response and byte coexist with an entire RX frame. Actual
SRAM RX writer backpressures TX terminal after local SUBMIT
accepted, actual message verdict separately retained, true
PRX/PTX and PRX/TXE W1C. Exact transport ACK does not release
RX packet result or TX snapshot/ticket. Early RX COMMIT
backpressured, independent TX stage; revoke masks both old
word offers/responses/verdicts, actual old RX stage drains.
Revoke after both actual message acceptances while both
word responses held; accepted RX writer persists, exact local
TX ABT after lease drain; no fabricated wire completion.
Fresh open requires both NIC lifecycles and both word drains
plus trusted peer proof. Coordinated reset retains packet
SRAM, fresh ticket1. Concurrent independent word staging.
Twelve injected regressions rejected: omit one word drain,
bypass both, truncate RX sequence/length/index or TX
ticket/index, invert RX data/LAST, TX success or RX verdict.
Flattened generic Yosys check/SCC gates PASS: exactly two
8192x8 packet RAM lanes and two 1514x8 private stages, 1
clocked read/write each, no latch or duplicate RAM/loop.
Legacy direct full NIC 180,621 checks and six full SRAM scans,
six altered wirings rejected; word-lane unit 19,596 checks,
eleven altered wirings rejected, generic shape PASS.
Existing Icarus constant-select RX plan warnings unchanged.
Not real HPS bus/CDC or PHY throughput/timing evidence.

## M6n2d3a — coherent local output view

Tools/test_ne2000_host_view_lane.py --mutations --yosys:
three actual profiles (70-bit RX result passive, 80-bit TX
descriptor passive, 88-bit TX byte consumes) each 5,408 checks
and 662 bus operations; total 16,224 / 1,986. Passive profiles
zero consume edges; byte profile 78 actual controlled-source
consume edges. Real session guard supplies accepted epoch.
Exact full session/token, nonzero monotonic acquisition
history, token saturation, zero padding, arbitrary read order,
duplicate reads, invalid high index, complete read mask.
Frozen historical word response survives actual source change
during stall; changed identity, source session or non-key data
invalidates view including simultaneous offered READ/RELEASE.
Sticky stale even when identical bits reappear, exact DISCARD
only, no stale source consume. One response slot, no overwrite,
passive release distinct from actual source consume. Revoke
wins exact otherwise-valid release; coordinated reset masks
held response. Accepted consume followed by lost response
ambiguous, old session reject prevents replay.
Fourteen injected regressions rejected: wrong request or
source session, invalid source, truncated view token, replay,
low-only or ticket-only source compare, stale resurrection,
word index alias, incomplete release, consume on discard or
passive profile, response overwrite, revoked consume.
Flattened generic Yosys check/signals: 432/442/450 synchronous
FF bits, no inferred RAM, latch, async FF or SCC; explicit
generate tie to constant zero confirmed on both passive
source_consume ports. Adjacent regressions actual combined
word frontend 143,759 checks, 3 SRAM scans and correct
memory shape/zero SCC; real session guard 278,770 checks plus
4,352 bit-equation checks PASS. Controlled source only, not
actual NIC view binding or physical host bus/CDC proof.

## M3w1 — experimental 720×480 color, 50 MHz system

Actual wide RTL load test (Tools/test_atlas_ddr_load.py --wide):
Q16 unsupported under stated load, Q32 selected. Native synthetic
DDR model periodic waitrequest and READ_DELAY=4+cycle%7,
same arbiter/backend/control contracts, ~27 MHz pixel and
50 MHz system. Q16 idle-contender max-address color frame
345,600 hits/0 misses, 11,040 read commands/172,800 beats;
stressed color 203,277 hits/142,323 misses (explicit failing
miss-free gate, not concealed). Q32 6,362,865 raster checks,
953,344 image pixels across four frames. Color at max valid
base 345,600/0 and stressed color 345,600/0, each 5,760
commands/172,800 beats; stressed color competitors
14,212/14,212 responses; mono 131,072/0 both before/after.
16 sprite tiles per color frame, 128 Q16 sprite requests /
2,048 beats; 2,043 visible sprite pixels per color frame incl.
right/bottom coordinates. 160,540 native read checks,
6,420 audio beats, 3,202 samples each of four PCM voices,
12,808 exact sample checks and no underruns.
Wide blitter 172,836 checks /172,818 word transactions
(9 reads,172,809 writes), full 172,800-word fill exactly
to max physical address, invalid width/height/one-past reject,
odd pixel RMW and 360-word copy pitch. Actual optional wide
CPU video top 1,463 checks: Q32, commit range rejects old
base, absent backend correctly errors, qualified external
clock and lock-loss reset, native Classic isolation.
Actual protected DDR top with wide profile 2,673 checks,
legacy phases 2,543/2,541, reset client bridge27, boot hold11.
Graphics planner six tests include wide bounds and full
per-pixel/odd edge and nonoverlap, default old profile.
No physical PLL, HDMI or Quartus timing claimed.
Fresh complete default RTL suite after optional core integration
passed, including original Classic ALU/CPU and pixel/frame
tests, 6,300,030 legacy Q16 burst pipeline checks, legacy
blitter 13,158 checks; final Q32 wide rerun exactly reproduced
the four frame results above. Generic Yosys line pool memory
shape: two 256x16 (legacy) or two 360x16 (wide) synchronous
read/write dual-clock line RAMs, no multiplier/latch/SCC;
Tools/test_wide_video_shape.py. Current full-board project
generator now explicitly excludes offline NE2000 sources
not actually connected to the board (prior generated QSF
mismatch from new unconnected files); existing QSF/SDC bytes
remain unchanged, 52 FPGA pin and 304 HPS assignment checks
and board pin test passed. No new physical constraints claimed.

## 2026-12-27 M3w2 — wide board fit-only source and clock capability
- RED: missing PLL qualification module and absent wide HDMI parameter;
  GREEN: actual guard/backend/client bridge with host control and clock
  qualification 48 checks, 3 ARM pulses, exactly one native write
  accepted before and drained after loss; stale stage/early start/relock
  cannot grant new access. Three compileable targeted mutants failed:
  loss without asynchronous pulse capture, direct asynchronous admission,
  omission of staged-capability invalidation while disabled.
- Original DDR host provision 37 checks, standalone DDR diagnostic 554
  checks/256 written words/16 reads. Actual generated 99-port interface,
  64 hard-I/O bindings, 52 FPGA and 120 HPS reference pins, 304 HPS
  electrical assignments. Legacy/video, legacy AV, wide board source
  elaborations with explicit simulation-only PLL fixtures PASS.
- Actual HDMI register-level I2C logic slave: 66 legacy video-only,
  98 legacy AV, 72 wide video-only checks. NACK/stuck-SCL verified.
  Actual core AV owner 2485 checks and PCM/IRQ 324 checks PASS.
- 9 SDC Tcl fixture cases PASS (unique generated clock and target,
  measured period/phase/duty, 27 pins, forwarded clock and both
  I/O delays; deliberately missing/ambiguous cases rejected).
  NOT an actual Quartus SDC evaluation.
- Critical fit report audit synthetic fixtures: 19 diagnostic,
  6 legacy full, 9 wide full PASS. No real wide fit evidence.
- Full C-host lifecycle and CPU/guard/DDR co-simulation 53+66+433
  checks (380 reads/36 writes); protected actual top 2543/2541 legacy,
  2673 wide, client bridge 27, boot hold 11 PASS.
- Verified portable wide fit-only private package: 53 exact RTL
  sources, 173 ZIP entries, same actual generated HPS system with
  bit-identical guard/backend/mailbox agent, QPF/QSF/SDC exact,
  no PLL simulation fixture, .sof or .rbf. Real pixel PLL IP must be
  generated by Quartus Lite; no Quartus, actual PLL lock, 27 MHz
  pin/CDC/PVT or physical HDMI/audio test performed here.
- Fresh complete `python3 Tools/test_hack_rtl.py` exited 0
  (including legacy 6,300,030 RGB/burst raster checks and top-wide
  regression). No new physical result inferred from this rerun.

## 2026-12-27 M3w3 — synthetic Q32 service margin
- RED unknown --wait-cycles argument, GREEN range/profile validation and
  exact delay measurement in existing wide fixture. D+phase+2 observed
  cycles per native acceptance, wait bound 0..6 phases per seven; default
  D4/W2 unchanged. All strict raster/ownership/audio/sprite assertions
  remain enabled. Parser tests 4 methods, 13 malformed-report subcases,
  all PASS; unexpected simulation/compile errors are not service results.
- 13 strict profiles, 9 all-frame PASS, 4 explicit video deadline misses.
  Per-case command exit nonzero on deadline failure. Full matrix in
  Spec/atlas_video_720_profile.md. At W2 D11 response 13–19 cycles
  (260–380ns); 345600 hits/0 misses stress, D12 response 14–20 cycles,
  267732/77868 though all 172800 words returned. D16/20 fail stress,
  D32 fails idle-contender color. All observed failures were video,
  not PCM/data faults before simulation stopped. No physical
  HPS service-time guarantee or hardware timing change.
- W6/D4 passed with fixed observed 6-cycle read response because only
  phase 0 accepts; deliberately correlated periodic service fixture,
  not a monotonic worst-case proof.
- Reproduce with `python3 Tools/atlas_ddr_margin.py NEW_DIR --run --jobs 4`;
  `python3 Tools/test_atlas_ddr_margin_report.py`.
- Fresh unchanged default 512×256/Q16 CLI regression exit0:
  5,568,435 raster checks, 524,288 logical pixels, all four frames
  131,072 hits/0 misses, 12,900 PCM checks, 155,633 native reads.
- PDF refreshed from current source: 172 pages, 58 Mermaid vector
  diagrams plus four embedded IEC SVG drawings, 234 PDF bookmarks,
  all 226 relative links checked, all pages rendered/inspected and
  new PLL/margin pages 60–63 reviewed at higher resolution.

## M3w4: native DDR-line-aligned Q32 (opt-in)

- Isolated wide prefetch: 732,837 checks; 6,703 commands, 200,286
  beats, 200,192 stores, 880 starts, 7 aborts. Complete aperture edge,
  all 16 residues in both modes, two adjacent rows, exact ownership,
  data/tags, error/stale/frame/cancel/drain/held command.
- Three deliberately broken alignment implementations rejected;
  Yosys check/SCC PASS for 222 generic cells (no latch/memory);
  formal pre-change equivalence with alignment off: Q16 legacy
  451 cells, Q7 legacy 451, Q32 wide 458; no unproven cells.
- Real simulated native Avalon accept counters and independent
  requested-range scoreboards agree: baseline 13,680 video lines;
  candidate 11,040, both color frames, 19.3% fewer. Q32 logical
  5,760 commands and 172,800 words unchanged.
- Baseline D4 PASS and D12 VIDEO_DEADLINE 77,868 missed pixels
  reproduced; aligned W2 D4,11,12,13,14 PASS, each 6,362,873
  raster checks, 953,344 pixels, 12,808 PCM checks. D14 stressed
  345,600/0, competitors 7,424 minimum, response 16..22 cycles.
  D15 191,381/154,219 and D16 176,324/169,276 hits/misses,
  explicit deadline failures (not full frame traffic).
- Full fresh Tools/test_hack_rtl.py exit 0; margin report
  parser five unittest methods including 5 alignment mutants plus
  original 13 mutants. No physical board release or activation.
- Updated PDF 174 pages, 59 rendered Mermaid diagrams plus four
  IEC SVG diagrams, 235 bookmarks, inspected new pages 63–65
  and corrected assembler diagram page 104 (numbered labels had
  been parsed by Mermaid as Markdown lists).

## M3p1 actual DDR line-budget test-only experiment

17 cases, `Tools/test_ddr_video_line_budget.py`:
- 480p D4 and D14 full load PASS 480/480 lines, minimum
  567 and 203 clocks slack, native expected 11,040 per frame.
- 720p60 D0 video-only PASS 720/720, min 125 clocks; D0/full,
  D2/idle and blit+audio, D4/idle/blit+audio/full, D14/idle
  all LINE_DEADLINE. D4/idle completes 673 lines in frame.
- 720p30 full load D4/8/10/11 PASS 720/720 (D11 min 23 clocks,
  460,800 exact video words, 28,800 native reads, 17,299
  real blitter writes and 6,399 PCM samples).
  D12/13/14 fail line-start deadline; actual frame completion
  numbers and on-time counts in Spec/atlas_video_720p_target.md.
- Three parser tests, 13 negative controls. Native corrupted data
  and bad byte-enable mutation explicitly rejected.
- Line traffic/source accuracy only; no physical real-time,
  raster rendering, refresh-rate compatibility or 720p blitter proof.
  Production RTL and issued Quartus candidates unchanged.

## M3p2 isolated native two-line prefetch and logical 854 fallback

- 122,858 isolated checks, 1,104 native reads, 17 writes,
  949 overlap cycles, 13,019 full FIFO cycles, 21 simultaneous
  pop/push edges. All offsets 0–15/lengths1–32, top aperture/end
  sentinel, exact native address order, immediate/delayed replies,
  backpressure, masked writes. Six mutations rejected.
- Exact guard clone check, 46 guard checks, 4 accepted native
  commands (revoked held prefetch, two buffered lines, drain).
  Yosys generic 188 cells; zero check problems and SCCs.
- Prefetch line-budget profiles: native 720p60 D4 idle PASS
  720/720, min131 clocks; three row slots D4 blit+PCM PASS
  720/720 min1084, full load still 6/720 on time; D11 idle
  not sustained. 720p30 D14 full load PASS min177 clocks.
- 854×480 source over standard 720p60 output scheduler, two
  logical rows D4 PASS (94 clocks), D8/11/14 fail; three
  logical rows D4/8/11/14 all PASS, exact 480 lines, 6720
  logical commands, 204960 words, 13260 native reads.
  Prefetch D14 min1554 clocks, 11095 blitter writes and CPU
  reads, 2048 simulated sprite words, 3200 PCM checks.
  Existing serial D4/11/14 three rows PASS, D14 min1191,
  8411 blit/CPU completions. No physical scaler/HDMI claim.
- Parser six test methods, original 13 negative controls and
  strict backend/depth/fallback total checks. Existing backend
  48,557 and guard 37 checks pass. Default full and wide
  Quartus generator/pin/SDC fixture checks pass with no source
  changes; no new fit/programming.
- Fresh full Tools/test_hack_rtl.py exit 0. PDF refreshed to 177
  pages, 62 Mermaid vector diagrams plus four IEC SVG, 237
  bookmarks, 257 repository links verified; new pages 66–68
  visually checked.

## M3p3 independent 854 raster and real three logical row slots
- Fresh 54,715,149 mapper assertions, 3 complete 1650×750
  rasters / 2,764,800 visible outputs (valid/invalid/faulty),
  all 409,920 source pixels represented, exactly four injected
  expected misses and ten valid sprite overlays. Maximum legal
  base, invalid base, midframe config write only commits next
  blank, 480 source releases per frame, precise one-clock tagged
  lookahead, no stalls, positive 720p60 timing.
- Fresh row-pool 3,354,195 assertions, 925,440 scored visible
  pixels (one full frame + 3 lines), 208,476 stores, 488 offered
  rows including deliberately nested duplicates/stale descriptors,
  480 correct first-frame releases and all three slots reused
  161/168/161. Aborted partial and overflow never publish, shared
  reset clears ownership. Previous early blank-unlock and
  missing lock on new source row expose negative controls.
- Four mapper mutations (x/y/stride/early release) rejected,
  blank lock mutant rejected. Yosys generic no multiply/divide/
  modulo/latch/SCC, exact three 427×16 dual-clock synchronous
  RAMs, one read and one write each. Physical CDC and fit not
  certified. No production RTL modifications.
- Default legacy and wide fit project/pin/SDC fixture tests
  rerun PASS. PDF refreshed to 179 pages, 63 Mermaid vector
  diagrams plus four IEC SVG, 238 bookmarks, 258 repo links
  verified, new pages 68–70 visually reviewed.

## M3p4 actual experimental 854 DDR-fed raster
- Fixed 427-word Q32 prefetch: 834,241 checks, 7,847 commands,
  239,246 beats, 239,152 stored, 578 row starts, seven aborted
  partial fills; exact full aperture, all 16 residues, stable
  offered command, old-frame drain/stale floor, malformed Last,
  invalid mode/range, ordinary error and shared reset. Four
  wrong pitch/unaligned/length/retract mutants rejected.
- Complete actual scanout+mailbox+source-progress+prefetch+3 RAM
  pipeline on real arbiter/guard/PCM/existing blitter and
  additional CPU/synthetic sprite-tile load. D4/W2 serial,
  D14/W2 serial and D14/W2 experimental native prefetch each
  PASS 4,634,104 raster assertions, 921,600 pixels/0 misses,
  480 releases, 6,720 logical requests, 204,960 native-source
  words, 13,260 native lines, 2,048 sprite tile words and
  3,200 PCM checks. Blitter and CPU responses 18,811 / 8,409 /
  11,097 respectively. D14 read response 16..22 clocks.
- Generic Yosys check/assert no SCC/mul/div/mod/latch; exactly
  3 independent 427×16 dual-clock RAMs in flattened pipeline.
  Existing QSF projects and production RTL unchanged.
  No physical DDR/clock/sprite/HDMI certification.

## M5-ROM1 independent native initialized ROM diagnostic
- Native basic shell 6,960 instructions, literal padded ROM
  SHA256 8d3f98673ff2a616614cbfd66a321893c299d04be6553d7b24b79b2133438893.
  Actual synchronous CPU/RAM/monochrome scanout cold-start
  3,154,798 checks, 946,626 retired instructions, 131,072
  image pixels, 13 acknowledged key presses and two genuine
  HELP/VERSION responses; reset reboots same ROM.
- Actual board-wrapper simulation 2,134,103 checks, 2
  debounced button presses, 31 I2C transactions, inverted
  forwarded clock; exact 40-pin fit project with no physical
  HPS/SDRAM ports. Ten synthetic report audit fixtures PASS.
- 18 verified ZIP entries exactly from checked source, no
  bitstream, standalone project, no physical board programming.
- Fresh full native ROM cold bootstrap --shell-run 87,062
  checks (Classic 203,732, Plus 416,733 boot cycles, injected
  clear failure 4,504). Functional screenshot real ROM 11,512
  words; VERSION/MOUNT/RUN return 42.
- Windows/Linux exchange offline prototype: 10 file safety and
  round-trip cases, real guest functional MOUNT/TYPE/RUN and
  exact export; C↔real Avalon/sector co-sim 28,463 checks,
  18,640 reads, 2,849 writes, five read-only snapshot sectors,
  denied guest write and unchanged SHA256. No live SD or network
  configuration. Exchange preview ZIP seven verified entries.

M5-ROM-FIT1 — real standalone fitted report and cold boot
- Quartus Lite 25.1: synthesis, fitter, assembler successful, final timing;
  device 5CSEBA6U23I7, 40 exact active pins, 50/25/25 MHz clocks.
- 40 timing entries across four PVTs, all positive and TNS 0.
  Minimum setup +6.557 ns, hold +0.166 ns. Actual fitted instruction
  ROM 32768x16 and generated MIF, 64 M10K; total M10K 112.
- Audit initially demanded clk_50 recovery/removal despite only external
  asynchronous KEY0 reset; corrected topology-specific requirement to
  internal clk_25 recovery/removal, retaining all other corners and checks.
  Exact unconstrained ports, zero illegal/unconstrained clocks and ROM
  MIF/geometry checks now required. Fifteen synthetic cases PASS and
  actual fit report PASS. Human review still required, no automated
  board programming permission inferred. Default drive/slew and unrecognized
  async_reg warnings documented; final hardware timing signoff not claimed.
- Physical monitor photograph on 27 December 2026 20:38 local shows
  ATLAS16 and native ATLAS> prompt after temporary JTAG procedure. No
  raw private photograph or personal paths published. This verifies
  standalone Classic ROM startup and HDMI output, not external memory,
  Hack+ full platform or keyboard/storage.
- User subsequently confirmed both physical HELP and VERSION button
  commands completed successfully. Standalone native Classic ROM milestone
  PASS. LED telemetry, actual SD/USB keyboard and full Hack+ not tested.

M5-EXCHANGE1 — full actual RTL guest with protected C HPS media binding
- C full lifecycle mock: 114 checks; real full-profile RTL: 66 checks.
  Live RUN invalidated on halt/reload/revoke, uncertain revoke retains
  reservation. Read-only native media path and exact keyboard readback.
- Real 11,512-instruction AtlasOS loaded with actual C full-profile
  loader via ordered Avalon-MM. Native MOUNT (2 sectors), TYPE LETTER.TXT
  (2 sectors), RUN HELLO.ATX (2 sectors, returned 42). Actual CPU MMIO,
  sector transport, full capability guard and simulated native DDR.
  619,373 C assertions, 563,528 reads, 37,719 writes, six sectors, exact
  framebuffer glyphs and unchanged read-only snapshot SHA256. No
  injected guest writes or direct host RAM access. First test's final
  framebuffer assertion used the wrong rows for the explicit newline;
  checked actual shell implementation and preexisting functional oracle,
  corrected expected rows 6 and 8, fresh full run PASS.
- Disk image 77 checks; sector service 7,104 checks; ten portable folder
  safety cases; separate sector co-sim 28,463 checks; functional shell
  exchange and byte-exact export PASS. Existing CLI rejects non-ARM and
  wrong scopes. Physical MMIO whitelist unchanged. No actual user media
  writes, network share or physical HPS DDR acceptance.
- Native 97-word test guest (small assembled sector/key/fault fixture):
  80,250 C checks, 78,674 reads and 1,414 writes, actual header words
  read by CPU, actual keyboard character, denied complete guest WRITE
  (ATLAS_IMAGE_READ_ONLY) with no snapshot mutation. Reload invalidated
  old binding; after fresh epoch, deliberately uncertain data-register
  delivery after a real accepted write caused terminal link error; no
  retry, no keyboard/data write after fault, revoke/drain succeeded.
- Fresh complete Tools/test_hack_rtl.py regression exited 0 (75 PASS lines; existing Icarus capability warnings). No production RTL modifications in this step.

M5-API1 — versioned language-neutral AtlasOS API, opt-in
- ATX2/2 SYS opcode18, checked service IDs 1..4; all previous ATX1
  binaries/default ROMs unchanged. Four native services query ABI,
  OS version, capabilities and buffered console PUTC. No new CPU
  opcode or hardware address. Unknown syscall, magic/version mismatch
  and unreachable malformed instructions rejected.
- Reference tests 3 suites (8 explicit cases, 12 faults); Python SDK
  3 and dialect 3 suites (16 unsupported source forms, capacity,
  no overwrite, 16-bit arithmetic). Compiler parses bounded AST,
  never executes source Python on host. HELLO.py → 34 instructions.
- Actual independent guest assembly oracle: 216 cases, 10,578 words
  vs 196 cases and 10,511 legacy words. Actual CPU RTL PASS 216
  cases, 1,236,542 retired instructions; legacy 196 cases, 1,005,902
  retired. Full shell opt-in ROM 11,579 words; legacy 11,512 and
  exact prior browser runtime 0.3 build check PASS.
- Exact API runtime HTML 0.4 DOM harness: real native MOUNT/RUN
  API.ATX, HELLO ATLAS16, actual result 0x002A and framebuffer;
  older ATX1 program still executes, Classic unavailable fallback.
  User-facing ZIP contains eight validated entries, including runtime,
  compiler, editable source, compiled ATX2 example and C contract.
  No physical FPGA upload or new hardware programming approval.
- Full actual C↔RTL HPS guest co-simulation with the 11,579-word
  API-capable ROM and real compiler-generated AtlasPython file:
  MOUNT, TYPE LETTER.TXT, RUN HELLO.ATX, six sectors,
  HELLO ATLAS16 / RUN OK 0x002A framebuffer glyphs and result 42.
  621,702 checks, 565,646 reads, 37,920 writes; image SHA256
  unchanged. Synthetic DDR; no physical API/SD/network claim.

M5-TEXT1 — real 854×480 fixed-cell text plane and native console
- Unmodified Terminus 4.48 regular 8×14 source BDF and OFL. Verified
  1,354 glyphs all fixed 8×14, 191 printable ISO-8859-1 glyphs plus
  deterministic control fallback, 4,096-byte MSB-left font ROM.
  3 font-import test suites including 10 malformed/proportional
  mutants and missing Latin glyph; exact ROM deterministic.
- Actual 854→720p raster RTL: 10,203,505 assertions, 921,600
  captured physical-output pixels, one blank and two complete
  published frames. Each pixel/coordinate/sync and bank transition
  checked with independent oracle. Partial/extra/conflicting stage
  rejected; four mutants (partial/unframed publish, reversed glyph,
  short glyph row) rejected. Exact captured image SHA256
  1667fb130122cd983d370d3f0f43f2816f188fd777df832425d262b562222c3d.
- Generic Yosys check/assert no SCC/mul/div/mod/latch; 202 cells,
  exactly two 3604x16 RAMs with independent write/read clocks,
  one synchronous 4096x8 glyph ROM. No physical RAM packing/timing claim.
- Native real Hack CPU asynchronous test RAM/ROM + experimental MMIO
  + actual text-mode RTL: 3,358-word test program, 2,608,162 checks,
  2,499,749 retired (including idle) and 90,384 writes; 7,208 native
  published cell words, independent shadow oracle, busy/scroll/wrap/
  CR/backspace/Latin-1, all writes bounded, 921,600 captured pixels.
  Native output SHA256 58dd1e2fadac46edb96d5299aa5c03a0863fec32dfd893c2770c8d6fc0d961f8.
- Separate native full OS text-profile ROM 9,101 words in exact HTML
  Runtime 0.5 functional device model: boot, MOUNT, DIR four columns,
  RUN imported AtlasPython API result 42. Maximum 256-file directory
  pages 112+112+32, every name and column, MORE completion. Previous
  Runtime 0.3/0.4 exact build, native API RTL and RUN regressions pass.
  No physical FPGA upload, full top integration or final timing claimed.

M5-TEXT1 UI hotfix 0.5.1: same guest ROM, native integer scaling and
fullscreen button; denied embedded iframe fallback and Escape. DOM
checks cover 1920×1080→1708×960, 1280×720→854×480, small-viewport
scrolling, DPR2 and fallback. Actual Chromium at 1920×1080 booted
native AtlasOS and reported genuine fullscreen and 1708×960 canvas
(2× pixel scale). Exact HTML 0.5.1 MOUNT/DIR/RUN API regression PASS;
previous 0.5 remains exact and unchanged.

M5-TEXT2 — full logic top / native OS / actual HPS sector / text plane
- RED: full C/RTL text-profile fixture could not elaborate before
  optional top aperture was implemented (missing TEXT854_MMIO).
- GREEN: exhaustive complete 16-bit decoder and text-port selection,
  exactly four addresses, no overlap, Classic/default-off and board
  reset isolation; mode fixtures 220,179 / 220,173 / 220,179 checks.
  Complete `Tools/test_hack_rtl.py` regression exit 0 (92 PASS lines).
  Regenerated-map consistency initially detected the experimental
  select inside the generated section; it was moved outside. Nine
  canonical memory-map tests pass, generated declarations unchanged.
- `Tools/test_ddr_full_host.py --native-text854`: actual full host
  lifecycle, Avalon agent, protected native ROM load, real Hack CPU,
  DDR guard with synthetic DDR, ordered sector transport, real text
  MMIO + dual-clock text banks, simulated 74.25 MHz pixel clock.
  Loaded 9,101 words; boot banner/prompt, MOUNT 6, TYPE LETTER.TXT 7,
  RUN HELLO.ATX 19 and native result 42, DIR 16 at two columns,
  correct cell text and all 3,604 final cell attributes, six sectors,
  revoke and stale-session denial, unchanged image SHA256. C host:
  560,230 checks, 502,925 reads, 30,494 writes; exit 0.
  Existing timer startup unique-case warnings only, no test errors.
  Default `Tools/test_ddr_full_host.py` PASS 80,250 checks, 78,674 reads,
  1,414 writes, image unchanged. Functional 256-entry pagination and
  exact HTML 0.5.1 DOM regression PASS. Integrated test observes real
  front-bank words, not the physical RGB waveform; isolated raster
  already exercised every output pixel in M5-TEXT1. No physical
  PLL/SD/HDMI or real HPS memory accessed.

M5-TEXT720-FIT — isolated native text720 fit-only
- RED HDMI init fixture missing HD_720P parameter; GREEN exact
  37 I2C writes, ACK/NACK/stuck-SCL tests 78 checks. Legacy 25 MHz,
  wide and audio variants 66/72/98 checks respectively, unchanged
  transaction values. New 0x3B reserved bit preserved; RGB 16:9 full
  range announced, auto-VIC expected but not read from real device.
- RED missing board wrapper; GREEN actual synchronous Hack CPU,
  read-only initialized instruction ROM and RAM, native 8076-word
  test program, real 854 text MMIO and renderer, qualified behavioral
  PLL and I2C target. 6,375,338 checks, exactly 7,208 staged cells and
  two complete banks, all 3,604 final words, 1,237,500 total raster
  positions, 921,600 active HDMI RGB output pixels plus sync/DE.
  Sub-system-clock lock loss immediately blanks output, CPU resets,
  requalification with NACK remains black. Exact repeat PASS, image
  PNG SHA256 04f199e11cc188465faea6543b279bf729d2ff4648f866c8383beb3128850012.
  Native ROM padded SHA256 77ae55b01ee72004877a4827690e2aeaf18834ca8fadf4858deb299dcd531052.
- Static known 38-pin and derived-clock SDC checks; deterministic
  fit-only ZIP, 23 entries, SHA256 cd1381aed3e3766cdc1ec574f24f19f573bcea7e056fcf51ed186b1d7c13a015.
  No programming binary, vendor QIP absent until generated; behavioral
  PLL excluded. 18 positive/mutated synthetic preliminary fit-audit
  cases pass; real report still requires full manual review.
- Previous 854 text raster regression 10,203,505 and CPU/native
  console 2,608,162 checks, exact prior image hashes unchanged;
  nine memory-map tests PASS. No physical PLL, timing, FPGA or monitor
  acceptance claimed.
- Isolated prior native Classic ROM unchanged functional behavior:
  3,154,798 core / 2,134,103 board-wrapper checks PASS, 31 I2C writes,
  both demo commands. New PDF: explicit 90% scale, 203 pages, 252
  bookmarks, 71 Mermaid diagrams and eight image figures; no render
  errors or out-of-page text/image bounds, all-page overview and
  six new section pages visually reviewed. 9.27 pt body text (the
  initial large PNG without print max-width caused global shrink,
  corrected before release).

M5-EXCHANGE2 — content-addressed catalogue / active guest isolation
- `python3 Tools/test_atlas_exchange_catalog.py`: 10/10 Linux cases,
  deterministic identity, new content creates new inode, pinned old
  descriptor unchanged, damaged existing content and symlink rejected,
  source symlink/hardlink rejected, private/separate roots, failed link
  cleans staging, change during read, inventory signature mismatch,
  two actual simultaneous identical publishers and CLI activation flag.
  New CLI failed first before implementation; signature contract also
  failed first before the descriptor-based metadata checks were added.
- `python3 Tools/test_atlas_exchange.py`, `test_atlasfs.py`: 10/10 each.
  `test_atlas_exchange_native.py`: native functional guest MOUNT, TYPE,
  RUN and exact export PASS. Portable preview package verified all seven
  entries; SHA256 99c263de16c5b1b4ae275712263da9c6da4af66918c65a2f7f289e4142063eec.
- `python3 Tools/test_atlas_exchange_sector_cosim.py`: actual C service/
  sector Avalon RTL 28,463 comparisons/checks, 18,640 reads, 2,849 writes,
  five sectors, denied guest write and unchanged image SHA PASS.
- `python3 Tools/test_ddr_full_host.py`: C lifecycle 114, profile 66,
  actual Avalon/full guest/guard test 80,250 checks, 78,674 reads,
  1,414 writes, same image SHA PASS.
- `python3 Tools/test_ddr_full_host.py --native-catalog`:
  actual C HPS loader, read-only media binding, native CPU, sector
  transport, framebuffer and modeled DDR; second version physically
  created on host only after first media descriptor is armed. Native
  original content MOUNT=6, TYPE=7 (old glyphs exact), RUN=19/42.
  619,374 checks, 563,528 reads, 37,719 writes, six completed
  sectors; explicit revoke and unchanged old SHA256 PASS. Red fixture
  initially rejected new catalogue option at argc validation.
  Existing Icarus constant-select/unique-case implementation notices
  and timer unique-case startup warning remain; no new test failures.
  This is co-simulation, not physical DDR/HPS/SD/network acceptance.
- System book §17.7.2 pp. 154–156: 205 pages, 253 bookmarks,
  72 rendered Mermaid diagrams, eight figures, 281 repository links,
  305 source local links; no rendering errors or outside-page blocks.
  All page overviews and new pages reviewed; final revision pixel
  identical on 204 pages, changed p.156 visually checked. PDF SHA256
  899ac4a15f43d8ba9bc922a46d7177619bf420f2a625e19763c3a4fc78e42ffb.

M5-API2 — Atlas BASIC 0.1 compiler through actual CPU and PC runtime
- Test-first new compiler missing; canonical OSABIVER/OSCAPS query
  regression failed before aliases were added. Final
  `python3 Tools/test_atlas_basic.py`: 7 test groups PASS,
  nine independent successful programs, 29 rejected source forms,
  case-insensitive local symbols, deterministic equivalent AtlasPython
  image (152 bytes), implicit return, CLI new output/no overwrite.
  Python dialect, SDK and API suites: 3/3 tests each PASS.
- `python3 Tools/test_atlas_program_rtl.py --api`: 225 actual native
  CPU RTL ATX1/ATX2 cases including nine BASIC-compiled programs,
  1,359,999 retired Hack instructions PASS. Earlier Icarus constant-select
  notices, no failures. No altered CPU or interpreter ABI.
- `python3 Tools/test_ddr_full_host.py --native-basic`: real C loader,
  ordered sector transport, full CPU and actual native 11,579-word
  ROM/framebuffer with modeled DDR. 621,702 checks, 565,646 reads,
  37,920 writes, six sectors, MOUNT=6, TYPE=7, RUN=19 (42), exact old
  text and program glyphs; image SHA unchanged and revoke PASS.
  Existing unique-case simulation notices / timer startup warnings.
- Deterministic preview 8 entries SHA256
  3df784f551657f19ae614f4c26efb03d1b989bfc81b52c971d0d2f76c869bb4c;
  extracted actual CLI compiles 34 instructions and rebuilds
  DEMO.ATLASFS byte-identical. Real Chromium actual delivered
  Runtime 0.5.1 file input, MOUNT/DIR two files/TYPE HELLO.BAS/
  RUN HELLO.ATX=42/fullscreen 2x PASS. Verified screenshot.
  No physical SD/HPS/FPGA claim; no new CPU/host register addresses.
- Book §17.8.2 pp.158–160: 208 pages, 254 bookmarks, 73 Mermaid,
  eight figures, 286 repository links, 309 source local links;
  all page overviews and changed component pages 157–161 visually
  inspected; no out-of-page text/image bounds or rendering errors.
  PDF SHA256 1b792c774c1e9af276e66978700dd50367a546f68d06bed90e8631dd5be9fc84.

M5-TEXT720-FIT-R2 — actual first fit and logical corrective patch
- Actual R1 map success, 400 ALMs/335 regs/38 pins/132 M10K/1 PLL,
  assembler success; real Integer-N VCO M=49/N=3/div11, 50 MHz reference,
  74.242424 MHz output, 0 phase/50% duty, inversion correct. Worst
  setup pixel −6.008 ns and sys −5.520 ns; HDMI −1.969 ns;
  recovery −5.040 ns; hold +0.166, removal +0.437, pulse width +0.612
  global worst. Same-domain Fmax 67.24/108.66 MHz. Detailed paths:
  hdmi_ready_sync[0] (2), req_sync[0], ack_sync[0], front_valid_sync[0],
  recovery sys_qualified[3] to pixel_reset_pipe[0]/[1].
  No physical permission; user reports private, no vendor IP published.
- New static SDC tests failed initially, now 4 groups PASS incl Tcl
  fixture for exact actual clock/CDC nodes, six scoped exceptions,
  missing/duplicate clock/target/period/phase rejection. No blanket
  clock groups or multicycle. Exact 27 FAST_OUTPUT_REGISTER assignments,
  real Quartus synchronizer identification. Synthesis tool unavailable
  in development environment; actual R2 fit still awaited.
- Full real synchronous CPU/ROM/RAM, text framebuffer and board wrapper
  test after added output stage: 6,375,338 comparisons, all 921,600
  active pixels, RGB/DE/HS/VS and forwarded clock, brief loss immediate
  blanking and I2C NACK PASS. PPM/PNG unchanged, SHA256
  04f199e11cc188465faea6543b279bf729d2ff4648f866c8383beb3128850012.
  Native ROM hash unchanged 77ae55b01ee72004877a4827690e2aeaf18834ca8fadf4858deb299dcd531052.
- Three-file R2 patch source-only delivered, SHA256
  865e36a661741ae9df19d9cf56c6a15a857805f4f5ffcb6d7109ea2736a6e675.
  Audit 22 synthetic mutant cases PASS; actual combined R1 evidence
  now correctly rejects negative -6.008 ns after authentic VCO chain
  and pin/ROM/clock checks, without assuming the VCO is a pixel clock.
  No actual R2 timing accept yet.
- System book §7.5.10 pp.75–82 (actual timing laboratory pp.79–81),
  210 pages, 255 bookmarks, 74 Mermaid diagrams, eight figures,
  286 repository links, 309 source local links. All page overviews
  and revised chapter pages inspected, no outside-page bounds or
  rendering errors. PDF SHA256
  aac478cbe6b25c9811fb6ef08e0e53a3961cd5120ac931743d59e8d359d55f63.

M5-TEXT720-FIT-R2-ACTUAL — actual user Quartus 25.1 post-fit evidence
- Revision atlas_text720_diag, final Cyclone V 5CSEBA6U23I7;
  map/fit/assembler successful. 395/41,910 ALMs, 371 registers,
  38/314 signal pins, 1,065,600 memory bits, 132/553 M10K, one PLL.
  Both 3604x16 text banks dual clock, 4096x8 font ROM, 32768x16
  program ROM and RAM/framebuffer inferred. ROM/font initialization
  files reported. Exact 38 active pin mappings/dirs/3.3-V standards.
  All 27 video fast output registers actually packed, not just assigned.
- Real derived VCO (internal) and integer-N output divider: 50 MHz
  reference, M49/N3/C11, achieved 74.242424 MHz, reported period
  13.469 ns, 50% duty, zero phase; forwarded clock inverted with
  the correct master. 4 PVT corners: 44 timing entries, all TNS 0.
  Global minimum setup +1.495 ns, hold +0.162 ns, recovery +9.552 ns,
  removal +0.330 ns, minimum pulse width +0.612 ns. Slow-100C
  same-domain Fmax 69.39 MHz sys, 137.72 MHz pixel; not a new
  frequency release. Actual HDMI setup min +1.495 ns.
- STA read SDC OK, no unconstrained clocks; sole unconstrained input/
  output ports are KEY0, I2C and LEDs (3/8 respectively). CDC exact
  endpoint-scoped first-stage exceptions as in R2; downstream
  stages and HDMI path remain timed. Transfer summary includes path-
  based false paths in counts. Metastability reported 14 chains,
  0.214 fraction unavailable, shortest 1; worst-case computed
  estimate capped 1e9 years. Not production MTBF verification.
  Default drive strength/slew I/O warning remains; not measured
  board skew or signal integrity. Reused actual vendor PLL from
  prior generated IP, not published as project source.
- Preliminary audit on combined actual R2 outputs and verified
  existing PLL PASS; manual reviewed fit/STA/ROM/pin/packing.
  Only temporary FPGA JTAG monitor experiment approved.
  SOF SHA256 03f02318f2ebcfa8bd9f1b16dd3cd84f56dc4262c38d9908b9f592a1c5010927.
  Do not publish user bitstream, IP or reports. Physical display
  observation, production/whole HPS design acceptance pending.

M5-TEXT720-DISPLAY: actual user-operated temporary JTAG monitor
test reported successful; private photo inspected, shows second native
diagnostic text frame (yellow on blue), embedded Roman alphabet,
Latin-1 accented and punctuation examples, column line and LAST ROW.
No EDID/VIC/LED/reset measurement or separate production approval.
Font aesthetic rejected by user; physical image path passed but
readability/typography design acceptance remains incomplete.
The native 12×21-cell pixel previews are design-only, not new RTL.

M5-TEXT720-NATIVE-GRID1: `python3 Tools/test_atlas_720_cell_coords.py`
test-first missing module, then 7,095,711 comparisons PASS over entire
1650×750 raster. All 908,208 grid pixels, exact quotient/remainder
oracle for 12×21 cell, 34 rows, 0..3603 cell index, border null index,
frame publication pulse, delayed HS/VS/DE and reset. The RTL uses
incremental counters and row-base addition rather than reference
division or modulo. Not connected to framebuffer/ROM/board; existing
R2 physical result unchanged. No native font timing claim yet.
- Book §7.5.10: R1/R2 actual margin table, physical observation
  with font critique, and native grid coordinate rationale. 210
  pages, 255 bookmarks, 74 Mermaid diagrams, eight figures,
  287 repository links and 310 source local links. Compared all
  raster pages to previous verified PDF: only pp79/81/82 changed,
  visually inspected; no out-of-page boxes or render errors.
  SHA256 caacbe6b6ff5a90098e71898ca3f4f2786f3df929dc75e18db63f263ed002986.

M5-TEXT720-NATIVE-FIT1 — native 1280×720 selected C font candidate
- Original Liberation Mono Bold 2.1.5, embedded SIL OFL 1.1 copyright
  Google/Red Hat, source exact SHA256
  ddce09ee3483b2d5faf61f0baba8592e76e0ac6dd4ab36683e5334c288bf5eef.
  Font derivative Atlas Native Bold, Pillow 13.0.0 / FreeType 2.14.3,
  selected preview anchor (1,16), 18 px threshold128. All printable
  ASCII/Latin-1 bounds fit, 98,304 individual bits compared against
  independent raster, exact 8192-row rebuild PASS. ROM SHA256
  3745ca54293576992607ff5a4a4f8e80ec516d8c7054e2a0c50af0d77589d4c7.
- Test-first native board builder failed before native option,
  then `python3 Tools/test_text720_native_diag.py`: actual
  synchronous CPU/ROM/RAM, native coordinates, glyph ROM, text bank
  and R2 output wrapper; 8,056 ROM words / padded SHA256
  75f27c2f8325677e8378094ae2da420eff830824e744afeb91936825d9405b59.
  6,375,338 checks PASS, 921,600 RGB/DE/HS/VS visible pixels,
  two complete banks, short lock loss immediate blank and I2C NACK.
  Actual RTL image 1280×720 SHA256
  7bd6f4d5d8773a87b5073394d4ba3eea1e4ddd7d5b3bd5d0502a8cceb0d35b3a.
- `test_text720_native_package.py`: exact old R2 pin and I/O
  assignments, SDC same except new native renderer hierarchy;
  24 deterministic verified entries SHA256
  ddc9112cb9bb0f9bad2f8bbb2045b87e9adc7ca837d84135b068742326d7d532.
  No vendor PLL or bitstream distributed. Old R2 ROM rebuild same
  SHA256 77ae55b01ee72004877a4827690e2aeaf18834ca8fadf4858deb299dcd531052.
- Fit audit `--native` requires native ROM filename and cannot
  confuse legacy font evidence; 25 synthetic cases PASS, actual
  older R2 evidence still passes default scaled audit. New actual
  fit/STA not available on development host; user compiling new
  project; only fit requested, no programming yet.
- Book §7.5.10 pp81–82: direct native font ROM/geometry, actual
  RTL raster and new fit procedure. 211 pages, 255 bookmarks,
  74 Mermaid diagrams, nine figures, 289 repository links,
  313 source local links. All-page overviews/revised pages
  inspected; no out-of-page boxes/errors. PDF SHA256
  8f4c27028ac53dd0edaf5387ec367973d4f30e19316ae6b1f3beb90943d6cf47.
- Actual first native candidate synthesis failed at
  atlas_720_cell_coords.sv line 33: Quartus lexed the adjacent '?'
  after a sized decimal literal as part of the numeric token.
  Corrected spacing before ternary separator; new regression catches
  unseparated literal/ternary before compilation. Physical re-fit
  requested. This is a lexical portability correction, not a timing
  exception or changed counter logic.
- HF1 regression red (literal adjacency), now exact native grid
  7,095,711 and full board wrapper 6,375,338 checks repeat PASS,
  same image SHA256 7bd6f4d5d8773a87b5073394d4ba3eea1e4ddd7d5b3bd5d0502a8cceb0d35b3a.
  Updated deterministic native package SHA256
  edb58bdd6a1ba541e6b1f11418bd26836848ac5c1283c941c9d1ff8ec848c342.
  User applied equivalent one-line local edit; new fit pending.
  Book HF1 updated p.82 only (all other raster pages identical),
  checked p.82 in detail and no clipping; PDF SHA256
  f342082dc137451ad3d8f77fa98d00af4081f0c3d1131e27be6fa53a5561df67.

## 2026-12-28 — M5-TEXT720-NATIVE-FIT1-ACTUAL
- Actual native Quartus 25.1 successful completion, correct revision,
  38 pin matches and all TNS zero. 44 setup/hold/recovery/removal/pulse
  checks; minima +1.472/+0.168/+8.566/+0.459/+0.612 ns.
- 371 ALMs, 345 registers, 140 M10K, 1,131,136 block bits, one PLL;
  native 8192×12 glyph ROM and both 3604×16 dual-clock text RAMs.
  27/27 fast output-register packing, matched PLL M49/N3/C11,
  74.242424 MHz, 50% duty, zero phase, inverted forwarded clock.
- No production MTBF or electrical timing guarantee. Existing I/O
  drive/slew warnings and incompletely constrained external signals
  remain. Native monitor test pending; latest observed image showed
  old scaled Terminus variant, accepted as fallback by user.
- HDMI audio output reported audible on real board by user; exact
  bitstream, four-voice workload, sample count and timing not verified
  by that observation. Combined native-profile test still required.

## 2026-12-28 — M5-MODE720-EXPERIMENTAL
- New mode selector unit 140 checks, asynchronous relative clocks,
  two-register graphics alignment, sync invariant, frame boundary
  request/ack, invalid/busy, reset and idempotent cases PASS.
- Actual mode command/status facade and selector 15 checks PASS.
  Exhaustive real top Hack+/Classic opt-in/on/off decode and reset
  285,718 checks each (571,436 total) PASS.
- Independent Hack instruction oracle for assembled MODE parser
  15 scenarios: case, exact parse, status, busy, unsupported,
  mismatch, failure and timeout; existing shell 18 scenarios PASS.
- Rebuilt previous boot-only, shell, API and text854 profiles
  byte-identical to prior builder. New opt-in display ROM 10,055
  instructions; no canonical map or physical host whitelist change.
- PDF 213 pages, 256 bookmarks, 75 Mermaid diagrams, 317 source
  local links, 406 PDF link annotations; all-page visual overview,
  revised pages 82–84 and bounds inspected, zero render errors.
- Native 720p text integration through actual full-top CPU, protected
  C loader/guard, synthetic DDR, ordered read-only AtlasFS sector
  service and native renderer: 560,231 C checks, 502,925 reads,
  30,494 writes, six sectors, 9,101 guest ROM words, MOUNT/TYPE/
  RUN=42/DIR, verified every cell and 252 native output pixels of the
  actual first directory glyph. Read-only image digest unchanged,
  revoke/guard checked. This is not a physical full-board HDMI test.
- Original full `Tools/test_hack_rtl.py` regression exited 0;
  canonical map 9 tests, cold boot 75,258 checks, 25 synthetic fit
  audit fixtures all PASS. Known Icarus constant-select/unique-case
  warnings remain; do not infer Quartus hardware timing.
- Final audio-observation PDF revision: 213 pages, 256 bookmarks,
  75 Mermaid diagrams, 406 PDF link annotations. 208 pages pixel
  identical to reviewed first render; pages 82/85/99/100/168
  inspected individually. No clipped block bounds. Final SHA256
  61ee8b6f131b04da9c9ed970c2a99b20bc0c0fc072eac35f41f7425df57f24a8.

## 2026-12-28 — M3p-BLITTER854
- RED test requested missing NATIVE_854 parameter; GREEN
  actual 854×480 geometry test 205,016 comparisons,
  204,996 transactions (21 reads, 204,975 writes), entire
  204,960-word FILL reaching exactly 0x3FFFFFF, rejection
  of overflow/illegal dimensions without any transfers,
  odd last-column, COPY and transparent STAMP over three rows.
- 720×480 172,856 checks/172,836 transactions, same old
  geometry and new STAMP extension. Original 512×256 DMA,
  concurrent master and failure regression 13,158 PASS.
- All are RTL fixtures, not a physical RAM/HDMI or bus-load
  measurement. The actual board top still uses legacy geometry.
- Final 854-blitter book revision: 213 pages, 256 bookmarks,
  75 Mermaid diagrams, 406 PDF link annotations. 206 pages
  raster-identical to reviewed audio revision; pages 82/85/87–90/168
  inspected individually; all text block bounds valid, render errors
  zero. Final PDF supersedes previous SHA:
  06c7cabfb4c881c11ab1f112582c9e81d8b92960f00530522219c854b526690d.
- Full MODE profile `python3 Tools/test_ddr_full_host.py
  --native-text720 --native-mode` exited 0: 10,055 guest ROM
  words, 640,869 C checks, 570,672 reads, 33,438 writes,
  six sectors. MOUNT/TYPE/RUN=42/DIR, native 252-pixel glyph
  oracle, MODE reports TEXT, lowercase mode graphics selects
  actual green RGB pixel from real 854 scanout, MODE reports
  GRAPHICS, MODE TEXT acknowledged, MODE 9 rejected with
  unknown command, protected revoke and immutable image SHA
  verified. The graphics fixture supplies constant synthetic
  data rather than a new DDR video master; text/graphics
  common raster assertion held. This is a logical full CPU/
  host/mode-source test, not physical video fit or real DDR
  graphics/PCM/blitter simultaneous-load acceptance.

## 2026-12-28 — M3p-NATIVE720-SHARED
- RED missing wrapper; first test font path was truncated because
  parameter inherited integer type, corrected as string. Early
  multi-frame test had zero video responses / all raw pixels missed:
  diagnostic found testbench protocol_fault=z from implicit
  generate-scoped net (declaration later). Moved explicit wire
  before generate, added early 5,000-cycle progress gate and exact
  per-pixel failure detail. Never bypassed actual DDR pipeline.
- GREEN actual common display wrapper, same system/pixel clocks,
  read-only video master via real frame CDC/row prefetch/guard,
  five-master stress including real four PCM voices, real 854
  blitter, CPU/synthetic sprite load. D4/W2 and D14/W2 each
  21,327,313 raster/status checks, 2,764,800 active pixels,
  0 misses, 1,440 row releases, 20,160 video commands, 614,880
  words/39,780 native reads, 9,628 PCM samples, 2,048 synthetic
  tile words. Blitter completions 57,685/26,218, CPU 57,027/25,589;
  model native latency 6..12/16..22 clocks. Three exact selected
  frames (black, native text, DDR graphics).
- CPU hold recovery variant D4/W2 28,436,419 checks, four
  frames (including restored text), 3,686,400 active pixels,
  no misses, 26,880 video requests, 819,840 words/53,040 native
  reads, 76,755 blitter completions, 76,096 CPU, 12,824 PCM
  samples. Partial text fill abandoned; in-flight transfers
  preserved, selected source restored only at frame boundary.
- Legacy original 854 D4/W2 test 4,634,104 checks PASS
  (921,600 pixels, 0 misses, 6,720 video commands, 204,960 words).
- Exact native Classic screen 3,712,503 checks, 524,288
  2x pixels incl. reset/sync. Legacy and native VGA config
  commits 89 checks each; valid maximum and one-past invalid.
- First actual native core test, before sprite integration,
  2,605,638 checks, 28,426 native reads, 439,383 video beats;
  actual HPS guard/ROM-loader CPU, Classic screen, 252 native
  text glyph pixels, actual MODE graphics and data from native
  DDR model; safe quiesce before core reset. No physical PHY.
- Native sprite two-frame standalone real loader/cache/scaler
  9,280,573 checks, 12,122 scaled sprite pixels, 256 bursts/
  4,096 words, priority/flips/key/right-bottom clipping PASS.
- Canonical memory map 9 PASS. Full original RTL regression
  passed before sprite adaptation; final rerun also exited 0
  (92 PASS lines).
  Generic Yosys shape test not run: executable unavailable.
- Final actual opt-in native Atlas core plus sprite test
  `Tools/test_atlas_native720_top.py` exited 0: 74 assembled
  CPU words loaded by real HPS mailbox, 2,641,430 checks,
  28,898 native model reads including 16 sprite native reads,
  446,431 video beats. Classic actual screen 2× pixels and
  no DDR, guest native 252-pixel glyph, mode graphics with
  actual DDR pattern, actual sprite overlay/tag and protected
  quiesce before board reset. No physical board binding.
- Final real sixteen-sprite + actual 854 DDR + four PCM + actual
  854 blitter + synthetic CPU D4/W2 workload exited 0:
  26,856,914 checks, 2,764,800 active pixels, 0 misses,
  1,440 releases, 20,160 video requests, 614,880 video words,
  39,780 native reads, 57,326 blitter and 56,653 CPU completions,
  6,144 sprite words, 9,628 PCM samples; modeled latency 6..12.
  D14/W2 also exited 0: identical count and zero misses,
  25,909 blitter and 25,266 CPU completions, latency 16..22.
- Exact lookahead/scaler regression exited 0: 54,715,149 checks,
  2,764,800 outputs, 409,920 unique source pixels, 4 deliberately
  injected misses, 10 sprite hits, 3 frames. Native mode decode
  test also exited 0; wide board pin/SDC fixture (9 cases) PASS.
- Book PDF rebuilt: 214 pp, 256 bookmarks, 411 links, 76 rendered
  diagrams; structure checker PASS, all page thumbnails audited,
  updated display and sprite pages individually reviewed, text
  bounds valid, zero diagram rendering errors. SHA-256:
  5108c15270c96dd027c9b5bd7b3cafbe552973bbcfec711141f4d2d5eff8ec45.

## 2026-12-28 — M3p-NATIVE720-AV-BOARD
- RED simultaneous HD_720P/AUDIO_PROFILE register trace failed at
  write index 35; GREEN 50 exact writes, 104 checks incl. NACK and
  stuck-SCL timeout. Other profiles 66 (legacy), 98 (old AV), 72
  (wide video-only), 78 (HD video-only), all PASS.
- HD AV transport RED incomplete profile. GREEN 4,145 checks,
  237 slots, two fault events, no I2C before qualified pixel clock,
  pixel-loss mute/reconfigure, audio PLL-loss sticky and NACK.
  Old AV 2,485 checks, 147 slots, two fault events; actual core
  PCM and IRQ 324 checks. Native video launch RED missing module,
  GREEN 413 checks incl. signal coherence, blanking and relock.
- Existing actual-Qsys port-contract gate caught four 32->1-bit
  reset expression warnings from native integer parameter.
  Explicit boolean comparisons preserve behavior and eliminate
  truncation. Updated source regex tests to require boolean.
- Actual generated HPS metadata and exact port declarations
  reviewed: 99 ports, 64 reused HPS hard-I/O bindings, no exposed
  XSD, 304 HPS electrical assignments and exact 52 FPGA pins.
  Legacy video, legacy AV, wide, native video and native AV
  wrapper elaborations passed with explicit simulation PLLs.
  Existing provision control 37, diagnostic core 554, wide PLL
  qualification/drain 48 checks PASS.
- Native project: exact 27 video output FF assignments; 13 Tcl
  fixture cases on actual SDC syntax/selection logic (not
  TimeQuest), full original and wide project pins/constraints
  checks PASS. Two real PLL IPs absent until user generation.
- Actual native AV board simulation exited 0: 82 assembled guest
  words, real Avalon agent + control + guard + CPU + DDR pipeline,
  modeled native DDR and PLLs, I2C sink + digital I2S receiver.
  64,265 assertions, 28,442 native reads, 3,544 audio slots,
  3,410 nonzero L/R slots, 100 I2C writes incl. relock.
  Actual output-pin native glyph (252 pixels), selected guarded
  graphics pixel and signed PCM, raw lock loss blanking and
  relock cannot restore DDR lease. No vendor HPS simulation.
- Private portable fit package exact 66 RTL files, native project
  QSF/SDC/QPF, font and license, generated Qsys review plus
  packaged-source elaboration PASS; no bitstreams or simulation
  PLL fixtures. 2,124,803 bytes, SHA-256
  266fc4f9e00eba221d218e220e9f55a009256b959810daa6069b5ede1969440f.
  This is not Quartus fitting or programming authorization.
- Book rebuilt: 216 pages, 257 bookmarks, 417 PDF links,
  77 rendered diagrams; structural check PASS, all page
  thumbnails and new chapter pp.100–102 visual audit PASS,
  all text blocks within bounds, zero render errors. SHA-256:
  c6a6d346ca9a568d0ae9ffa94414b654f1a8b2a7df5e847bd5e05e09449d2293.
- Final stricter board fixture exited 0: 64,302 checks,
  28,444 native reads, 3,545 audio slots, 3,412 nonzero L/R,
  100 I2C writes. Force waitrequest before a real native read,
  short PLL loss while accepted command is stalled, guard/client
  remain owned until the reply; no automatic memory regrant.
- Full original RTL suite final exit 0 (92 PASS lines).

## 2026-12-28 — M7a-NATIVE854-PLAN
- RED native profile test missing NATIVE_854; GREEN seven unit
  methods (legacy, wide, native), exact 427-word stride/last pixel,
  odd-left/right and first bank-boundary examples, 82 native
  independent full-buffer comparisons including 60 seeded clips.
  No native kernel code or physical allocation in this step.

## 2026-12-28 — M7a2a-NATIVE854-CLIP
- RED guest clip source missing. GREEN baseline clip/address
  on 279 independent cases (reference and actual Hack RTL
  62,232 assertions, max 13,103 clocks).
- RED baseline exceeded 500 retired-instruction threshold;
  GREEN fixed bit contribution shift-add, 445 ROM words with
  test harness, 279 actual guest instruction-level oracle
  cases and 7,112 actual Hack RTL assertions, max 333 clocks.
  Includes unsigned oversized dimensions/color, signed extremes,
  zero/empty, last pixel, bank boundary, odd/even and seeded
  cases. All writes confined to trusted scratch; no MMIO or
  physical DDR transactions, no kernel/ATX linkage yet.

## 2026-12-28 — M7a2b/M7a3/M7b
- RED trusted FILL source missing; GREEN actual guest instruction
  oracle 70 cases, 212,739 compared changed words incl. partial
  edge on DMA error/timeout, maximum 5,243,399 instructions
  (deliberate timeout path). Bank WP restored on returned paths.
- Actual native CPU + real bank/blitter/guard under modeled DDR:
  12 edge/clip/invalid/ownership cases + Classic, 92,876 checks,
  519 writes, 1,125 native reads, 9,821 video words, 485 CPU bank
  reads, five DMA reads. Actual full fill 1 case + Classic:
  8,471,976 checks, 204,960 exact writes, 48,647 native reads,
  751,947 video word responses. Both exited 0, no physical claim.
- RED PRESENT missing then preflight busy/IRQ failure;
  GREEN 19 instruction-model cases including valid A/B,
  rejected front/invalid token, busy/mode busy/blitter busy,
  IRQ enabled/in-service, commit/error/timeout, two post-ACK
  VBlanks, MODE error/timeout and quarantine. Max 3,408,281
  retired instructions (deliberate timeout).
- Opt-in reference graphics API 4 test methods incl. transactional
  errors, queue length, exact SDK byte equality, malformed syntax.
  Existing reference/program/API/SDK/BASIC suites 9+3+3+7 PASS.
- Test-only actual ATX stage 231 independent instruction-model
  cases, max 521,135 instructions; actual Hack CPU RTL 231
  cases, 1,348,972 retired instructions, 436,649 assertions.
  Read/write bounds verified; no MMIO or release-ROM linkage.
- Trusted executor host instruction model PASS: successful A and
  B complete batches, no batch, stage fault, DMA failure,
  previous front unchanged. Actual complete native board-core
  graphics execution and retirement are separate acceptance gates.
- Native presentation full-core actual trusted guest PASS:
  8,624,952 checks; 106,084 native reads (reset=13,260,
  A=53,040, B=39,784), 16 patch writes, 1,639,680 video
  words, 8 VBlanks; guarded A display remained intact
  until B commit and retirement. Simulation, not FPGA timing.
- Integrated native MODE-only ordered C/HPS/real RTL PASS:
  MODE TEXT, GRAPHICS, readback, TEXT, invalid mode, revoke;
  412,161 checks, 360,186 reads, 30,256 writes, 2,665,761
  actual guarded DDR video word responses, 165,490 modeled
  green native lines. Immutable read-only image SHA verified.
  Files-only separate regression pending.
- Legacy full C lifecycle and native sector/keyboard/revoke
  regression PASS 80,250 checks, 78,674 reads and 1,414 writes;
  immutable image SHA unchanged.
- PDF 220 pages, 259 bookmarks, 425 links, 79 rendered diagrams,
  all text blocks within page bounds; changed pages visually
  inspected. SHA256 976c77363463fbec8c5defb9211f533998fc9bfe851bbd05be5ddc7882f99d70.

- RED no native init routine; GREEN 17 actual assembled guest init
  cases, max 3,408,163 retired instructions (intentional timeout).
  Old surface A/B/reset, old request busy, unsupported IRQ/ISR,
  wrong/rejected MODE, VGA rejection, old/current busy and lost
  VBlank budgets, final TEXT readback, no framebuffer write.
- RED missing graphics_api build keyword; GREEN actual 11,881-word
  assembled ROM with four precise old ROM SHA256 baselines checked,
  three boot hook conditions, dynamic capability/geometry, native
  staged successful A/B, malformed/unavailable/IRQ/error discard,
  deferred output, MODE GRAPHICS quarantine preflight. Host model,
  not real IRQ timing. Existing API/VM/SDK/Python/BASIC regressions
  4+9+3+3+7 test methods, MODE 15, RUN 16, executor and PRESENT19,
  init17 plus opt-in ROM oracle passed together.
- Real C/RTL graphics-only fixture added, with actual guarded
  complete 204,960 word clear/16 patch word oracle, actual pixel
  checks, timer IRQ monitor and AtlasFS RUN bad/good plus MODE TEXT.
  Compile check and C -Werror compilation passed; full execution
  acceptance not yet asserted.
- Actual full native graphics API test finished exit 0:
  12,103,504 checks; malformed batch rejected, 204,960 ordered
  clear writes, 16 exact patch writes, 95,660 native reads,
  1,478,559 real video words and 8 VBlanks, expected RGB pixels
  and protected revoke. Test-only assembled ATX stage/executor
  wrapper, not the complete shell ROM or physical timing.
- Atlas C 0.1 RED missing compiler import; GREEN five test
  methods, bounded syntax/rejections, API values and no-overwrite.
  CLI output for C/BASIC/Python GFXDEMO byte-identical ATX2
  35 instructions, SHA256 c343d0a1543f2bcc81f46af48b935b8d09b65fc6bd6341eb89d8cc5c4c0fb9c6.
  Existing graphics/API/Python/BASIC 4+3+3+7 methods re-run PASS.
- Actual warm ROM replacement exit 0: 9,702,665 checks, 119,340
  DDR reads (66,300 A / 53,040 reset), 1,844,640 video words,
  9 VBlanks. HPS loader halts CPU and replaces ROM while
  previous A config remains live; init confirms TEXT/base
  zero across 4 VBlanks, old A reads retire, no DDR writes;
  protected revoke PASS. Simulated DDR not physical board.
- Both C examples also pass host C99 -pedantic -Werror syntax
  checking, without linking/executing host code.
- Integrated native normal 10,055-word AtlasOS files-only run
  exit 0: MOUNT result6, TYPE result7, RUN result19/value42,
  DIR result16, 6 completed sectors; native 720p glyph pixels,
  595,237 checks, 534,064 reads, 33,356 writes, 2,262,009 actual
  native video word responses, 140,030 modeled green native lines.
  Read-only image SHA unchanged, protected revoke PASS.
- Current default full C lifecycle fixture regression re-run exit 0:
  80,250 checks, 78,674 reads, 1,414 writes, immutable image PASS.
- Updated PDF: 222 pages, 261 bookmarks, 436 links, 80 rendered
  Mermaid diagrams; 344 local links, 80 external link occurrences,
  189 balanced fences, 102 tables; all text blocks within page
  boundaries, all page overviews and pages 173–175 inspected.
  SHA256 624ab2c7a9a59dc396eabb7b66d78bd86340e7b1c5061a745393d2cfa692c5d6.

- Full actual native graphics shell C co-simulation completed exit 0:
  MOUNT 6/2 sectors, RUN BAD.ATX 46/4 sectors no draw, RUN HELLO.ATX
  19/42/6 sectors, MODE TEXT 40 with hidden text restored. Exactly
  204,960 clear and 16 patch writes, actual native RGB pixels,
  170 accepted timer IRQs, 754,613 checks, 670,548 reads, 38,838
  writes, 4,305,441 video words, 190,950 modeled green lines.
  Protected revoke and immutable image SHA unchanged.
- Native glyph RED missing routine; GREEN actual guest 97 host
  cases, 1,758 exact changed words, 852,270 instructions, max
  valid/preflight 39,922. Multi-span, bit15, prevalidation of all
  rows, clipping, packed-byte preservation, back/quarantine/Classic
  isolation, injected error/timeout. Actual guard/native RTL 14 cases
  + Classic exit0: 153,314 checks, 104 writes, 1,597 reads, 23,535
  video replies, 25 bank/49 DMA reads. Optional real FreeSans input
  actual 17 cases + Classic exit0: 253,165 checks, 178 writes,
  2,913 reads, 42,975 video replies, 59 bank/74 DMA reads.
- Native graphics font importer RED absent, GREEN all 191 masks
  compared to independent full-canvas raster for included
  Liberation Mono Bold (5,874 pixels) and separate local FreeSans
  Regular (4,277 pixels); deterministic JSON, reject invalid
  codepoints/size, no output overwrite. W/i advances 8/8 and 13/3.
- Desktop scene RED absent, GREEN actual assembled FreeSans draw
  208 operations, 15,420 ROM words, 204,960 exact final words,
  1,620,520 instructions; injected second draw failure discarded.
  RGB332 exact preview scaling. Fallback 209 ops, 15,256 ROM,
  1,541,347 instructions. Standalone full native DDR/raster harness
  compiled and currently running, not yet passed.
- Desktop shell RED missing desktop_font flag, GREEN actual
  27,864-word FreeSans and 27,690-word fallback assembled models:
  two exact complete A/B frames, old A preserved, ignore non-Esc
  while graphical, MODE TEXT acknowledgement releases guard,
  failed draw/IRQ/ownership fail closed. Existing graphics ROM
  exact SHA unchanged, old build regression PASS. Actual integrated
  desktop shell RTL fixture launched, not yet passed.
- Desktop/font update PDF: 225 pages, 262 bookmarks, 444 links,
  81 rendered diagrams including glyph-to-FILL and captured
  reference desktop image; 351 local links, 81 external link
  occurrences, 190 balanced fences, 102 tables. All text bounds
  and page overviews, changed pages 175–177 visually reviewed.
  SHA256 4a8654ba62b91c18c06bb0ff96efc5384d9ba34019e420717214fed57b5cb4b2.
- Escape protection regression RED actual C exchange rejects 140;
  GREEN only explicit Esc140 newly admitted, unknown 139/141/ffff
  refused without writes; true guest captures 140, read-only media/
  stale epoch/revoke tests remain PASS (80,252 C checks, 78,674 reads,
  1,414 writes). No raw physical mapping introduced.
- Pointer reference RED missing module; GREEN four methods testing
  half-open desktop regions, native/legacy saturating movement,
  single click on same-region release, drag-out/disconnect/invalid
  sample and reconnect/held button cancellation. Actual desktop
  draw/shell oracle regressions after shared layout refactor PASS.

### Native monitor phase 1

- RED: missing monitor generator and optional boot/header flags.
- GREEN: `Tools/test_atlas_monitor_guest.py` executes the actual
  assembled translator against the independent Hack CPU interpreter.
  35,402 cases / 4,330,095 retired instructions / 3,022-word fixture,
  all 1,792 canonical C forms in both directions, every reserved or
  noncanonical negative instruction word rejected, numeric A limits.
  Writes restricted to the private monitor RAM range.
- GREEN: `Tools/test_atlas_monitor_shell.py`, actual linked dispatch
  10 commands, 6,330 retired instructions; exact output queue and
  existing unknown-command behavior. Monitor ROM 13,146 words.
- GREEN: deterministic C ROM header regression, combined compact
  desktop/cursor/BEEP/monitor 28,608 words with bundled Liberation
  Mono (little-endian SHA256
  6495e0f452c5db071317b6f2d59a09d0c2d038777f33917dc66d8020d210a92d).
  No physical board proof. Protected RTL keyboard/console gate running.
- Default native text ROM byte-identical to preceding checkpoint
  (9,101 words). Book chapter 17.5 revised and PDF rebuilt: 228 pages,
  266 bookmarks, 464 links, 83 diagrams, no out-of-bounds text;
  changed pages 160–161 visually inspected. Front matter unchanged;
  all other Markdown chapters byte-identical. PDF SHA256
  a598715cd6bb3a8fe803a8d2044d369aeb19e5f85fe8e2629ff7d7f2fffb497f.

### Native monitor staging (phase 2)

- RED: count not initialized and missing LEN alias. GREEN:
  `Tools/test_atlas_monitor_buffer.py`, actual assembled shell,
  128 words, 103,173 retirements, full/range/corrupt count cases;
  exactly one program word written on successful PUT, zero on
  invalid, full, inspection, and logical clear.
- `Tools/test_atlas_monitor_buffer_rtl.py`: actual synchronous-fetch
  `hack_cpu` with fixture RAM and test-only PC reset trampoline;
  155 full commands, 6,820 comparisons, 102,201 retirements,
  9,048 RAM writes with address guard, no non-RAM read.
  Distinguish this CPU RTL proof from entire board/DDR.
- Regression: 35,402 single-word cases, 4,330,095 retirements;
  linked shell 10 commands, 6,494 retirements, 14,209-word monitor ROM.
  Compact Liberation Mono desktop/cursor/BEEP/monitor combined 29,671
  words, deterministic header SHA256
  fdfe357c53d0d30ca64bb8ea3f42c3cdb23ec2bc5c0d7139cfe83e57a5bd60c9.
- Book 17.5 staging update: 228 pages, 266 bookmarks, 464 links,
  83 diagrams, all text bounds checked, pages 160–161 visually reviewed;
  existing front matter unchanged. PDF SHA256
  b8635a78a89838dead5bd97bf65cc7f0556e27c14a74f8e712b5c58fae6e9764.

### Native monitor guarded exchange and actual header CLI

- Full native text monitor co-simulation passed (five keyboard
  commands, including invalid assembly and reserved encoding,
  exact native text cells). 507,097 C checks / 445,708 reads /
  39,571 writes / 0 sectors; exact read-only image SHA and revoke.
  This is the tested single-word build, not a physical FPGA test.
- Separate `--monitor-buffer-only` exchanges PUT/LIST/LEN/CLR
  through the real keyboard and checks staged RAM words and text;
  full RTL run is pending.
- RED actual header CLI omitted new argparse switch (default CLI
  AttributeError and --monitor rejected). GREEN actual default and
  opt-in CLI subprocess outputs byte-identical to Python helper.
  Local FreeSans 20120503-10 font source matches prior SHA256.
  Actual command-line combined compact desktop/cursor/BEEP/monitor
  twice yields 29,660 words and LE SHA256
  e136e07bf073a6e5e3293f5004c273af9350c2de0f1f3c878b1d055a99609cc5.
  Font and generated mask/ROM header are not redistributed.

### Monitor Runtime 0.6

- RED missing runtime HTML. GREEN rebuild/check both existing
  text runtimes and new monitor HTML; old outputs byte-identical.
- Real Chromium (two runs) via actual UI: 10 keyboard commands,
  precise guest console text and staged words 0x002A/0xEC10,
  count reset and range rejection, immutable demonstration disk,
  MOUNT / RUN API.ATX => 42, 2× fullscreen at 1920×1080.
  Zero external requests, JS errors or unmodeled writes.
- HTML SHA256 880a5b807935aed8699d7ed7e90ac1d78425519af625fa6d6b8e3d9d53633213.
  Captured native monitor screen at 1708×960 (integer 2×), not
  a physical board screenshot.
- Linked in book 17.5; rebuilt PDF 228 pages/266 bookmarks/466
  links/83 diagrams, all text bounds and changed page 161 verified;
  unchanged original front matter. SHA256
  e13063ad5f26ee25526046d12fd34cb4801106af029d75835a73591ac97b8183.

### Native label and forward-reference stage

- Full prior monitor buffer C/HPS/RTL passed at entry to this cycle:
  six real keyboard commands, exact staged RAM and native text,
  548,391 checks / 482,025 reads / 42,712 writes / 0 sectors,
  immutable read-only image and revoke.
- RED missing optional build flag, named-label help and header CLI.
  GREEN actual linked guest test, all classic predefined names,
  duplicate/name/range/capacity guards, multi-symbol selective fixup,
  full 128-word patch: 201,255 retirements, ROM 15,678 words.
- GREEN actual synchronous CPU RTL (fixture RAM, no non-RAM
  read, bounded writes): 183 commands / 25,778 comparisons /
  151,075 retirements / 13,857 guarded RAM writes. Every valid
  staged word/tag checked after every command; base buffer
  155-command regression PASS. Complete protected symbol
  keyboard/console integration run pending (previous help text build,
  identical symbol data path).
- Combined deterministic compact GUI/cursor/BEEP/symbols header
  with repository Liberation Mono 31,140 words, SHA256
  246249825dcfa9f413ee47d0feabb74c0f6e2a727f8b6eb950e5290a1112ac2a.
  Matching local FreeSans 31,129 words, LE SHA256
  eec52c86157c640dd6e5399a08c1a592289693cc8ae71a48175098bcf489fea5;
  generated font/ROM not redistributed.
- Actual real Chromium Symbol Runtime 0.7 11 keyboard commands,
  unresolved/duplicate and range rejection, exact 2× fullscreen,
  MOUNT/RUN ATX2 42, and explicit downloaded two-word .hack
  with no guest memory change. Zero external HTTP requests,
  JavaScript errors, unmodeled writes. Node export bounds and
  all 65,536 encoding classification count verified.
  Old 0.5, 0.5.1 and 0.6 builds byte-identical.
- Symbol runtime HTML SHA256 b48f4ddf28ea11886489fab4017a87cf8ca6d88b245a152b4020fae92198c37b;
  book 17.5 updated and PDF rebuilt (229 pages, 267 bookmarks,
  467 links, 83 diagrams), all text bounds and modified page 161
  visually checked, non-monitor manuscript and front matter unchanged.
  PDF SHA256 85d71944ad86e085bcf637832f797507ed112d4f857b8a49b8d7874c9a6c7b1f.

### Native PUTHEX ingress and offline exchange

- RED missing profile flag, header CLI and bounded import parser.
- GREEN actual linked guest 141,545 retirements, ROM 15,800 words:
  valid words, malformed/reserved words, full/corrupt count,
  exactly one word with cleared tag per successful PUTHEX.
- GREEN actual synchronous-fetch CPU RTL 140 commands / 23,576
  comparisons / 143,079 retirements / 14,313 checked RAM writes;
  base symbols RTL regression remains PASS.
- Actual header CLI import profile with compact desktop/cursor/BEEP
  and repository Liberation Mono 31,262 words LE SHA256
  b9a09020269251e1ea7813991f91798c0bce24c3adfd17277763f2c323b94125;
  same locally supplied FreeSans 31,251 words LE SHA256
  5b6867ac189a320f479251cb3b05dd8e85c1fa8fa1112da21e2de87698115a61.
- Node strict bounded .hack parser LF/CRLF, malformed and noncanonical
  input rejected before guest input, maximum 128 accepted.
- Actual Chromium small-file round trip: malformed whole file
  causes zero commands, 3 actual PUTHEX commands / exact guest words
  and downloaded bytes, nonempty guard and cancellation. The 128-word
  actual browser test is separately running.
- Actual full protected named-label exchange completed, 7 keyboard
  commands with unresolved forward reference, exact patch, reserved
  SCREEN symbol and CLR. 608,173 C checks, 534,380 reads,
  47,141 writes, zero sectors, exact native console cells,
  immutable test disk and clean revoke. Initial symbol build,
  unchanged functional path after usage-text-only ROM update.
- Final exchange UI layout test at 1920×1080: native 854-pixel
  wide canvas without fractional scaling; 3-word explicit import,
  export round trip and cancellation repeated successfully.
- Exchange Runtime 0.8 HTML SHA256
  09f94aa7cd48f736ba0282075c7f7c0990af0bb1c5bed099382a34c776bb9301.
  Book chapter 17.5 includes actual input/validation contract;
  229 pages, 267 bookmarks, 468 links, 83 diagrams, all text
  bounds checked, modified pages 161–162 visually reviewed.
  Preexisting front matter and all other chapter source unchanged.
  PDF SHA256 2e85c707433558c8b2fe9f281de15bc97cd35b7181bea13bed7106ab4b0bba30.
- Completion: real Chromium full-size 128-word browser test
  exit 0. Each staged word inspected and downloaded .hack file
  compared byte-for-byte, in addition to malformed/nonempty/
  cancellation checks. Prior UI layout build, identical input
  and export code; final layout tested in separate 3-word run.

### SDK 0.2 structured loops, numeric output and Jack

- RED missing shared branch emitter, control constructs, numeric
  helper and Jack ATX2 front end. GREEN existing SDK tests and
  936 signed/unsigned boundary/random comparison cases across
  compilers; exact equivalent BASIC/Python/C loop bytecode (38
  instructions, 118 ATX steps, 12345 + LF and return 42).
  Invalid scopes, conditions, branches, budgets and host syntax
  rejected. Existing successful straight-line programs unchanged.
- Numeric signed/unsigned formatting uses ordinary ATX arithmetic and
  SYS4, boundary words and reserved scratch guard PASS; NUMDEMO
  298 instructions/1040 guest ATX steps outputs -32768 and 32768.
- Jack restricted source: HELLO and BARDEMO byte-identical with
  equivalent BASIC; Jack LOOPDEMO standard i<6 outputs the same
  12345 and 42; NUMDEMO uses legal -32767-1 spelling. Strict
  rejects unsupported calls, objects, syntax, literal/range and
  invalid scopes; budget failure transactional.
- Focused actual guest/RTL CPU (test trampoline, guarded data RAM)
  41 cases, 3,547,205 retired Hack instructions PASS, with
  successful loop/decimal/Jack, budget faults and memory confinement.
- Actual native graphics/DDR/scanout loop BARDEMO from equivalent
  BASIC/Python/C bytecode (Jack graphics equivalent proven):
  11,931,624 checks, 204,960 full clear writes, 64 exact patch
  writes for four rectangles, 93,471 native reads, 1,444,541
  video words and 8 VBlanks. Exact sampled pixels and protected
  revoke PASS. No physical board claim.
- SDK 0.2 ZIP deterministic, 45 entries, all extracted four
  compilers actual CLI checks, validated immutable image.
  SHA256 256094320245e8d47cf98cb8e85b7433247057c763a0abe36860cb80bed4e8df.
  Real Chromium with actual final extracted package, MOUNT and
  RUN LOOPDEMO, NUMDEMO, JACK, HELLO, all return 42 and exact
  native console output; fullscreen/zero external requests,
  JS errors or unmodeled writes. Existing Exchange 0.8 runtime
  unchanged. Full separate native HPS keyboard/sector RUN
  regression pending.
- Technical book 17.8.5a control flow/decimal/Jack, actual
  instruction-index diagram and graphics-loop evidence.
  PDF 231 pages / 269 bookmarks / 476 links / 84 diagrams,
  bounds checked, pages 177–179 visually reviewed; existing
  personal foreword/front matter unchanged. PDF SHA256
  217468290798be3fb7b7ea9b6c24d773bc3c9e0664c709fc77a5f15012fd199d.
- Completed full native protected SDK control-flow exchange,
  actual compiled LOOPDEMO.BAS in read-only AtlasFS. MOUNT/TYPE/
  RUN prints 12345, returns 42, DIR; 595,525 C checks,
  534,311 reads, 33,356 writes, six verified sectors.
  2,262,009 guarded DDR native renderer words, 140,030 modeled
  green lines; native cells verified, immutable image and revoke,
  exit 0. This is integrated RTL/C simulation, not FPGA timing.

- Native-pointer fit-report audit: 28 synthetic archive cases, two
  nominal (including rounding of printed MHz) and 26 rejection cases.
  Checked scoped PLL lineage, forwarding and phase/rate, DDR timing
  from same report, pin map, Qsys receipt source hashes and ABI,
  missing/duplicate/mixed evidence and stale revision. Regressions:
  diagnostic 19, full 6, wide 9, text 25, standalone ROM 15 fixture
  cases; generated pointer Qsys exact source and prepare tests.
  No executable FPGA access or actual timing claimed.

- M6n2d3b actual local NE2000 view profile:
  191,464 checks / 12,591 command-word operations / 387 RX and
  1,643 TX peer edges / 3 whole packet SRAM scans / 13,171 view
  operations / 1,634 exact byte consumes; 11 deliberate wiring
  failures detected. In particular direct byte-ready ignored,
  passive view release distinct from real command ACK,
  same-edge guest STOP rejects release, each stale owner independently
  prevents drain. All three simultaneous held responses reset,
  stale result plus staged TX revoke, reopen rejects old epoch.
- Legacy same fixture 143,759 checks, 11,700 command operations,
  262 RX / 1,641 TX peer edges, 3 SRAM scans, 12 mutants rejected.
  Independent view lanes 16,224 checks/14 mutants,
  word lanes 19,596 checks/11 mutants. Yosys 0.23 flattened both
  word frontend profiles: 8192x8 twice, 1514x8 twice, synchronous
  single RD/WR, no inferred latch or combinational SCC.
  Icarus 12.0 simulation; not Quartus fitting, board or ETH0 test.

- Direct combined host frontend regression: 180,621 checks, six full SRAM scans.

- Combined exact ROM oracle: FreeSans 31,251 words, 1,729,805
  retirements, 204,960 exact framebuffer words, named monitor
  fixup/PUTHEX and staging retention, cursor/guard/close/text
  and isolated BEEP wrap and stop in the same binary.
  SHA256 hex 61eec57aea55ffd5db9507fac5c4430b9ad46727ff3ebd2dc35ef53e0229c69d.
  Fallback Liberation Mono 31,262 words, 1,649,382 retirements,
  same checks; hex SHA256 d4906c9a47e888eebfb3e47cb89b260fb78ea39acedc846ac6ceb23563e40667.
  Previous compact pointer, BEEP, PUTHEX and four graphics baseline
  oracle regressions PASS. Exact same FreeSans ROM supplied to
  full native CPU/DDR/720p simulation (ongoing, not yet PASS);
  combined test additionally checks actual post-desktop guest
  monitor staging and rejection.
- Textbook sections 17.8 and 18.3 updated, 234 pages / 271 PDF
  bookmarks / 482 links / 85 Mermaid diagrams. All text bounds
  and all page thumbnails, detail pages 184, 185, 225–227
  reviewed. Original personal foreword and all preceding
  Markdown contents byte-identical; TOC page numbers updated.

- Completed exact combined FreeSans ROM 31,251-word actual
  native RTL test: 44,025,010 checks, 8,266 boot writes,
  204,960 clear writes, 160,064 draw writes, 317,219 reads,
  4,726,890 video words, 231 timer IRQs, 128 cursor writes,
  256 cursor beats. All 204,960 framebuffer words and actual
  pixels, ignored hidden CLI input, held-connect/drag/disconnect
  cancellation, semantic disk and close, acknowledged TEXT;
  native keyboard PUTHEX 002A, LIST 0 and syntax rejection
  of PUTHEX 8000 after GUI. Protected revoke, COMPACT_EXIT=0.
  BEEP linked; its digital timing separately exercised in
  isolated CPU/PSG fixture, no physical HDMI audio claim.
- Updated technical PDF: still 234 pages, 271 bookmarks, 481
  links, 85 Mermaid diagrams, no text bounds violations. Exactly
  pages 183–185 differ in extracted text from the previous
  technical PDF; inspected those and page overview. Personal
  foreword unchanged. SHA256
  65ae5a4e3540fa8dedd7a7964f018a08c6112715266a109e885bf008d4efcb52.

M6n2d4a: `python3 Tools/test_ne2000_host_envelope.py --mutations
--yosys yosys` (Icarus 12.0, Yosys 0.23): PASS 1,624 checks,
all 13 envelope mutations rejected; generic 286 synchronous
FF bits, zero RAM, latches and combinational SCC. Five controlled
peer lanes, held request/response, high session/token, full index,
wrong opcode, selected-only response, exact passive result lookup
codes 1–3, early/other reply, fault retention and revoke in three
phases. No real NIC envelope binding or CDC yet.
Actual unchanged NIC regression re-run separately: view profile
191,464 checks / 11 mutations rejected; default profile 143,759
checks / 12 mutations rejected; both generic memory shape and
zero SCC/latches confirmed.

M6n2d4b: `python3 Tools/test_ne2000_host_envelope_frontend.py
--mutations --yosys yosys` PASS 126,574 checks, 24,992
envelope operations, 1,585 keyed actual message verdicts,
1,514 TX bytes, one full RX frame and one 16-KiB SRAM scan.
Real packet contents and FCS, guest PRX/PTX, immutable TX
snapshot under later source overwrite, full indices, separate
lookup/ACK/release/completion, passive result/descriptor views,
held rejected envelope owner, guest STOP on actual RELEASE
peer edge, revoke before peer edge and after accepted byte,
retained pending ticket and exact abort, peer-proof admission
and coordinated reset exercised. Eight deliberate binding
mutations rejected. Generic synthesis zero SCC/latches and
exactly two 8192x8 plus two 1514x8 synchronous memories.
Legacy actual NIC profiles re-run: 191,464 / 11 mutations
(view), 143,759 / 12 mutations (direct), both memory shapes.
Isolated envelope 1,624 checks, 13 mutations, 286 FF bits
re-run. No physical timing, HPS CDC or network access.

Technical book 235 pages, 272 PDF bookmarks, 483 links,
86 Mermaid diagrams and 10 additional figures. Complete
thumbnail overview and detailed new section pages 227–229
reviewed; bounds and internal link page ranges pass. Prior
personal front matter and preceding source byte-identical.
PDF SHA256
94ebb3dd5443b791b408b7a7d9425d355b968864e04ad20fac01f89d2d77b58c.

M6n2d5a: `python3 Tools/test_ne2000_cdc_mailbox.py --mutations
--yosys yosys` (Icarus 12.0 / Yosys 0.23) PASS six ratios
5:7, 7:5, 3:19, 17:3, 5:5 and 11:13. 40,770 checks and
1,554 complete transactions; 259 per ratio. Each ratio's
non-identical counts (263 host requests, 261 peer requests,
260 peer responses, 259 host responses) explicitly represent
coordinated resets with discarded outstanding state. Full
183/186 bits, varied stalls, stopped clock on either side,
admission inhibit, remote reset-release proof, immediate mask
and four lost-verdict phases tested. Twelve functional mutants
and three first-stage fanout mutants rejected. Generic shape
757 FF bits, exact four control chains/two reset release
chains and all bundled payload capture connections checked,
zero RAM/latch/SCC. No actual NIC CDC binding or physical
timing/MTBF claim.
Actual unchanged envelope/NIC fixture rerun: 126,574 checks,
24,992 operations, 8 binding mutations rejected, four synchronous
memories and zero combination SCC/latches verified.

## M6n2d5b actual dual-clock envelope
Icarus 12.0: `Tools/test_ne2000_host_cdc_frontend.py`
126,674 assertions, 24,984 complete ordinary operations,
1,585 actual keyed verdicts, 1,514 immutable TX bytes, one
RX frame/FCS and one 16 KiB full guest SRAM scan. Host/NIC
half clocks 7/5 then 3/5 ns, hostile held reply, source pause
and quick START/STOP, actual accepted TX-byte verdict loss,
retained ticket, reset-proof withdrawal and held-open tests.
Ten functional mutants rejected; stale peer confirmation
failure independently observed before implementation.
Yosys 0.23: exact two supervisor control synchronizer
shift chains/first-stage fanout, no SCC/latches, original
four sync packet RAMs. Isolated mailbox fresh regression
40,770 checks/1,554 transactions, 12+3 negative variants;
single-clock actual envelope fresh regression 126,574 checks,
24,992 operations and eight negative variants. Icarus known
rx_plan constant-select sensitivity warning; accepted models
compile and run. No physical electrical/timing/MTBF evidence.

## M6n2d5c full-profile crossing inventory
Yosys 0.23 flattened actual complete profile: 375 exact
register-crossing paths, 369 direct payload bits and six
single-bit first stages, four local reset-release chains.
Conservative walk includes sequential D, enable/reset and
memory paths; five deliberate structural faults rejected:
unregistered run decode, first-stage fanout, permuted
payload, foreign-clock enable and wrong reset stage.
Full actual dual-clock bench rerun after registering run:
126,674 checks, 24,984 ops, 1,585 keyed verdicts,
1,514 TX bytes, RX/FCS and 16 KiB SRAM; all ten functional
mutations rejected, four synchronous packet memories.
Tcl synthetic TimeQuest-selection fixture passes positive
case with 13/20 ns periods, rejects eight bad endpoint/clock
cases before exception calls. No real STA command execution,
routed physical timing, MTBF or board acceptance.

Atlas16 technical book: structure PASS 275 heading anchors,
392 local links, 84 external occurrences, 204 fences,
111 tables/911 rows, 88 Mermaid structures and all 20
chapters. Chromium 156.0.8078.159, Mermaid 11.4.1:
240-page PDF, 275 bookmarks, 494 links, all 88 Mermaid
and 10 other figures embedded, no render errors or
out-of-page word/invalid internal-link targets. All page
thumbnails and new pages 228-234 reviewed. Front matter
pages 2-5 exact extracted text, all original Markdown
bytes preserved except insertion of sections 18.3.14c-e.

M6n2d6a: `Tools/test_ne2000_supervisor.py --mutations --yosys yosys`,
Icarus 12.0 / Yosys 0.23. 344 explicit comparisons, 3 modeled
opens, 1 exact ticket abort, 1 normal revoke. Deliberate
proof-during-reset defect reproduced before correction; 14
functional mutations rejected in accepted test. Epoch saturation
injected only in testbench. Generic synthesis no undriven nets,
SCCs or latches. Model is synchronous; actual frontend binding
and physical privileged HPS transport not yet proven.
Unmodified actual ordinary dual-clock frontend regression passed
126,674 comparisons, 24,984 operations, 1,585 keyed verdicts,
1,514 TX bytes, one RX frame and full packet SRAM scan; generic
synthesis preserved four synchronous packet memories and exact
control synchronizer chains. Existing Icarus constant-select
sensitivity warnings in rx_plan unchanged.

M6n2d6b `Tools/test_ne2000_supervised_frontend.py --mutations --yosys yosys`
Icarus 12.0 / Yosys 0.23: 126,783 behavioral comparisons,
24,986 ordinary ops, 34 administrative ops, 1,585 keyed
verdicts, 1,514 real immutable TX bytes, one RX/FCS frame,
one full 16 KiB SRAM scan. 305,833 extra wire correspondence
samples. Eight binding faults rejected (six by correspondence,
two by actual loss mask). Synthesis: no undriven signals,
SCCs or latches, exact control synchronizers, four synchronous
packet memories. Existing rx_plan Icarus sensitivity warning
unchanged. Isolated supervisor regression: 344 checks,
fourteen mutations rejected; generic synthesis also clean.
Actual admin CDC, physical HPS and peer evidence still open.

M6n2d6c1 `Tools/test_ne2000_admin_cdc.py --mutations --yosys yosys`
Icarus 12.0/Yosys 0.23: 4,238 assertions, 617 completed and
618 accepted administrative operations (one discarded by
coordinated reset), one exact modeled abort, 512 randomized
stale requests across three ratios, clock pause and loss
before/after command acceptance. Nine mutations rejected,
including stuck queued request without rearm gap and lost
reply when response gated by loss. Generic synthesis: 592
ordered payload bits, four two-stage synchronizers, no
undriven signals, SCC or latches. Actual isolated supervisor
344 checks and fourteen mutations rerun, passed. No actual
three-clock NIC or physical timing yet.

M6n2d6c2 `Tools/test_ne2000_three_clock_frontend.py --mutations --yosys yosys`
Icarus 12.0/Yosys 0.23: 126,863 functional comparisons
(final count includes explicit equality of actual admin totals),
24,987 ordinary ops, 41 administrative ops (41 actual takes,
41 replies), 1,585 keyed verdicts, 1,514 real immutable TX bytes,
RX/FCS, full SRAM scan. 306,119 additional privileged wire
samples; six deliberate integration faults rejected. Generic
synthesis confirms 961 ordered payload bits, ten exact
two-stage control synchronizers with sole first-stage fanout,
four synchronous packet memories; no undriven signals, SCCs
or latches. Initial fixture reset held across all three
clocks to avoid uninitialized simulation at first admin edge.
Existing Icarus rx_plan sensitivity warning unchanged.
No actual physical reset/STA/HPS/ETH0 qualification.

M6n2d6d `Tools/test_ne2000_three_clock_inventory.py --mutations
--inventory three-clock-inventory.json --yosys yosys`: 971
functional registered crossings (961 data + 10 control),
ten separate reset_q sink entries, primary loss same sink
set, both only via exact mailbox_reset; six release chains,
51 explicit nonclock/nonroot-reset port domains, eleven
ordinary output mask groups. Nine deliberate structural
defects rejected. Synthetic three-clock Tcl fixture: exact
ten control cuts and 4 × 3 bundle constraints, all endpoint
and clock identities preflight, nine invalid cases rejected
before any timing call. Unchanged ordinary-only fixture:
six controls/two bundles and eight bad cases passed again.
No real STA, resets or board timing verified.
Unmodified actual three-clock RTL regression passed again:
126,863 functional checks, 24,987 ordinary ops, 41 admin ops,
1,585 keyed verdicts, 1,514 TX bytes, RX/FCS and full SRAM scan,
306,119 privileged wire samples; 961 ordered bundled bits,
ten exact synchronization chains, four memories and zero SCC/latches.

### M6n2d7a — HPS reset loss indication (offline)
- Source-only protected Qsys path hps_0.h2f_reset -> ddr_guard.reset_sink
  -> port_reset_active checked; no direct reset export or board changes.
- Icarus 12.0: 147 explicit assertions, 29 qualified loss episodes:
  sub-period and halted-clock reset, held/reset reassertion, overlapping
  service loss, real supervisor epoch increments, immutable STATUS reply,
  stale proof rejection, OPEN refused until separate fresh proof.
- Six behavior mutations and four generic structural mutations rejected.
  Yosys 0.23: exact two asynchronous hold and two synchronous sample bits,
  registered loss OR; no raw/first-stage bypass or combinational SCC.
- Regression: supervisor 344 checks/14 mutants; admin CDC 4,238 checks/
  9 mutants; actual three-clock 126,863 functional and 306,119 wire
  correspondence samples; protected Qsys source test. No physical
  proof, generated Qsys or STA. Existing RX-plan Icarus sensitivity
  warning unchanged.

### M6n2d7b — retained administration owner (offline)
- Isolated source-clock owner: 3,121 explicit comparisons, 265 wire
  takes and 265 synthetic keyed wire responses with 256 high-entropy
  round trips, fences before/after take and after reply, new service
  generation, replay prevention, exact result/retire keys, retained
  retired snapshot, identity lockout and full-width saturation.
- 19 deliberate defects rejected; generic synthesis no latches,
  undriven nets or SCCs. Existing independent HPS loss monitor
  (147 checks/10 mutants), admin CDC (4,238 checks/9 mutants), and
  actual three-clock NIC (126,863 checks, 306,119 wire samples) pass
  separately. No actual integrated owner/NIC or physical proof yet.

### M6n2d7c — actual retained-owner three-clock NE2000 (offline)
- 127,009 functional checks, 24,987 ordinary operations, 42
  administrative allocations/wire takes/replies/actual NIC takes/replies,
  1,585 keyed ordinary verdicts, 1,514 immutable TX bytes,
  one RX/FCS and full 16 KiB packet-SRAM comparison.
- 306,247 extra actual wire correspondence samples. Real ticket 3,
  halted a_clk, held STATUS across HPS reset, replacement generation,
  retained exact retirement, rejected stale offer, queued old ABORT
  before CDC take and packet-service loss both yield real STALE,
  actual accepted STATUS survives loss before capture; fresh proof
  and exact ABORT then greater OPEN. New coordinated lifetime.
- Nine deliberate binding defects rejected; generic synthesis
  retains 961 existing payload bits, ten prior synchronization
  chains, four packet memories; no SCCs/latches/undriven nets.
  Isolated owner and HPS loss regressions pass. Physical ingress,
  reset ancestry, CDC/STA, external proof and ETH0 not yet qualified.

### M6n2d7d — retained-profile structural CDC and constraint candidate
- Yosys 0.23: 971 functional paths (961 data + ten scalar controls);
  20 registered reset origin/sink entries (two origins, same ten
  sinks), one raw shared capture ARST, six mailbox release chains,
  separate five loss-monitor bits, 55 port domains, 793 owner bits.
  18 structural mutants rejected; exact local owner wire alias order.
- Mock Tcl: 22 constraint calls; 14 negative selections rejected
  without applying any. Prior candidate fixture passes unchanged;
  no reset exception or blanket asynchronous clock group.
- Actual retained NIC regression 127,009 functional, 306,247
  wire samples, 42 admin takes/replies and owner correspondence,
  four synchronous packet memories. No board fit or physical STA.

### SDK 0.2 R3 — packaged runtime default-media usability fix
- Delivered R2 archive verified: all four ATX2 programs in SDK02.IMG;
  manual image selection MOUNT/RUN worked in browser. Generic default
  demo image instead contained A.TXT/API.ATX/COUNT.ATX and not the
  three SDK demo names, so loading the HTML without image selection
  could produce file-not-found. R3 specializes the packaged HTML
  default image and label/button/help only, not its guest ROM/CPU
  model or the general-purpose Exchange runtime.
- Exact embedded bytes equal standalone SDK02.IMG; deterministic
  package 45 entries, 8cd092c17bad6b37c44b995796c5c71acc7b3e4d66758f5cac840fceaf3e446e SHA256.
  Tested four extracted compilers; browser MOUNT/DIR and all four
  RUNs (mixed-case filename included) with no file input and with
  explicit file input, full-screen/no network, SDK02 restore button
  after loading another image. No hardware or disk writes.

### Desktop Runtime 0.9 preview — actual guest ROM
- Exact FreeSans compact combined 31,251-word ROM, hex SHA256
  61eec57aea55ffd5db9507fac5c4430b9ad46727ff3ebd2dc35ef53e0229c69d
  (matches full actual RTL fixture), functional native display,
  FILL, frame commit, cursor tile and coherent pointer MMIO in
  browser. No scripted desktop geometry/region hit testing.
- Actual extracted HTML: boot, DESKTOP, raw 1280×720 canvas
  exactly equal 720p reference (921,600 pixels), native cursor
  and real Disk semantic event, drag cancellation, actual
  window X and ESC return to TEXT, 1× native fullscreen.
  Embedded SDK MOUNT and LOOPDEMO/NUMDEMO/JACK RUN verified after
  close; no unmodeled reads/writes, text rejection, external
  requests or JS errors. Buttons currently produce semantic
  events rather than applications. No physical timing, sound
  waveform, USB or network model. Generic Runtime 0.8 unchanged.

### ATX3 interactive reference / AtlasEdit (28 Dec 2026)
- Actual 2,016-byte BOTH editor image assembled using generic
  memory LOAD/STORE and UI SYS; TEXT-only and GUI-only images.
  Python validates manifests/all instructions, full-width bounds,
  event/mode restrictions, 1024 chars and model rollback.
- Independent JS reference compared 1,800 seeded events with exact
  Python error, immutable frame and full 2048-word private memory.
- Embedded actual ATX3 images in browser: same document/caret
  after TEXT↔GUI switch, generic GUI widget action, editing,
  enforced one-mode profiles, explicit PC TXT export. Offline,
  no network or JS errors. Reference only, no native guest
  interpreter, AtlasFS write or physical timing claim.

### AtlasEdit reference R2 — user keyboard feedback
- Four-arrow native app bytecode events (UP=261, DOWN=262);
  preferred logical column across unequal-length lines/mode changes,
  bounds, Home/End document-relative. BOTH image 2,528 bytes.
- Document-level capture in HTML, focus restore without scroll,
  native select/text controls retain keyboard behavior. Browser
  test forces body focus and verifies all arrows, no page scroll,
  TEXT and GUI editor state. 1,800 exact Python/JS events incl.
  vertical navigation plus actual browser profile/export test PASS.
- User-delivered R2 HTML SHA256
  f332a8320cf5f1877af2090e72d8c8725a4cd8e62438242d1127043c5dd3041d;
  still host reference, not current native guest interpreter.

## M5-APP2a/b native ATX3 isolated loader/event core
- Loader 1,683 cases (230 valid, 1,453 invalid), independent
  decode/actual assembly oracle 657,057 Hack instructions,
  max 72,658, real CPU RTL 660,423 incl trampoline.
- Event core 310 events (261 images), 1,077,730 Hack oracle
  instructions; actual CPU RTL 1,573,727 incl loads/trampolines.
  Exact committed words and mode, inactive bank writes only;
  reject stack/PC/budget/memory/event/mode/UI faults. Real
  AtlasEdit image validates but typed rendering explicitly
  faults unsupported; no native editor release yet.
- Isolated native code 1,367 ROM words, no default boot
  builder/combined ROM or hardware changes. Behavioral RAM.
  Icarus existing hack_cpu.sv constant-select advisory.
- Build/test commands in Spec/atlas_atx3_native_isolated.md.

## M5-APP2c isolated native UI acceptance
- 1,683 relocation loader fixtures and CPU RTL unchanged.
- 310 event-core cases / 1,091,087 Hack instructions;
  281 full UI events / 13,306,187 Hack instructions checked
  against Python model: actual unmodified editor TEXT/GUI/BOTH,
  exact copied strings, complete 32-item/3,504-word frame,
  mode/profile/caret/actions, invalid bounds/ASCII, rollback.
- CPU RTL 300 images / 591 events / 15,164,199 retires incl
  load/trampoline; exact full committed frame bank and state,
  guards on all writes (inactive only), no MMIO.
- Browser native ROM exact comparison 1,800 events,
  99,609,219 Hack instructions. Real Chromium full UI/focus,
  action, export/offline regression passed. Previous reference
  R2 rebuilt byte-identical; native preview opt-in only.
- ROM budget reproducible via Tools/report_atlas_rom_budget.py;
  unchanged 31,251-word combined hash; isolated code 2,101 words.
  No combined integration, physical hardware or renderer proof.

## M8-BASIC-APP03 / programming editor preview
- 18 invalid source cases + four invalid budgets and exclusive output.
  Native oracle 41 events / 5,746,445 Hack instructions; actual RTL
  26 images / 41 events / 6,444,390 retires incl loads/trampolines,
  exact state/full frame. Signed arithmetic/word wrap, checked
  arrays, budget rollback, frozen FOR bound, numeric formatting,
  profiles and authorized actions. Existing BASIC 7, control 6
  and numeric 4 regressions pass.
- Real Chromium offline generic runner loaded actual compiled
  custom file, Counter/Buffer/Arith, invalid file retained previous
  instance, empty frame and profile guards passed.
- Five language setup lexical rules, comments/strings/numbers,
  explicit/colon/braces/none indentation, exact THEN/start
  cursor and custom/invalid config. Real Chromium native editor
  path BASIC/Python indent, filetype, setup import rollback,
  mode change, PC export and arrow focus. Host syntax presentation,
  native guest document edits.
- Extracted SDK 0.3: 20 entries, SHA verification, all examples
  rebuilt identical, real browser source typed/exported then
  extracted PC compiler emitted own 232-instruction program,
  actual isolated native runtime showed 7 in TEXT and GUI.
- PDF 254 pages, 285 bookmarks, 514 links, 92 rendered Mermaid
  diagrams +10 figures, zero diagram errors; visual checks and
  unchanged prior front matter pages 2–5. New 17.10 pp188–195.

M5-APP2d1 actual assembled equivalence: 131 cases, all 128
readback failures + two unsupported capabilities + success;
same ordered writes/state/commits/bank. Guest cursor and actual
compact FreeSans pointer shell regressions PASS. Default
combined ROM hex SHA unchanged; opt-in 30,610 words, 641 saved.
Full compact cursor RTL/DDR/video regression launched, result
pending at this checkpoint, no physical acceptance.

M5-APP2d2: compact scene actual Hack code verified both
204,960-word buffers against independent raster for FreeSans
and Liberation Mono, with error aborts; synthetic cache
cases verified all 15 injected failure positions. Compact
shell 182 assembled static responses across seven profiles;
18 direct shell scenarios both modes. Actual compact pointer
and desktop shell event regressions PASS. Exact combined
31,251 -> 24,750 words, default unchanged. Prior compact
cursor full RTL PASS 3,623,804 checks. Combined cursor +
streamlined scene full RTL still running.

M5-APP3a: banked ATX3 native loader 1,684 cases, 706,918
instructions; 637 events, 28,573,861 instructions including
maximum 1,018-instruction image and split, restoration and
active snapshot checks. Synchronous actual CPU, bridge and
window RTL PASS 29 images, 59 events, 17,860,068 clocks,
8,595,945 retires, 29,544 external reads, 38,237 writes
and injected external fail-stop. Synthetic delayed external
memory only, not physical board acceptance.

M5-APP3b: 84 actual Hack-renderer oracle cases, 5,439,518
instructions: independent expected grids, 3,604 cells each,
AtlasEdit/BASIC, clipping/wrap/scroll/caret, corrupt frame,
unavailable/busy, bank select/restore and stage-count failure.
Actual synchronous CPU / bank / window / retired TEXT MMIO /
720p text plane PASS 2 images, 12 events, 10 accepted frames,
108,120 exact stage, shadow and acknowledged front cell checks,
4,291,870 guest clocks and 1,990,511 retires. No physical
hardware or full combined OS acceptance.

M5-APP3c linked native TEXT shell PASS 18 cases, 2,649,190
Hack instructions counted in selected lifecycle paths. Actual
native file checksum parser connected to dispatch, corrupt file
rejected, GUI-only/wrong mode/malformed image rejected, busy then
retry, real key translation, saved shadow and APP CLOSED/prompt
publication. Legacy ATX1 passed in linked profile and 16 original
RUN oracle fixtures. Full compact desktop plus app links at
28,430 words; combined RTL/physical release still open.

M5-APP2d2 long combined streamlined cursor+scene RTL completed:
PASS 44,027,929 checks, 8,266 boot writes, 204,960 clear words,
160,064 draw words, 317,219 DDR reads, 4,726,890 native video
words, 231 timer IRQs, 128 cursor writes / 256 cursor beats,
monitor ingress/LIST/rejection and pointer close. This was the
cursor+scene profile without new app shell, not physical.
M5-APP3c full top TEXT shell RTL fixture launched against 28,430
word linked profile; actual MOUNT and first five complete editor
frames observed (22,382,208 checks so far). Remaining acceptance
pending at this checkpoint; no final PASS claim.

M5-APP3d actual Hack AFN1 font tests PASS 229 cases per font
(FreeSans 1,190,380, Liberation Mono 1,178,370 Hack instructions),
95 masks and metrics, independent RGB332, corrupt fields and
copy/select fault rollback. GUI renderer 29 cases each (FreeSans
4,402,456, Liberation Mono 4,368,599 instructions) including
actual native copied frames, independent whole back surfaces,
malformed/duplicate-action metadata, failure/non-publication.
Linked native GUI shell PASS 19 cases / 4,895,942 instructions:
FONT, RUNGUI, pointer actions/rearm/drag cancel, F1 native MODE,
editor state, ESC restoration and hit priority. Exact full ROM
31,468 words SHA256 0424668bf20214f774beca1d02e9485fc07abe1a59536333debcaeaf1bf0ddc7.
Prior all-compact no-app 24,750 words hash unchanged (cfe359...),
legacy RUN 16 and shell 18 scenarios PASS. Offline actual full
ROM browser PASS MOUNT/FONT, exact GUI RGB332 and TEXT frames,
pointer, F1, arrow/delete, ESC restores shell, legacy RUN,
no unmodeled I/O or network. Extracted SDK 0.4 checks every
digest, actual own compiled 62-instruction BOTH application
mounted via new AtlasFS image, FONT/RUNGUI/F1/ESC, no overwrite,
logical BEEP and monitor PASS. New 259-page PDF 290 bookmarks,
522 links, 94 Mermaid and actual native GUI screenshot.

M5-APP3c long combined native TEXT shell RTL completed:
PASS 44,743,691 checks / 8 frames / 57,664 exact cell comparisons /
1,060 restore checks / 26 sectors / 24,649 app reads / 18,900 app
writes / 382 timer IRQs / 10,283,458 retires / 21 commits. Full real
ROM 28,430 words, HPS mailbox, AtlasFS, native editor and counter,
malformed/legacy/checksum rejection and text-plane restoration.
M5-APP3d GUI full top fixture extended to load actual font resource,
RUNGUI, button/pointer and ESC. Compiled and actual MOUNT/FONT
observed; final GUI RTL run still pending, not claimed PASS.

M6n protected relative MMIO: `test_ne2000_admin_mmio.py`,
`test_ne2000_admin_mmio_frontend.py`, `test_ne2000_packet_mmio.py`,
`test_ne2000_mmio_frontend.py`. Isolated administrative owner
17,089 compares, 3,540 bus requests/3,538 replies, 67 actual wire
takes/replies, 18 mutants; actual admin NIC 132,079 compares,
1,514 TX bytes, RX/FCS, complete 16 KiB SRAM, 424,620 wire checks,
14 exact allocations and retirements, eight mutants. Isolated
packet adapter 8,905 checks, 69 takes/66 releases, 22 mutants.
Dual actual NIC 228,753 checks, 1,636 ordinary ops/8 admin ops,
56,414 ordinary and 816 admin bus transfers, 1,635 takes/1,634
releases, one intentional loss, 60 TX bytes and one RX/FCS,
whole NIC SRAM scan. Final byte/COMMIT failed at 2,048-cycle
source idle fixture, passes at explicitly selected 16,384-cycle
budget. No on-board timing, real Linux or ETH0 throughput claim.
All four relative-MMIO hierarchies passed generic Yosys synthesis
(no latches, undriven nets or combinational SCCs); dual wrapper
rejected seven independently injected binding defects.

M8-BASIC-NATIVE1 actual Hack RTL (isolated behavioral RAM):
`test_atlas_native_basic_expr.py --rtl`: 353 cases, 830,894 retired,
187,801 guarded reads, 72,597 writes; 523 ROM words incl trampoline.
`test_atlas_native_basic_line.py --rtl`: 516 lines, 501,636
retired, 100,728 reads, 39,790 writes, 330 assignment writes; 981
ROM words. Sequential variables/result and kind match expected,
failed or nonassignment lines never write variables.
`test_atlas_native_basic_program.py --rtl`: 23 programs, 271,459
retired, 52,640 bounded reads, 26,779 writes. 1179 ROM words incl
fixture trampoline. Source length/line/output boundaries, CRLF,
failure rollback of published output, EXIT stops, repeated runs
clear variables. No host-evaluated expression execution, no MMIO,
no combined AtlasOS or physical board claim.

M8-BASIC-NATIVE1b isolated relational evaluator actual CPU RTL:
1,813 cases, 2,725,811 retires, 563,839 guarded reads, 210,920
writes. Independent signed oracle (+/- extrema cross-product,
randoms, all six comparisons, arithmetic truth, invalid/chained
conditions, prefixed source start). Expression source length restored
on every exit. 841 words including expression routine and trampoline.
Not yet linked into BASIC IF/WHILE statements or full ROM.

M5-APP3d original 31,468-word actual native GUI app shell RTL PASS:
55,680,602 checks, two frames / 409,920 framebuffer word comparisons,
636 restore checks, 16 sectors, 10,779 app reads, 5,971 app writes,
416 timer IRQs, 11,266,068 retires, seven commits. Actual AFN1
resource, button interaction and ESC restoration. Synthetic guarded
DDR, not physical board. Original profile, not new union.

M8-BASIC-NATIVE2 test_atlas_native_basic_control.py --rtl: 105
programs, 2,222,980 retires, 481,679 guarded reads, 210,946 writes,
7,049 index words. Old runner RED rejected IF; actual Hack code
prevalidates structure, strict execution budget and no partial
published output. Compact 7-word index does not overlap console.
test_atlas_native_basic_shell.py and --union: 17 each, 1,793,952
and 1,803,104 Hack instructions; signed decimal output, mode gates,
checksum rejection, source numeric/legacy ATX/native TEXT app.
Full TEXT native BASIC top RTL fixture launched, pending.
test_atlas_scene_table.py: actual assembled renderer, 220 draws,
6,390 -> 5,142 words including drivers (1,248 saved), 204,960
exact words each A/B, three error paths, 1,717,593/1,755,883/
1,751,099 instructions, raster SHA256
fecf1a97ad40c36e8f337136ea868a2c713ccd1b55e09a381be3acb121c527f6.
test_atlas_boot_table.py: 1,485 -> 688 words (-797), identical
screen fixture; test_atlas_os_boot.py --banner-compact actual RTL
75,254 checks, both modes and injected failure. A first experiment
violated untouched application RAM; corrected by table in cold
workspace 32..179, cleared before ready, test then PASS.
test_atlas_shell_match_compact.py: 354 dispatch comparisons,
31468 -> 30744 in original GUI build (-724), original input intact.
New GUI+BASIC union 32079 words SHA256
9d20f2c0b09c8e23e5d909706b49ce9fb12b55d48de74848c118be2160d17044,
32768-32079=689 words available. Existing old TEXT/GUI
oracles PASS 18/19 cases, GUI image hash unchanged.
Offline full union browser: BASIC COUNT.BAS outputs 0,1,2,30,4 and
42; BAD.BAS error 4 line 2 with no partial output. MOUNT/FONT,
native exact GUI/TEXT frames, button and keyboard, editor/F1/ESC,
legacy RUN; no page errors, network or unmodeled I/O.
Offline union desktop test also PASS pixel-exact 1280x720 raster,
full-screen, cursor and Disk selection, drag cancellation, real X/ESC,
SDK LOOPDEMO/NUMDEMO/JACK. Extracted SDK 0.5 all 61 entry digests
verified; own BASIC source and separately compiled 62-instruction
BOTH app contained in same custom image, source returns 7 and
prints 0/2/4, FONT/RUNGUI/F1/ESC, BEEP/monitor logical tests,
no overwrite/external traffic or unmodeled I/O. Consolidated package
SHA256 cce6a6bd46d8f257bbe3c3b23a1e2e7d704632c39e7c4a24e34c0bdd3c489a56.
Technical PDF 265 pages / 297 bookmarks / 523 links / 97 rendered
Mermaid diagrams, new §§17.12.4–6 with actual source screen and
reproducible sample. No personal preface update.
Exact TEXT profile full top fixture running, actual MOUNT observed.
New exact union full top fixture (--native-basic --gui) launched
against 32079-word ROM, checks pending; not hardware acceptance.

M7-EDIT-LEX1: test_atlas_native_word_class.py --rtl PASS 1,270 cases,
19,372,585 actual Hack CPU retires, 3,808,923 guarded reads,
1,819,178 writes, 313 ROM words incl trampoline. Five language
families, exact word/case/line-start membership, edited extension
and keyword, invalid config/token and transactional error. Host
test_atlas_native_edit_colors.py PASS 272 canonical palette colors,
16 config colors, changed/invalid theme, exact RTL palette list.
test_atlas_native_theme_validate.py --rtl PASS 41 actual CPU
cases, 6,205 retires, 1,160 reads, 364 writes, 79 ROM words incl
fixture trampoline. Theme table read-only, no publication.
Isolated setup data routines only, no guest editor/renderer binding.

M7-EDIT-LEX2: test_atlas_native_document_lex.py --rtl PASS 69 cases,
3,521,606 retires,740,615 guarded reads,340,431 writes,70,656
committed spans/rollback checks,1670 ROM words incl WORD_CLASS.
test_atlas_native_indent.py --rtl PASS 98 cases,1,189,915 retires,
234,686 reads,88,617 writes,5,046 class/plan checks,1388 words.
--chain --rtl PASS 82 cases,8,974,248 retires,1,822,800 reads,
853,071 writes,4,933 plan/class checks,3066 words incl trampoline.
Independent JS exact source/class/plan oracle with five profiles,
custom extension/words/delimiters/indent and malformed input,
max source. Native extension detector actual RTL PASS 59 cases,
74,918 retires,15,577 reads,6,832 writes,285 words. Host existing
lexer/indent regression PASS, exact IF terminator boundary fixed.
Cloud interruption lost previous live full-top jobs; restored
verified source and re-launched exact 32079-word union RTL.
No claim of new full board acceptance or native editor color.

M7-EDIT-SETUP1 isolated actual CPU RTL (synthetic banked memory):
test_atlas_native_setup_load.py --rtl PASS 38 cases, 939,002 retires,
304,367 guarded reads,164,140 writes,4,293 external reads / 5,505
external writes,35 selections,3,065 published words. All six
profiles, customized JSON, malformed header/sections, selector and
readback failures; previous published metadata retained on failure,
stage readiness invalidated and quarantine verified.
test_atlas_native_setup_stage.py --rtl PASS six complete load-stage-
lexer-indent profile chains, 16 stage attempts,928,834 retires,
240,219 reads,120,834 writes,35,690 checks,5,494 external reads /
2,449 writes. Host actual instruction model: 17 attempts,928,753
steps,4,271 ROM words incl all isolated services and trampoline.
These are not full-top or physical board tests.

M7-ROM2: test_atlas_scene_table.py reference FreeSans PASS 220 draws,
6,390 streamed -> 4,669 table ROM words (previous table 5,142),
204,960 exact words on both back surfaces and unchanged old front,
poisoned table reload, three DMA failure paths. Raster SHA256
fecf1a97ad40c36e8f337136ea868a2c713ccd1b55e09a381be3acb121c527f6.
test_atlas_cursor_compact.py PASS 131 cases with exact write/readback
order (all 128 fault positions and capability cases), 1,528 original
-> 707 compact words (previous compact 887).
test_atlas_native_basic_shell.py --union PASS 17 cases, 1,803,104
actual Hack instruction model steps, whole union 31,426 words.
These are host instruction-model tests, not new full-top RTL or
DE10 acceptance.

M7-ROM3 compact monitor: test_atlas_monitor_guest.py PASS 39,467
cases, 8,823,345 host instruction steps, 1,627 ROM words incl
trampoline. Actual synchronous CPU test_atlas_monitor_mnemonics_rtl
PASS 71,826 vectors (all 65,536 word disassemblies and 6,290
assembly probes), 2,276,978 checks, 20,790,569 retires, 3,450,068
guarded reads, 2,994,267 guarded writes, 1,615 ROM words incl fixture.
Native monitor buffer/symbol RTL PASS 155/183 commands, 6,820/25,778
checks; native shell, buffer, label and PUTHEX host regressions pass.

Packed static shell responses PASS 59 whole-RAM/queue scenarios,
940 words saved. Static scene runs PASS 220 visible draws /65
records, 476 words saved, both 204,960-word back surfaces exact,
four injected DMA fault positions, unchanged raster SHA256
fecf1a97ad40c36e8f337136ea868a2c713ccd1b55e09a381be3acb121c527f6.
Shared hexadecimal formatter PASS 1,686 exact native queue cases,
365 words saved. Prior compact cursor actual full RTL PASS 3,623,804
checks, 128 tile writes,54,775 reads,144 tile line reads,256 sprite
beats. The complete compact candidate needs fresh full-top RTL.

M8-RAM fix: test reproduced BASIC replacing directory snapshot.
Relocated source/index and four committed AFN1 metadata saves:
test_atlas_native_basic_control.py --rtl PASS 105 programs,
2,222,980 retires,481,679 reads,210,946 writes,7,049 index words.
Linked native BASIC shell --union PASS 19 cases,2,053,447 host
instruction steps,28,282 resident words. SDK0.5.1 archive exact
embedded Node core PASS 11,268,228 functional cycles: 128 cached
names, DIR+206-line BASIC+MORE with exact cache and font preservation,
ASM/DISASM, own compiled BOTH app GUI/F1/ESC, exact full static raster,
unchanged read-only image, zero unmodeled reads/writes. Browser UI
retest unavailable (Chromium executable absent; official download
failed). No physical FPGA claim.

M7-EDIT-SETUP2: common header/section validators, operator exact
ranges. Actual CPU RTL lexer PASS 75 cases,7,724,102 retires,
1,577,485 reads,739,977 writes,76,800 complete class/rollback checks;
includes all printable ASCII across six profiles. Load PASS
38 cases,898,301 retires,296,205 reads,160,101 writes,4,293 external
reads/5,505 writes,35 selections,3,065 published words. Stage PASS
6 profiles/16 attempts,927,963 retires,240,038 reads,120,903 writes,
35,690 checks,5,494 external reads/2,449 writes. Host combined 3,888
ROM words,17 stage cases/927,882 steps. Isolated synthetic banks.

Prior 32,079-word integrated native BASIC+GUI full-top actual RTL
PASS: 69,326,997 checks,2 frames/409,920 cell checks,1,696 restore
checks,24 sectors,10,779 app reads/5,971 writes,549 timer IRQs,
14,598,233 retired instructions,15 commits. It is an earlier
ROM, not the current SDK. New compact full-top run pending.
M7-EDIT-RESIDENT1: experimental 32,657-word full linked ROM actual
CPU RTL fixture six profiles/20 stage attempts,994,901 retires,
261,888 guarded reads,132,803 writes,91,728 checks,6,686 external
reads/2,449 writes; host 927,149 steps,47,760 protected RAM checks.
Actual functional guest SETUP command PASS verified AtlasFS two
valid profiles, bad header/checksum rejection and rollback,
directory cache, bank restore and unchanged read-only disk,
4,876,407 cycles. No actual editor UI or physical bank acceptance.

M7-EDIT-COLOR1/ENTER1: final 32,676-word linked ROM actual CPU RTL
PASS six profiles/20 stage attempts, 992,754 retires, 261,888 reads,
132,803 writes, 91,728 checks, 6,686 external reads/2,449 writes.
Host fixture 925,079 instructions/47,760 protected RAM comparisons.
Verified guest SETUP shell 4,828,915 functional cycles; actual
syntax render TEXT/GUI exact full cells/raster, correct EDIT.ATX
identity, no-setup fallback, edit reclassifies, F1/ESC and read-only
disk, 17,952,058 functional cycles. Smart Enter independent planner
17 cases/both modes; integrated native guest 36 exact document
states in BASIC/Python/C/Jack/Hack, TEXT/GUI, exact text/caret and
unchanged disk, 81,897,897 functional cycles. Functional CPU/device
model is not full-top RTL or physical FPGA timing qualification.

M7-EDIT-NEW1 final 32,626-word ROM: actual CPU RTL six profiles/20
stage attempts PASS 990,818 retires, 260,920 reads, 132,803 writes,
91,728 checks, 6,686 external reads/2,449 writes. Host 923,147 steps,
47,760 protected RAM comparisons. Manual SETUP shell 4,828,116 cycles.
Native renderer 17,884,578 cycles, actual smart Enter 36 doc states
81,516,281 cycles. Actual native NEW test seven names across six
profiles, exact blank buffer and smart Enter, 33,820,862 functional
cycles; wrong profile 2,699,052, truncated manifest 2,344,223,
missing profile 2,433,097, previous profile retained in all three
failures. Every fixture read-only and no unmodeled reads/writes.
SDK 0.6 re-opened, all 82 entries and digests, setup bytes reproduced
from the actual packaged JSON/tools. Exact embedded ROM/disk
18,084,785 functional cycles (BASIC and Python filename selection,
syntax, TEXT/GUI frame, font, directory and BASIC/COUNTER); same
embedded core with custom 128-entry image 11,125,104 cycles (long
BASIC, monitor, own BOTH app, static GUI raster). Browser DOM
verification unavailable (Chromium executable absent); no physical
FPGA qualification.

M8-BASIC-DIV1: actual CPU RTL 623 expression cases, 1,296,972
retired instructions, 310,263 guarded reads, 119,617 writes; host
reference 622 ROM-word expression fixture. 250 seeded arbitrary
16-bit operand pairs plus signed edge, precedence and zero-divisor
cases. Actual complete ROM guest file command 7,607,193 functional
cycles: signed result, control-flow comparison, exact output, error
8 line diagnostics, no partial output, preserved directory/font,
automatic NEW after BASIC, unchanged read-only disk. Candidate
32723 ROM words, old default 32626. No FPGA claim.

M7-EDIT-EXPORT1 actual guest 24,288,181 functional cycles:
exact TEXT/GUI source/caret, three language names, reject busy,
malformed state/frame, wrong executable or non-editor; no reads
of inactive state, no memory/image writes. Exact generated UI
scripts with DOM/download adapter: explicit button produces
matching Blob in both modes and rejects queued input/closed app.
This adapter is not actual browser DOM/layout verification.
M8-BASIC-APP4: 18 malformed sources, 37 images/58 native Hack
events, 7,893,453 reference steps; actual CPU RTL 8,979,881 retires
including loading/trampolines, exact published state/frame and
rollback. New /, STEP negative/positive/nested/frozen/zero/wrap,
two views, former app examples pass.
SDK0.7 reopened 89 entries/digests, reproducible setup resources;
exact packaged UI exporter produces BASIC PRINT 42 and APP TEXT
source files, packaged compiler emits 205 ATX3 instructions, both
executed in actual guest after read-only pack (2,488,887 cycles).
Actual CALC/DIVDEMO/DIVZERO 6,559,154 cycles. Earlier editor/font/
directory/BASIC/GUI regression 18,123,201, long BASIC 128 files,
monitor and own BOTH app/static raster 11,125,102 cycles. Nine-page
PDF companion rebuilt deterministically; all pages visually checked.
No real browser DOM or physical FPGA timing qualification.

M7-ROM5: differential native shell dispatch 2343 distinct lines,
2367 inputs incl overflow; CPU RTL 871,138 retires, 208,842
guarded reads, 107,762 writes, 56,808 source words unchanged.
Candidate 32723 ->32411 words. BASIC structural classifier exact
105 programs, 2,346,721 CPU RTL retires, 519,879 reads/245,364
writes, 7,049 index words; union 32248 words with both compactions.
M7-EDIT-OPEN1: combined opt-in 32623-word actual guest. Good
scenario 30,391,335 functional cycles including 1024-character
document and native BASIC 2011-byte source; old editor 5,362,214,
missing profile 4,718,037 cycles. Verified LF/CRLF normalization,
empty and invalid input, oversize/missing file, automatic profile,
TEXT/GUI and NEW, failed select, checksum corruption, previous
profile preserved on missing resource. Read-only image.
Actual CPU RTL seed/normalizer 9 cases, 92,296 retires, 29,199
guarded reads/15,692 writes, 2,067 seed reads/1,035 writes, 2,060
exact seed checks. Source selection/restore faults checked with
synthetic bank. New storage reservation is not physical validation.
Prior SDK0.5.1 actual full-top RTL PASS 69,384,763 checks,
two frames/409,920 cells, 1,696 restores, 24 sectors,
10,779 app reads/5,971 writes, 549 timer IRQs, 14,611,427 retires,
15 commits. New editor-union comprehensive top regression launched
(32411-word intermediate candidate), no outcome yet.

SDK0.8 exact archive 91 files/digests, reproducible setup resources,
9-page illustrated-text manual all rendered pages reviewed. ROM
32623 words. Actual UI-script adapter: NEW and OPEN COUNT.BAS,
committed source export TEXT/GUI, stale/close rejection. Actual
exported source -> packaged app compiler -> new read-only image ->
guest BASIC and ATX3 (2,489,235 cycles); SDK example guest 16,393,978
cycles incl 2011-byte BASIC, CRLF OPEN/edit/reopen and missing/oversize
guards, CALC/DIV tests. Existing editor, BASIC/font/directory/GUI
regression 18,164,668 cycles; separate custom 128-entry image
11,126,132 cycles. No actual browser DOM, no physical board.

M9-COPY1: JS copy codec exact Python v1 reference new/replacement,
empty/odd/binary/many entries, invalid names/characters, duplicate,
corruption, max directory/volume and original bytes unchanged.
Generated exact native runtime UI-script adapter with actual guest
TEXT/GUI: new image, explicit replacement, invalid/queued/closed
states rejected; exact downloaded images independently equal
Python reference; no original disk mutation. Native code unchanged
at 32623 words. Python regular image CLI copy: 3 test groups,
atomic publication, injected stage fsync/link failures, directory
fsync failure leaves complete image and reports uncertainty;
original existing output and unsafe input preserved. Prior AtlasFS
10 reference groups including C regular media regression PASS.
No real browser DOM or live media writes.

M6n2d9a: strict C11 GCC build (`-Wall -Wextra -Werror`), 8,770
portable codec, independent vectors and callback sequencing checks.
Actual packet adapter/controlled wire co-sim 633 checks, 157 reads,
71 writes; actual admin adapter + retained FPGA owner/controlled
wire co-sim 839 checks, 271 reads, 73 writes. Both consume each
clocked protected response; driver receives simulated uncertainty
after verified acceptance and reconciles without replay. Fresh
capture verification regression red before patch and green after.
No real network/address mapping, peer proof or physical claims.

M6n2d9b full production C host + actual dual protected MMIO NIC
co-simulation: 185,191 assertions, 52,206 reads, 25,212 writes,
12 admin commands, 1 RX/FCS frame (68 guest DMA bytes), all
60 snapshot TX bytes verified after guest overwrote TX RAM.
Explicit lost accepted bus reply re-observed, STOP prevents
false drain until actual ACK, simulated HPS loss produces LOST
and exactly one unacknowledged ordinary owner. New accepted
epoch/session recovers, old session refused. Each accepted bus
reply consumed; test controls external proof/lease independently.
No physical HPS bridge, ETH0, or driver authorization claims.

SDK0.9 exact 92-file ZIP and all file digests; same 32623-word
guest ROM and sample image as SDK0.8. Actual script/guest copy
adapter new and replacement copies match independent Python
reference. Guest remount NEW.BAS 5,963,363 cycles, COUNT.BAS
replacement 6,117,648, original missing 1,409,765; exact BASIC
output and OPEN source, no disk writes. Packaged regular-file CLI
copy byte-identical to UI. Prior sample 16,393,978 cycles and
editor/BASIC/font/counter 18,164,668 cycles PASS. Ten-page manual
rendered and inspected; final packaged PDF identical to reviewed
PDF. No live SD or FPGA acceptance.

SDK0.10: exact tail-merging unit CPU equivalence and legacy
peephole guard tests PASS; resident ROM 32623 -> 31807 before
FOR/text. Combined profile 32572 words, 196 free. Native FOR
baseline red (first FOR syntax status 2), literal PRINT baseline
red (first literal status 2). Combined actual Hack CPU RTL
340 programs / 6,420,080 retires / 1,395,516 reads /
633,589 writes / 7,049 index words PASS; memory guards and
independent per-output literal pointers/tags. Includes signed
boundary/overflow, explicit STEP zero, nested 32 blocks, 2048-byte
source, 64 output operations, exact quotes/empty and legacy cases.
Exact SDK0.10 ZIP 98 entries and digest validation. Actual guest
native FOR/literal transcript and native editor TEXT/GUI
22,402,074 cycles; new source with FOR and text typed in actual
editor, saved in new/replacement image, fresh guest remount and
execution 6,742,172 and 6,896,457 cycles; original missing
1,571,207 cycles. Reference Python image and packaged CLI match.
Previous native sample 17,708,938 and editor/font/GUI 19,068,873
cycles; packaged APP compiler recompiled exact CALC.ATX.
SDK0.9 exact archive regression passed against unchanged baseline.
All 11 manual pages rendered/inspected. Full-top tail-only candidate
initial real transcript PASS at 13,383,329 checks, final not yet
observed; another FOR full-top test launched; device model not real
browser or physical hardware.

M10-PAYLOAD1: exact SDK0.10 archive SHA256 pinned and full
digests verified, embedded/standalone disk equality, 32572
little-endian words. Seven archive defects rejected (tampered
payload, duplicate, traversal, missing, recomputed manifest
with mismatched disk, symlink, incorrect expected SHA).
Existing protected C interactive loader compiled with exact
header, ARM path syntax-only, non-ARM no MMIO opened. Mock
production full-profile loader + exact header 456,415 checks:
full correct transfer and deliberate corrupt final staged echo
rejected before LOAD/RUN, reservation retained, tail untouched.
No physical ROM readback or real HPS access.

SDK0.11: Writer seed RTL, exact 32728-word union ROM, both native
identities each 9 cases / 92302 retirees, 29199 reads, 15692 writes,
2060 exact seed checks; malformed source and one-shot protection PASS.
ATX3 actual Hack CPU RTL shared event bank test: 41 images, 100 events,
29231410 clocks, 13766681 retires, 78998 reads and 93936 writes PASS.
Exact 106-entry ZIP: actual native Writer/WOPEN/TEXT/GUI/error/editor
preservation 39794019 guest cycles, copy remount and reopen 6505992.
Actual page UI scripts with modeled DOM: source/active font/frame
verified, PDF/text/IMG export without guest changes; reject corrupt,
queued, non-Writer. Native framebuffer vs print plan compared pixelwise
except caret; Python and JS PDF layout/bytes identical, seven tests.
Prior BASIC FOR/literal, native sample, editor/font and BASIC copy/run,
PC APP compiler regressions PASS. Rendered 11-page BASIC and two-page
Writer manuals and example PDF reviewed. Not real browser or physical
board/printer qualification.

M10-PAYLOAD2: SDK0.11 and SDK0.10 exact payload extraction,
nine archive defect classes rejected including mixed/unknown
profiles. SDK0.11 native Writer and BASIC disk entries required;
32728 expected ROM words, exact header compile and mock guarded
loader 458287 checks; original SDK0.10 456415 checks rerun.
Deliberate last echo corruption failed before RUN. Non-ARM
binary denied access. Offline only.

SDK0.11 real Chromium 158 (offline): actual Writer keyboard,
F1 and PDF/TXT/IMG downloads byte-exact; native BASIC typed,
auto-indented, copied via UI, file chooser remounted, output
2/4/6 and BASIC OK 3. Exact bundled C/Python/Jack compiled
38/38/36 instructions and guest RUN returned 42 each. All five
native filename profiles and colors/indent tested, custom edited
JSON keyword/indent roundtrip with exact compiled resources.
Original and new images immutable, no JS errors/network/unmodeled
I/O. These supersede earlier modeled-DOM-only limitations.

M10-ROMBANK1/2: 762205 overlay loader/CPU checks, 143 retires,
13 RAM stores, 2 precise IRQ entries and returns; all 1..4 page
counts, duplicate/early/overlap/last corruption/abort, held
selector, invalid IRQ vector, Classic and last PC wrap, warm/cold
reset. Exact segmented linker and generated gates: 245922
checks, 85 retires, 5 RAM stores; D preserved, one-page mismatch
traps before any overlay, 18 invalid source/link cases rejected.
Generic Yosys netlist 57344×16 one clocked read/one clocked write,
check -assert zero reported problems. Exact delivered source
reproduced; partitioned guest FOR/literal 22480908 cycles, editor
19142590, sample 17818563, Writer 39862199, exact PDF parity/copy.
2 actual bank changes / 2783 common gate writes in one
BASIC/profile test. Exact partitioned BASIC actual synchronous
CPU + banked ROM (fixture reset/return only) 340 programs,
12729894 clocks, 6364947 retires, 1381219 guarded reads,
634609 writes, 7049 index words, 122880 load checks. No full
physical top/fit, no new host authorization or physical addresses.
Banked candidate additionally exercised actual Chromium (not
only the instruction model harness): same native typed BASIC
copy/chooser/remount, three compiled guest programs and actual
Writer PDF/TXT/IMG downloads passed without JS errors or HTTP.

Full existing Tools/test_hack_rtl.py regression rerun after
overlay candidate (legacy unchanged): exit 0, 76 PASS summaries,
including 41155 CPU vectors (direct and held), 73769 memory
decoder checks, two CPU IRQ modes and both full IRQ top profiles,
video/sound/SDRAM logical paths. Explicit simulator warnings do
not represent Quartus timing or physical board acceptance.
Technical PDF rebuilt from the public 712e402 source: 276 pages,
306 bookmarks, 536 links, 102 vector diagrams, 12 figures, zero
diagram render errors. All pages rendered; pages 2–271 identical
at thumbnail scale to prior technical PDF; unchanged original
preface/danksagung text, six changed/new pages visually reviewed.

### SDK0.12 – exact linked functional guest, actual Chromium
Final candidate: common 24495, overlays 5589 + 3847, 32 gates,
54 redirected sites. Original flat SDK0.11 reproduced. APPS12.IMG
SHA256 3e9411ddf163797e0e002c9142a35ff2d8f0b761db538cf82d851249ed5b28fd.
Tests (all PASS): test_sdk12_desktop_history.cjs (native ring and
actual pointer launches), test_sdk12_writer_fonts.cjs (boot + three
fonts, exact bytes and paired source), test_sdk10_native_language.cjs
(22313112 model cycles), test_sdk06_editor_core.cjs (18957880),
test_sdk07_programs.cjs (17848883). Actual Chromium keyboard and mouse
test_sdk12_desktop_history_browser.py verified default mount, config
disable, history, three launch/close sequences, exact font data,
unchanged document/caret, A4 PDF, zero external requests or JS errors.
Glyph run merge: 97 cases / 1758 exact changed words, repeating mask
16→1 blits (12616→1653 instructions). Writer benchmark 52 samples,
53434279→38189985 guest instructions. Host raster matches 4×921600
pixels, observation 46.3→23.4 ms. SDK archive 115 members verified,
SHA256 6dca0064944a55fcf30bc36bc2f0830f54a790fdd93fcbd153786757743766ee.
Physical FPGA clock/fit, SD and actual printer not tested by this run.

M10-ROMBANK3: opt-in 3-page image, 21755 common, pages 5589/3847/2886,
41 gates/65 sites. Functional actual monitor including
128 forward fixups and interleaved BASIC/editor (373 bank changes);
all SDK0.12 native guest regressions passed. Actual Verilator 5.032
synchronous CPU/overlay: 340 BASIC cases, 12729894 clocks,
6364947 retires, 1381219 guarded reads/634609 writes, 7049 index words.
Monitor symbol suite: 183 commands, 25778 comparisons, 435850 retires,
59535 guarded writes, 375 selector writes. Hex suite: 140 commands,
23576 comparisons, 244828 retires, 36448 guarded writes, 409 selector
writes. All 3 RTL runs had 147456 load checks. Icarus 11 could not
elaborate original CPU enum/struct casts; used unmodified CPU with
Verilator instead. Physical full-top/Quartus timing remains open.

### SDK0.13 native arrays, strings and editor quick-test
Final three-page common 21755, pages 5589/4600/2886, 41 gates/65 sites;
APPS13.IMG SHA256 bf31bfb58ffbec21375a8196a69adad35ee00d4cc9eaebd1dba7517fc00738bc.
Red tests confirmed missing native DIM, string assignment, LEN class,
direct BASIC test action; green tests pass. DIM count aligned with
existing App BASIC count. 136 array/literal isolated programs,
197 string/array/literal isolated programs, 3414999 actual Hack
instructions for latter. Complete synchronous CPU+RTL overlay:
467 programs, 16919178 clocks, 8459589 retires, 1829254 guarded reads,
868773 writes, 7049 index words, 147456 load checks. Native actual
files ARRAY/STRINGS and bounds/undefined no-output failure; read-only
disk, prior font and directory cache unchanged, native editor and
monitor/ATX3 regressions all PASS. Browser tests actual Chromium: boot
automount, invalid path rejection, config disable, history, desktop,
three fonts, PDF download; direct typed Hello World in TEXT/GUI,
same source/caret and image after tests, undefined string atomic
error, cooperative cancellation and disabled non-BASIC profiles,
no external request or JS error. Missing and corrupt AFN1 file
status 9/71 retained prior font and document. Sidecar model exact
independent single-file Python image, 64-line native transcript,
atomic error and cancel. Setup loader 38 cases/904061 instructions;
App compiler 18 negative cases/58 native events/7893453 instructions,
batch compiler 7 tests, AtlasFS-copy exact oracle passed. Exact
SDK0.12 disk and instruction store preserved; flat SDK0.11 source
reproduced as build prerequisite. SDK0.13 archive 126 byte-checked
members SHA256 2c22612fb8d3ef849a175a3c536803e210f899006b86fdfb692881603c6d330e;
280-page systembook, 106 rendered diagrams and 15-page BASIC manual.
Physical FPGA, SD and printer not exercised.

M10-ROMBANK4 logical full-top probe: 624548 checks, 33606 retires,
2 genuine native timer IRQ entries/returns, 7 selector attempts.
Held loading, exact per-retire fetch across 3 pages, selector readback,
late echo mismatch, early release, live load rejection, legacy ROM
command isolation, noncommon IRQ trap, overlay-origin selector trap,
held recovery, Classic hold verified. Default Verilator full top
boot-hold 11 checks; IRQ 1005 checks / 3 entries and returns passed.
Physical memory-map validation 9 tests, full and native/wide project
static electrical/source/timing intent tests passed; QSF adds only
definition of existing overlay module to source list. No Quartus STA
or board access. Exact native text guest harness passed as below.

M10-ROMBANK4 exact SDK0.13 guest on logical full top with guarded
synthetic DDR, native 720p renderer and ordered read-only host sector
mailbox passed: 29465163 checks, 9333059 actual retirements, 79
selector writes, 332 common timer IRQs, 31 sectors, 315249 DDR reads/
10269 writes. Verified all 2003 AFN1 words; array return 55, string
return 7, bounds/undefined 10/4 and zero published outputs; cache and
font unchanged, monitor forward fixup exact. Separate invalid profile
selector collision test: 45 checks, never retires. Actual physical
transport/GUI integration, Quartus fit and timing remain open.

### M10-ROMBANK5 logical typed loader and actual readback SHA
- Independent hashlib SHA vectors: 15 messages, 108 blocks, 7145 checks,
  including padding boundaries, input perturbation during busy and reset.
- Real overlay store + typed transport: 3342943 checks, 557136 responses,
  245759 successful echoed words. All four extents, independent SHA
  over actual readback, bad consistent WRITE/CHECK data detected,
  wrong echo, early COMMIT/RUN, wrong addresses, duplicate/stale epochs,
  live write rejection, response stalls, lease loss mid-hash and at RUN
  acknowledgement, abort and board reset (volatile epoch).
- Real host client through Verilated actual logical top: 344084 requests;
  separate trusted SHA pin before any command; held default, explicit RUN;
  linked foreground signatures 101/202/303, 35000 retired instructions
  after release, 3 selector writes, native timer entry and return.
  Forged epoch, mutated echo and lost RUN acknowledgement each cause
  verified held/unpublished/drained lease revocation. An adapter that
  failed to revoke was detected as unconfirmed, not reported safe; a
  disconnected lease issues no new command.
- Exact SDK0.13 typed full native TEXT guest: 30766862 checks, 9506881
  retirements, 79 selectors, 332 IRQs, 31 sectors, 328509 guarded DDR
  reads/10269 writes. Device pin
  3c6d04f81ecdfd8c7c121d57e569f7ee8287bbb66791080f3d65e154234714a6.
  Actual independently pinned SHA and exact every word readback, legacy
  hold release cannot override ATO1 hold, protected synthetic DDR,
  exact AFN1/font/BASIC arrays & strings, atomic errors, monitor fixup,
  lease revoked at end. No physical access.
- Canonical map 9 tests and full/native/wide board project tests pass;
  default QSF deliberately excludes new unbound modules (no pin, timing
  or resource change). Physical Quartus fit/STA and real board untested.
- Separate exact SDK0.13 GUI/PSG typed-full-top profile:
  86457538 checks, 14511859 retirements, 3 selectors, 532 actual
  timer IRQs, 488641 protected synthetic DDR reads and 373232
  writes. Verified all 204960 RGB332 854x480 framebuffer words,
  159878 draw writes, 921600 actual 720p HDMI-path pixels, no
  underflow in the compared frame, 128 exact cursor tile words,
  pointer close returned TEXT; BEEP actual normal timer (not
  accelerated fixture), 400 oscillator half-period transitions
  at 25000 system-clock edges, 10833322 monitored audio clocks,
  signed +/-768 stereo and silent stop. First negative GUI
  run used the wrong text-mode font oracle (Liberation Mono Bold);
  actual SDK0.13 screenshot independently matched the FreeSans
  oracle exactly (0 differing pixels). Correct pinned FreeSans
  yields the exact RTL comparison; wrong font now rejected before
  compiling. No physical HDMI I2S, electrical timing or board.
- Regression: isolated four-page store 762205 checks/143 retires,
  linked logical full-top 624548 checks/33606 retires, invalid
  selector fixture 45, flat boot-hold 11 and IRQ 1005 checks.
  Standalone ATO1+SHA Verilator lint --Wall clean. No generic
  synthesized physical timing claim.

### M10-ROMBANK6 ATB1 logical relative narrow bridge
- Actual 32-bit register bridge + typed ATO1 + actual instruction store:
  complete explicit request staging and pinned actual readback,
  backpressure, incomplete/partial and duplicate submits, stale epochs,
  response reads and incorrect ACK cannot release CPU, exact ACK
  required, lease flush and reset. Direct regression counts below.
- Actual Python pinned host -> ATB1 relative register adapter -> test
  C++ subprocess -> actual native top: 1330486 reads, 1572941 writes,
  98308 acknowledgements. Genuine three-page bank signatures
  101/202/303 and timer IRQ entry/return. Deliberate mutated response
  identity detected before any ACK, lease revoked and held/unpublished.
- Relative bridge standalone --Wall lint clean; map 9 tests and
  full/native/wide source and pin/timing-intent static tests passed.
  No absolute Qsys address, external lease/CDC or physical work.
- Final enhanced direct regression: 4327928 checks, 131081 typed
  replies, 1312959 relative reads, 2097349 writes, 6820665 clocks;
  two complete 32768-word images checked against independent SHA.
  Lease loss while typed request was backpressured flushes pending
  request, and coincident loss with an otherwise exact RUN ACK
  suppresses ACK combinationally and never releases the CPU.

### SDK0.14 immutable BASIC slices and ASC
- Baseline exact native interpreter: expected syntax failure on LEFT$.
  New native test 273 programs, 4477386 actual Hack instruction steps
  and 4749 isolated words. Independent raw descriptor and decoded
  character oracle, random quotes, zero/invalid bounds, nested numeric
  expression, array reference, snapshots, failed assignment preserved,
  full source and atomic output verified.
- Exact partitioned SDK14 actual synchronous CPU+overlay RTL:
  543 test programs, 19116764 clocks, 9558382 retires,
  2064497 guarded reads/975914 writes, 7049 index words, 147456
  staged loader checks. Exact original SDK11 and SDK13 pinned ROM/disk
  reproduced. New three-page pin
  708547e9267f6a5ff798426ad46ccbb410b3d5b368bb5d1dcd0f1de34d91f055.
- Actual offline Chromium SDK14: native console SLICE.BAS result 65,
  resident highlighting of LEFT/RIGHT/MID/ASC stems, direct editor
  test exact transcript in TEXT and GUI, SLERR.BAS error 10 line 3
  without partial output; source/caret and image immutable.
  Previous Hello World direct action/cancel/disabled profiles and
  desktop/automount/history/Writer fonts/PDF regression all pass,
  no web/JS errors.
- Separate exact SDK0.14 logical native TEXT top through ATO1 with
  independently pinned actual image SHA, guarded synthetic DDR and
  sequenced read-only sectors: 35932799 checks, 11173529 retires,
  107 bank selections, 399 native timer IRQs, 39 sectors, 381549 DDR
  reads/10269 writes. Native font, all earlier ARRAY/STRINGS/error cases,
  SLICE.BAS result 65 and rendered Atlas/16/tla/65/5/"b", SLERR.BAS
  error 10 line 3 without partial output, third-page monitor, lease
  revocation. No actual FPGA, physical HPS or SD access.
- Packaged SDK0.14 offline PC ZIP 139 exact byte-checked members,
  extracted SHA256SUMS verification and actual Chromium slices/ASC
  regression on extracted entry point passed. Archive SHA256
  34bc2898a0b1af768312f7e722268a38626476c1920079192638033db8effa2b.
  BASIC manual 17 pages; technical book 289 pages, 111 rendered
  Mermaid diagrams, 320 bookmarks, 540 links; new pages visual
  inspection and all previous body text preserved. No new SOF/RBF.

### SDK0.15 native string conditions
- RED exact SDK14 rejects typed string comparison; GREEN 377 actual
  Hack programs/5979670 machine steps in 5276 isolated words.
  Independent Python lexicographic oracle 84 random pairs, all six
  operators, literal/variable, quote pairs and embedded operators,
  empty/prefix/case, IF/WHILE, mixed type and atomic errors.
- Exact partitioned SDK15 synchronous CPU+overlay RTL 647 programs,
  22249922 clocks, 11124961 retirements, 2409648 guarded reads/
  1140301 writes, 7049 index words, 147456 loader checks. Exact SDK14
  predecessor image and disk reproduced unchanged. New SHA
  e32419f14192efee0aa0c60cb2241cbf0f21d90750bb5bb7a9c2e0c5f516d789.
- Exact native logical top via ATO1 protected synthetic DDR:
  42388867 checks, 13256954 retires, 140 bank switches, 482
  IRQs, 47 read-only sectors, 447849 DDR reads/10269 writes.
  CMP.BAS result15 and CMPERR.BAS status2 line3; lease revoked.
  No physical FPGA/HPS/SD access.
- Actual Chromium command and direct TEXT/GUI editor string relations,
  syntax highlight and atomic errors passed; prior slices, Hello,
  cancel, history, automount, desktop app clicks, Writer fonts and
  PDF regressions passed.
- Extracted SDK0.15 archive: 151 byte-verified members, SHA256
  4c6579e07086e92f542712c563aca63fc460313f9c65af903f33b0b24a4afdd1;
  SHA256SUMS pass and Chromium comparison test on extracted HTML passes.
  BASIC handbook 18 pages, technical book 291 pages, 112 rendered
  diagrams, 321 bookmarks and 541 links; new pages visually inspected,
  previous body preserved. No new programming file.

### SDK0.16 cooperative native INPUT
- RED exact SDK15 Chromium reports syntax2 line2 with same source
  fixture, not suspension. Intermediate prompt flush deadlock found:
  console text shadow only published at idle; opt-in phase7/6 flush
  adds explicit published prompt barrier without changing ordinary PRINT.
- Isolated native 277 signed decimal fixtures/suspension/resume/cancel,
  171325 Hack steps; 377 preceding functional fixtures/5991188 steps.
  Actual isolated CPU RTL 60681 steps, 12967 reads/6931 writes.
- Exact synchronous linked CPU/overlay RTL 647 existing programs,
  22283554 clocks, 11141777 retires, 2410895 guarded reads/
  1140948 writes, 7049 index words, 147456 loader checks.
- Exact ROM SHA a7c0e9564a4f81e9a61fc79101f70863e71f2840dd267c06d699b6ca2407767b,
  final disk 096858fab50fbc178826cccb65f835f99f4cee37784b34c9249c7e5885c1129a.
- Actual Chromium console and editor direct TEXT/GUI input: retry,
  overflow, backspace, signed extrema, cancel and atomic errors. Native
  prompt/echo visible, PRINT only on success. No primary disk or source
  mutation; no web requests. Native INPUT syntax highlighting verified
  via resident text framebuffer, not CSS.
- Prior SDK0.15 ROM, APPS15.IMG, and browser HTML reproduced byte
  identical with INPUT opt-in disabled.
- Browser fast real key presses initially lost samples while native text
  was flushing. Add acknowledged key-code queue only for INPUT state;
  ROM and APPS16 disk remained byte identical.
- SDK12 desktop, automount/history, three click launches, Writer fonts
  and PDF regression passed on SDK16 candidate. Initial regression
  harness lacked standalone pinned font resources; rerun with exact
  prior font fixture passed. SDK13 Hello World/cancel/profiles and SDK14
  slices, SDK15 comparisons passed.
- Final exact full native TEXT top via ATO1 with final APPS16 image:
  82435934 checks, 26177461 retires, 38339 bank selections, 999 IRQs,
  72 read-only sectors, 858909 protected synthetic DDR reads/10269
  writes (boot/font only). Native visible INPUT retry on out-of-range
  and raw overflow, backspace, result42, precise cancel11 line2 and
  error8 line3, withheld PRINT absent, directory and AFN1 preserved,
  protected lease revoked. No actual FPGA/HPS/SD access.
- Actual Chromium rapid typed 20 and22, no lost keys; exact same
  ROM/disk. Native TEXT renderer keyword color and editor hidden/active
  input form verified. Earlier SDK13/14/15 direct tests and desktop/
  Writer regression passed. Warnings from standalone Verilator
  elaboration remain nonfatal; no physical Quartus fit claim.
- Final SDK0.16 offline PC ZIP 165 byte-verified members, SHA256
  0c8c54d91d8769990c5c5d3fc5b6555be2b2815365954042a14106db0c4315ff.
  Extracted SHA256SUMS pass; actual Chromium rapid keys, complete INPUT
  flow in console and editor, and configured keyword pass on extracted
  entry point. BASIC manual 19 pages; system book 293 pages, 113
  rendered diagrams, 322 bookmarks, 542 links; new pages visually
  inspected; previous body retained. No SOF/RBF.

### SDK0.17 optional literal INPUT labels
- RED exact SDK16 Chromium fixture syntax2 line1, isolated SDK16
  prefixed fixture syntax2 line2. GREEN literal parser descriptors,
  immutable source and quote/empty/length/loop/error cases 142787
  Hack steps, prior INPUT + 277 decimal fixtures/171519 steps,
  377 prior functional cases/5991188 steps.
- Actual isolated CPU RTL 96784 steps/20788 guarded reads/10965 writes.
  Exact synchronous linked 647-program regression 22283554 clocks,
  11141777 retires, 2410895 reads/1140948 writes, 7049 index words,
  147456 loader checks. Exact previous SDK16 ROM/disk/HTML reproduced.
- Actual Chromium custom prompt quote/retry/result42, direct editor
  TEXT and GUI, precise syntax error, source immutable. Exact image
  e58b245986e57356323aa1e93577ec9e921724c5558cdd3fafea6b9620d1c204,
  disk 4959a3fe68c9c3d129f5c2fc9f7b3d3af2e673a8bf5c6fe3f25b390ead856810.
- Final focused full native TEXT exact top via ATO1: 52732741
  checks, 16594300 retires, 29184 bank selections, 616 IRQs, 32
  read-only sectors, 553929 protected DDR reads/10269 writes.
  Native custom prompt quote/retry result42, malformed syntax2 line2
  with no Withheld, plain INPUT result42, preserved font/directory,
  third-bank monitor, drained and revoked lease. Focused new-feature
  suite; SDK16 previously ran full 82435934 checks. 647 exact linked
  regression and previous browser fast input, INPUT, string/slice,
  Hello/cancel/profiles, desktop/history and Writer fonts/PDF passed.
  Verilator elaboration warnings nonfatal; no actual hardware or fit.
- Final SDK0.17 PC ZIP 180 byte-verified members, SHA256
  44435edf1625e5df83e8434b31babe4bcc3bc078ec988d235a1bd179bc012e78.
  Extracted SHA256SUMS pass; actual Chromium custom prompt and
  rapid plain INPUT tests on extracted HTML passed. BASIC manual
  20 pages; system book 295 pages, 114 rendered diagrams,
  323 bookmarks, 543 links; changed pages visually inspected;
  prior book body preserved. No new SOF/RBF.

### SDK0.18 signed infix MOD
- RED exact SDK17 native syntax2 on PRINT 7 MOD 3. GREEN 152 new
  functional programs/965106 Hack steps; 377 prior/5991918 steps.
  Actual isolated CPU RTL 141284 steps, 31163 reads/15907 writes.
- Exact synchronous linked CPU/overlay RTL 799 programs, 24210832
  clocks, 12105416 retires, 2631625 reads/1256167 writes, 7049
  index words, 147456 load checks.
- Actual Chromium shell and direct TEXT/GUI test, configured
  syntax, precise signed results and zero-divisor atomic error,
  no source/disk mutation. Exact ROM
  bebbf8d6b162ec027ebb1bb9c84e7f3754de160bd18775f9d8ae8ee8fd069bc5
  and disk 5eb7addfd786d17c4ce782365759f0710c006f729a44d29563575234f2d12088.
- Final focused full native TEXT exact top via ATO1: 57899175
  checks, 18260949 retires, 29178 bank selections, 682 IRQs, 42
  read-only sectors, 606969 guarded synthetic DDR reads/10269
  writes. Exact MOD output staged, zero divisor status8 and
  withheld PRINT, prior label/plain INPUT, monitor, preserved
  AFN1/directory and revoked lease. Previous SDK17 ROM/disk/
  HTML reproduced byte-identically. Actual Chromium previous
  prompt/input, comparisons/slices, editor/desktop/history,
  automount and Writer fonts/PDF regression passed.
  Verilator warning tolerance; no physical Quartus fit claim.
- Final SDK0.18 PC ZIP 196 byte-verified members, SHA256
  114e4bca9b035d17003014eca79e1168c2ab6d71bff253f85a6b3253cd63a325.
  Extracted SHA256SUMS pass; actual Chromium MOD native shell and
  direct TEXT/GUI tests passed on extracted HTML. BASIC manual 21
  pages; system book 297 pages, 115 rendered diagrams, 324
  bookmarks, 544 links; new pages visually inspected, prior
  body preserved. No new SOF/RBF.

### SDK0.19 native text INPUT and immutable arena
- RED exact SDK18 actual Chromium and isolated native syntax2
  on INPUT A$. GREEN native 177180 steps, aliases/slices/compare,
  quotes, empty, exact capacity, prior INPUT 171909 and labels
  143185 steps; 529 previous cases/6960758 steps. Actual isolated
  CPU RTL 210163 steps/46385 guarded reads/23403 writes.
- Linked exact synchronous CPU/overlay 799 regressions,
  24221816 clocks, 12110908 retires, 2631759 guarded reads/
  1257815 writes, 7049 index words, 147456 loader checks.
- Actual Chromium shell and direct TEXT and GUI, overlong
  retry, quote/alias/slice/comparison and staged PRINT, empty
  input, capacity error6 and Escape error11, immutable editor/disk.
  Exact SDK18 ROM/disk/HTML reproduced. New exact image
  62b1a9414ae441d1791417ec03e28cca3877f5f5020da9e759fa0841a3aadccf,
  disk d79ee4a1169c1a947858f83ac1b27a2c3420098f65f7e0f3c8aa24ca9be7f60e.
- Exact focused native logical TEXT top via ATO1: 64356285 checks,
  20344308 retires, 40921 bank switches, 766 IRQs, 37 sectors,
  673269 DDR reads/10269 writes. Typed string input, alias/slice/
  compare and staged output, empty, cancel, numeric INPUT,
  third-page monitor, drained and revoked lease passed. No
  physical board test; full prior browser regression also passed.
- Final SDK0.19 PC ZIP 214 byte-verified members, SHA256
  89d876e5163bfc102cdee87a9ff8901708f3a693ca37c2dbf6a13d92b0638203.
  Extracted SHA256SUMS pass. BASIC manual 22 pages; book
  299 pages, 116 rendered diagrams, 325 bookmarks, 545 links;
  pages 1–296 unchanged in extracted text; prior final page
  retained with appended section. New pages visually reviewed.
  No new SOF/RBF.
  Extracted HTML actual Chromium string INPUT, TEXT/GUI and immutable disk passed.

### SDK0.20 candidate native VAL
- RED exact SDK19 native error4 on VAL(A$); GREEN 128 new
  functional programs / 918296 steps plus actual typed heap cases,
  previous 657 combined cases / 7881628 steps. Isolated actual
  CPU RTL 240963 steps/53080 reads/26681 writes.
- Linked exact CPU/overlay 927 programs, 26074454 clocks,
  13037227 retires, 2833950 guarded reads/1359473 writes,
  7049 index words, 147456 loader checks. Actual Chromium
  shell/direct TEXT/GUI VAL.BAS and VALERR.BAS, syntax
  highlighting, immutable editor/disk passed. SDK19 ROM/disk/
  HTML exact byte identity reproduced.
- Focused exact ATO1 native logical TEXT top: 30776062 checks,
  9510808 retires, 3175 bank switches, 332 IRQs, 27 sectors,
  328509 synthetic DDR reads/10269 writes. Typed heap conversion,
  source slice, atomic overflow and monitor, drained and revoked
  protected lease passed. No physical DE10-Nano test.
- Prior actual Chromium regression: SDK19 string INPUT, MOD,
  literal prompts, numeric INPUT/rapid keys/highlighting,
  string comparisons/slices, native editor BASIC action,
  desktop/history, automount and Writer font selection/PDF passed.
  Harness initial fixture names required APPS20.IMG and font
  fixture extraction; corrected invocations passed.
- Final PC ZIP 221 byte-verified members, SHA256
  3067bf3294d0be6631569eca03dd7184a9d6829ae84f2fc9a8391f53b87e51f7.
  Extracted SHA256SUMS pass; exact extracted HTML tested in
  Chromium and byte-identical after layout-only package rebuild.
  23-page BASIC manual, 300-page book, 117 diagrams, 326 bookmarks,
  545 links, pages 1–298 extracted text unchanged. New pages
  visually checked. No new SOF/RBF.

### SDK0.21 candidate native STR$
- RED SDK20 syntax2 on signed STR$; GREEN 131 new native
  programs/1530679 Hack steps, atomic exact-capacity snapshot.
  788 combined functional cases/9419285 steps; prior native
  numeric/string INPUT and prompt and typed VAL passed.
- Exact linked actual CPU/overlay RTL 1058 programs,
  29130830 clocks, 14565415 retires, 3170562 guarded reads/
  1525295 writes, 7049 index words, 147456 load checks.
  Isolated actual CPU RTL 388015 steps, 87031 reads, 41842 writes.
  Exact SDK20 ROM/disk/HTML byte identity restored with new
  capacity fixture STRCAP.BAS distinct from prior STRERR.BAS.
- Exact ATO1 native logical TEXT top: 26903996 checks, 8260964
  retirements, 31 bank switches, 282 IRQs, 27 sectors,
  288729 synthetic DDR reads/10269 writes. Native signed format
  with immutable aliases/staged output, composed VAL expression,
  capacity error and previous monitor, protected lease drained.
  Actual Chromium shell and direct TEXT/GUI tests passed with
  STR stem highlighted, '$' plain punctuation as existing
  LEFT$/RIGHT$; editor and disk unchanged.
- Prior actual Chromium regression: native VAL, string/numeric
  INPUT, literal prompts/rapid keys/highlighting, MOD, comparisons,
  slices, editor BASIC test, automount/history/desktop/Writer
  font menus and PDF all passed. Initial highlight assertion
  compared to '=' (same palette index), corrected to plain '$';
  STR stem confirmed configured. Original STRERR fixture retained.
- Final PC ZIP 228 byte-verified members, SHA256
  7f2e79a44423724a25522513bf95b0184f8dc20c09285cbc8332339ae17f4b74.
  Extracted SHA256SUMS pass and extracted HTML actual Chromium
  STR$ test passed. 24-page BASIC manual, 302-page book,
  118 diagrams, 327 bookmarks, 545 links, previous 300 pages
  unchanged in extracted text; new pages visually verified.
  No new SOF/RBF.

### SDK0.22 native string concatenation
- RED SDK21 syntax2, GREEN 105 native programs/1618944 steps,
  typed string INPUT aliases, quote pairs, 212-character slice/
  comparison, exact capacity and atomic failure. Combined 893
  actual Hack programs/11047911 steps; prior INPUT/VAL/STR pass.
- Exact synchronous linked CPU/overlay RTL 1163 programs,
  32377642 clocks, 16188821 retires, 3531596 guarded reads/
  1692860 writes, 7049 index words, 147456 loader checks.
  Isolated actual native CPU RTL 453082 steps, 102300 reads/
  48282 writes. Actual Chromium shell and direct TEXT/GUI,
  original editor/disk preserved. SDK21 ROM/disk/HTML byte-identical.
- Exact ATO1 native logical TEXT top: 34651525 checks,
  10760967 retirements, 8770 bank switches, 382 IRQs, 27 sectors,
  368289 synthetic DDR reads/10269 writes. Typed INPUT and STR
  composed with concatenation, exact staged pointers 5939,5951,
  5939; capacity error before allocation, monitor fixup and final
  lease revoke passed. No physical DE10-Nano test.
- Prior actual Chromium regression: native STR, VAL, text/numeric
  INPUT, prompt, MOD, comparisons, slices, editor BASIC test,
  rapid keys and highlight, desktop/history, Writer menus/PDF
  and automount all passed.
- Final PC ZIP 235 byte-verified members, SHA256
  ece5e63c455925450f19bf74a6f21c1c1aa4b7ed98700bb036d8aeb34a6cfe86.
  Extracted SHA256SUMS pass and extracted HTML browser concat
  test passed. 25-page BASIC manual, 304-page book, 119 diagrams,
  328 bookmarks, 545 links, previous 302 pages extracted text
  unchanged; new pages visually verified. No new SOF/RBF.

### M10-ROMBANK7 async relative ATB1
- RED missing wrapper test; direct initial ratio passes, added
  stopped-host reset fails on stale raw armed register; GREEN
  source-qualified armed/fault synchronization. Replaced periodic
  wait stimulus (reverse clock phase resonance) with one guaranteed
  target wait cycle per access. Back-to-back/partial/dual accesses,
  stable payload under stalls; malformed host payload and stale
  held strobes, fresh lease and exact destination RUN ACK revoke.
- Actual ATB1/ATO1/SHA/overlay two full one-page images per ratio,
  independent pin 41d961672c369507bed5c3db35ad6f455cc4c8dd3ad4919c17cb578d80f87e76.
  7/11 ns half-periods: 7238286 checks, 131079 typed replies,
  1063029 reads/2097300 writes at both host and target, 3160328
  stalls, 28443357 device cycles. 13/5 ns: 7221903 checks, 131079
  replies, 1054828 reads/2097300 writes each, 3152128 stalls,
  61466911 device cycles. Each full image correspondence exact.
  Standalone lint clean; no physical timing or actual HPS access.
  Full/native/wide project inventory unchanged, all tests passed.
- Previous unmodified direct ATB1 same-clock regression
  also passed 4327928 checks, 131081 replies, 1312959
  reads/2097349 writes, 6820665 cycles. New default generator
  exclusion verified all three relevant project tests byte-stable.
- Technical book 306 pages, 121 diagrams, 329 bookmarks and
  545 links, previous 304 pages extracted text unchanged.
  New diagrams and pages visually verified. No SDK ROM/disk
  change, SDK0.22 remains the latest PC test artifact.

### SDK0.23 expression relocation and CHR$
- RED SDK22 BASIC_EXPR bank1; GREEN moved 1322 words intact to
  common, 42 gates/66 redirects unchanged, page0/2 word counts
  unchanged. Pure relocation exact 1163 linked programs,
  32377642 clocks/16188821 retires identical. SDK22 ROM/disk/
  HTML reproduced byte-identically after final CHR patch.
- RED SDK22 CHR$(32) syntax2; GREEN 112 native cases /
  1260360 steps, 1005 combined / 12317681 Hack steps.
  Isolated actual native CPU RTL 482299 steps, 108587 reads/
  51184 writes. Exact linked common+CHR 1275 programs,
  34899990 clocks, 17449995 retires, 3799460 guarded reads/
  1825449 writes, 7049 index words, 147456 load checks.
  Actual Chromium shell and direct TEXT/GUI quote-pair handling,
  configured syntax and control rejection, original disk/editor intact.
- Pure expression relocation focused exact native TEXT top matched
  SDK22 34651525 checks, 10760967 retirements, 8770 switches,
  382 IRQs, 27 sectors, 368289 DDR reads/10269 writes.
- Final CHR and common expression ATO1 logical top 39806939
  checks, 12423559 retires, 8324 switches, 449 IRQs, 43 sectors,
  421329 synthetic DDR reads/10269 writes. CHR printable/quote,
  control rejection, native string INPUT/concat, monitor and
  drained typed lease revoke passed. Physical acceptance separate.
- Prior actual Chromium regression: native concat, STR, VAL, text/
  numeric INPUT, prompt, MOD, comparisons, slices, editor BASIC
  test, rapid keys and highlight, desktop/history, Writer
  menus/PDF and automount all passed.
- Final PC ZIP 244 byte-verified members, SHA256
  08cf2bb61e428837b217e7dd1b930216596e218c08de9ed7ef8bfb7a697f21eb.
  Extracted SHA256SUMS pass; actual extracted HTML browser CHR
  test passed, byte-identical after layout-only package rebuild.
  26-page BASIC manual, 308-page book, 123 diagrams, 332
  bookmarks, 545 links, previous 306 pages extracted text
  unchanged; new pages visually verified. No new SOF/RBF.

## SDK0.24 browser-host BASIC APP preview

- SDK23 immutable ROM pin
  bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa.
  Rebuilt SDK23 and SDK24 ROM, image and HTML independently,
  byte-identical to their respective release candidates. SDK24 image
  68f810b7cb131cab857d4b607464e7bf33eb6463f69852767148c9b6f444bf05.
- Independent Python/browser compiler differential: 148 byte-identical
  ATX3 outputs, 18 invalid source rejections. ATX3 copy validates
  profiles, entrypoints, opcodes and service IDs, exact original font
  and immutable image; duplicate and invalid name/code rejected.
- Direct actual Chromium APP preview of COUNTER: byte-for-byte
  exported ATX3, exact native text cells and RGB332 framebuffer
  against Python AppMachine; plus key, F1, mouse click, F1, Escape;
  cancellation/restart in main GUI editor, duplicate image rejection,
  TEXT-only ARITH, GUI-only GUIHELLO, invalid APPBAD. Original main
  editor/caret/image intact; no web/JS errors. Actual extracted
  release HTML also passed. All 13 prior Chromium native BASIC
  test scripts through SDK23 passed unchanged on Runtime 0.30.
- PC ZIP 253 members, SHA256
  58d5e552222d810484e45b6b56fec160b56316256031b586a9fa32078283e2a3.
  Extracted SHA256SUMS pass. Final layout-only rebuild changed
  documentation/checksums only; tested HTML and image byte-identical.
  Book 310 pages, 124 diagrams, 333 bookmarks, 545 links;
  first 307 pages text identical and existing page 308 retained
  before the appended section. 28-page BASIC manual, new pages
  visually checked. Personal preface approval unaffected.
- The first additional logical top test matched two GUI frames and
  three TEXT frames, including native key, F1 and mouse. The final
  assertion incorrectly expected file-dispatch scratch RAM9664 to
  clear after RUN. Native APP restoration instead clears RAM2805
  and RAM2785 (shell_atx3_text.asm); test corrected to require
  these actual lifecycle fields, unchanged directory and published
  shell. No change to product RTL or ROM.
- Final exact logical native top: PASS 58,691,331 checks,
  15,636,419 CPU retirements, 642 bank switches, 582 IRQs,
  28 actual file sectors, 537,796 synthetic DDR reads and
  434,979 writes. Both GUI frames (204,960 words each) and
  all three TEXT frames (3,604 cells each) matched independently.
  Actual key, F1 round trip, mouse/button, ROM lifecycle state,
  original directory, monitor fixups and typed lease revoke passed.
  Verilator 5.032; 650 ms simulated time. No physical board
  qualification or new SOF/RBF.

## M10-ROMBANK8 — source-only Platform Designer route

- Fresh restored SDK24 exact ROM pin
  bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa
  and APPS24
  68f810b7cb131cab857d4b607464e7bf33eb6463f69852767148c9b6f444bf05;
  regenerated release HTML and image byte-identical to SDK24 ZIP.
- The separate native pointer/DDR source preserves existing
  HPS configuration, old pipelined bridge, protected DDR and mailbox,
  and adds a direct LW relative 256-byte candidate outside the
  earlier bridge extent. All 24 CDC port roles/directions/widths
  audited against actual RTL; local Tcl parser stubs parsed the
  source. No Qsys vendor generation performed.
- Independent synthetic generated-output review: PASS good case
  including omitted default-zero waitrequestAllowance and 53 rejected
  defects: map/alias/units/port/clock/reset/source/QIP/HDL bindings.
  Actual earlier user-supplied R2 generated Standard 25.1 files
  separately verified read-only by the existing DDR reviewer and
  the new HPS wiring parser (36 native AXI nets and agent reset
  controller); this is old ABI1.0 generation, not new ATB1 evidence.
  Actual R2 uses uppercase HPS LW role names and h2f_rst_n; new
  fixture reflects observed style. No external files published.
- Prior HPS DDR/pointer source tests, generated extended/DDR
  metadata reviews (10 + 16 fixtures), pointer exact source/QIP
  review, DDR fit report (19), full (6), wide (9), native pointer
  (28) synthetic report tests remain green. Default full/wide/native
  QSF inventories unchanged; old logical top lint runs with its
  pre-existing width/comb warnings, no errors.
- Existing unchanged CDC standalone lint and exact two unrelated
  clock ratios re-run: 7,238,286 + 7,221,903 = 14,460,189 checks;
  131,079 replies per ratio; exact typed images, stage/readback,
  reset/session/held-access semantics and revoke; no physical proof.
- Deterministic portable source-only package: 37 members,
  SHA256 d135e7126cae31e666870650fb39aab48484680e1e82c43ad61de35cb7551d58.
  Extracted hashes checked, extracted reviewer rejects missing
  generated output, accepts synthetic expected schema, no overwrite.
  No SOF/RBF, no physical mapping or hardware permission.
- Actual prior R2 QIP review additionally passed 127 references,
  114 unique: the 13 vendor HPS sequencer pre-source pairs are
  intentional HPS_ISW_FILE and MISC_FILE references. A first
  all-duplicate prohibition was RED on this observed convention;
  corrected to permit only that bounded pair for vendor .pre.c,
  .pre.h, .pre.xml paths, still rejecting duplicate custom RTL
  and a third vendor reference. The portable package was rebuilt
  from the corrected verified source.
- Technical book regenerated from checked source: 313 pages,
  126 embedded diagrams, 335 bookmarks and 549 links; first
  309 prior pages text-identical and page 310 prior lines retained
  before the appended section. All four affected pages visually
  inspected; zero diagram rendering errors. Private preface
  approval unchanged.

## M10-ROMBANK8 exact SDK24 full native logical integration

PASS source-copy CDC (Verilog bytes from opt-in Qsys source),
relative ATB1 bridge and ATO1 through the actual banked Hack+
native top, pinned unchanged SDK24 ROM + APPS24. Synthetic host
clock half-period 7 ns/device 10 ns; no actual AXI/HPS hardware.
49,152 exact words staged/read back, real SHA verified; 98,308
typed replies, 897,073 reads / 1,572,928 writes exactly equal
on host and target, drained; no direct typed bypass. Legacy
release held until matching RUN ACK; actual guest boot/MOUNT/FONT,
three TEXT and two GUI raw frames independently compared, real key,
mouse/button, F1 round trip, shell restoration, unchanged directory,
monitor and spent lease rejection after revoke. 84,926,607 checks,
15,583,548 retires, 642 switches, 582 IRQs, 28 sectors,
856,038 synthetic DDR reads / 434,979 writes. Verilator 5.032.
No new physical generation, board, timing acceptance or programming.

## SDK0.25 — mutable APP strings, same native ROM

- RED previous APP compiler rejects the $ suffix at DIM. GREEN
  bounded APP strings in Python/JS (both emit existing ATX3);
  all 148 SDK24 APP programs byte-identical compared with the
  frozen old JS emitter. 41 new parity cases, 14 rejected sources.
  Copy/self-append, exact capacity and rollback, LEFT$ clamping,
  CHR$ printable bounds, empty ASC, dynamic widget length,
  numeric LEN/ASC identifiers retained, and shared divider/
  multiplier/formatter scratch interaction.
- 68 actual isolated native interpreter events, 4,610,932
  instructions with independent AppMachine state/frame oracle.
  Verilator actual CPU RTL 45 images / 68 events,
  5,597,102 retired instructions incl loads/trampolines. Earlier
  APP corpus regression 37 images / 58 events, 8,979,881
  retired instructions incl loads/trampolines.
- Exact SDK24 recovered ROM, disk and HTML reproduce byte-identically
  with frozen browser compiler. SDK25 final ROM
  bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa
  unchanged; APPS25 final
  42fde4ee06cbe603501806b11f41c4f6f8b1b327429c505f28ebd1d5c7155a9b.
  Independently rebuilt final SDK25 ROM/disk/HTML byte-identical.
- Actual Chromium on final candidate: TEXTIN.BAS from native editor,
  byte-identical ATX export and immutable IMG copy, real native
  TEXT cells and RGB332 framebuffer vs independent Python oracle,
  key, Backspace, F1 round trip, GUI clear button, movable caret
  at text end and fresh APP typed through native editor. Main
  editor/caret/image retained, no web or JS errors. Prior SDK24
  browser APP tests and all 14 SDK12–23 browser scripts passed.
- Initial TEXTIN full top with caret-at-start variant: PASS
  63,677,268 checks, 16,875,119 CPU retires, 1,365 switches,
  632 IRQs, 29 sectors, 578,805 synthetic DDR reads / 491,907 writes.
  Final caret-at-end candidate full guest test run separately.
- Final exact caret-at-end SDK25: PASS 63,677,573 logical native
  top checks, 16,875,214 CPU retires, 1,367 bank switches, 632 IRQs,
  29 sectors, 578,811 synthetic DDR reads / 491,907 writes. Full
  typed ROM SHA, native TEXT/GUI frames, Backspace, mouse,
  mode round trip, closure and directory retention verified.
  Additional browser diagnostic test: fresh invalid APP source
  reports source line in editor; original editor and disk unchanged.

### SDK26 candidate — native APP fault diagnostics
- Red: actual SDK25 native APP source typed in editor, bounded string
  overflow on KEY. Native response 68, VM status 6, APP lifecycle
  cleared; browser incorrectly displayed normal APP closure.
- Green: identical native ROM and disk, actual browser displays
  APP_MEMORY (6), original editor/disk untouched, explicit normal
  close after restarting the same source remains normal.
- SDK25 exact ROM/disk/HTML reproduced using frozen preview source;
  SDK26 candidate APPS25.IMG and ROM remain byte-identical.
- Existing SDK24 preview and SDK25 strings browser suites passed on
  Runtime 0.32 candidate. Dynamic START overflow also reports the
  real APP_MEMORY (6); normal close and immutable primary guest
  verified with real Chromium.
- SDK26 exact candidate rebuilt independently (ROM, disk, HTML
  byte-identical). Pinned SDK25 HTML differs only in the reviewed
  preview script and visible runtime label. 265-member archive and
  all checksums verified; extracted CLI demo ATX byte-identical.
  Technical book 315 pages, first 314 page texts unchanged;
  revised final page and manual page 32 visually checked.

### SDK27 — strict APP RIGHT$/MID$ and LINEEDIT
- Baseline compiler rejected RIGHT$(A$,2). Both current
  compilers now emit exactly identical bytecode for 66 valid
  programs, reject 7 invalid sources, and 190 pre-SDK27
  programs remain byte-identical to frozen SDK26. Earlier 148
  SDK24 legacy and SDK25 bounded string cases also pass.
- 150 isolated native events, 15,161,226 executed instructions,
  including exact 1024-character RIGHT$ and empty MID$ at 1025,
  aliases, negative/out-of-range inputs, capacity rollback,
  dynamic arithmetic sharing scratch locals, and native line editing.
  Real CPU RTL 66 images / 150 events, 17,900,003 retires with
  loader/trampolines. Only the large test fixture watchdog was
  explicitly expanded to 6M Hack instructions after the 2.5M
  small-fixture timeout; native VM instruction budget unchanged.
- SDK26 exact HTML/disk/ROM reproduced with frozen compiler;
  SDK27 exact HTML/disk/ROM independently rebuilt. Guest ROM
  byte-identical. APPS27.IMG SHA256
  076730a495f74a0aa12155520e12b9e7b65d8bf7464b3b1d5249b4bd891b9bfa.
  All 72 existing file resources byte-identical, only LINEEDIT.BAS
  and LINEEDIT.ATX added.
- Actual Chromium on SDK27 candidate: file-backed native editor,
  exact ATX export, raw TEXT and RGB332 framebuffer vs independent
  reference, arrows/middle insertion/Backspace/F1, immutable original
  editor and disk. SDK25 strings and SDK26 runtime-error browser
  regressions both passed. Full native system RTL PASS:
  79,837,282 logical checks, 20,598,365 CPU retires, 1,864 bank
  switches, 782 IRQs, 30 sectors, 700,955 DDR reads / 723,413
  writes; exact typed ROM SHA, native file-backed caret movement,
  insertion/Backspace, TEXT and GUI frames and full mode roundtrip,
  directory retention, closure, monitor and lease revoke.
- All 14 SDK12–23 actual browser regressions passed with SDK27.
  SDK12 initial test stopped after successful boot because the
  separate reference font fixture was absent; restored the exact
  earlier font files, rerun verified Writer/menu/history/desktop
  without external HTTP or JS errors. No product code change.
- Fresh CUT.BAS typed entirely through the actual native editor
  compiled RIGHT$/MID$ in the browser, produced exact native TEXT
  labels tla and 16, closed normally, retained source and disk.
- SDK27 273-member ZIP verified all checksums and pinned exact
  HTML/disk; extracted CLI LINEEDIT output 649 instructions
  byte-identical to packaged ATX. System book 316 pages,
  129 diagrams; first 315 pages text unchanged, new diagram
  visually reviewed. 33-page manual including current launch
  instructions and slice example visually checked on changed pages.

### SDK28 candidate — APP signed decimal STR$/VAL
- Red baseline rejected STR$(-32768) assignment. Both current
  APP compilers produce identical bytecode for 65 valid cases,
  reject five invalid sources, and 256 pre-SDK28 cases remain
  byte-identical to frozen SDK27. Earlier 148 frozen SDK24 and
  151 current browser-host references pass.
- 139 actual isolated native events, 11,403,923 instructions;
  real CPU RTL 65 images/139 events, 14,657,917 CPU retires
  including loader/trampolines. Signed minimum/maximum, canonical
  STR, strict VAL format/range, negative/positive/zero, leading
  zero and outer spaces, aliases, nested expression and rollback,
  existing VAL array and STR$ variable compatibility checked.
- Actual Chromium on candidate NUMFIELD file source/export,
  genuine native TEXT and RGB332 frames, Enter, button, Backspace,
  negative result, F1 round trip, immutable original editor/disk PASS.
  Full native system RTL PASS: 88,368,662 logical checks,
  22,257,633 CPU retires, 1,437 bank switches, 849 IRQs, 32
  sectors, 754,531 DDR reads / 893,047 writes. Exact typed ROM
  SHA, native file-backed decimal input and GUI calculation,
  TEXT/GUI roundtrip, closure, monitor, directory and lease revoke.
- SDK27 prior ROM/disk/HTML independently reproduced using frozen
  compiler, SDK28 exact ROM/disk/HTML independently reproduced.
  New APPS28.IMG SHA256
  954485aecb55eaabc8d972a90e4546d77d0fd87ca9dcede06ebeab200003441b.
  Candidate browser test separately verified empty VAL input
  returns native shell 68 / VM 6 with original source and disk
  retained, not an invented zero or normal closure.
- Restored the exact prior bundle and candidate source from the
  private checkpoint after cloud workspace renewal; rebuilt
  candidate matched the pre-renewal ROM, disk and HTML SHA256.
  Re-ran actual CPU RTL and browser tests with matching outcomes.
  All 14 SDK12–23 actual browser regressions pass on SDK28, including
  native BASIC interpreter, Writer, fonts, history and desktop.
- Added a consolidated APP 0.7 grammar/reference (types, syntax,
  event and widget contracts, limits, native/host distinction) to
  supplement the 34-page BASIC manual. Earlier system-book pages
  remain unchanged; new diagram and launch/reference pages checked.
- SDK25/26/27 actual browser regressions all passed after the
  workspace renewal: mutable strings, native runtime errors,
  native caret editing and fresh typed RIGHT/MID source. All 74
  old file resources are byte-identical; only NUMFIELD pair added.
- SDK28 final 282-member archive verified all checksums; extracted
  CLI NUMFIELD compile 962 instructions byte-identical to packaged
  ATX. Current 34-page manual, unified full APP grammar and 317-page
  system book (130 diagrams); first 316 page texts identical and
  final diagram/changed manual pages visually checked.

### SDK29 candidate — lexical APP conditions
- Baseline APP compiler rejected IF A$=B$ THEN. Now both
  compilers emit identical bytecode for 147 accepted programs
  and reject five invalid sources; 321 prior programs remain
  byte-identical to frozen SDK28.
- 312 native events, 23,429,375 actual instructions, including
  six relations, zero length/prefix/ASCII/case/doubled quotes,
  variable and literal operands, WHILE, 1024-character self
  compare within budget and dual-presentation app.
  Real CPU RTL 147 images/312 events, 29,442,253 retires incl
  load/trampoline; opt-in large fixture watchdog only.
- Actual Chromium on candidate MATCH.BAS: actual native editor,
  exact ATX export, native TEXT/RGB332 pixel oracle, Enter,
  Button, F1, positive/negative case-sensitive result,
  immutable main editor and disk. Full native system RTL PASS:
  87,106,651 logical checks, 21,854,196 CPU retires, 1,225 bank
  switches, 832 IRQs, 29 sectors, 740,199 DDR reads / 892,663
  writes; exact typed ROM SHA, native file-backed lexical input,
  TEXT/GUI match/mismatch frames, mode roundtrip, closure,
  directory, monitor and lease revoke.
- SDK28 exact ROM/disk/HTML reproduced using frozen compiler;
  SDK29 exact ROM/disk/HTML independently reproduced. Same ROM,
  APPS29.IMG SHA256
  9b93a8db4f03dd8a35326954a88398c72668c31fbbe2fdbbd5311f70748ccf51.
  All 76 previous file resources identical, only MATCH.BAS/ATX
  added. All 14 SDK12–23 actual browser regressions pass.
- SDK25/26/27/28 actual browser regressions pass on SDK29, including
  native string editing, error diagnostics, substring caret and
  signed number field. Browser-host test 148 frozen SDK24 and
  152 current Python reference programs, 18 invalid source cases.
- Fresh DECIDE.BAS typed entirely through the actual native editor
  and compiled as an APP with a literal lexical condition; the
  native TEXT frame exactly matches LT, primary source and disk
  retained after normal close.
- SDK29 final 291-member archive verified all checksums; extracted
  CLI MATCH compile 573 instructions byte-identical to packaged
  ATX. Current 35-page manual and APP 0.8 reference, 318-page
  technical book (131 diagrams); first 317 page texts identical.
  New diagram and changed manual pages visually checked.

### SDK30 — two-span APP string concatenation
Red baseline rejected A$=B$+C$. Python/browser emit identical
code for 70 accepted sources, reject 4 invalid, 468 old
programs byte-identical to frozen SDK29. Actual 156 native
events 18,328,796 instructions, including exact 1024-character
aliased suffix shift, overflow rollback and GREET both modes.
Actual Chromium native source/ATX, greeting, keyboard,
Backspace, F1, GUI clear, raw TEXT/RGB332 oracle and immutable
primary editor/disk passed. Final real CPU RTL PASS 70 images, 156 events,
21,590,597 retired instructions including loader/trampolines.
Full native system RTL PASS 75,409,747 checks, 19,351,774
CPU retires, 2,341 bank switches, 732 IRQs, 30 sectors,
660,519 DDR reads and 695,069 writes; exact guest ROM SHA unchanged.
Actual Chromium SDK25–29 regression tests also passed.
- SDK12–23 actual browser regression suite: all 14 cases pass
  against SDK30 candidate. Extracted SDK30 archive: 300 members,
  all SHA256SUMS pass; CLI GREET compile 662 instructions exactly
  equals packaged ATX. Actual extracted offline Chromium GREET
  test passes. Technical PDF 319 pages, 132 diagrams; first 317
  page texts exactly unchanged, new pages visually verified.
  BASIC manual 36 pages, new chapter inspected; physical fit open.

### SDK31 — APP signed remainder
Red SDK30 compiler rejects -32768 MOD -32768. Python/browser
emit identical bytecode for 97 accepted sources, reject 4;
540 frozen predecessor cases unchanged, including legacy MOD
identifier. Test vectors include positive/negative divisor,
-32768, signed wrap, nested expressions, mixed / and MOD,
left precedence, zero-divisor transactional rollback. 198
actual native events, 21,576,732 instructions. Real CPU RTL:
97 images, 198 events, 24,933,777 retired instructions including
loads/trampolines. Actual Chromium CYCLE native pixels and
keyboard/mouse/F1 match independent oracles. Exact SDK30 and
SDK31 builds reproduced from pinned original SDK11; same ROM.
Full native system RTL PASS 59,945,407 checks, 16,063,304
CPU retires, 1,898 bank switches, 599 IRQs, 31 sectors,
550,247 DDR reads / 431,679 writes, exact unchanged ROM SHA.
All 21 prior actual browser regressions SDK12–30 passed,
including earlier SDK24 native APP export and UI. Final CYCLE
browser test additionally types a fresh native REST.BAS and
exports an immutable MYCYCLE.ATX image copy. Startup smoke
confirms LOOPDEMO/NUMDEMO/JACK, MODE GRAPHICS/TEXT and immutable disk.
- SDK31 final 311-member archive: all extracted SHA256SUMS pass.
  Extracted CLI CYCLE compile 503 instructions exactly matches ATX.
  Both actual offline extracted browser tests (CYCLE and startup)
  passed. 37-page BASIC manual, 320-page technical book, 133
  diagrams; first 318 prior page texts identical and updated pages
  visually inspected. New concise test checklist and release-gate
  overview included in archive. No physical board access.

### M6n2d10a — bounded portable packet runner
- RED link missing runner implementation; GREEN 1,676 exact
  C bus/state assertions. ASan/UBSan passes with leak detection
  disabled (LeakSanitizer ptrace limitation; no dynamic allocation).
  Existing driver 8,770 checks PASS.
- Actual Icarus three-clock NIC full C co-simulation PASS:
  203,779 assertions, 69,340 relative reads, 26,546 writes,
  12 admin, one RX/FCS, 60 actual immutable TX snapshot bytes;
  5,253 runner steps and one uncertain final submit/ACK each.
  Existing explicit STOP-held-result, LOST, newer-session gates
  continue to pass. Icarus emits existing constant-select diagnostics.
  No physical network or HPS access; trusted lease is fixture-only.
- Final actual three-clock rerun after explicit fixture ownership
  generation transitions passed identical counts. Technical PDF
  321 pages/134 diagrams, first 319 prior page texts identical;
  changed pages 320/321 visually checked. SDK0.31 emulator archive
  remains unchanged; no new user programming file.

### M6n2d10b/c/d and M6n2d11a — C lane, frame and offline loopback
- Red failing links before implementation: lane service, RX frame,
  TX frame handoff, offline in-memory queue APIs absent. Final
  `Tools/test_atlas_ne2000_frame_services.py` PASS: 8,770 original
  driver, 1,676 packet runner, 3,832 lane, 670,533 RX, 1,100,211
  TX and 196,407 offline-loop exact C bus/state assertions.
  ASan/UBSan pass with leak detection disabled due existing sandbox
  ptrace restriction; fixed buffers, no dynamic allocation.
- `Tools/test_atlas_ne2000_frame_service_mutations.py`: all eight
  compile-successfully deliberate faults rejected (incorrect view
  consumption/key, omitted command rejection ACK, wrong RX LAST,
  fabricated early PRX, uncertain TX success, handoff before snapshot
  release, duplicate queue ticket, consume busy RX queue).
- Actual 3-clock NIC baseline C/RTL co-simulation with production
  lane service PASS 190,152 checks, 4,992 lane steps, 125 commands,
  62 validated views; actual RX path incl maximum filtered frame
  PASS 1,986,845 checks and 50,600 RX frame steps; complete RX/TX
  PASS 2,095,075 checks, 120 TX bytes, 2 definitive decisions.
- Actual offline loopback default PASS 2,280,163 assertions,
  800,824 reads, 307,886 writes, 12 admin, 2 RX/FCS frames and
  180 TX snapshot bytes. 52,636 RX frame steps (3 frames incl
  max filtered), 8,872 TX frame steps (3 decisions). Source guest
  RAM changed after snapshot; actual guest PTX/TXE/no descriptor;
  diagnostic TX-to-RX copied exact original bytes to real packet
  SRAM, verified 68-byte header/frame/FCS, IRQ. Existing STOP/LOST,
  exact retirement and strictly newer session retained. No raw I/O.
- Final **extended actual RTL/C stress** PASS 6,781,012 assertions,
  2,378,712 relative reads, 914,766 writes, 12 admin, 3 accepted
  RX/FCS frames (60-byte, 1514-byte and local loopback) and 1,694
  TX snapshot bytes (success/failure, 1514-byte and local loopback).
  101,264 RX frame steps, 4 frames including maximum filtered;
  81,620 TX handoff steps and 4 definitive local decisions. Exact
  maximum accepted guest ring header/data/FCS; maximum TX bytes
  immutable despite guest SRAM overwrite. Offline loopback exact
  RX SRAM/CRC and IRQ; existing held response STOP, LOST/newer
  session preserved. No actual ETH0 traffic or programming file.
- GCC 14.2 ARM hard-float cross build targets Cortex-A9 (`ELF32 ARM,
  EABI5`, `Tag_CPU_arch v7`, VFP argument registers), five production
  objects/ar archive and six statically linked offline test binaries.
  QEMU ARM user-mode 10.0.13 `-cpu cortex-a9` exactly repeats all
  native assertion counts. Reproducible `--cc ... --qemu-arm ...`
  runner. GCC `-fanalyzer` completed for all five production modules
  with no diagnostics. This is simulated ARM ABI verification, not
  actual HPS runtime, kernel or physical Ethernet access.
- Exact SDK0.31 ZIP (pin verified): additional actual offline
  Chromium editor profile test from extracted Runtime 0.37 passes
  BAS, Python, C, Jack, Hack ASM filename detection, keyword colors,
  native indentation (BASIC 2, other structured languages 4),
  outdent closing braces, F1 roundtrip. Modified C JSON keyword
  and indent-size=2 compile into ASE1/ASP1 resident resources in
  a new IMG, real editor recognizes both; originals immutable.
  No changes to the previously verified SDK0.31 package.
- Technical PDF 325 pages / 138 diagrams; first 320 prior page
  texts exactly identical, updated pages 321–325 visually checked.
  Personal preface approval remains separate; no physical access.

### M6n2d11b/c — opt-in tagged ordinary ingress and C provider guard
- RED missing gate/module/guard; GREEN actual packet adapter 218
  checks, 37 forwarded requests/36 consumed bus replies (one
  fenced), one packet/ACK. Ten distinct gate mutants rejected.
- Yosys 0.52 generic gate: 579 register bits, 94 cells, no RAM;
  flattened real full NIC baseline 9186 FF bits/3514 cells, tagged
  9637/3601; identical seven generic memories (four packet SRAMs,
  three small register arrays). No latch, SCC or undriven nets.
  No FPGA fit or physical CDC evidence.
- C bus guard 195 exact authority/provider checks, eight mutants
  rejected, ASan/UBSan pass (leak detection disabled due sandbox),
  GCC static analyzer clean. Expanded ARMv7/Cortex-A9 hard-float
  seven-fixture static QEMU suite matches native counts, guard 195.
- Actual tagged C provider/three-clock NIC PASS 8,295 checks,
  118 exact transfers and 240 coherent fixture observations:
  actual accept then lease replacement; old guard returns UNCERTAIN
  and refuses further access; new exact grant captures and retires
  retained reply, two real packets/two ACKs, no replay. Authority
  supplier is controlled fixture only; no physical HPS provider.
- Tagged default full frame path PASS 2,280,179 checks, 800,824
  reads, 307,886 writes, 12 admin, 2 RX/FCS frames, 180 TX bytes,
  exact offline loopback. Explicit stale-request and wrong-reader
  probes before and after replacement. Final tagged stress PASS 6,781,028 checks,
  2,378,712 reads, 914,766 writes, 12 admin, three RX/FCS frames,
  1,694 TX snapshot bytes, 101,264 RX steps/four frames including
  max filtered, 81,620 TX steps/four definitive decisions. Maximum
  real RX ring/FCS, maximum immutable TX snapshot, and exact
  offline loopback. Unchanged default PASS 2,280,163 checks with
  identical read/write/frame counters to earlier baseline. No
  HPS/ETH0 or physical programming access.

### SDK0.32 — APP ASCII case conversion
- RED unsupported UCASE$/LCASE$; initial 1024-character conversion
  exposed the event budget. Replaced dual signed comparisons with
  one exact unsigned alphabet range test; GREEN maximum strings.
- Python/JS 638 prior compiler cases byte-identical; 94 accepted
  including demo and max string, 5 rejected. 206 independent native
  event comparisons incl complete ASCII range, alias/empty strings,
  capacity rollback and two 1024-character operations. 41,223,984
  interpreter CPU instructions; actual RTL 94 images / 206 events
  and 45,882,392 retired instructions including loads/trampolines.
- Frozen SDK24 compiler 148 identical old programs; current browser
  APP compiler 155 valid reference programs, 18 invalid rejected.
- Actual Chromium candidate plus extracted preview: keyboard and
  widget events, TEXT/RGB332 oracle, F1 roundtrip, fresh typed APP,
  exact ATX and IMG copy export, untouched primary editor/disk.
  Startup previously shipped LOOPDEMO/NUMDEMO/JACK and MODE
  GRAPHICS/TEXT also passed on extracted Runtime 0.38.
- APPS32.IMG adds CASECHK.BAS and CASECHK.ATX only; all 82 prior
  resources byte-identical; unchanged instruction ROM. Technical
  book 329 pages, 141 diagrams, first 327 page texts exactly unchanged;
  pages 328–329 visually inspected. BASIC handbook 38 pages.
- Final native system RTL PASS 87,061,273 checks, 22,077,916 CPU
  retires, 1,500 bank switches, 849 IRQs, 34 sectors, 741,885 DDR
  reads and 893,525 writes. Real native file-backed CASECHK TEXT
  and GUI frames match the independent oracle; no physical access.

### M10-ROMBANK8-R2 — portable source generation/evidence runner
- RED runner missing from extracted package. GREEN actual portable
  script with synthetic generator fixtures and real structural
  reviewer: preflight no generation, exact argv, positive/negative
  review, generator exit 17 with result ZIP, source hash mutation
  before or during generation, symlinked IP and generated output
  rejection, existing ZIP preserved, collect-only, exact archive hashes.
- Reviewer runs on exact private source/generated snapshot; result
  contains only allowlisted profile metadata, synthesis, report/log
  and hash manifest. No programming file or unrelated local file.
- Original extracted source-only review regression passed; deterministic
  source kit 38 members. Actual vendor generation has not occurred.

### M6n2d12a — retained h_clk service authority
- RED missing allocator; GREEN actual tagged gate/packet adapter
  223 checks, 33 accesses and 32 replies (one fenced), one actual
  retained packet and ACK under replacement. 13 semantic mutants
  rejected (identity, arm, settle, monotonic token, max, fault/fence).
- Independent randomized transaction model 6,000 cycles/24,000
  exact pre/post observations, 241 allocations, 210 revocations,
  261 sticky faults; only external ports compared.
- Generic Yosys: standalone 325 FF bits/64 cells/no RAM, flattened
  tagged 9,637/3,601 vs managed 9,962/3,665. Exact seven memory
  shapes incl four packet SRAM; no latch, SCC or undriven net.
- Actual managed C/three-clock NIC provider 8,297 checks, 118
  transfers/240 observations; generated lease1 -> lease2 after
  true accepted SUBMIT, refused old guard, exact retained ACK,
  no replay. Previous tagged provider 8,295; untagged full default
  2,280,163 checks with earlier exact counters.
- Final managed extended full stress PASS 6,781,028 checks, 2,378,712
  relative reads, 914,766 writes, 12 admin, three RX/FCS frames,
  1,694 TX snapshot bytes, 101,264 RX steps/four frames including
  max filtered, 81,620 TX steps/four definitive decisions. Maximum
  1514-byte actual RX and immutable TX, exact offline loopback,
  STOP/LOST/strictly newer session retained. No physical access.

### M6n2d12b — coherent protected observation
- RED missing view and C observer; GREEN 238 actual view/allocator
  checks, 56 requests / 55 replies (one fenced), 12 RTL mutations
  rejected. A->B->A cannot resurrect an invalidated snapshot.
- Portable C 770 checks, 10 mutants, every fail/refusal/uncertain
  word/command position, reentry, impossible status and zero IDs.
  ASan/UBSan and GCC analyzer clean; static ARMv7 Cortex-A9 hard
  float QEMU passes all 770 checks.
- Yosys standalone 229 FF bits / 91 cells/no RAM; flattened managed
  9,962/3,665 vs observed 10,191/3,757, all seven memories unchanged,
  no latch/SCC/undriven nets.
- Actual observed NIC and C guard 6,875 assertions, 104 packet
  transfers, 215 observations, 1,936 protected observer words,
  actual accepted SUBMIT/fresh exact ACK without replay; source
  replacement during observation invalidates view, new lease3 exact.
  Prior managed provider 8,297, default untagged full 2,280,163.
- Actual guarded full RX attempt under established 16,384-cycle
  fixture timeout: code10, reason0, commit false, zero accepted
  bytes/IRQ/ring advance, exact terminal retirement. 101,219 total
  assertions, 1,786 transfers, 3,580 observations, 32,221 observer
  words. No hardware deadline altered, no false PRX. This is a useful
  performance counterexample; further bulk/FIFO path needed.
- Explicit diagnostic 262,144-clock relaxed fixture, full fresh
  observations: 1,661,866 assertions, 1,527 frame steps, 29,626
  transfers, 59,260 observations, 533,341 observer words including
  startup; actual RX SRAM/FCS/IRQ, max source idle 98,738 clocks.
- M6n2d12c retained one-lease monitor 969 checks, ten mutants,
  ASan/UBSan and ARMv7 QEMU pass. Actual guarded RX in original
  16,384-clock fixture: 1,527 steps, 59,054 observer words in frame,
  max source idle 15,589 clocks; 6.33 times shorter, exact SRAM,
  FCS, IRQ. Actual invalid status/release and fresh lease4; no stale
  access. Default 4,096-clock RTL unchanged, not throughput or physical
  qualification.
- Same retained monitor and actual guarded TX: immutable 60-byte
  snapshot despite guest SRAM overwrite, 2,217 frame steps, 85,724
  observer words, one definitive local PTX/IRQ, subsequent exact
  invalid release and fresh lease4. Combined guarded RX/TX provider
  test PASS 1,748,311 checks, 72,488 ordinary transfers, 144,986
  observations. No wire access. Separate diagnostic fixture at the
  default numerical budget 4,096 gives exact safe TIMEOUT, zero bytes,
  no commit/IRQ, 47,401 assertions; no production RTL change.
- Actual observed-wrapper extended direct frame-path stress PASS
  6,781,028 checks, 2,378,712 reads, 914,766 writes, 12 admin,
  three RX/FCS frames, 1,694 TX bytes; max 1514 RX/TX and exact
  offline loopback. This extended regression uses the pre-existing
  relative exchange path (not monitor per-word observation).

### M6n2d13a — pre-effect RX block stage
- RED missing stage; GREEN 3,432 assertions, 855 accepted operations,
  854 consumed replies (one fenced); 11 semantic mutants rejected.
  All byte-enable residues, minimum/maximum frames 60/61/63/1514,
  exact 379 word snapshot and masked unused bytes; no holes, early
  seal, overwrite, stale request/read or partial upload exposure.
- Initial muxed RAM read inferred asynchronous; corrected independent
  registered read port. Generic Yosys 0.52 one memory 379x32 with one
  clocked read/write, no latch/SCC/undriven nets. No FPGA fit.
- Standalone local stage only, never actual RX descriptor/packet/ETH0.

### M6n2d13b — actual RX-only bulk handoff
- RED missing wrapper; GREEN 177,375 directed checks, 6 complete SRAM
  scans, independent zlib frame/FCS oracle 60/61/63/1514 bytes.
  8 BEGIN, 1,824 actual accepted bytes, 6 COMMIT and 6 ACK. Wrong
  launch/terminal full tags, outstanding reply, premature seal,
  wrong length, replay, actual DMA claim timeout without PRX,
  six-byte/precommit and postcommit revoke.
- 16 deliberate control/binding/data mutations rejected. Default
  4096-clock source and claim deadlines unchanged; max local accepted
  source beat gap 3 clocks, maximum observed launch-terminal 9,877
  clocks including actual max packet writer (not wire throughput).
- Generic Yosys flattened composition had expected 379x32 clocked
  read/write word RAM and retained actual RX memories, no SCC/latch/
  undriven nets. Regression stage 3,432 checks/11 mutants and actual
  original RX frontend 199,604 checks/6 mutants PASS. Existing
  Icarus constant-select sensitivity notices in unchanged rx_plan.
  No physical FPGA fit/HPS/ETH0 test.

### M6n2d13c — combined local guarded RX/TX
- RED missing opt-in configuration; GREEN 287,202 actual RTL checks,
  10 complete 16 KiB SRAM scans, 13 RX BEGIN/2,124 bytes/11 COMMIT/
  10 ACK, 1,634 immutable TX bytes. 59 RX bytes overlapped a real TX
  SRAM copy, TX completion waited 327 clocks through real RX writer;
  same-edge independent terminal ACK/completion. Both real owners
  retained on revoke; wrong admin ticket and stale reader/tag/ticket
  rejected, old TX locally cancelled, peer proof before reopen.
- 16 combined deliberate mutations; unchanged standalone RX-only
  behavior 177,376 checks/6 scans/16 mutations. Original actual
  host full frontend 180,621 checks/6 scans/6 mutations PASS.
- Generic Yosys both modes differential underlying memory shapes
  exact plus one synchronous 379x32 RX word RAM, no SCC/latch/
  undriven nets. Existing constant-select Icarus notices in rx_plan.
  No physical FPGA fit/HPS/ETH0; no new default hardware profile.

### M6n2d13d — actual local TX word extraction
- RED missing word adapter, then missing combined wrapper. GREEN
  109,060 checks, 3 exact full guest SRAM scans, 486 return words
  /1,938 bytes and 1,946 actual guard byte requests (8 canceled).
  8 actual RELEASE/COMPLETE, 60/61/63/1514-byte frames all masks,
  immutable source despite rewrite, exact source/reader/ticket,
  early release/complete, wrong order, STOP, lease revoke and
  real admin drain; 327-clock actual RX writer contention, real
  PRX/PTX/TXE. Maximum observed word return 12 local clocks.
- Corrupt actual returned byte index fixture: 49,453 checks/1
  full SRAM comparison, no bad-byte consume or fabricated result.
  18 functional mutants rejected. First flattened synthesis caught
  one combinational SCC; registered progress offer evidence fixed
  feedback. One structural reintroduction mutant rejected.
- Generic adapter 313 FF bits and zero memory; full combined
  delta 313 FF bits, unchanged previous memory shapes, no SCC/latch/
  undriven after fix. Prior combined RX/byte TX 287,203 checks,
  17 mutants incl extra drain, RX-only 177,376 tests/16 mutants.
  Existing constant-select Icarus notices in rx_plan. No physical
  vendor fit, HPS mapping or ETH0.

### M6n2d14a — actual RX stage across two clocks
- RED missing protected bridge; GREEN 19,265 actual stage assertions
  across six half-clock ratios, 4,764 host accepts/4,746 visible
  replies, 4,734 actual stage accepts/4,728 stage replies. Full
  1514 snapshot every word, exact final mask, source/dest/reader
  full tags, stopped clocks, stop admission only, delayed old
  reply same-grant revival, pre/postaccept revoke and late reply
  distinction, coordinated isolated reset. Corrupted echo 18 checks.
- 21 deliberate functional mutants, 3 structural raw crossing
  mutants rejected. Generic 1,833 FF bits, exact 315/302 bundled
  launch/capture bits, four control and four reset-release chains,
  no other raw crossing/undriven/latch/RAM/SCC. Original mailbox
  regression 40,770 checks, 1,554 transactions/12 functional+3
  structural mutants. No actual NIC or physical fit/HPS/ETH0.

### M6n2d14b — actual combined NIC protected stage CDC
- RED missing wrapper; GREEN 742,038 checks, 24 full 16 KiB
  SRAM scans across six independent clock ratios. 9,840 accepted
  RX bytes, 18 COMMIT/12 ACK. Full 1514-byte FCS/wrap, exact
  60-byte frames, held reply with halted host denies launch,
  stop during START, high grant mismatch and quarantined source,
  stale peer proof. Six-byte precommit loss no PRX; actual
  accepted writer and TX ticket retained on transport loss,
  explicit local old TX abort; real PRX/TXE, fresh session no replay.
- Startup asymmetric reset release fixed by independent registered
  idle proof. 13 functional and 4 structural mutants rejected.
  Generic 4,441 FF bits; 315/302/193 exact bundled capture bits,
  seven controls, six reset-release names, identical underlying
  memory shapes, no other raw crossing/undriven/SCC/latch.
- Candidate Tcl mock 7 first-stage cuts, 3 complete bundle budgets
  (810 bits), 9 bad endpoint/clock cases rejected before any cuts.
  Existing constant-select Icarus notices in rx_plan. No actual
  Quartus/TimeQuest, physical timing, HPS/ETH0, launch/TX CDC.

### M6n2d14c — actual RX launch and terminal over separate CDC
- RED missing protected launch bridge; GREEN 1,040,733 checks
  across six ratios and 36 full guest SRAM scans. 10,884 accepted
  RX bytes, 42 scheduler launches/36 real COMMIT/24 actual ACK,
  54 visible control responses. Exact max FCS/wrap, 60-byte frames,
  high source/destination/reader tags, premature launch with
  staging unstopped no accept, genuine local preflight error,
  sticky source loss, destination after acceptance status3,
  historical terminal after later remote revoke, transport loss
  leaves actual writer/PRX, fresh no replay. Ctrl stop only admission.
- Actual corrupt terminal frame 49,272 checks/no false ACK; actual
  corrupted reply echo 49,878 checks/no false visible result.
  21 functional and three structural mutants rejected.
- Generic isolated 1,659 FF bits, 267/276 exact bundled registers,
  four control and four reset-release chains, no other raw crossing,
  memory/undriven/SCC/latch. Existing rx_plan Icarus notices.
  Full production lifecycle binding, TX CDC, physical HPS/ETH0
  and vendor timing still not qualified.

### M6n2d14d — actual remote RX lifecycle
- RED missing integrated top; GREEN 1,121,677 checks/24 full
  SRAM scans six ratios, 10,164 actual bytes, 24 launches and
  COMMIT/12 actual ACK, 24 visible results. Max FCS/wrap, real
  60-byte RX, control stop during START, held old actual result
  blocks fresh session after actual NIC/TX admin drain. Genuine
  raw peer withdrawal required (not synthesized by gate).
  Destination revoke status3 retains true PRX and old reply;
  shared transport reset preserves actual commit, halted host
  delays both up/idle proofs, fresh actual session no replay.
- 10 functional and 4 structural mutants rejected. Generic
  6,115 FF bits, 315/302/193/267/276 exact bundles, 14 controls,
  12 reset names, unchanged underlying memory shapes, no other
  crossing/undriven/SCC/latch. Prior actual stage frontend
  regression 742,038 checks/24 scans/13 functional/4 structural.
- Mock Tcl candidate 14 scalar first-stage cuts, 5 complete
  bundled budgets (1,353 bits), nine invalid endpoint/clock cases
  rejected before any cuts. No TimeQuest execution, PHY, HPS
  privilege/physical register access or actual FPGA fit. Existing
  rx_plan Icarus notices. TX word CDC remains local.
- Prior isolated actual launch CDC regression after optional lifecycle
  gate default change: 1,040,733 checks /36 SRAM scans, both corrupt
  metadata fixtures 49,272/49,878 checks and generic 1,659 FF bits
  exact shape PASS; default control-drain behavior remains unchanged.

### M6n2d14e — actual protected TX word CDC (offline)
- `python3 Tools/test_ne2000_bulk_tx_cdc.py --iverilog-root <root> --yosys <yosys> --mutations`: PASS, 766,608 assertions in six independent half-clock ratios 5/7,7/5,3/19,17/3,5/5,11/13; 24 full 16 KiB SRAM comparisons, 2,916 delivered words, 11,628 delivered bytes, 48 real releases, 42 completions; actual 60/61/63/1514-byte frames, exact little-endian residue masks and immutable contents.
- Actual RX writer backpressured completion 316–324 destination clocks. Real failure gives TXE, true success PTX, simultaneous PRX/PTX W1C remains independent. No transmitted wire claim.
- Wrong independent source, reader and destination high tags; no-accept vs actual take lost; revoke after take but before launch masks payload; historical accepted release/complete is retained across intervening destination revoke. Old source quarantine, stopped host retains terminal, transport reset does not retire actual ticket; true local cancel required.
- Malformed actual word index 49,345 checks, corrupted echo 49,370 checks, one full SRAM comparison each; no unverified word take/terminal. All 21 intentional functional defects rejected.
- Generic synthesis: 2,003 FF bits; all 268/386 launch/capture bits direct and exact, four independent control and four reset-release chains, no other raw foreign domain dependencies, no RAM/latches/SCC. All three raw-crossing structural faults rejected. Not vendor timing evidence.
- Prior actual local packer regression PASS 109,060 checks/3 scans/1,938 bytes, actual malformed byte binding 49,453 checks/1 scan; 18 functional +1 structural mutant rejected, exact unchanged memory profile. Prior generic CDC mailbox regression PASS 40,770 checks /1,554 complete transactions, 12 functional +3 structural defects rejected.
- Book structure PASS 362 anchors, 441 local links, 152 diagrams; rendered 341 pages, all prior 339 page texts normalized identical. Inspected last two pages visually; existing renderer's pre-existing TeX fallback warning unrelated to this addition, render metadata errors empty.

### M6n2d14f — actual remote duplex integration (offline)
- `python3 Tools/test_ne2000_bulk_remote_frontend.py --iverilog-root <root> --yosys <yosys> --mutations`: six ratios 5/7,7/5,3/19,17/3,5/5,11/13; 2,628,473 assertions, 42 complete 16 KiB SRAM scans, 10,884 actual RX source bytes, 36 actual RX launches/commits, 18 ACKs, 30 visible RX replies. TX delivered 2,466 words / 9,828 bytes, 18 actual releases/completions. Actual 61/63/1514-byte frames checked, plus canceled held 60-byte snapshot.
- Independent RX-stage and TX word transactions outstanding together for 126–1,216 simulated host clocks; actual writer backpressured accepted TX completion for 316–324 destination clocks. Actual PRX/PTX/TXE and independent W1C. No real wire transmission claim.
- STOP during TX START must await real rising/falling ACK; RX/control stop independence; held actual TX terminal after NIC owner gone blocks new open even with both RX proofs complete and host halted. A prior high peer proof cannot become fresh merely due to transport drain. Common coordinated reset masks three transport lanes without retiring actual RX writer and TX ticket; explicit admin cancel and true peer withdrawal/reassertion required.
- Generic flattened synthesis 8,133 FF bits, 2,007 direct bundled bits, 21 independent control chains and 18 named reset-release pairs; same actual RAM shapes, no latch/SCC/foreign raw domain path.
- Candidate Tcl `Hardware/ne2000_cdc_fit/atlas_ne2000_bulk_remote_candidate.tcl` mock PASS 21 exact scalar first-stage false paths and seven complete receive-clock max/min/skew budgets. Twelve invalid selections rejected before applying any exception (including missing TX bundle/reset and wrong TX clock). Not actual TimeQuest/STA.
- All 10 functional and four structural mutants rejected, including TX-only drain bypass, synthetic peer proof, lost run/ack/idle or coordinated reset, raw foreign drain and first-stage fanout defects.
- Default dual RX regression PASS 1,121,677 assertions / 24 SRAM scans, all 10 functional + four structural defects rejected; unchanged 6,115 FF bits and 1,353 bundled bits.
- Book structure PASS 363 anchors, 441 local links, 153 diagrams; 342 pages, prior 340 normalized page texts identical. Last two pages visually inspected; render metadata errors empty.

### M6n2d15a — protected trusted grant handoff (offline)
- `python3 Tools/test_ne2000_grant_handoff.py --iverilog-root <root> --yosys <yosys> --mutations` PASS 6,497 assertions across six clock ratios 5/7,7/5,3/19,17/3,5/5,11/13; 24 actual destination grants and 24 source admissions, real retained allocator per fixture. Both stopped-clock startup cases, genuine independent peer low/high and quiescence, revoke before prepare ACK and echo check, committed but locally unqualified grant, same-source temporary identity change, exact historical reader without new-request permission, old-floor retention through shared transport reset and sticky destination provisioning lifetime fault.
- Corrupt prepared high lease, high session and return echo fixtures 157/157/150 checks; no corrupt commit; independent destination stale floor rejects subsequent locally plausible grant. Valid next lease after bad return echo can activate. All 19 functional and six structural mutants rejected.
- Generic synthesis 930 FF bits, 192/192 direct preparation/echo capture bits, seven source-registered two-stage control crossings, two reset-release pairs; no other raw foreign domain dependencies, RAM, latch or SCC.
- Mock candidate `Hardware/ne2000_cdc_fit/atlas_ne2000_grant_candidate.tcl` seven exact scalar first-stage cuts and two complete receiver-clock budgets, nine invalid selections rejected before applying any exception. Not vendor TimeQuest/STA.
- Original actual source allocator/adapter PASS 223 assertions, 33 accesses, 32 replies, 1 packet/ACK; 13 functional mutations rejected and generic synthesis. Independent randomized allocator model 6,000 cycles, 24,000 exact observations, 241 allocations, 210 revocations, 261 sticky faults. Actual remote NIC grant integration remains a separate step.
- Book structure PASS 364 anchors, 441 local links, 154 diagrams; 343 pages and prior 341 normalized page texts identical. Last two pages visually checked, render metadata errors empty.

### Atlas BASIC beginner volume and system-book separation
- 16 complete source examples checked against the verbatim printed
  code: ten native programs / 163,231 Hack instructions, five APPs
  / 13 native events / 581,444 Hack instructions with byte-identical
  Python and browser compiler output, one legacy ATX2 reference
  example (OSVERSION=1, ABI=256, capabilities=1, EXIT=0).
  Native numeric INPUT resume, bounds/overflow, lexically exact
  output, division-zero withheld output, APP fault rollback, TEXT/
  GUI switching, native event and widget queries exercised.
- Exact SDK32 archive SHA256 verified, Runtime 0.38 opened in
  offline Chromium; NEW WELT.BAS and actual guest keyboard entry,
  BASIC testen produced Hello World / BASIC OK 0. Actual GUI
  counter preview, immutable primary document/disk and no HTTP
  requests or JS errors verified. Three actual screenshot crops
  embedded in lessons; no hardware or new runtime build claim.
- Source separation preserves transferred language-development
  chapters, retains common system/ABI and 20 numbered system
  chapters, no BASIC program listings in the system handbook.
  Personal foreword and acknowledgements unchanged.
- Final PDF regeneration and inspection: BASIC volume 104 pages,
  115 bookmarks, 39 rendered diagrams; system volume 292 pages,
  328 bookmarks, 124 rendered diagrams. All pages visually inspected
  in contact sheets, selected lessons at reading scale; internal PDF
  destinations valid, no blank pages and no render errors.

### M6n2d15b — actual trusted allocator, grant handoff and single NIC
- `python3 Tools/test_ne2000_authorized_remote_frontend.py --iverilog-root ... --mutations --yosys ...`
  six clock ratios 5:7, 7:5, 3:19, 17:3, 5:5, 11:13:
  14,643 + 12,035 + 37,803 + 13,844 + 13,198 + 13,667 =
  105,190 functional/signal assertions; each two actual RX commits,
  one actual ACK, 60 actual TX bytes and three allocated leases.
- Concurrent RX-stage and actual TX words; held control and TX responses
  remain visible with historical reader after local destination fence
  while every ordinary ingress valid and ready is masked. Actual TX
  ticket blocks new grant until explicit local cancellation. Independent
  raw grant/NIC peer low/high, no manufactured proof. Actual RX writer
  and TX owner retained across common transport reset with source clock
  halted; actual IRQ/commit preserved without fake ACK. Old leases and
  stale ordinary requests cannot replay; live-clock reset keeps floors.
- Thirteen deliberate functional mutants rejected (all three actual
  launch gates, false ready, deny masks, reader coupling, drain bypass,
  lane-only drain, invalid peer proof and destructive allocator reset).
- Yosys flatten: 9,388 FF bits, unchanged memory shapes, exact 2,391
  capture bits in nine bundles, 28 control pairs, 20 named reset release
  chains, no unclassified cross-clock path, latch or SCC. Three raw
  crossing mutations (drain, source authorization, reader) rejected.
  Icarus reports pre-existing constant-select sensitivity warnings;
  no physical fit, timing, external network or board claim.
- Predecessor full reruns passed: actual three-lane frontend 2,628,473
  assertions and 42 complete SRAM scans, 14 rejected mutants; grant
  handoff 6,497 ratio checks and three corrupt capture/echo fixtures,
  25 rejected mutations. No changes to predecessor RTL.
- System textbook 293 pages, 125 diagrams, 329 bookmarks and source
  structure checks passed; prior pages 1–291 text-identical, final
  pages 292–293 visually inspected, valid links and no render errors.
  Separate Atlas BASIC volume and SDK32 remain byte-identical.

### M11a — Atlas C 0.3 console crosscompiler
- RED new Tools/test_atlas_c_m11.py failed on former unsupported
  for, bool/bit expressions and text (79 expected errors); GREEN
  four test methods, 80 explicit positive cases (including three
  files and one lesson example), invalid source and guest budget
  tests, original Hack assembly execution with bounded memory.
  Actual reference and guest tests include signed/unsigned edge
  cases, exact C 0/1 Boolean results, short-circuit step counts,
  nested loops/continue step/break, wrap, bitwise and literal output.
- Independent actual Hack CPU RTL fixture `--c-m11-only`: 91 cases
  (80 successful, one budget fault, 10 format/FS/additional cases),
  985,774 actual retired instructions. Existing 41 control-flow
  guest and RTL scenarios re-run, 3,547,205 CPU instructions.
  C, control, numeric print, BASIC, Python, Jack and OS API suites
  also pass (31 test methods). Old common example byte parity retained.
  Host GCC C89 syntax check for all three new sample files passed;
  no user C host execution. Existing CPU Icarus sensitivity warnings.
- Exact SDK32 ZIP source digest checked; 18-member C03 kit with
  byte-identical unchanged Runtime 0.38 and all 84 original disk
  resource bytes plus three C sources and three compiled ATX files.
  Actual offline Chromium tests for CHELLO, CSUM, CBITS prove native
  result 0/42/1, exact console buffer and screen rows. Extracted
  packaged CLI compiles a new OWN program, denies existing output;
  extracted AtlasFS tool creates a new copy, refuses overwrite;
  actual guest RUN OWN.ATX returns 7, visible exact text. Original
  disk immutable, no JS errors, network or unmodeled device access.
- Separate AtlasC-Handbuch.pdf: 10 pages, 6 lessons, 11 bookmarks,
  7 TOC destinations, 3 rendered diagrams, all pages visually
  inspected, source/link checks PASS, no renderer errors. Existing
  BASIC and system PDF bytes unchanged. No physical fit/board or
  complete ISO C compiler claim.

### M6n2d15c — combined timing candidate preflight
- `python3 Tools/test_ne2000_authorized_constraints.py`: 97 exact
  collection/command mock fixtures across eight timing profiles,
  89 failures rejected. New authorized: one positive with all
  register endpoint lookups before first call, exactly 28 first-stage
  scalar cuts plus 27 max/min/skew bank constraints, 20 reset release
  chains, receiving periods 13/20 ns. Nineteen negatives: missing
  ordinary TX/ordinary reset/grant reset/late grant echo/second stage,
  wrong name, cross-child alias, duplicate grant, wrong/ambiguous/
  missing/invalid clock, equal clocks, prefix and missing command,
  duplicate plan, cross-role plan alias, size and period discrepancies.
  Zero attempted constraint calls for every combined failure.
- Re-ran real optional authorized three-lane NIC fixture in six
  clock ratios: 105,190 RTL checks, 13 functional and three structural
  mutants rejected. Generic Yosys flatten 9,388 FF bits, 2,391 exact
  capture bits, 28 controls/20 reset names, unchanged RAM, no other
  raw crossings/SCC/latch. Existing Icarus constant-select warnings.
- Source-only Tcl candidates not included by any active board QSF.
  All README relative links resolve; no private download references.
  Current SDK32 0.38 and C03 user paths separated from M10. No vendor
  STA, physical timing, live network or board claim.
- System textbook 294 pages, 126 diagrams, 330 bookmarks. All
  previous 293 pages text-identical; page 294 visually checked,
  internal destinations valid, no render errors. BASIC and C
  textbook binaries unchanged.

### Runtime 0.39 — native directory masks
- RED new guest shell test lacked native_dir_glob; GREEN native assembled
  DIR/ MORE across classic and Hack+ console modes, multiple leading,
  internal and consecutive stars, ?, case folding, exact/full-width
  names, extensionless *.*, no-match, invalid mask and plain DIR,
  immutable cache and paginated match count. Legacy DIR cache test
  passes 15 scenarios; legacy shell FS oracle and packed prefix matcher
  regression pass (2,343 input lines, 2,367 actual CPU vectors,
  871,138 retired instructions; 354 folded dispatcher cases).
- Exact linked SDK32 baseline ROM SHA bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa
  reproduced; new candidate ROM SHA
  199b24b7ade1f44eb4beabe2a0817a2d80d8035b4e2f489602babbd1ad4df5d0.
  Common 23,621/24,576, page lengths 5589/6621/2886 unchanged.
- Actual linked common-ROM CPU RTL 14 mask scan fixtures, 3,526,408
  retired instructions, expected bitmap/count and immutable cache
  with guarded reads/writes. Native shell text output and pagination
  independently verified by the exact offline Runtime 0.39 Chromium
  fixture with original 84 files and constructed maximum 256 files,
  including multi-page W*.BAS and *.*, no missing/duplicate matches.
  Previous LOOPDEMO/NUMDEMO/JACK, MODE GRAPHICS/TEXT, new HELLO
  BASIC editor test and native GUI counter preview also pass.
  Original source and disk remain immutable, no JS/network errors
  or unmodeled device access. No hardware fit/physical release.

DOS1b native fixture (not production ROM):
- Independent Hack and actual CPU RTL agree for 364 calls, 133 directory
  sectors, exact 17-word results; optimized 10,050,970 CPU retires vs
  26,054,778 full-sector fingerprint comparison in the Hack oracle.
  Fixture 2,608 vs 2,590 ROM words. Max tested matched call 1,215,060
  retires over all 16 directory sectors.
- 65,537-byte and empty files, full 256-name volume, ordered name/index,
  late error, failed remount, old/wrong-owner tokens, request mutation,
  untrusted admin ops, same-sum node/name and size/checksum mutation,
  independent CRC reference, corrupt cache, status-last and raw-status
  demotion. No premature result or data-sector access.
- Two targeted gate bypass mutations fail independent oracle; in-flight
  duplicate dispatcher attempt leaves snapshot unchanged. Prior DOS1a
  both generated assembly profiles byte-identical; 1,845-call regression,
  34 existing lookup fixtures, 10 AtlasFS tests pass. No board testing.

M6n2d15d:
- Portable typed C 35,063 checks, fifteen injected faults, fourteen
  semantic mutants rejected; native ASan/UBSan/static analyzer.
- Linux durable lifetime ledger 225 checks, real process crash at
  three transaction boundaries, 24 concurrent unique allocations,
  failed fsync/rename/readback, malformed/symlink/FIFO/hardlink,
  no auto-reprovision/no wrap; nine mutants rejected, native
  sanitizers/static analyzer. No physical power-cut proof.
- Six actual authorized-NIC C/RTL co-sim clock ratios: 1,788,974
  RTL / 167,268 C checks, 5,190 actual offers, 5,184 peeks,
  5,178 consumes, 26,244 observations. Six distinct allocated
  cold lifetimes, independent grant/raw NIC peer proof and real
  owner drain. Twelve real RX/9,444 bytes, ring/FCS/wrap and
  12 COMMIT/ACK; thirty TX/10,560 bytes, all partial masks,
  30 real RELEASE/COMPLETE and PTX/TXE. Wrong high source and
  reader tags, accepted/revoked stage and unconsumed TX reply,
  exact supervisor abort, fresh grant no old replay.
- Unchanged authorized RTL 5:7 regression 14,643 checks and
  thirteen functional mutants rejected. No live HPS/MMIO/ETH0.
- Six simulator cold lifetimes were allocated by the actual Linux
  ledger helper; ASan/UBSan co-simulation at 5:7 passed. No ARM/HPS
  build or device run in this cycle. System textbook rebuilt to
  296 pages / 127 diagrams; prior 294 page texts identical, two new
  pages rendered and visually inspected. 332 bookmarks, 540 links,
  no Mermaid failures.

DOS1c protected snapshot:
- Both original and relocated native instruction oracle layouts:
  361 calls, 49 sectors, 13,861,066 retires; exact records and
  no post-mount sector reads for all 256 entries. Actual relocated
  synchronous CPU/bridge/window RTL: 369 calls, 51 sectors,
  13,903,655 retires, 14,399/9,764 external reads/writes; max
  match 15,849 instructions / 31,868 fixture clocks. Real
  backend write/read error fail-stop and CPU restart recovery.
- Exact 24-entry listing: 3,621,409 -> 370,983 instructions;
  including mount and open 3,770,231 -> 749,465, 50 -> 2
  directory sector requests. Native oracle, not elapsed time.
- Lease loss, stale old lease record, cache identity, malformed
  CRC, independent valid-CRC extent bounds, readback corruption,
  status-last, header and owner/handle revocation. Five removed
  integrity-gate mutants rejected. Existing DOS1b default
  generator profiles byte-identical; 364 calls previous
  metadata oracle, 1,845 DOS1a calls, 34 lookup fixtures,
  10 AtlasFS tests passed.
- Exact SDK32 and Runtime0.39 reproduced, all 14 candidate-range
  literal uses reviewed; fourth page source capacity 3,171 words,
  identical previously initialized three-page prefix. No actual
  production ABI, physical DDR/SD access or fit.
- System textbook regenerated and visually checked: 298 pages,
  128 diagrams, 333 bookmarks and 540 links; all previous 296
  page texts exactly unchanged, no Mermaid failures.

DOS1d1 common parser + page3 source-only candidate:
- Existing Runtime0.39 digest, SDK32 baseline and prior isolated
  snapshot layouts reproduced; 13 native scenarios, 36 directory
  sectors, 4,596,605 instructions, 4,560 writes / 4,553 readbacks;
  empty/256 directories, four prior selector values, ordinary lookup,
  header restart, bad directory/checksum, lost and missing lease,
  readback fault. Three fail-stop probes, five mutations rejected.
- Actual CPU + transactional instruction overlay loader + actual
  delayed bank adapter/window: 11 cases / 25 sectors, 1,273,580 retires,
  2,616,779 checks, 1,104 writes / 1,097 readbacks, 11 genuine IRQ
  entry/returns, cold disarm, absent page fail-stop. Fixture sets
  parser PC/initial banks only at quiescent boundaries. No new
  physical boot/timing/DDR/SD pass.
- SDK32/0.39 exact temporary candidate native Node runtime with no
  supplied lease: 27 commands on 84/256 files (27,991,431 functional
  cycles), DIR/MORE, LOOPDEMO/NUMDEMO/JACK, MODE, prior BASIC/editor
  (25,738,005 cycles), Writer (42,373,492 cycles). Disk immutable;
  guard observed no candidate arming writes; original name
  cache/fonts preserved. Selector return-site guard unit test passed.
- Prior native snapshot oracle both layouts 361 calls, prior metadata
  364 calls and DOS1a 1,845 calls all pass. Common 23,908 words,
  page3 549; no production reader, dispatch ABI or hardware claim.
- Actual extracted temporary candidate Chromium headless-shell:
  automatic mount, DIR/MORE on 84/256 files, earlier ATX2 and MODE,
  native guest editor, Hello World and GUI counter passed; disk
  copies immutable, no network requests or page errors. Regular
  Chromium binary could not launch in this host (local socket
  restriction); the headless-shell browser passed the full test.
- Previous independent 34 lookup fixtures and 10 AtlasFS tests
  passed. System textbook rebuilt to 299 pages / 129 diagrams;
  previous 298 page texts exactly unchanged, new page visually
  inspected; 334 bookmarks, 540 links, no Mermaid failures.

DOS1d2 linked private QUERY reader:
- 20 native cases, 437 queries, 58 directory mount/lookup sectors,
  10,453,396 native instructions, 5,920 staged writes / 4,432
  protected query reads. Four prior pages, full256/empty media,
  independent handles/owner/SCAN/END, full/exhaustion, remount/header/
  lookup revoke, suspended mount, lease/header/count/name/CRC/extent/
  cursor/mask corruption, late lease and status-last. Eight targeted
  integrated mutations rejected. Exact DOS1d1 candidate digest unchanged.
- Actual CPU + transactional instruction overlay + delayed real data
  bank adapter/window: 11 parser + 19 query cases, 420 queries /
  82 directory sectors, 12,126,502 retires, 30,261,176 checks,
  7,152 staged writes, 11,887 bank reads (4,742 in query),
  450 actual IRQ entry/returns; exact private status-last, D and
  both selectors restored, no query metadata writes, no legacy
  directory/sector buffer mutation. Delayed read bus fault holds CPU
  before status; cold disarm/recovery and missing-page fail-stop.
  Fixture places parser/QUERY PC and initial banks only while quiescent.
- Same 24 names in same linked ROM: unarmed legacy lookup
  1,011,936 vs protected OPEN/STEP/END 385,642 instructions
  (61.89% fewer); incl actual mount 1,053,087 vs 769,121
  (26.97% fewer), directory sectors 50 vs 2. Functional native
  instruction benchmark, not real elapsed-time/storage speed.
- Actual temporary no-lease SDK Node guest: 27 commands/84 and
  256 files, 27,993,633 cycles, old ATX2 and MODE; BASIC/editor
  25,740,054 and Writer 42,377,070 cycles, original disk/name cache/
  font unchanged. Guard observed no candidate arming writes.
  Actual offline Chromium headless-shell auto mount, DIR/MORE on both
  disks, ATX2/MODE/editor/native Hello World/GUI counter pass with
  immutable disks, no external requests/page errors. No new public SDK.
- Exact prior SDK32/runtime0.39 layout; DOS1d1 native 13 cases and
  actual RTL default rerun 2,616,779 checks, 11 IRQs; DOS1c native
  both layouts 361 calls, DOS1b 364, DOS1a 1,845, 34 lookup,
  10 AtlasFS and selector return-site guard passed. No physical
  timing/DDR/SD/HPS, public SYS or file-data verified read claim.
- System textbook regenerated to 300 pages / 130 diagrams; exact prior
  299 page texts retained, page 300 visually inspected, 335 bookmarks,
  540 links and no Mermaid failures. Final RTL rerun separately
  asserts all 450 injected IRQ contexts returned before completion.

### M11c — Atlas C 0.5

- `Tools/test_atlas_c_m11c.py`: 221 independently specified success
  programs, eight zero-divisor fault cases, 55-local cap; nested
  expressions, signed boundaries, mixed unsigned and compound forms,
  restored quotient/remainder, skipped unreachable faults. Max
  successful execution 2,308 ATX2 steps. Same real assembled guest
  and bounded RAM; faults publish zero result/count/steps; subsequent
  program works. Exact bytes of 157 M11a/b prior examples retained
  (combined SHA256 9ac1b59caae463244555d72b80cb4ded0e378ffeb2d00e9f9f6a26f21e792e2c).
  Previous test_atlas_c_m11.py, test_atlas_c_m11b.py and
  test_atlas_os_api.py also passed.
- `Tools/test_atlas_program_rtl.py --c-m11c-only`: PASS 240 ATX
  real CPU RTL cases, 20,895,159 retired instructions; no hardware
  or ROM changes. Icarus 12 constant-select advisory unchanged.
- `Tools/package_atlas_c03.py SDK32.zip C05.zip --m11c`: 24 members,
  original SDK32 runtime byte-identical; 84 original disk entries
  byte-identical, ten C files added; all member hashes verified.
- Executed exact extracted offline C05 Browser kit using Chromium:
  CHELLO, CSUM, CBITS, CMATH, CDIV, individually compiled OWN (30),
  ZERO.ATX fail-closed (shell ATX STACK, zero result and output
  length, hidden text not published), CDIV recovery. No network,
  unmodeled access or JS errors; disk images unchanged.
- C textbook regenerated to 14 pages, 5 figures, division code
  and explanation visually checked; system book 301 pages, 131
  figures (all prior 300 page texts identical); no Mermaid errors.
- No new physical board test, GUI ABI or native C compiler claim.

### DOS1d3a — bounded protected complete-file reader

- Actual native staged reader with the unmodified storage.asm HAL
  (fixed continuation) and relocated existing FILE_WORD validation:
  53 cases, 90 sector READ requests, 22,528 indexed HAL reads,
  3,795,492 instructions, 20,225 staged writes, 19,510 protected
  bank reads, isolated ROM 1,882 words. Empty, odd/even sector edges
  through 4096 bytes, size and extent rejection, readback/sum16
  checksum and odd/whole padding corruption (including matching
  adjusted sum), owner/token, stale/shorter reopen, token exhaustion,
  authority, retained request fields, device error/drained timeout,
  late lease at readback/final/fetch, changed LBA/header, no partial
  publication; old raw file/status untouched. Nine mutations rejected
  (checksum, both padding paths, write-protect readback, owner, index,
  final lease, LBA binding, status-last).
- Actual synchronous hack_cpu, hack_rom, atlas_cpu_bank,
  atlas_bank_window, atlas_sector_mmio and atlas_sector_transport
  testbench with real host tokenized register strobes and delayed
  abstract memory: 32 cases, 1,438,397 checks, 63 READ requests,
  15,360 indexed reads, 2,635,005 retires, 14,342 stage writes,
  14,113 protected reads. Exact transport session/request ID/LBA,
  full host sector completion, partial transport failure, host error,
  existing HAL timer cancellation, delayed bank fault fail-stop;
  no media write/prepare command or writes to legacy file results.
  No physical DDR/SD/HPS, no linked application ABI.
- Previous original complete-file and atomic dispatcher oracle
  passed 41 fixtures; DOS1d2 linked snapshot regression 20 cases,
  437 queries, 10,453,396 native instructions, eight mutants rejected.
  Linked candidate and public SDK unchanged. No new ROM delivery.

System textbook now 302 pages, 132 diagrams; all prior 301 page
texts identical, new page visually inspected, no Mermaid errors.

C05 R2 packaging regression (user reported missing CDIV.ATX):
original delivered C05.IMG contains exact CDIV.ATX (2128 bytes);
the runtime default had still been APPS32.IMG. Only embedded image,
labels/config and default-demo selection bookkeeping changed.
Exact extracted Chromium runtime started without selecting any
image, mounted C05, and ran CHELLO, CSUM, CBITS, CMATH and CDIV.
Also checked own compiled app, zero-divisor fault and recovery in
alternate image, then Demo reload to C05 and CDIV again.
No guest ROM changes, external requests or JS errors; disk images
unchanged. C book 14 pages; previous texts identical except page 4,
visually checked. R2 package 24 members with hashes verified.

### DOS1d3b — linked checked metadata-to-file handoff

- Actual linked SDK32/0.39 parser/overlay against native Hack oracle,
  storage.asm and independent device MMIO: 33 scenarios, 42 file READ
  sectors, 4,215,987 instructions, 9,984 staged writes and 9,750
  protected reads. Exact one-use ticket from matching STEP, owner/token
  rejection, retained name/index/metadata and protected CRC re-read,
  no raw ingress, one slot with stale token rejection, empty/large and
  odd sector boundaries, concurrent query/FILE rejection, deferred
  unchanged legacy command, matching-owner teardown, corruption,
  lease loss including final commit, IO/timeout, readback, forced
  parser/stale bank-busy fail-stop and cold disarm. Seven integrated
  authorization mutations rejected (owner, token, ticket, record
  re-read, metadata compare, scheduler defer and teardown).
- Actual synchronous CPU + transactionally loaded four-page overlay,
  delayed bank bridge/window, actual sector MMIO/transport; directory
  sectors fixture-supplied, file sectors through real tokenized HPS
  port. **24 cases, 134 file calls, 28 file sectors, 6,400 indexed
  reads, 2,353,533 retires, 4,773,382 checks, 5,382 file stage writes,
  5,137 WP reads, 247 actual IRQ entry/returns, one actual delayed bank
  response fail-stop and cold disarm.** Exact matched record read twice,
  exact stage sector and fetch word address, complete private result
  before status; no physical media writes or old raw file/status
  mutation; partial host completion, timeout, lost lease at final
  output. No actual HPS driver, physical lease, timing or FPGA claim.
- Candidate SHA256 ec30d866a11a5d1701853f52e3fca1eb39f3ba1f8c1057df3dba1cfea7109f1e,
  common 24,310/24,576, fourth page 6,314/8,192. Previous DOS1d2
  exact SHA retained and independent native 20/437-query/8-mutant
  tests passed; DOS1d3a native 53/9-mutant tests unchanged/pass.
- Native unarmed temporary SDK32 browser runtime: 27 DIR/MORE, old
  demos and MODE commands on 84/256 files, 28,258,455 functional
  cycles; BASIC/editor 25,929,062 and Writer 42,787,790 cycles.
  Exact offline Chromium boot/mount, prior commands and editor
  native Hello World and graphical counter passed; guard observed
  no nonzero private file/ticket/lease/bank activity. SDK and
  official ROM distributions unchanged, no new emulator package.
- System book 303 pages, 133 diagrams; all prior 302 page texts
  identical, new page visually inspected, no Mermaid errors.
- C05 R2 separate actual browser check OPEN CDIV.C: native editor
  snapshot equals exact 297-character source in the packaged example.

### M11d — Atlas C 0.6
- Native reference + assembled guest: 64 successful array cases,
  ten ATX_STACK fault cases, 21 invalid declaration/access/budget
  rejection examples, post-fault return 42. Prior 386 C binaries
  aggregate SHA256 81fc8dcdeae797419e9728f799cd4bd29da5243bd3bee3edc63c12e364eb487d.
- Actual CPU RTL: 85 cases, 1,322,353 retired instructions.
  No new RTL or ROM. Existing Icarus constant-select warning.
- Offline browser: C06 default boot, six native examples, exact
  CARRAY.C in the guest editor, separately compiled OWN, bounds
  fault hides buffered text, CDIV recovery, demo restores C06.
  84 original disk entries byte-identical, 12 added. No network/JS errors.
  The editor's generic export filename remains atlas-edit.c.
- Historical test_atlas_c two multiply-rejection expectations were
  obsolete since M11b; now explicit positive multiplication tests.
- System textbook 304 pages, prior 303 page texts exactly unchanged.
  C beginner book 15 pages, six diagrams. Both newly added pages
  visually inspected; no Mermaid errors.
- Final cross-language regression: all 36 unittest methods covering
  Atlas C, Atlas BASIC/Jack and shared API pass. Final extracted C06
  ZIP SHA256 a8866ac8a9b419f6c3dda7605c6443c49fbee44065de3f41c7bb4cf54c2c8cfa,
  all 27 archive members verified and final browser rerun passed.

### GFX1a — native exact frame predicate
- 120 native cases (111 independent raw pairs incl header bounds,
  unused words and max spans, seven selector injections, two saved
  selector aliases); 3,696,564 instructions/176,102 protected reads
  across raw pairs; candidate 154 ROM words excluding fixture.
- Actual delayed CPU/bank RTL: 79 cases, 1,337,200 retirees,
  63,687 protected requests, 3,723,758 bench clocks, exact expected
  bank/offset trace, three backend error fail-stops. Icarus existing
  always_* constant select warning; no physical DDR/HDMI.
- Native committed separate frames on Editor Left and Counter X
  produce identical independent raster/pixels on both surfaces.
  Predicate cost 5,957 vs redraw 704,215 instructions (613 blitter
  starts); Counter 2,555 vs 186,542 (178 blitter starts). Subsequent
  actual edit/increment differs; font change explicitly disproves
  any blanket claim that descriptor equality implies screen equality.
- Existing unpatched native renderer 29 cases/4,402,456 instructions;
  banked loader 1,684 cases, 654 events/30,887,391 instructions passed.
  No production ROM, no emulator or FPGA release change.
- System book 305 pages / 134 diagrams: all prior 304 page texts
  unchanged exactly, new page visually inspected, zero Mermaid errors.

### GFX1b — acknowledged-front reuse candidate
- Independent transition matrix: 965 actual synchronous CPU/bank
  cases, 164,640 retires, 2,006 exact WP reads, 365,549 bench clocks,
  three error fail-stops plus context mutation during read. Existing
  Icarus constant select warning. Behavioral backing and MMIO only.
- Actual linked flat unpatched GUI: 18 displayed frames, 5,359,190
  Hack instructions, 1,834 compare reads, 30,393 words vs 29,893.
  No-op keys and actual pointer Home action retain front, all pixel
  words, blitter/present counts and mode; input lifecycle still rearmed.
  Forced no-op redraw polls 183,580 Counter / 704,802 Editor; skip
  polls 3,197 / 6,599; event costs 29,856 / 92,756 before skip poll.
  Not hardware timing or complete event speedup.
- Changed frame, expired receipt, font context mismatch, VGA status
  change during compare, F1 text/GUI and app reload, selector mismatch
  and failed restore verified. No new production ROM or SDK.
- Existing unmodified linked native GUI shell 19 cases, 4,896,062
  instructions, 29,893 words, ROM SHA256 a635f0d812098d35b535309e4a25f8a44a583a6e532eea3b24e4e0c48be7e0e2.
  Existing GFX1a 120 native cases passed with prior totals unchanged.
- System book 306 pages/135 diagrams, prior 305 page texts exactly
  preserved, new page visually inspected, zero Mermaid errors.

### GFX1c current banked generic GUI candidate
- RED: baseline real linked native Counter redraws identical frame.
  GREEN: independent raster comparison of actual front, 4 forced
  redraws, 12 exact gate restore checks, unsafe IRQ bypass, restore
  failure traps. Candidate SHA256
  8119c9d47e278d946a2830e211193c55fd813ddc36abbc83f902508b27c8c7b8.
- Real synchronous overlay store, loader, CPU, protected bank adapter
  with delayed responses: 37 cases, 220607 checks, 21551 retires,
  469 protected reads, 37 IRQ returns, 222530 clocks. Icarus reports
  its existing constant-select warning in hack_cpu; test passes.
- Actual SDK32 functional JS runtime: 16,381,683 guest cycles, 650
  IRQs; 3 interrupted overlay executions. Counter same-frame event
  32587/32570/32575 cycles vs forced 168941; changed frame, fallback
  Editor/Writer/TEXTVIEW, mode switch, original disk unchanged.
- Real extracted offline Chromium: full front exact on no-effect
  keys, pointer increment redraw, F1 modes, unchanged disk, no network.
- Existing DOS1d3b on combined image: 33 native cases, 42 file READ
  sectors, 4216027 native instructions; 7 targeted mutations rejected.
  RTL: 24 cases, 134 file calls, 28 file sectors, 6400 indexed reads,
  2353573 retires, 4773422 checks, 247 IRQs, one bus fail-stop.
- SDK10 native BASIC/editor, desktop history/launcher, native Writer,
  SDK31 offline startup examples/mode switches passed on combined image.
- Common 24555, pages 5591/6621/2886/6822 words. No hardware fit.
- System book 307 pages/136 diagrams; text of all 306 preceding
  pages exactly unchanged; new page visually inspected, no Mermaid
  rendering errors.

### M11e — Atlas C 0.7
- RED: all new function fixtures rejected by prior compiler.
  GREEN: 38 accepted reference cases and actual assembled native
  guest; three fault cases (division zero, checked subscript and
  budget) plus recovery. 26 invalid source cases rejected. Prior
  386 C0.5 programs and 74 C0.6 cases byte-identical; latter aggregate
  SHA256 2230b4fa789e570d9cccf132bfff019125da05d8fd91ebca3ed7ce2037b7594f.
- Actual CPU RTL: 52 cases, 1,041,840 retired instructions. Existing
  Icarus constant-select warning only. 41 C/BASIC/Jack/API unit
  methods passed; initial command typo named nonexistent test
  module, corrected to test_atlas_c and rerun clean.
- Exact extracted C07 ZIP: 30 members; 84 original disk entries
  byte-identical, 14 C entries (seven source/ATX pairs). Browser
  automatic C07.IMG boot, all seven programs, exact OPEN CFUNC.C,
  independent packaged compiler nested-call OWN, copy/no-overwrite,
  ZERO divide fault withheld output, CDIV recovery and demo reset
  verified. No external network/JS errors, no ROM or physical change.
- System book 308 pages/137 diagrams, prior 307 page texts exactly
  unchanged. C handbook 17 pages/eight diagrams; new lesson and
  reference visually inspected. Mermaid errors zero.

### M6n2d15e — HPS host ARM cross-build and whole-archive co-sim
- RED: old three test CLIs reject explicit compiler/QEMU options;
  no host archive builder. GREEN: actual static ARM ELF32 EABI5
  hard-float fixture validation and QEMU Cortex-A9 execution.
- GCC 14.2.0, binutils 2.44, glibc ARMhf 2.41, QEMU 10.0.13,
  Icarus 12.0. Both independent ARM archive builds byte-identical
  SHA256 fb223044689843f47e1e84294e5516a8508af018db528983556a7dd28ea4ff58.
  Ten production objects; each readelf attributes ARMv7 and VFP
  registers; exact ar inventory; invalid build produces no
  archive; existing output not replaced.
- Target selector 17 checks (real static ARM runs, 13 incompatible
  files rejected); mutually exclusive sanitizer/QEMU mode rejects.
- ARM bulk 35,063 checks, 15 injected faults, 14 mutants rejected;
  ARM Linux ledger 225 checks, 24 concurrent allocations and three
  process crash boundaries, nine mutants rejected.
- Direct-source and whole-archive actual NIC ARM co-sim: each
  six ratios 5:7, 7:5, 3:19, 17:3, 5:5, 11:13, 1,788,974 RTL /
  167,268 C checks. Actual ARM ledger fixture allocates six distinct
  cold lifetimes per suite. Identical actual offer/peek/take counts,
  12 RX / 30 TX, old owner abort and no old replay. Whole archive
  linked into both test programs, no other C units silently rebuilt.
- Native archive co-sim 5:7 and native mutation/sanitizer suites,
  native sanitized source co-sim, 97 Tcl timing fixtures (89
  reject) pass. Icarus existing RX plan constant-select warning.
- No physical HPS kernel, protected provider, nonrollback storage,
  MMIO, ETH0, routed CDC, Quartus fit or deployment.
- System book: 309 pages/138 diagrams; prior 308 page texts precisely
  unchanged, new page visually inspected; Mermaid errors zero.

### GFX1d — actual paired ROM system-clock profile

- 1048 actual linked native cases compare both return sites, four
  initial selectors, unsupported capability, success and all 128
  cursor readback faults. Five fail-stop probes pass.
- 56 cold + 24 hot identical-input actual synchronous RTL paired
  cases, 361713 / 456591 checks; three candidate context rejects.
  Actual 8743 -> 9003 clocks, 3150 -> 3280 retires, identical
  2443 bank-stall clocks, 128 reads + 128 writes. Hot move 86
  clocks / 43 retires unchanged; unchanged/hide 54 / 27 unchanged,
  and identical memory intent counts. Unsupported 32 -> 92 clocks
  without overlay switch. Versioned JSON records all 80 pairs.
- Exact SDK32 and GFX1c baseline hashes; new SHA
  9922449649ecec54c180559df3ba4226296d9c1efa248027bfac258a5c5e999f.
  Common 24080/24576. GFX1c 37 RTL cases/220607 checks, native
  four full redraws and twelve exact restores pass. Actual JS
  runtime no-op 32570–32587 vs forced 169292 cycles, 650 timer
  IRQs, 2 from overlay. Real Chromium complete-front, mouse change,
  mode switch, immutable disk. Native Writer/Editor/TEXTVIEW
  fallback, startup examples, native languages/desktop history pass.
- DOS1d3b co-resident regression: 33 native cases/42 sectors,
  4216033 instructions, 9984 writes, 9750 WP reads; 24 actual
  RTL cases, 134 file calls, 28 sectors, 2353579 retires,
  4773428 checks, 247 IRQs, 1 bus fail-stop; 7 mutants rejected.
- Existing Icarus constant-select warnings only. No actual FPGA
  timing, physical hardware fit or released SDK.
- Four static negative relocation probes (scratch collision, exterior
  interior reference, altered fixed caller, unsupported dependency).
- System book 310 pages/139 diagrams, preceding 309 page texts
  exactly preserved, new page visually inspected; zero Mermaid errors.

### GFX1e — Writer exact reuse and separated performance ledgers

- RED previous GFX1d Writer receipt remains revoked. GREEN exact
  plain Writer mode/page0, no syntax/pending font, saved/current
  render identity and recheck. Ten pinned dependency drifts plus
  scratch conflict rejected. Seven native context mutants expose
  unsafe reuse and unmutated guard rejects them.
- Actual paired functional Node native Writer: all 2112 state words,
  frame records and payload, full 204960 visible framebuffer words,
  verified font, actual document/caret and selector
  equal. Eleven unchanged 7007503 -> 1166013 functional cycles,
  5447 -> 0 Blitter commands; seven changed 4483579 -> 4496866,
  still full redraw. Real font menu three choices, missing/corrupt
  resource full redraw before rearm followed by reuse; text/F1/close
  revoke and generic/Editor TEXTVIEW fallback. Actual Chromium
  keyboard/mouse plus font change, no network/JS errors.
- Actual synchronous logical RTL *guard only*: 57 cases, 304602
  checks, 53255 retires, 1625 protected reads, 67 returned IRQs,
  304786 fixture clocks. Capture actual empty/seeded Writer frames
  from functional trace; compare 19298 / 23510 actual fixture
  clocks, 7107 / 8619 retires, 5084 / 6272 stall clocks and
  310 / 382 protected DDR reads. Changed caret declines after
  8792 clocks/137 reads. Mode/selector/font/geometry/IRQ mutations
  and identity withdrawal during reads reject. No display writes.
- Linked GFX1c native raster/fault tests, 12 selector restores
  and Counter no-op 32596–32613 vs 169222 forced functional
  cycles. Native language, Writer, desktop/history, font menu,
  startup browser and original disk verified. Actual DOS
  33 native cases/42 sectors, 4216035 instructions; actual RTL
  24 cases/134 calls, 28 sectors, 2353581 retires, 4773430 checks,
  247 IRQs/1 fail-stop; 7 targeted mutations rejected.
- Exact combined SHA
  86b653c9e521ce57d7b8749a3d9ae10d5b425094eba364ca586390394e31fb3e;
  common 24082/24576, page3 6864. Existing Icarus warning only;
  no physical release or whole-event RTL timing claim.
- System book 311 pages/140 diagrams, prior 310 page texts
  exactly preserved, new page visually inspected; zero Mermaid errors.

### DOS1e — actual native ATX3 owner lifecycle

- RED previous profile has no scheduler owner module; GREEN actual
  validated loader issues monotonic nonzero generation with consumed
  one-use receipt, private QUERY/FILE owner stamped and rechecked.
  Native all four selectors, wrong phase/absent owner, odd EOF,
  actual lifecycle teardown, stale independent token, exhaustion
  and cold disarm, direct unarmed issue and withdrawn owner during
  protected record read rejected; pending read fail-stop retains HAL.
  Six targeted actual native mutants detected (unarmed issuance,
  wrap, unstamped owner, phase bypass, missing late recheck,
  abandoned pending HAL). Two independently rechecked paths trap.
- Actual synchronous CPU/overlay/sector transport: 8 cases,
  four selectors, actual files 0/1/513/4096 bytes, 73 FILE calls,
  11 completed sectors, 2816 indexed reads, 2816 stage writes,
  2819 WP reads, 989017 retires, 2088205 checks, 152 IRQs returned.
  Four pending HPS token requests intentionally left intact by
  actual exit fail-stop, next fixture explicitly resets storage;
  not a production cancellation/recovery proof.
- 176 versioned logical RTL lifecycle/gate rows; issuance 152
  clocks/76 retires, exhausted144/72, revoke334/167, successful
  query OPEN2050/1025, match STEP 31352–31700 clocks. Excludes
  HPS delivery, no baseline speed claim or real board timings.
- Actual extracted SDK32 Node and Chromium native owner lifecycle
  including no issuance on missing/corrupt app, F1/key/Writer font
  menu retain owner, close/mount revoke, generation exhaustion
  via fixture; unchanged original disk, no actual lease or public
  syscall. Combined GFX1e actual guard RTL 57/304602 checks
  unchanged and Counter/Writer/native language/desktop/browser
  startup regression passes.
- Candidate SHA fde971e96693abf092189c1426e01f9b2ab58d79c1e3c78c9383fd7a24403cc9,
  common24442/24576 and page3 7528. Icarus old constant-select
  warning only. No physical lease/fit/flash or public SYS/writes.
- Unchanged prior DOS1d3b actual RTL 24 cases/134 calls, 28
  sectors/4773382 checks, 247 IRQs and one bus fail-stop rerun.
- System book: 312 pages/141 diagrams; prior 311 page texts exact, final page visually checked; Mermaid errors zero.
- Native unsigned generation 65535 query and scratch collision checks passed.

M11f Atlas C 0.8
- RED: all 48 newly accepted cases initially rejected for nested return.
- GREEN: 48 expected successes, 4 expected transactional faults and
  recovery on actual assembled native guest, 16 rejected sources.
  Pair reference 6 cases; 5 targeted implementation mutations detected:
  missing return jump, wrong helper join, incorrect branch merge,
  erroneous arm fall-through, missing loop fall-through restoration.
- 501 prior C0.3–0.7 programs byte-identical (including 38 accepted/
  three failing-runtime C0.7 sources, SHA256 aggregate
  ad3478983cb02ab098237d9ba50a5f0d7eb566546cb61fe2a05c446a424a7317).
- Actual CPU RTL fixture 69 cases, 838890 retired instructions; expected
  status/value/output/ATX steps and permitted memory reads/writes.
  Existing Icarus constant-select nonfatal warning only. Six paired
  clamp cases: no-hold asynchronous fixture clock counts 3983/3134,
  4033/3512, 4266/3544; same result and output within each pair.
  Not whole-system synchronous or physical FPGA timing.
- C08 package: 33 members, 84 original disk entries exact and 16 C
  files added; eight examples verified in actual extracted offline
  browser, OPEN CRETURN.C exact native source, independent packaged
  toolchain OWN program, transactional ZERO fault, CDIV recovery
  and demo reset. No JS/external-network errors or disk modification.
- C book 20 pages/10 diagrams, system book 314 pages/142 diagrams;
  previous 312 system page texts identical, no Mermaid errors.
  C pages overview and new pages visual checks, new system pages checked.
  Both structure validators pass. Kit does not change SDK32 ROM.
- Final C/BASIC/Jack/shared control-flow/API unit suite: 54 test methods passed.

DOS1f0 shared common revocation cleanup
- RED exact prior image could not satisfy 200-word reclaim (24442).
  GREEN 24236 common words (340 free); candidate SHA256
  857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047.
  Prior base exact DOS1e. No page size change, source fixed 53
  distinct M=0 writes, fixed continuation and timer ISR checks.
- Native 160 paired cases, four targeted mutations detected
  (normal/fatal mode, missing slot zero, missing mount revoke),
  two source topology rejections.
- 320 paired actual synchronous logical RTL cases, 5,554,289
  baseline / 5,548,225 candidate checks, all 16,384 local words
  exact per case, no external DDR transactions, instruction selector
  unchanged, original FAIL bank reset and four stalls retained.
  Timer IRQ adds same 28 clocks; pending and busy paths identical.
  FAIL 634->428 clocks/122->69 local writes; restore 334->340,
  fatal nonpending 244->254; actual invalid return remains fail-stop.
  Explicit 206 common-word tradeoff, no physical board timing.
- Full previous owner native (real loader and four selectors/file
  read/EOF, stale tokens, cold/exhaustion, six prior mutants);
  actual combined CPU/sector RTL 8 cases/73 calls/11 sectors,
  989053 retires/2088241 checks/152 IRQs (four actual pending HPS
  requests retained), 2816 indexed reads, 2816 writes, 2819 WP reads.
- Real extracted SDK32 Node and Chromium native app owner lifecycle,
  paired real Writer pixel/state and font/mode no-op/changed
  frame/fallback, actual Chromium mouse/key/close pass; exact disk
  unchanged/no lease. Actual guard-only synchronous RTL 57 cases,
  304602 checks, 53255 retires, 1625 protected reads, 67 IRQs,
  304786 clocks (all prior counts exact). Existing Icarus warnings
  about constant selects only. Initial Writer runner command lacked
  the required baseline argument; corrected and paired test passed.
- System book 316 pages/143 diagrams, prior 314 page texts identical,
  new two pages visually checked, no Mermaid errors. Source-only.

HPS-PERF1 ARM pure RAM codec
- Baseline pinned C source SHA256
  61506bed14ceacfc84579952072b9692d82e20f5c598875c9bdec0bdbb4d7de4.
  Initial baseline actual ARM driver 8770 existing checks passed.
  RED unchanged candidate fails 50% profile improvement (3456/3456).
  Intermediate word-chunk C reached 168/164/213/264/337 trace units.
  Final C SHA256 a624932c777f2a58734ec0d012ee4b0667e649a2527a4b2c72c150135b9a0cc4:
  25 exact paired cases, valid 3456/54, 2782/38, 2936/46,
  3500/39, 6997–6999/62; invalid same or lower. Guest dynamic
  instruction-unit trace via QEMU 10.0.13 one instruction per TB,
  no chaining; not physical CPU clocks or bus timing. Static GCC
  14.2.0-19 Cortex-A9 Thumb-2 ELF codec symbol/helper bytes
  2166->586. Native sanitizer oracle and both ARM builds
  2,064,506 checks per run; exact arrays and both alignment offsets,
  source immutability, reserved values and null; seven actual
  mutations rejected. Initial negative test array too short for
  admin decode signature, corrected; leak sanitizer unsupported
  under sandbox, detect_leaks=0 while ASan/UBSan active.
- Pinned budget passed exact fresh ledger, 10 negative cases
  rejected mismatching domain/compiler/flags, case or result,
  extra work, truncated budget. Actual static baseline/optimized
  offline benchmark binaries verified ARM and five paired QEMU
  smoke digests exact; no physical benchmark yet.
- Existing native sanitizer and ARM 8770 checks; simple actual C
  RTL packets/admin using new ARM whole archive and native sanitized
  sources: 633 checks/157 reads/71 writes and 839 checks/271 reads/
  73 writes. Full static ARM archive deterministic twice, 10 members,
  SHA256 0564989161a97ad7b821ae2b56ed669c9d6ad7115941b1c7170f98cec7e5095f.
- Actual full default ARM/RTL NIC 2280163 checks, 800824 reads,
  307886 writes, 12 admin, 2 RX/FCS frames, 180 TX snapshot bytes.
  Reconciled uncertain submit/ACK, max filtered and loopback.
  Actual protected observed/managed/tagged ARM provider 6875 checks,
  104 transfers/215 observations, 1936 observation words, exact
  retired replacement no replay. Six ratios whole-archive bulk
  1788974 RTL / 167268 C checks (same established counters).
  Icarus existing nonfatal RX-plan constant-select warnings only.
- System book 318 pages/144 diagrams, prior 316 page texts exact,
  appended pages visually checked, no Mermaid errors. Source-only.
- Selected actual project-only ARM symbol disassembly saved; pinned budget/profile rerun generated byte-identical JSON.
- Full static ARM tagged max-frame stress also passed: 6781028 checks, 2378712 reads, 914766 writes, 12 admin, 3 RX/FCS frames and 1694 immutable snapshot TX bytes, uncertain reconciliation and offline loopback. Exact prior counters.

## M10-ROMBANK9a – isolated eight-page overlay

- Icarus: 1,990,788 independent direct RTL checks; exact high
  address and count, last word mismatch, one-past-end and wrapped
  address rejection, all eight fetch edges, selector/IRQ/reset
  restrictions.
- Production synchronous Hack CPU: 270,568 checks, 105 retires,
  one precise IRQ and return in page 7; five held selector clocks.
- Seven compiling mutations rejected at functional assertions,
  not by timeout: count truncation, write and verify wrap,
  write and fetch alias, selector alias, early commit.
- Four-page regression: 762,205 checks, 143 retires, 13 RAM stores,
  two IRQ entries and returns; offline IR1 image and linker
  (245,922 checks, 85 retires, 5 RAM stores, 18 rejected fixtures)
  remain unchanged.
- Yosys 0.52: single 57344×16 and 90112×16 memory, each one clocked
  read and one clocked write port; 16/17-bit addresses, 3/4-bit
  counts, 2/3-bit bank, PC 15 independently verified.
- No physical M10K count, allocation, timing or board claim.
  Existing Icarus constant-select sensitivity warning from hack_cpu
  is unchanged. Current public releases still use four pages.
- Existing default full logical top under Verilator 5.032:
  624,548 checks, 33,606 retires, two IRQ entries/returns,
  seven selector attempts.
- Intermediate images of 2–7 pages (including terminal count
  0x10000) checked; each next unpublished selector refused.
- Technical book 320 pages, 146 rendered diagrams; prior 318
  page texts identical and two appended pages visually checked.
- Final source default top valid fixture and invalid selector
  fixture (45 checks) both pass. Explicit width comparisons avoid
  introducing new Verilator width warnings in the overlay.

## M10-ROMBANK9b – IR2 image format and linker

- Explicit profile=8 offline ATLAS-IR2; profile=4 unchanged.
  216 image checks, 280 rejected cases. All 1–8 counts, full
  180224-byte extent, crossing 0xFFFF→0x10000, exact hashes,
  malformed padding/order, bool/unknown fields, exclusive output,
  bounded regular sources and required CLI SHA pins. Four IR1
  pre-change image and manifest digest pairs byte-exact. Legacy
  public load_pinned entry refuses IR2 for every count before
  status/command/revoke transport access.
- 87 linker assertions, 22 rejected cases, exact original IR1
  image/metadata/label digests. Eight common D-preserving gates.
  Actual synchronous CPU and MAX_PAGES=8 ROM with exact linked
  fixture: 516,801 checks, 211 retires, 16 RAM stores. Seven-page
  prefix deliberately traps missing page 7 before overlay retire;
  full eight-page load visits every page, preserves D and returns
  to page 0 with scratch clear. No physical authorization.
- Six mutations rejected: manifest-driven profile, short
  physical-address metadata, ignored source pin, ignored padding,
  masked far page, removed gate failure branch.
- Previous IR1 image and linker 245,922 checks; direct wide RTL
  1,990,788 checks, actual CPU wide 270,568 checks repeat pass.
- Existing Icarus CPU sensitivity warning unchanged; no physical
  fitter, clock, MMIO or board qualification.
- Actual unchanged IR1 pinned Python host on Verilator logical
  top: 344,084 typed requests, three confirmed revocations,
  one correctly detected unconfirmed revocation, exact bank/IRQ
  signatures. IR2 is not accepted by this entry point.
- All 1–8 link counts verified for both gate variants, including
  exact physical extent and unmasked page literal. System book
  322 pages, 148 rendered diagrams, prior 320 page texts exact,
  appended two pages visually checked.

## M10-ROMBANK9c – isolated ATO2 typed loader

- Actual Verilator 5.032 transport/store/SHA, eight independent
  hashlib pins: 10,863,535 checks, 1,843,314 replies, 671,743
  completely verified words; 11,676,120 held / 112 running
  RTL clocks. All 1–8 counts and exact high physical word,
  0x10000 frontier and 0x16000 end; aliases rejected.
  Consistent corrupt final high word rejected by pinned SHA;
  no early COMMIT/RUN, high hash lease loss, simultaneous RUN
  ACK/lease loss, stale reply/command, abort and reset.
- Recompiled exact previous ATO1 source and bench vs current:
  3,342,943 → 3,342,944 checks (added width check), same
  557,136 replies, 245,759 verified words and exactly
  3,538,931 held / 40 running clocks. Current ATO1 Python host
  on actual logical top 344,084 typed requests, three
  confirmed and one detected unconfirmed lease revocations.
  Current ATB1 bridge 4,327,928 checks, 131,081 typed replies,
  1,312,959 reads / 2,097,349 writes, 6,820,665 clocks.
- Exact machine-readable ATO1 and ATO2 cycle budgets,
  14 changed-counter/missing/duplicate report tests.
  Logical fixture clocks only, not physical frequency.
- Seven compiling RTL mutants rejected by functional assertions:
  ATO1/ATO2 capability alias, target count truncation, address
  latch truncation, SHA length truncation (at 0x10000 count),
  digest mismatch ignored (at 0x16000), premature RUN release,
  and lost lease priority at simultaneous RUN ACK.
- Yosys 0.52 generic synthesis both profiles: independent width
  check, no transport latch, 603 (default) and 604 (wide) hierarchical cells. No
  device resource mapping. Technical book 324 pages / 150 clean
  diagrams; all prior 322 page texts identical and two new pages
  visually checked.

### M10-ROMBANK9d (2026-12-30)
- RED: explicit-profile test refused absent keyword; GREEN: 22 strict
  preflight refusals before mutation, including malformed wide status
  and wrong profile/capability. Existing IR2 image test 216 checks,
  280 rejected cases, four pinned IR1 image/manifest pairs.
- Verilator 5.032 isolated ATO2 actual store/transport/SHA/CPU:
  942101 typed requests, exact held 180227 commands (2N+3), explicit
  RUN adds one. All 90112 CHECK addresses verified. 1000 running clocks,
  500 retires, 8 bank switches, masks 255/255, scratch 0, bank 0, no trap.
- Injected stale epoch at 65536, forged echo at 90111, lost RUN ACK
  and status count 90113: four verified revocations. Ignored revoke:
  explicitly unconfirmed, then test-only cleanup.
- ATO1 actual prior top: 344084 typed requests; expected marker and
  IRQ signatures, three confirmed revocations and one detected
  unconfirmed, identical previously measured fixture result.
- Book: 325 pages, 151 diagrams, existing 324 page texts unchanged,
  new page visually inspected. Book structure checks pass.
- No Quartus fit, board timing, HPS writes, actual FPGA programming,
  eight-page SDK or physical register-map change.
- Existing ATB1 pinned real native host regression: 1330486 relative
  reads, 1572941 writes, 98308 acknowledgements; genuine signatures/IRQ,
  bad identity never acknowledged.

### DOS1f1 (2026-12-30)
- RED missing new provider; GREEN 562 individual checks, six
  compiling provider mutants plus actual runtime mount-hook
  mutation rejected by semantic assertions. Private typed
  copy/exports, shared buffer rejection, duplicate identity,
  bounds, pin and async supersession, replace/rotate/retire.
- Actual paired SDK32/DOS1f0 exact ROM: 8521471 guest retirements,
  44 sectors and 11264 source-word checks each, all eight
  checkpoints matched incl native owner/status and read-only
  executable lookup. Direct emulated READ tests pending mount
  stop, immutable captured LBA, cancel, busy/DONE replacement,
  reset, wrong pin, invalid LBA, retired CPU. No native lease.
- Existing Writer 42811426 and BASIC 25934736 functional
  instructions exactly identical in paired runs, BASIC 1814
  bank changes/4596 selector gate writes. Existing lifecycle,
  native Writer and editor tests passed.
- Actual Chromium offline media replacement and stale selection,
  automatic/manual mount, old CPU retirement, SDK31 startup,
  SDK32 CASECHK TEXT/GUI and exported IMG, actual Writer font
  menu/owner lifecycle passed. No page errors or external traffic.
  Candidate regenerated byte-identically, SHA256
  8f7d5cb5852e3c72dac4850078f3ec101408e59139e3284b6a707d1cbb5c3d49.
- Book 326 pages (152 diagrams), previous 325 text pages identical,
  new page visually inspected; zero Mermaid errors. No RTL change,
  hardware clock measurement, physical storage access or writes,
  native snapshot authorization or new SDK release.

### GFX2a (2026-12-30)
- Actual DOS1f0 native Writer full draws: 14 captures, twelve
  candidate pairs, four repair/two present-only, six fallback.
  All accepted full 204960-word surfaces and carried alternating
  receipts match. Odd adjacent bytes verified, glyph/paper underlay.
- Native masked-word helper 199 isolated instructions: 381 actual
  synchronous CPU/bank cases, 16928 checks, four compiling mutants
  reject. Per-call maximum 377 clocks, 171 retires, 39 stalls;
  exact paired group ledger (only isolated repair). 272 actual
  captured native operations; fixed 400/180/40 bounds.
- Existing Writer dependency/7 mutations, geometry, guest executor
  and 19 native PRESENT regressions pass. No linked ROM changes,
  production receipt owner or physical performance claim.

Systembuch 327 Seiten, 153 Diagramme; alle 326 vorherigen
Seitentexte identisch, neue Seite visuell kontrolliert.

### ERR1 (2026-12-30)
- 178 records/15 domains and exact 72 status sites for both pinned
  ROMs; 37 real native completed shell events, passive observer
  exactly preserves status/cycles/display. Domain collisions,
  unknown/stale context and eleven catalogue schema mutants rejected.
- 216 actual linked native BASIC queue cases incl unknown status and
  invalid line, five compiling semantic mutants. Page1 +635 words,
  common and other pages unchanged. Actual synchronous Hack CPU,
  four-page loader, timer: 40 prior cases/253113 checks, 432 new
  cases/658153 checks, 40 paired reductions; exact queue and tail,
  raw status unchanged. Max 1642 logical clocks/821 retires.
- 15 paired real native full command cases; six normal paths exact
  8255176 functional retires, nine failure/cancel computation and
  results identical; formatter 7380→4819, full error events
  12503451→12514757 (+0.0904% including longer text).
- Real offline Chromium shell success/error and second-guest Editor
  error pass with unchanged source/disk and no web traffic.
  Test-only native candidate; existing SDK and DOS1f1 media owner
  unchanged, no physical board/performance qualification.

Systembuch 328 Seiten, 154 Diagramme; alle 327 vorherigen
Seitentexte identisch, neue Seite visuell kontrolliert.

### DOS1f2 (2026-12-30)
- 562 prior immutable media and 102 new lifecycle checks; 45
  independent Python metadata vectors, 17585 field/vector assertions,
  13 compiling semantic mutants rejected including three actual
  runtime hook omissions. Exact dense values, generation and phase.
- 868 actual native record observations across SDK and boundary
  pairs; 87 sector completions/22272 words each, exact prior guest
  traces. Original 8521471 functional retires, 44 sectors/11264
  words. Empty/full/mixed and correct-pin invalid file padding
  tested: native READ ERROR 13 revokes evidence.
- Original Writer 42811426 and BASIC 25934736 functional
  instructions identical, prior BASIC selector counters unchanged.
  Real offline Chromium authorized MOUNT, lookup/launch/no-match,
  alternate image/TYPE, ordinary remount, late chooser/reset.
- Actual record/cache/result/retained header corruption, malformed
  pinned volume, pending boundary, forced header, stale arm and
  retirement rejected; native marker/stage zero, no bank218
  publication or physical timing claim; source-only host adapter.

Systembuch 329 Seiten, 155 Diagramme; alle 328 vorherigen
Seitentexte identisch, neue Seite visuell kontrolliert.

### GFX2b (2026-12-30)
- GFX2a pinned actual full Writer capture regenerated; four repaired and
  two unchanged target-surface cases agree over all 204960 words.
- 162 synchronous CPU/bridge/window cases, 115206 checks, six compiling
  mutants rejected. Exact inactive addresses, directions, masks, saved
  buffers and untouched tails; five injected DDR failures remain
  pending/fail-stop and two injected selector mismatches return 4.
  A deliberately premature-success implementation failed the test.
- Per repair 68 reads/68 writes, selector writes 136→8, paired isolated
  logical clocks 23834→17038 or 24582→17065/17085; 416 isolated words.
  Same delayed RTL backend domain, not full-emulator cycles or board
  timings. Max single invocation 15485 clocks / 7127 retired instructions
  across the tested cases. Fixed JSON ledger and reproduction.
- Previous GFX2a single-word baseline rerun: 381 cases, 16928 checks,
  four mutants, exact prior ledger. Reference planner four tests;
  clip 279 guest + RTL cases, 7112 RTL assertions; native functional
  PRESENT 19 and FILL 70 cases (212739 independently compared words),
  seven graphics model tests. Strip ledger regenerated byte-identically.

Systembuch 330 Seiten, 156 Diagramme; alle 329 bisherigen
Seitentexte identisch, neue Seite visuell kontrolliert.

### M11g (2026-12-30)
- RED shared call option missing; GREEN explicit shared lowering tests,
  including nested arguments, disjoint frames, every-entry initialization,
  eight-deep call graph, repeated helper arrays and early value return.
  Six transactional faults (stack/budget/output), one corrupted return
  ID, nine invalid source fixtures, six compiler mutations detected.
  501 preceding C0.3–0.7 programs byte-identical, C0.8 default stable.
- Native assembled guest and actual CPU RTL fixture: 86 cases, 1805653
  retires, independent expected results/outputs/status and permitted
  memory access. Paired same-source inline/shared test values 0/92/168,
  static ATX 100→76 or 92→68, logical CPU clocks 12854→19626,
  16470→23242, 14494→21266; asynch RAM/ROM no holds, not board timing.
  Fixed JSON gate; higher cycles are an explicit opt-in size tradeoff.
  CSHARE.C inline capacity rejection, shared result 42.
- 62 accepted source fixtures, six runtime-fault sources, corrupted
  return ID and recovery. C0.8 previous 52 sources byte-identical to
  the pinned pre-M11g compiler; fixed aggregate SHA256
  4b57f1206586df99e3cbe489bcdc4c1f562d35ac03a5c42df2b8eec7b820b881.
  553 prior C sources verified in total; final 69 C/BASIC/Jack/
  system/control-flow unit methods pass.
- Exact extracted C09 kit: 36 members, all 84 SDK32 original disk
  entries identical, 18 C entries. Offline Chromium exercised nine
  native examples, OPEN CSHARE.C exact source, independently compiled
  OWN.ATX using packaged --shared-calls, ZERO fault without partial
  output, CDIV recovery and demo reset. No JS/network errors or
  disk modifications. Kit still uses original SDK32 ROM.
- Separate C book 22 pages, 11 diagrams, ten beginner lessons;
  all pages overview, changed/new pages visually inspected.
  System book 331 pages, 157 diagrams, prior 330 page texts identical,
  new page visually inspected. Both structure validators pass;
  no Mermaid errors.

### HDL-NAME1 (2026-12-30)
- RED Verilator 5.032 parsed the 135 selected files and rejected four
  existing reserved mailbox instance identifiers. GREEN 135 files parse,
  native FILL/PRESENT hierarchy elaborates, 385 nonfatal warnings as
  inventoried (not warning-free lint). Rename only; reversing the new
  identifier recovers all 19 changed existing files exactly.
- 180 exact renamed hierarchy references in eight Tcl and seven Python
  files. Tcl mock 97 fixtures (8 positive, 89 negative) unchanged;
  four additional deliberately stale candidate paths rejected before
  any timing exceptions. No broadening of selectors or timing waivers.
- Paired actual Icarus audio and seven NE2000 CDC suites plus Yosys
  flattened structural audits: 6622402 explicit RTL checks on each
  side; 64 PASS and 112 total normalized PASS/finish-time records
  pairwise identical. Actual audio 535 checks/512 bits/1 fault event.
  Largest authorized topology 9388 FF bits, 2391 bundled capture bits,
  28 controls/20 reset names as before. No extra raw crossings/SCC/latch
  in tested structural suites; no vendor STA, physical or ROM claim.
  Fixed Spec/atlas_hdl_mailbox_name_paired_v1.json.
- Fresh new `--full` test entry point passed the fixed paired ledger
  after the independent before/after runs. Systembuch 332 Seiten,
  158 Diagramme; alle 331 bisherigen Seitentexte identisch,
  neue Seite visuell kontrolliert, keine Mermaid-Renderfehler.

### M10-ROMBANK9e (2026-12-30)
- RED Verilator missing distinct ATB2 module. GREEN actual ATO2 and
  synchronous eight-page store over relative ATB2 bus, two complete
  90112-word images independently pinned SHA256
  9a680064e9e2b26d2b2a33b0249e926ff1b72631605e536bae01cbee50b561dd.
  12261711 checks, 360462 typed replies, 3610392 reads/6127946 writes,
  19476753 logical cycles. Separate written/verified register counts
  65535/65536/90112, actual eight published selects and first/last
  stored bank words. Common-PC selector restriction respected.
- Invalid ninth page, out-of-range word 90112, reserved CTL/address/
  data fields, missing thirteenth field, partial operations, busy
  staging, duplicate GO, stale identity, wrong ACK, wrong ATO profile
  and dropped lease; exact accepted/acked counts, one final revoked RUN
  unacked. No CPU release on concurrent correct ACK and lease loss.
- No physical HPS bridge, CDC, full real CPU program or board timing
  claim in this same-clock fixture; prior ROMBANK9d covers isolated
  actual CPU execution. Fixed ATB2 budget JSON; ATB1 unchanged.
- Seven compiling semantic mutants rejected: truncated address, truncated
  eighth-page count, missing mandatory word, truncated status count,
  wrong typed profile allowed, discarded data and unchecked ACK identity.
  Fixed ATB2 ledger freshly regenerated byte-identically twice.
- ATB1 full same-clock regression before and after the new module:
  4327928 checks/131081 replies/1312959 reads/2097349 writes/6820665
  cycles exactly unchanged. Yosys generic cell/FF bits ATB1 258/440,
  ATB2 277/443; no latch or SCC. Standalone ATB2 lint clean, all-selected
  source compatibility test 136 files parses and chosen top elaborates
  (386 nonfatal warnings, one extra timescale warning for new module).
- Systembuch 333 Seiten, 159 Diagramme; alle 332 bisherigen
  Seitentexte identisch, neue Seite visuell kontrolliert,
  keine Mermaid-Renderfehler.

## DOS1f3 stage-only
- Five paired native functional images, 430 records, 6880 bank writes
  and 6880 readbacks, exact independent Python CRC vector words;
  18 images × 16 generations independently calculated.
- Transient, persistent, torn native readback, altered lease, invalid
  volume and reset/remount/forced-header faults reject stage authority.
  Default unarmed paths and later ordinary LOOKUP traces retain
  identical guest counts. No marker1 or ready2/native mounted count.
- Synchronous CPU/store/adapter: 12 cases, 26 sectors, 1297113 retires,
  2652509 checks, 1104 writes, 1097 readbacks, 12 IRQs, missing-page
  fail-stop; private query denied in pending state, marker1 rejected.
- Fixed ledger in Spec/atlas_dos_native_stage_cycles_v1.json. No
  production ROM/SDK or physical board/HPS/media change.
- Four actual native guest semantic host mutants rejected, including a
  transient live-lease corruption after receipt. Fixed ledger rerun exact.
- Actual offline Chromium: complete native stage and exact record words;
  lookup/unarmed remount/reset revoke; zero network or page errors.
  Unmodified secondary Writer 42811426 and BASIC 25934736 functional
  guest instructions identical on both builds.
- Systembuch 334 Seiten/160 Diagramme, alle 333 bisherigen
  Seitentexte identisch; neue Seite visuell kontrolliert,
  keine Mermaid-Renderfehler.
- Existing DOS1d1 default synchronous fixture rerun: 2616779 checks,
  1273580 retires, 25 sectors, 1104 writes, 1097 readbacks and 11 IRQs,
  matching the prior baseline exactly.
- Existing DOS1d2 default synchronous reader rerun: 11 parser/19 query
  cases, 420 queries, 82 sectors, 12126502 retires, 30261176 checks,
  7152 writes, 11887 reads (4742 query), 450 IRQs, one bus fail-stop;
  exact preceding reader baseline retained.

## M10-ROMBANK9f — explicit ATB2 typed host through real isolated CPU
- 72 relative-register boundary scenarios including profile/signature,
  malformed or inconsistent split status, 17-bit address, eighth-page
  count, identity exhaustion, complete staging including zero word,
  stale epoch/sequence, pending readback, typed reply and RUN state.
  13 compiling semantic host mutants rejected. Existing profile/image
  preflight independently rejects 22 invalid cases.
- Complete pinned 90112-word IR2 passes actual same-clock ATB2/ATO2
  and synchronous CPU fixture; zero retires/bank switches before RUN
  ACK; after 1000 ticks all eight bank-signature masks 255/255,
  8 bank switches, no trap, receipt has no physical access authority.
  180228 GO/ACK; 7125011 reads /3063876 writes /10189904 logical
  ticks, 49152 high-address transfers incl. 24576 CHECKs.
- Actual register-boundary fault injection: forged HALT reply and last
  wide readback never acknowledged; lost actual RUN ACK revokes without
  retry; denied supervisor revocation remains unconfirmed until separate
  actual cleanup. Total 540684 GO /540681 ACK, 21375051 reads,
  9191619 writes, 30568015 logical ticks; three confirmed failure
  revocations, one detected unconfirmed, one actual explicit cleanup.
  No further CPU retires after confirmed lease loss.
- Existing ATB1 pinned real native host regression exactly
  1330486 reads,1572941 writes,98308 ACKs, native signatures/IRQ.
  Existing same-clock ATB2 bridge regression exactly 12261711 checks,
  360462 replies,3610392 reads,6127946 writes,19476753 ticks. No
  production ROM/physical HPS/CDC/Qsys/board or SDK changes.
- Systembuch 335 Seiten/161 Diagramme; alle 334 vorherigen
  Seitentexte identisch, neue Seite visuell kontrolliert,
  keine Mermaid-Renderfehler.
- Final version including drain guards: full actual host/RTL fixture
  freshly rerun, exact machine-readable budget reproduced byte for byte.

ERR2a — exact ERR1 functional diagnostic evidence candidate:
- Rebuilt both pinned host profiles; unchanged exact 57344-word ROM
  and SDK32 media, 72 status sites, 4 BASIC commit writers, six
  input-profile mutations.
- 37 actual paired native shell responses; 31,583,286 functional guest
  retirements on each side, exact screen hashes/status/counter.
  Native GUI launch/event/close and BASIC INPUT pending/cancel paired.
- 23 lifetime/terminal cases, including all four genuine guarded
  non-return paths, false quarantine, delayed screen commit, raw and
  detail fault injections, counter wrap and lifetime revocation.
- Eight compiling semantic observer mutants rejected. Actual offline
  Chromium validated native BASIC, GUI and old object retirement after
  UI reset and media change; source image unchanged, no web/page errors.
- Existing ERR1 original 37 shell events, five catalogue tests, 15
  paired BASIC native events reproduced prior pinned ledgers; original
  browser second-guest Editor diagnostic passes unchanged.
- No added guest instruction, ROM word or new SDK; JavaScript observer
  overhead and board timing not measured. See
  Spec/atlas_error_receipt_contract_v1.md and fixed JSON ledger.
- Systembuch 336 Seiten, 162 Diagramme; alle 335 vorherigen
  Seitentexte identisch, neue Seite visuell kontrolliert, keine Mermaid-Renderfehler.

## DOS1f4a publication preflight
- Four actual native paired images (0/5/84/256 entries): matching
  independent metadata/CRC, 5,520 stage writes and readbacks plus
  5,520 check reads; identical MOUNT/LOOKUP text, same disk sectors.
  Denied stale/forged pins, state/marker-only forced return, native CRC
  failure, CRC-valid retained mutation, unarmed remount and reset.
- Actual synchronous CPU/store/adapter 12 parser cases, 16 preflight
  gates, 544 check reads, 2,893,401 retires, 5,748,563 checks, 2,208
  staged writes, 2,745 total reads, 18 IRQs; no native query access in
  checked state; missing-page fail-stop. Prior stage-only RTL exactly
  1,297,113 retires, 2,652,509 checks and original functional ledger.
- Non-opt-in boot unchanged; ordinary response adds six guest
  retirements at aligned boundary; paired Writer 42,811,426 →
  42,810,966 and BASIC 25,934,736 → 25,934,745 retirements with
  existing functional assertions. Exact ledger and reproduction in
  Spec/atlas_dos_native_check_v1.md. No physical timing or SDK claim.
- Two compiling mutants (native CRC comparison skip and host retained
  bank revalidation skip) rejected. Actual offline Chromium checked
  native receipt, lookup/remount revocation and retired prior CPU
  after reset with no external traffic or page errors.
- Systembuch 337 Seiten/163 Diagramme; alle 336 vorherigen Seitentexte
  identisch, neue Seite visuell kontrolliert, keine Mermaid-Renderfehler.

## M10-ROMBANK9g — distinct wide asynchronous native path
- Verilator 5.032: two complete pinned 90,112-word images per ratio,
  SHA256 d9a27d02282eb56eaceb7eafb229b5a760512b3baaa0ebe3ef1bf96ea61eff31.
  7/11: 38,728,371 checks, 360,461 typed replies,
  2,923,216/6,127,905 host and target reads/writes,
  9,050,891 exact source/target payload comparisons,
  9,051,120 stalls, 81,461,497 device cycles. 13/5:
  38,638,241 checks, 360,461 replies, 2,900,678/6,127,905 host
  and 2,900,678/6,127,906 target reads/writes, 9,028,353 exact
  source/target payload comparisons, 9,028,583 stalls, 176,058,788
  device cycles. The single original unacknowledged staging write
  during changed-master fault at 13/5 is now explicitly audited;
  no replacement write, no replay, staging revoked. Both reset
  aborted accesses never accepted. Native first-run signatures
  255/255, eight changes, 506/515 retirees. Matching RUN-ACK at
  destination loses lease in second image; no new native retirement.
- Three compiling mutants rejected (missing dedicated word field,
  CDC high-address-bit drop, immediate lease loss ignored). Combined
  lint only existing nonfatal TIMESCALEMOD warnings. Original
  ATB1 async exact 7,238,286/7,221,903 checks, prior device cycle
  budgets; ATB2 same-clock exact 12,261,711 checks/360,462 replies,
  19,476,753 cycles. No actual FPGA/HPS timing claim.
- RED default full/wide/native project source inventory: old
  generator picked up unused logical-only ATB2 module added in 9e.
  GREEN explicit exclusion; existing QSF/SDC/QPF byte-identical,
  52 FPGA pins/304 HPS assignments, 9/13 SDC Tcl fixture cases.
  Existing source-only ATB1 Qsys exact 38-file ZIP, SHA256
  be2a24ba447a83a452db7532ecfc8098e25c3019408c8cecdc698372408467e0.
  No programming file or physical address change.
- Systembuch 338 Seiten/164 Diagramme; alle 337 vorherigen
  Seitentexte identisch, neue Seite visuell kontrolliert,
  keine Mermaid-Renderfehler.

## M10-ROMBANK9h — real cold DOS preflight in bank4
- RED explicit profile unsupported; GREEN source/image verified IR2
  90,112 words SHA256 a32518870394d7cd08211d8c13692f9f2829fcf13bf8e784166fbd82d94c1192,
  exact legacy IR1 image, rejects implicit upgrade/reserved selectors.
  Common/page0–3 old ordinary labels and instruction paths retained;
  only checked gate relocations and deliberate cold entry changed.
  Five added gates, common 24,351; bank3 7,530 (662 free);
  bank4 597 (7,595 free). Three reserved bank entry stubs.
- Four paired actual functional native images, 345 records, 5,520
  capture writes/readbacks and 5,520 second check reads, identical
  outputs and disk sectors; every successful cold check +34 retires,
  ordinary boot/MOUNT/LOOKUP and stage-only exact vs old check.
  Actual failure unwinds 4→3 without grant; original and relocated
  full fault suites pass, including forced return/CRC-valid retained
  corruption. Two semantic mutants rejected. Exact paired Writer
  42,810,966 and BASIC 25,934,745 retirements in both profiles.
- Actual synchronous 8-page CPU/store/adapter 12 parser cases/16
  preflights, 544 protected check reads, 2,946,901 retires,
  6,117,612 checks, 2,256 stage writes, 2,793 reads, 18 actual IRQs
  (6 page4), 468,942 page4 retires, 29 cold selector requests,
  missing fifth/fourth bank fail-stop. Extra missing fifth test
  stages 48 words before rejecting preflight; actual private query
  denied from checked state. Prior F4a exact 2,893,401 retires,
  5,748,563 checks; F3 exact 1,297,113 retires, 2,652,509 checks.
- Actual offline Chromium real checked MOUNT, lookup/remount
  revocation, old CPU retirement via reset; no external traffic or
  page errors. Fixed machine-readable paired ledger reproduced.
  No physical timing, SDK, native file authority or board release.
- Systembuch 339 Seiten/165 Diagramme; alle 338 vorherigen
  Seitentexte identisch, neue Seite visuell kontrolliert,
  keine Mermaid-Renderfehler.

## DOS1f4b1 — actual native post-LOOKUP preflight (isolated)

- Explicit source-only IR2 90,112-word image, common 24,402 (+51),
  bank3 7,536 (+6), bank4 1,086 (+489), 51 gates. Prior IR1/IR2 pins exact.
- Real paired 5/84/256-record images: 5,520 additional protected reads,
  no changed staged words or sectors, exact visible text. Successful
  cold cost +68,688/+1,145,851/+3,500,610 functional retires. Actual
  SDK32 RUNGUI COUNTER.ATX owner issuance after receipt withdrawal.
- Ordinary unarmed/stage boot/MOUNT exact; TYPE lookup +6, GUI font+
  launch+close -1 due polling alignment. Writer +81 (42,811,047),
  BASIC +2 (25,934,747), exact normal output assertions retained.
- Synchronous CPU/IR2 store/bank adapter: 10 recheck cases, 64 additional
  protected reads, 4,058,012 retires, 8,168,301 checks, 2,736 writes,
  3,817 reads overall, 29 IRQs (17 bank4), 67 cold selector requests.
  Actual private query denied even after checked recheck. Prior IR2 RTL
  exact 2,946,901 retires/6,117,612 checks. Fixture trusted shell context;
  real functional host tested separately. Both native CRC-skip and host
  retained-comparison-skip mutants rejected. Actual offline Chromium
  positive/missing TYPE and reset, zero page errors/network requests.
- Detailed fixed ledger: `Spec/atlas_dos_native_lookup_recheck_cycles_v1.json`.
  No physical timing, release or persistent storage claims.
- Systembuch 340 Seiten/166 Diagramme; vorherige 339 Seitentexte exakt
  unverändert, neue Seite gerendert und visuell kontrolliert.

## GFX2c — capture-only linked Writer receipt, isolated IR2

- Exact previous DOS1f0 base, explicit IR2 common 24,552 (24 spare),
  page4 1,162, 46 gates, reserved banks5–7 trap; prior IR1/IR2 DOS
  pins unchanged. New read-only protected capture, no surface writes.
- Real 14 paired complete front/back images and 13 pre-caret papers,
  13 status-last receipts, 442 protected reads, 3,892 observed region
  stores, same 6,735 blits/14 presents. Capture cost +3,077..3,600
  guest retires per changed frame; total +46,012. Whole Writer
  42,811,426 → 42,857,755, BASIC/Editor 25,934,736 → 25,934,749.
- Actual synchronous IR2/store/CPU/adapter/PRESENT fixture, delayed
  VGA+mode and two actual separated pending events, 14 cases including
  missing fifth bank, 490,992 checks, 25,877 native retires, 204 reads,
  4 committed receipts, 4 actual timer IRQs, 32 data selector writes.
  Status after both restored selectors; no frontend word access.
- Actual offline Chromium GUI/TEXT, font menu, no-op/changed frames
  and close. Eight functional faults and three compiling mutants
  rejected. Actual normal BASIC and other app close/relaunch pass.
- Real 251-line BASIC successfully indexes all 224 phase-local words;
  prior DOS1f0 and GFX2c both fail-stop on next real LOOKUP at native
  RAM3277=834 check. No receipt consumed. Pre-existing collision is
  tracked as blocker; do not merge. No physical timing or SDK release.
- Fixed exact ledger `Spec/atlas_writer_dirty_receipt_cycles_v1.json`.
- Systembuch 341 Seiten/167 Diagramme; alle 340 vorherigen Seitentexte
  exakt unverändert, neue Seite gerendert/visuell geprüft, keine
  Mermaid-Fehler.

### BASIC1PHASE — long BASIC foreground lifetime (isolated)

- Actual long success/error/INPUT resume/cancel, both profiles:
  2,561 overlapped index stores, 2,560 bounded sweep stores, 4 acquires/
  releases each. Exact cache/font/disk/output, next TYPE/MOUNT/RUNGUI;
  old next native LOOKUP trapped. Ten guard faults, three compiling
  mutants rejected. Both actual offline Chromium profiles passed.
- Native synchronous CPU/store: IR1 9 cases / 3,194,850 checks /
  2,298,215 retirements; IR2 combined 9 cases / 3,293,266 checks /
  2,298,303 retirements. Both four actual timer IRQs. Combined capture
  and PRESENT RTL 14 cases / 490,599 checks, four actual IRQs and
  four receipts. Paired 14 full surfaces and 13 papers exact.
- Paired actual long terminal 2,031,989 → 2,047,832 guest retirements;
  regular Writer and BASIC/Editor workloads +0.46–0.47%. No physical
  speed or test claim. Ledger Spec/atlas_basic_dos_phase_cycles_v1.json.
- System book 342 pages/168 diagrams; all 341 prior page texts unchanged,
  new page checked visually and no Mermaid errors.

### M11h — Atlas C 0.10 optional direct checked shared return

- RED fast selector absent; GREEN 67 valid sources, 6 runtime fault
  sources, 15 corrupted return IDs across three callsites, 9 invalid
  sources and four targeted mutants rejected. CLI three modes,
  mutual exclusion and non-overwrite checked. 71 C09 shared source
  outputs exact fixed aggregate pin; 553 earlier default programs
  remain byte-identical. 80 broader unit methods passed, including all seven FastShared methods.
- Actual CPU RTL 117 cases / 2,526,228 retirements, 18 paired
  measurements (6 sources x 3 modes). Fixed ledger reproduced byte
  identical; original C09 RTL 86 cases / 1,805,653 retirements and
  exact previous ledger unchanged. Direct dispatch saves 4.67–7.73%
  vs C09 in six cases (one static ATX instruction per site); inline
  remains faster. No physical clocks or ROM changes.
- C10 kit: 39 members, all 102 C09 disk entries and 18 C source/ATX
  examples identical; two new CFAST files. Exact embedded SDK32 ROM,
  extracted CLI, original immutable disk, 10 native program
  transcripts, OPEN CFAST.C and OWN/transaction fault/recovery in
  browserless native Runtime core. DOM test blocked by unavailable
  local Chromium IPC; not a new browser/UI or physical acceptance.
- Offline source PDF: system 343 pages/169 diagrams, all 342 old
  page texts, bookmarks and links unchanged and four sample pages
  pixel-identical; C 24 pages, 12 diagrams, 11 lessons, full page
  overview/new lesson reviewed. Reproducible alternate renderer
  documented while normal Chromium pipeline temporarily unavailable.

## DOS1f4b1-PHASE — explicit host-derived BASIC isolation

- Exact predecessor and candidate pins in
  `Spec/atlas_dos1f4_basic_phase_v1.md`; both previous phase ROM pins,
  the original DOS1f4b1 functional ledger and old isolated RTL ledger
  reproduced. No changes to released SDK32.
- Actual pinned JS runtime long BASIC entry modes (unarmed, stage,
  checked, rechecked), INPUT resume/cancel/reset/retire, fresh MOUNT
  and checked recheck/owner; eight phase-specific guard fault cases,
  ten inherited core faults, four compiling mutants rejected. 45
  metadata vectors, independent CRC oracle, 12 prior recheck faults;
  three protected recheck workloads and six ordinary paired paths
  exact outputs, reads, storage and no native read grant.
- Synchronous CPU/store 16 cases / 3,801,307 checks / 2,684,132
  retirements / 558,665 reads / 281,593 writes / five actual IRQs,
  exact per-release 640-word sweep, six rejected inert-state faults.
- Paired long BASIC 2,032,001 → 2,047,872 functional guest instructions
  (+0.78%), exact screen, result, cache, font and immutable disk; old
  next lookup traps, new actual GUI launch succeeds. Ordinary full
  Writer +0.47%, full native language +0.47%. Exact ledger
  `Spec/atlas_dos1f4_basic_phase_cycles_v1.json`. No hardware cycles.
- Offline PDF addendum: system 344 pages, 170 diagrams; all 343
  previous page texts/links/outline and four rendered samples exact;
  new page 344 rendered and visually inspected. DOM/physical open.

## DOS1f4b2a — exact host application load/owner receipt

- Exact pinned host rebuild; native ROM and physical page geometry
  byte-identical to DOS1f4b1-PHASE. Six paired actual launch/close cases
  including maximum 4096-byte ATX3 and timer IRQ at actual state14
  store: 59,014,145 guest retires and 2,330 IRQ entries/returns per side
  exact, identical text, storage and protected metadata counters.
  34 actual file READ requests/strobes/completions, 8,704 padded
  file-word stores, 8,074 native opcode/operand reads, 4,037 validated
  instruction decrements, 8,146 exact code-word stores. Host-only trace
  adds no guest instructions; no physical speed claim.
- 38 further fault/lifecycle cases: 37 denied proof (including valid
  native program execution after same-checksum sector/stage/copy
  mutation, decoded incorrect stores restored, wrong LBA replacement,
  forced checksum/validator/loader/owner/render PCs, stale scope/owner,
  reset, retire and exhaustion) plus actual fresh owner2. No native
  valid marker/READY or owner publication marker6. 21 independent
  checksum-preserving semantic mutations and nine compiling mutants
  rejected. 46 independent media vectors, 19 valid metadata; CRC oracle
  for 16 generations. Actual host NO proof on unrelated TYPE/BASIC.
- Fixed `Spec/atlas_dos1f4_app_proof_cycles_v1.json`; previous checked
  lookup and BASIC-phase functional/RTL ledgers preserved. The new
  host is not HDL; existing 16-case/3,801,307-check RTL verifies the
  unchanged native path, not a new native proof gate.
- Offline PDF addendum: system 345 pages/171 diagrams, old 344 pages'
  text, links and TOC exact, 4 pixel samples exact, new page rendered
  inspected. DOM/physical/persistent/public file ABI remain open.

## DOS1f4b2b — owner-bound native grant, isolated fixture

- Exact linked IR2/pinned HTML rebuild; prior b2a host and native phase
  flags remain reproducible. Four paired actual shell launches with
  84 records, each 1,344 extra protected reads and no new writes,
  identical text/legacy sector counters, 1,146,459–1,146,528 extra
  functional guest instructions for the one-time cold validation.
  Ordinary app-only launch/event/two mode switches/close +14 total
  guest instructions. Prior BASIC phase long runs +26 each, exact
  lifecycle/fault results apart from IRQ-dependent step alignment;
  previous metadata recheck and b2a host proof on the new profile pass.
- Actual real owner fixture private QUERY/FILE: verified LETTER.TXT
  directory index50, 36 bytes/18 exact words; owner stamping, ticket,
  pending busy, wrong handle/EOF, file/owner closure correct. Same-mode
  event retains, mode switch/close revokes, new owner2 cannot reuse
  old token. 37 host fault/lifecycle cases, e.g. CRC-valid changed
  protected records, forced commit return, owner/lease withdrawal,
  pending file trap, unknown BASIC-entry marker1/6/request retained,
  private mid-query/mid-file changed record, cache, checksum corruption.
- Native CPU/store/bank RTL: 23 cases including max256, six positive,
  4,300,292 checks, 3,971,423 retires, 4,624 read requests (incl query),
  three actual IRQs and 40 selector requests. Seven native publication
  writes exact order, READY2 last. Six compiling RTL machine-code
  mutants and six host semantic mutants rejected. No physical timing.
  Fixed ledger `Spec/atlas_dos1f4_owner_publish_cycles_v1.json`.
- Offline system PDF addendum: 346 pages/172 diagrams, old 345 pages'
  text, links and TOC exact, 4 pixel samples exact, new rendered page
  visually inspected. No public SYS/file ABI, persistent writes,
  new SDK or physical/DOM acceptance.

## ROMBANK9i cold diagnostic source and host regression

- Exact b2b ROM and SDK32-based candidate chain reproduced. New common
  24,306/24,576 vs 24,573; page4 2,953 vs 1,881; one additional linker
  gate. Old default and previous explicit profile pins unchanged.
- True synchronous CPU/instruction-store RTL: 232 paired message cases
  (29 × four caller selectors × two timer conditions), 10,776 vs
  56,552 retirements, +192–198 per response (+384–396 logical clocks),
  29–30 extra read and 13 extra write intents, zero bank data waits.
  Exact D, A continuation, application RAM and ordered output stores;
  two explicit selector writes, prior selector restored. 282,853 +
  355,481 + 172,116 fixture assertions = 810,450. Nine denied cases,
  including real four-page publication with missing page4 rejected
  and linker readback routed to common FAIL. Four compiling
  machine-code mutants rejected. Four non-static source bodies and
  three invalid opt-in variants rejected. Initial linear dispatch
  exceeded the proposed 280-instruction bound; balanced direct
  dispatch now stays at 198 or below. Icarus emits its existing
  constant-select always_* compatibility warning.
- Functional exact b2b/ROMBANK9i: 18 paired actual shell commands,
  9 cold (+192–198 foreground retirements), 9 hot (0 difference).
  12 actual Writer keyboard/mode operations, exact full framebuffer
  and guest-state hash; unchanged foreground retirements. Raw timer
  IRQ instruction differences counted separately. Previous native
  owner 23-case RTL ledger exactly retained (4,300,292 checks);
  four actual owner publications, 37 host fault/lifecycle cases,
  private 36-byte fetch/close, ordinary app-only path exactly
  unchanged. Long-source BASIC exact paired JSON ledger unchanged
  including suspended INPUT and error paths.
- Technical PDF offline strict append 1 page, 1 diagram; 347 pages,
  173 diagrams. Prior 346 pages text, links and TOC entries exact;
  four representative pixel samples exact, new page rendered and
  visually checked. Canonical full browser renderer and physical
  acceptance remain open; no new SDK or public SYS release.

## DOS1f4b2c exact private file host witness

- 8 paired actual native loads, lengths 0/1/36 (two)/511/512/513/4096,
  5705 total payload bytes, 15 sector lines/3840 staged words,
  2854 individual FETCH words exact; no extra normal guest
  instructions, forced timer interrupt +12. Independently generated
  SDK32 bounded data fixtures and record oracle. Actual baseline
  same-sum local HAL tamper accepted status1 and changed word;
  candidate refuses proof/revokes native lease.
- 35 further scenarios including actual fault injection, rejection,
  positive lifecycle and previous counterexample. False tickets,
  wrong LBA, wrong/omitted/duplicate reads and stores, same-sum
  substitutions, late/fabricated completion, mode/owner/reset/retire,
  protected FETCH corruption, close/reopen, EOF and oversize tested.
  12 independent malformed expectations rejected. Three deliberately
  forced completion scenarios can still return native status1; no
  proof, revoked lease, subsequent native FETCH denied. No public
  syscall/physical integrity claim. See fixed machine-readable ledger.
- Prior exact cold/hot and owner functional fixed ledgers passed.
  Candidate physical instruction image byte-identical to ROMBANK9i;
  no additional native cycle/ROM cost. No canonical DOM or physical
  board qualification, persistent writer or new SDK release.

- Strict offline PDF append: 348 pages/174 diagrams, prior 347
  pages exact text/links/outline and four pixel samples; new page
  rendered and visually inspected. Canonical full browser remains open.

## DOS2a AtlasFS persistent host generation transactions

- 21 actual Python test groups, including 32,767-sector maximum
  and 256-directory-entry boundary, exact byte reopen and no-op.
  Actual pinned production C read-only media old/new/old comparison,
  bounds/write rejection. Explicit confirmed blocked read/write LBAs,
  five exhausted/terminal I/O code cases, transient/short retries,
  stage readback errors and same-sum change, precommit/during-commit
  corruption, stale receipt, inaccessible/nonregular source,
  lock, safe CLI. Ten pre/post commit fault boundaries, two rename
  call uncertainty cases and six actual subprocess exits/reopens.
  Ordered actual syscall adapter fsync and readback checks. Seven
  runnable mutants rejected. Existing v1 codec 10 groups pass.
  Fixed group ledger `Spec/atlasfs_generation_tests_v1.json`.
- Regular Linux filesystem only; no physical SD power-loss test,
  no FAT32 commit guarantee, no native guest WRITE/public SYS.
  ROM unchanged by construction. Host overhead is not a measured
  guest or hardware timing result.

- Strict offline technical PDF append: 349 pages/175 diagrams.
  Prior 348 pages exact text/links/outline and four pixel samples,
  new page visually inspected. Canonical full browser remains open.

### CODE1 (2026-12-30)
- Rebuilt exact pinned app/owner/cold/file-proof candidates plus
  independent SDK32 metadata vectors. Four actual paired owner
  launches; 336 CRC records captured and compared to exact
  relocated linked bytecode, bit oracle and native interpreter.
  1,099,390 CRC retirements each, 95.89% of measured extra
  instructions; same output, sectors and owner/IRQ balance.
- 512 arithmetic input pairs / operation, 372 CRC functional
  cases. Actual synchronous CPU + fixture: 288 CRC and 9,216
  integer profiles, modeled waiting at 0/1/3. Independent result,
  boundaries, exact I/O sequence, scratch guard, cycle accounting.
  Inert device RED; four semantic mutants rejected for each.
- Actual Yosys 0.52 Cyclone-V mapped primitive netlists, check
  zero problems; Icarus 12.0 exact replay 192 CRC + 4,608 integer
  cases, same cycle rows as source. No physical ALM packing, route,
  STA, bus controller or FPGA board speed claim.
- Exact machine-readable evidence and execution commands under
  `Spec/atlas_codesign_review_v1.md`. Full production ROM and bus
  unchanged; no new SDK/physical release. FPU section is external
  vendor reference latency/area and proposed measurement only.
- System book strict technical append: 352 pages, 178 diagrams.
  Prior 349 pages exact text, links and TOC, four exact pixel
  samples; new three pages visually inspected.

### CODE2a (2026-12-30)
- Inert endpoint and inert optional-driver RED; 13,470 endpoint
  checks/36 sessions, five runnable mutants rejected. Exact
  count/bit-order/ready/busy/done/abort, reset/disabled,
  partial-result zero and illegal-access fault tested.
- Actual synchronous CPU six profiles/32 inputs each:
  missing capability, working endpoint, stuck BUSY/timeout,
  wrong count, start fault and result status fault.
  Full register sequence, status, exact output, immutable
  buffer/guards, bounded fallback verified. No actual top,
  banked owner, IRQ or physical integration tested yet.
  See `Spec/atlas_crc32_optional_v1.md`.
- Isolated endpoint Cyclone-V Yosys full controller mapping:
  114 ALUT, 60 FF, no DSP/M10K; actual mapped netlist has
  same 13,470 checks/36 transactions, no fit/STA claim.

### CODE2b (2026-12-30)
- Canonical map 32,768 words/193 registers/150 symbols passes;
  existing default RTL suite 76 PASS summaries. HPS-loader real
  CRC top: 32 inputs/profile cases, 1,006,878 checks, 16 actual
  timer IRQ entries/returns (14 during CRC), deliberate IRQ read
  and abort ignored; partial word loader halt and board reset,
  Classic/default, bank/screen, RMW and reserved neighbors.
  12 collision configurations/192 checks; six compiling mutants.
- Real 8-page native owner fixture: 23 cases each old, optional
  absent and present, identical 4,624 reads/3 IRQs/40 selectors;
  six positive grants each. Three fault profiles each two
  successful fallbacks, one plausible wrong result denied.
  Six compiling owner machine-code mutations rejected with
  enabled CRC. Actual max owner clocks 7,038,531→736,882.
- Actual pinned SDK32 functional guest plus independent private
  host proof, six profiles; correct payload (36 bytes) and
  revocation for positive cases, faulty CRC and CRC-valid
  changed record denied. Explicit functional test adapter only.
  No physical board or official ROM/SDK or full combined top.
  See `Spec/atlas_crc32_integration_v1.md` and exact ledgers.

- PDF CODE2b: 355 Seiten, 180 Diagramme; alle 352 bisherigen Seiten behielten Text, Links und Gliederung, vier gerasterte Stichproben waren pixelidentisch; neue Seiten 353–355 visuell geprüft.

### AES1a — shared modal alert candidate

- 1,111 native calls, 234,353 guest retirements; synchronous CPU+ROM+RAM
  fixture 858,202 checks, 236,575 retires, 473,150 logical clocks, max OPEN
  7,352 clocks and other call 628. Nine compiling core mutants rejected.
- Actual CPU/bank-window delayed peer 38 rows (6 good,8 denied,24 failstop),
  465,702 checks, 187,844 retires, 413,538 clocks; 2,518 writes,1,262 reads.
  Active frame untouched; no successful receipt on ambiguous response error.
- Three native renderer pairs exact 854×480 pixels, conditional chrome +3
  blits. Stage/install/render measured separately. Two full functional
  app/alert/restore paths using actual shared PRESENT and confirmed native
  pointer OK/Cancel; 3 PRESENTs each, exact previous screen, no data change.
  Eight additional compiling installer/renderer mutations rejected. No
  physical timing, shell API or default SDK claim. See
  `Spec/atlas_modal_alert_candidate_v1.md` for exact table and commands.
- Existing unchanged native GUI renderer 29 cases/4,402,456 guest
  retirements, linked GUI shell 19 cases/4,896,062 guest retirements,
  native desktop input 3,173 samples/496,876 guest retirements passed.
  Pinned AES1a core and renderer budget assertions passed. PDF 358 pages,
  182 flowcharts plus native screenshot: all 355 prior pages text, links,
  outline preserved, 4 raster spot checks pixel-identical; pages 356–358
  visually inspected, complete tables and screenshot present.

### AES1b — linked native modal help

- Exact current cold IR2 ROM before optional feature unchanged; new image
  common 24,555, page5 2,063 words. Old PC labels intact except generated
  gates/reserved page, binary changed only 5 anchor words plus gate links.
- Actual linked synchronous CPU + 8-bank load/readback and protected
  delayed peer 23 cases/681,634 checks, 92,884 retires, 206,106 clocks,
  1,192 writes, 852 reads, 16 precise timer returns. Stage+abort accepted
  8, denied before transfer 7, delayed failstops 8. Six runnable linked
  mutations rejected. No physical video/timing validation.
- Functional actual shell F2, exact old app pixels/state/descriptors/source,
  two actual input paths, subsequent +/- app buttons, F1/Esc, BASIC release
  sweep and new app. 4 injected errors (2 pre-display safely aborted, 2
  uncertain presentation/restore quarantined); TEXT, Editor and Writer
  denied; actual live verified owner denied before any page write and
  preserved. 8 earlier private-file proof cases exact, delta0 except test
  injected IRQ +12. Prior ordinary VERSION/MOUNT/FONT/DIR and X key counts
  exact, launch +4 guest retirements, toggle -9 incl polling/IRQ phase.
- Offline Chromium 156 direct and extracted ZIP entry path: real F2, Enter,
  pointer OK, ordinary +/- and Escape; no network/JS errors, immutable disk.
  Five archive members verified SHA256SUMS. Native screenshot and exact
  machine budget in Spec/atlas_modal_alert_shell_cycles_v1.json.

AES1b Lehrbuch: 361 Seiten (183 Diagramme); die bisherigen 358 Seiten wurden auf identischen extrahierten Text, Links und unveränderte Inhaltsverzeichnis-Einträge geprüft, vier Stichproben zusätzlich pixelidentisch gerendert. Neue Seiten visuell geprüft.

### ROMBANK9j / AES1c

- Exact old stage write trace 2,483 writes from independent old CPU reference;
  actual sync CPU + IR2 store 20 rows, 585,312 assertions, 120,812 retires,
  241,624 logical clocks; 4 timer returns, all four selectors restored,
  10 pre-entry denial and 2 delayed injection denial cases.
- 10 native alert open/close cases (Terminal menu/icon, missing 3 apps/repeat,
  invalid volume, corrupted data, malformed header after previous missing),
  3 injected graphics failures quarantined, 5 executable mutants rejected.
  Held key, drag and skipped sample ignored; zero TEXT mode writes during
  graphical errors. Independent 409920-pixel oracle + original desktop exact.
- Existing three icon launches/returns paired: launch deltas -3/-14/+508;
  close +518/+11/+518. VERSION/MOUNT/FONT/DIR +6/+6/+12/+6; Counter -33,
  ignored key/F1 round trip unchanged. Functional emulator counts only.
- Actual old F2 stage/abort RTL repeated: 23 rows, 681634 checks, 92884
  retires and 206106 logical clocks. F2 positive/fault/denied paths unchanged;
  actual live owner grant preserved, eight paired private file payload
  cases unchanged except explicit IRQ (+12). All disk images read-only.
- Chromium 156 direct and extracted ZIP actual menu/icon, Enter/mouse and
  missing Editor valid alternate image; existing Calc launch/return, no
  network/JS errors. Six archive members, exact SHA256 verification.
- Systembook PDF 364 pages, 184 diagrams; previous 361 page texts, links,
  outline preserved, 4 raster spot checks pixel-identical and 3 new pages
  visually inspected. No physical timing, overall Quartus or FPGA release.

### AES1d direct graphical desktop

- Exact AES1c 18-case baseline red: actual mode writes [0,1] at launch,
  [0,1] at close; Files [0], Terminal already graphics. Final 24 guest
  cases (12 twice) all correct. App/menu and return [1,1], error placeholders
  [1,1], desktop Esc/old X [] and only deliberate Text mode [0]; no transient
  TEXT in other 11 paths. Independent exact desktop pixels restored.
- 14 native alert cases including real malformed ATX3 version with valid
  filesystem after owner revoke; held input/drag/gap ignored, 3 injected
  graphics failures quarantined, five runnable direct-launch mutants rejected.
- Actual sync CPU+IR2 new stage 20 cases, 582488 assertions, exact independent
  2460 write trace, all four selectors + precise timer returns. Prior F2
  stage RTL 23 cases/681634 assertions and functional F2 complete; actual
  verified owner preserved and eight file proof pairs (explicit IRQ +12 only).
- Actual Chromium 156 direct and extracted ZIP click all 12 actions;
  explicit app F1 round trip separate from desktop text menu; CLI VERSION
  after deliberate menu selection. Exact framebuffer, no web/JS errors.
  Six ZIP members verified. Common ROM 23005, 1571 free.
- PDF 367 pages, 185 diagrams; previous 364 pages text/links/outline exact,
  4 old raster samples pixel-identical and 3 new pages visually inspected.

### BOOTMODE1 PC-only candidate
22 complete native boots; 58 CPU/IR2 parser RTL cases, 275639 assertions,
4570 retires, 9140 modeled clocks, 28 timer returns, 308 bounded reads.
Three executable mutants rejected. 24 direct launch and 14 native errors,
three injected graphics faults, F2, live owner and eight file proof pairs
repeated. 582488 scene RTL and 681634 modal RTL checks. Actual Chromium
extracted ZIP tested six startup paths; no external network or JS errors.
Common ROM 23730/24576. 369-page PDF, 186 diagrams; all prior 367 pages'
text and links unchanged, prior outline prefix identical, four sampled old
pages pixel identical, two new pages visually inspected. No physical release.

### ROMBANK9k — cold native boot
Common 23730 -> 23370 (1206 free), page6 2779 -> 3528. 22 paired native
boot cases identical outcomes, startup +0..820 guest retires. Actual
CPU/IR2: 105 rows, 303375 assertions, 30382 retires, 60764 modeled clocks,
52 precise timer returns, 380 bounded reads, 163 selector writes,
13798 overlay retirements. Guard failures before staged data access,
post-entry trap retains page. Four executable mutants rejected.
24 direct desktop cases, 14 alerts + three faults, 20 scene RTL rows
582488 checks, F2 23 rows 681634 checks, live owner and eight file proof
pairs and actual offline Chromium six paths verified. New screenshot
identical to prior desktop. Prior 369 PDF pages text, links and outline
preserved, four raster samples identical, two new pages inspected.

### AES2a — independent Window core and chrome
1122 actual native calls: initial 401773 -> 351137 guest retires, 1181 ->
1007 ROM words on identical normalized work area fixtures. Synchronous RTL
647441 assertions, 353381 retires, 706762 modeled clocks, 3501 state writes,
max1350 clocks. Five table + two chrome runnable mutations rejected.
Native chrome 922 words, 11 exact 409920-pixel backframes, 15 snapshot
denials with zero blits and two injected fill failures (early/partial).
Actual native browser direct/extracted ZIP 10 actions, exact frame raster,
native presentation; no JS errors/external web. Existing full OS image
unchanged. System PDF 374 pages /188 diagrams; prior 371 pages text/links/
outline exact, four raster samples identical, three new pages inspected.

### AES2b — native Window drag and properties
3296 reference-vs-native calls,1959125 guest retirements, max update752,
release1065; actual synchronous CPU/ROM/RAM 3242199 assertions,1965717
retires,3931434 modeled clocks,5420 object/global writes,28688 capture writes,
max2134 clocks. Nine core and three outline executable mutants rejected.
Two complete back-frame outline tests, twelve invalid receipt/geometry
denials with zero blits, one partial fill failure. 52 actual offline
browser states direct/extracted identical JSON and screenshots, 48
graphics-only MODE requests, native property and all edges/corners,
Esc cancel, matching controls, no JS/network errors/unmodeled I/O.
Changed move preview 131076 guest retires; clamped unchanged 674 and no
frame swap. Old AES2a native core/chrome regression passed. System PDF
376 pages/189 diagrams, prior 374 pages text/links/outline prefix exact,
four raster samples identical, two new pages inspected. No physical claim.

### AES2c — native Window descriptor transport
3296 paired actual native calls with poisoned working local table,
699 commits /2597 no writes,7418232 retired,267665 protected reads,
46833 writes. 13 fault/denial cases, four additional selector variants,
three executable mutants rejected. Actual synchronous CPU and bank-window
delayed peer full corpus 3296 calls,699 commits,6486590 assertions,
7421874 retires,18055142 modeled clocks,267799 reads/46901 writes incl
init+response-fault injection; CPU holds before accepted publication,
old authoritative snapshot intact. Actual offline banked browser 52
states and pixels identical to AES2b, graphics-only presents unchanged,
5872206 vs5631051 guest cycles (+4.28%). Conservative transport profile
not hardware timing. Prior AES2b HTML exact unchanged. PDF 378 pages/
190 diagrams; prior376 text/links/outline prefix exact, four raster
samples identical, two new pages viewed.

### AES2d — real native Calc window envelope
Actual SDK32 Calc, native graphics only launch and X return, translated
+/- actions, old local coordinate ignored, half-open X and drag-off
cancel, F2 native modal/pointer/restore, F1 native frontend roundtrip.
15 invalid copied app records denied before blit or present; isolated
second chrome fill fault leaves front surface unchanged. Synchronous
CPU + IR2 actual image: 3186 record and 1737 hit cases,2231058 assertions,
1569798 retires,3139596 modeled clocks,98012 bounded reads,3468 selector
writes. Five executable linked mutations rejected (including actual
modal-poll scope failure reproduced and repaired). 12 exact browser
frame/state hashes direct and extracted ZIP (SHA256SUMS pass).
24 native desktop launch variants,22 boot vectors, F2 success/failure
and live owner denial regression; native file/owner proof regression.
Calc added 35837..35850 guest instructions from paired launch runs;
non-Calc desktop actions 0 except existing app launch 507..1027
additional guest instructions. Paired ordinary CLI boot/version/mount/
font/DIR unchanged; Counter launch +6 and F1 roundtrip -7 guest
instructions. Common 23991 (585 free), no additional pages/gates.
System PDF380 pages/191 diagrams, prior378 texts/links/outline exact,
3 raster checks identical; both new pages visually inspected.

### DOS2b — staged AtlasFS file write host reference
16 actual regular-image groups, including exact last chunk retransmit,
foreign/stale owner and transaction, size/name/digest, explicit replace,
4 MiB/8192 chunks and concurrent duplicate commit (one backend call),
expiry/deadline/revoke, stale global generation, digest failure, blocked
LBA, commit failure unchanged, uncertain prior/proposed/other read-only
reconciliation and unexpected post-rename failure fence. Real production
C read-only provider opened old image before service COMMIT, consumed
old/new/old exact bytes afterward and rejected writes. Readable error
details and explicit do-not-retry uncertainty. Ten executable service
mutations rejected. DOS2a21 and v1 atlasfs10 tests passed. No new ROM
or hardware simulation: deliberately host-only service reference.
System PDF382 pages/192 diagrams. Prior380 texts/links/outline exact,
three raster samples unchanged, both added pages visually inspected.

### DOS2c/d — compiled native file RPC and captured transport
15 C host groups, 15 compiling behavioral mutants rejected. Real
POSIX callback with exact admission/observation, 4 MiB concurrent
duplicate save, blocked LBA and three timeout attempts, passive/status,
forged trusted ingress, 1000 malformed frames, expiry, unknown
prior/proposed/other/revoke. Actual GCC14 ARMv7 hard-float Cortex-A9
QEMU 10.0.13 versus x86: 8253 full wire responses and final image
byte hashes match, 4,194,304 payload bytes; production C pinned
read provider old/new/old 4,198,912 bytes match. Host ASan/UBSan pass
(leak sanitizer disabled: ptrace unavailable).
Actual Icarus candidate RTL guest port strobes plus compiled C host
and ARM C server: 13,451 strobes each, 16 guest-published responses,
18 host frames, one trusted reconcile, exact matching wire/image
hashes, actual UNKNOWN and lost result after successful commit,
pre/postclaim revoke/reset and stale/tag/partial/overrun protection.
14 compiling RTL mutants rejected and 0xffffffff ID exhaustion edge.
Yosys 0.52 one synchronous 282x16 RAM, 234 other register bits,
212 generic cells, check and no latch/SCC. Not actual Quartus fit.
Prior DOS2a21/DOS2b16/AtlasFS10 passed, original sector host7104 and
sector co-sim15325 checks (11664 HPS reads/1050 writes) unchanged.
No native guest SYS, mapped MMIO, physical HPS, media or timing claim.

System textbook: 385 pages / 194 numbered diagrams; previous 382 pages retain extracted text, links and outline; sampled previous pages 1, 77 and 382 raster-identical. All three new pages visually checked.

### DOS2e–g — retired native file endpoint and proof-bound receipt
DOS2e: 396 explicit outer checks,12525 pipe operations,15 complete
native replies,121714 actual CPU retirements,249757 simulated total
clocks incl peer,5076 PUT,930 FETCH and DATA read each,53 native
commands. Actual C/regular-image backend saves3; malformed/foreign
wire, real preclaim timeout, owner loss after real save, no stale
DATA, unread ACK denied. 11 compiling RTL mutants rejected. Flattened
generic Yosys0.52 memories: one clocked 282x16,253 other register bits,
315 cells, check -assert, no latch/comb SCC. Not actual Quartus fit.
DOS2f: exact unchanged SDK32 DOS1f4b2c ROM/HTML candidate rebuilt.
Actual native functional proof of 84 records/1344 words and
10617686 retirees. Independent trusted mount relation and BIND to
same exact source generation 0; actual C and separate synchronous
diagnostic CPU:26920 retires,1410 stores,248 DATA reads,4 complete
frames; fifth response fenced on actual runtime media retirement,
one durable save, no stale remount. 13 trusted reference groups,
14 executable JS mutants rejected. Exact proof object and mount,
not packet echo. Test-only trust broker, two distinct sim cores.
DOS2g: actual pre-ACK software magic/echo/status/range/CRC on 444-word
diagnostic. 24 valid frames (incl BAD_NAME) and18 corrupt replies
denied, actual corrupt COMMITTED reply fenced and data scrubbed,
2 actual saves. 11 assembled semantic mutants rejected. Six actual
paired native CPU raw and checked responses and image digests match
exactly; raw5656..5658 vs checked58838..60054 retires, additional
53180..54396. See ledger for each routine. Not measured physical
timing, existing CRC candidate needs reflected wire qualification.
DOS2a21/DOS2b16/DOS2c15 and old DOS2d exact 13451 strobes passed.
Systembook389 pages/196 diagrams, prior385 text/links/outline exact,
raster pages1,77,385 identical, all four appended pages visually checked.
No linked public SYS/native guest frame construction, durable boot/
recovery, deployable ARM persistent backend, actual physical bridge/
CDC/fit or FAT32/USB. No actual media changed.

DOS2h–j: journal 12 groups (35 transition process cuts, 4 initial cuts,
7 I/O faults), durable adapter 14 groups (6 actual process cuts), native
store 12 groups (108 independent-parser cases, 4 native process cuts).
29 compiling mutants rejected (10/9/10). Prior generation21/staged16/RPC15/
AtlasFS10 passed. Sanitized x86 vs ARMv7 Cortex-A9 QEMU stand-alone native
C processes: byte-exact 8,252 complete wire frames, 4,194,304 payload bytes,
4,198,912 independently read old/new/old bytes; 3 cutovers and 14 journal
observations, final generation4. Actual Hack CPU diagnostic plus RTL and
both C providers: same 15 complete frames, 922,334 retires, 1,850,203
simulation clocks, 4512 PUT, 930 FETCH+DATA; process exit after CURRENT,
CRC-corrupted real COMMITTED fenced, durable recovery and stale rejection.
See Spec/atlasfs_native_store_tests_v1.json. Systembuch393 pages/198
diagrams; previous389 text/links/outline exact, raster1/77/389 equal,
four added pages reviewed. No board, deployable daemon, public SYS,
physical power-loss, SD, USB or FAT32 proof.

DOS2k: single synchronous CPU executes owner publication and actual
linked private write gate. 12 exact captured AFW1 frames, 11 verified
replies (including legitimate errors), 1 CRC-valid impossible COMMITTED
state denied and fenced after actual persistence; 17 invalid typed
requests denied without transport. 3,384 PUT, 744 FETCH/DATA each,
3,989,055 CPU retires, 8,253,173 simulation clocks including loader/peer.
Actual timer IRQ, stale grant epoch, odd padding, unsigned offset carry,
4 MiB upper bound, 515-byte write and zero-byte save, duplicate COMMIT,
explicit remount fixture/current receipt, independent recovery. Prior
generation immutable. Seven compiling mutants with baseline controls;
50,647 prior initialized instructions compared, 312 changed A-words
only exact linker relocation. Common +106 words, bank5 2,094 words.
Prior 12 journal/14 durable/12 store/108 parser cases/15 RPC and 24 valid
+18 rejected diagnostic replies pass. See atlasfs_native_gate_tests_v1.json
for exact cost and hashes; full 512-byte chunk 328,107 retires (not physical
throughput). Systembook396 pages/199 diagrams, prior393 text/links/outline
exact, raster1/77/393 identical, all 3 appended pages visually checked.
Initial app proof and trusted ingress are fixture inputs, actual native
call site/remount/bridge/CDC/physical media/FAT32/USB not qualified.
Exact repeated linked-PC instrumentation isolated 252,049 request CRC
and 54,436 reply CRC retirements per 512-byte chunk (306,485 total,
93.41%); 21,622 non-CRC retirements. Repeated run has exact same wire,
image, ROM hashes and total clocks. No physical accelerator speedup.

DOS2l: seven actual CPU/C-service profiles each 12 exact frame pairs,
same response bytes and final persistent image, 17 local denials and
one returned real timer IRQ each; 84 total frames. Software328,107
full-block retires/656,563 sim clocks, serial and parallel37,470/75,289,
absent328,179; total scenario3,989,055 → 572,419 retires, sim clocks
8,253,173 → 1,419,901. Both accelerator versions 4,080 exact word
stores/24 sessions/72 controls/8,256 status reads/48 results, serial
65,280 busy clocks vs parallel0, no native throughput difference.
Bad capability, wrong count and wrong hardware reply result exact
fallback behavior; six targeted actual native/C fault cases incl
wrong request CRC, corrupted wire reply, unproved idle at start and
after real COMMIT, timeout and revocation. Seven standalone + six
native driver compiled mutants rejected; previous seven linked
mutants pass. Standalone 38 independent zlib vectors per variant,
7,157/7,152 checks. Generic proxy serial113 LUT+66FF versus
parallel133+45FF, longest 4-LUT chain both; binary equivalence
93/72 obligations proven and 6+6 arbitrary-defined-state reset
SAT proofs. Raw four-state mapped initial X simulation is not a
pass; formal and source simulation are the stated evidence.
No physical timing/ALM or public SYS/bridge/remount. Common unchanged,
bank5 +241 words, other81,920 instruction words byte-identical.
Systembuch399 pages/200 diagrams; prior396 text/links/outline exact,
raster1/77/396 identical, all 3 appended pages visually reviewed.
See atlasfs_reflected_crc_tests_v1.json for actual cycles.

### DOS2m — trusted file supervisor
17 direct synchronous Icarus transport + native C store groups;
one actual linked CPU group. 44 guest-verified frames, 35,736
fixture operations, 52 claim attempts and 47 publish commands
(3 not acknowledged/withdrawn). Exact direct/linked wire SHA and
canonical image SHA match. Actual CPU full-block 37,470 retires,
75,288 clocks (one fewer fixture clock than DOS2l), exact ROM;
205,045 total retires including native owner, 682,714 sim clocks.
Real pointer cutover I/O faults prior/proposed/other, restart,
owner loss before/during/after save, partial capture, failed arm,
unproved drain and ACK loss; no automatic replay. 11 compiling
mutants rejected, UBSan 17 direct groups passed, prior RPC15,
journal12, durable14, store12 groups pass (108 parser vectors).
Existing Icarus hack_cpu constant-select warning unchanged.
See Spec/atlasfs_hps_supervisor_tests_v1.json. Physical CDC/ARM
supervisor/MMIO/boot/native public SYS/remount/FAT32 open.

Systembuch 402 Seiten/202 Diagramme, 399 alte Seitentexte/Links/
Lesezeichen unverändert, Raster 1/77/399 exakt; drei neue Seiten geprüft.

### DOS2n — AFSM C/dual-clock bridge
3 raw bridge groups 54,277 operations; 18 C/RTL/store groups
990,766 operations, 48 verified frames. 3:5,7:2,2:9 independent
clock ratios, exact previous DOS2m direct/linked wire/image hashes
for six normal frames per ratio. Guest ACK advances after
PUBLISH while host accepted-edge status stays frozen; owner
mismatch/loss, STOP, access loss, invalid stage/seq/ACK, reset
and explicit recovery. Five fault cases per ratio, including
actual committed image with lost PUBLISH GO result, access
loss, lost read, inconsistent status/sequence; no automatic
repeat. Six RTL and three C compiling mutants rejected.
Generic Yosys check/SCC zero, ABC6 2164 LUT/1965 FF with one
282×16 memory vs transport 540 LUT/234 FF. Full block ideal
simulation ≈9919/46283/5220 CPU clocks for register path
(13051/9744/20010 HPS reads and 3480 writes each). Existing
pending loop theoretical 49152 CPU clocks with two clocks per
instruction, no physical latency or current ROM timing test
through bridge. See Spec/atlasfs_hps_bridge_tests_v1.json.

Systembuch 405 Seiten/204 Diagramme, 402 alte Seitentexte/Links/
Lesezeichen exakt und Raster 1/77/402 unverändert; drei neue Seiten geprüft.

### DOS2o — AFSB bulk and native guest
3 raw bridge groups 49,507 ops; 30 actual C/RTL/store groups
221,328 ops, 72 verified frames plus three CRC-invalid error
responses; 5 linked actual CPU groups, 22 verified frames
and two fenced committed-result recoveries (native reply CRC,
modeled delay65000 clocks). Same wire/image as DOS2m/n.
Host full-block access count −85.1..96.2%, modeled bridge
6.45..20.70×. Actual guest paused full block37470 retirements,
live normal38190 /1485 bridge clocks, slower38790 /2748 clocks.
Real owner publication and timer IRQ, unchanged ROM.
Autonomous mover 566+128 device clocks. 5 mover,6 bridge,
4 C link compiling mutants rejected; 30 bulk-link UBSan,
legacy AFSM18 and supervisor18 groups and11 supervisor
mutants pass, old guest tests incl.11 RTL+14 JS mutants and
generic check pass. ABC6 proxy2958 LUT/2419 FF +3 memory
cells (141×32 CPU→HPS,31×32 HPS→CPU,282×16 same CPU).
Yosys check/SCC clean. Existing Icarus constant-select note.
No physical timing or actual media. Detailed
Spec/atlasfs_hps_bulk_tests_v1.json.

Systembuch 408 Seiten/206 Diagramme, 405 alte Seitentexte/Links/
Lesezeichen exakt und Raster 1/77/405 unverändert; drei neue Seiten geprüft.

DOS2p: 11 actual native CPU/AFSB/C case groups; normal 6 frames exact
wire/image. 512-byte chunk build27331, PENDING65, total38034 retires.
1,500 actual timer IRQs across (65534,65535) to (1498,0) success; 5,000
actual IRQs after COMMIT expiry, generation1 independently recovered.
Backwards/high jump/negative budget/timer loss fail and recover; wrong
marker/selector/owner traps with zero new writes; disabled timer rejects
locally. All 7 compiling omissions rejected. Baseline linked native CPU
205045 and live normal HPS209365 retirements exactly unchanged.
ROM SHA4af06c652bdabb372946a4a555b18fbe2c3002f7e4ae3023ebe2ebd0002c25d3,
common24517/24576, page5 2799/8192. Private fixture, no real task
dispatcher or deployed HPS; no physical acceptance. Details in
Spec/atlasfs_native_pending_v1.md and atlasfs_native_pending_tests_v1.json.

Systembuch 411 Seiten/208 Diagramme; 408 bisherige Seitentexte, Links,
Lesezeichen und Raster 1/77/408 unverändert; drei Zusatzseiten geprüft.

DOS2q: 14 actual CPU/AFSB/C case groups on ROM
66f660dd28abd4c1b40023b9a4659b42305f9195796e1bf08be69118482f7864;
common24530/24576, page5 2851/8192. Six normal pairs same wire/image,
full chunk38129 retires including actual timer IRQs and fixed
render boundary/return. No-arm with grant20 vs baseline12 cold retires;
ungranted16, no hot KEY_POLL change. Explicit200000 model clocks delay:
195476 held (97.738%), 2262 retires, 4 actual timer IRQ wakes,
tick rollover (65535,65535) to (4,0) incl final completion. Forced
source-event accelerated deadline5000 actual IRQs after COMMIT,
guest failure3 and independently recovered generation1. Lost timer
source four watchdog wakes; loss after real tick likewise; three
watchdogs then READY succeeds. Disabled actual timer before request
local2 zero writes; after COMMIT failure3 and recovery. Wrong marker,
selector and owner trap, no new writes. 38 isolated hold gate
checks, 9 compiling RTL omissions rejected; 3 prior linked CPU
regressions exact (DOS2p38034 full block, DOS2o209365, earlier205045
retirements total). Generic Yosys/ABC 30 LUT6 proxy/18 FF; no memory
or SCC/check errors. No target fit/Fmax/power claim. Actual app input
still fixture, no general OS multitasking/public SYS. Details in
Spec/atlasfs_native_dispatch_v1.md / tests JSON.

Systembuch 414 Seiten/210 Diagramme; 411 vorherige Seitentexte, Links,
Lesezeichen und Raster 1/77/411 unverändert; alle drei Zusatzseiten geprüft.

Six compiling native omissions rejected with passing controls and specific
behavioral assertions; old DOS2p render-boundary submission red as expected.

DOS2r candidate ROM
c81b4299e2e1430a60a320c42020f3df5205b64aa1c5927d59ff00a3817ad8b8:
common24445/24576 (85 recovered), page6 385. Matched actual synchronous
CPU/IR2 plus delayed bounded DDR: 1690 shell loader cases (240 valid
1450 rejected), seven actual START events exact full state/frame words,
568 precise injected timer IRQs. Predecessor 1500358/candidate1997218
loader retires (+294 each), seven START 553582 equal, final instruction
selectors unchanged. Actual private launch revoke/owner issue, all
8 initial selectors and split-code bounds/canaries. 14 injected faults,
9 compiling loader omissions rejected with passing controls. No
full physical boot, public SYS or app-produced descriptor. Older
default profile pin and candidate dispatch regression separate.
Systembuch 417 Seiten/212 Diagramme: 414 prior texts, links, outline
and rasters 1/77/414 exact; all 3 appended pages inspected.

Repeated full candidate run identical. All 14 relocated-ROM DOS2q
dispatch groups match prior data/counters except relocated PC labels.

DOS2s explicit opt-in native ATX3 event payload staging (SYS42, private):
logical heap index and 1–512 bytes copied to a bounded private stage
(4992–5247); metadata 3640–3652, speculative marker 1, committed marker
2 only after successful event and owner/mode/work-bank validation.
Duplicate, failure, stale launch, owner teardown and range gates tested.
16 actual CPU/overlay/DDR test groups, 1,573,085 checks, 458,708 retires,
8 IRQs, 7 rejected compiling omissions; 1,690 loader regressions,
six normal dispatcher frames unchanged. Common ROM 24,574/24,576 words.
Next: recover common ROM, bind typed file operation/name/handle/receipt
and trusted HPS service. No public ABI, actual file write, media access,
or physical FPGA acceptance; this candidate is not a production image.
Systembuch 419 Seiten, 213 Diagramme.

DOS2t opt-in: protected immutable desktop scene staging in IR2 bank7
(BUSY8/EVENT15, fixed caller, saved selector/inverse, scope and IRQ guards,
restore readback), RAM4096–5435 overlap excluded before scene writes.
Recover 2,400 common words, 22,174/24,576 used, 2,402 free.
43 actual CPU/overlay runs, 16 valid and 27 fault cases, 1,119,685 checks,
exact ordered 2,483 prior scene stores; nine compiling omissions rejected.
Actual native shell instruction/MMIO model: exact A/B framebuffers/cursor,
+490 retires per complete desktop rebuild (~0.038% first frame).
DOS2s stage, DOS2r loader/start and normal DOS2q dispatcher regressions
exact counters/data, no hot path penalty. Next typed app request/receipt,
trusted HPS adapter and media qualification; public file API and target
acceptance still open. Systembuch 421 Seiten, 214 Diagramme.

DOS2u explicit opt-in typed app BEGIN (experimental SYS43, exclusive
EVENT16), 56 bytes: op/flags/total size/name/digest. Actual VM event
and accepted native text renderer precede bounded descriptor preparation.
Marker4 materializing; recheck owner/mode/bank/IRQ; marker3 prepared
last, ARM and boot/epoch remain zero. Invalid jobs scrub stage; controlled
owner revoke scrubs prepared/partial descriptor. No HPS submission.
24 actual CPU/overlay/DDR rows, 11,641,009 checks, 24 IRQs, 4 prepared,
10 malformed, 7 traps, 1 busy render, 2 failed events; 1,056 independent
name vectors (170/886); nine compiling omissions rejected. 16 generic
stage cases same outcomes (+356 total retires); seven START events
unchanged; one extra SYS43 loader row intentionally accepted; exact
43 scene regression cases and six C-peer frames (+4 retires per call).
Common 23,104/24,576; 1,472 words free. Next trusted boot/lease association,
native transaction/result/receipt and actual HPS submission; public API,
SDK and FPGA/media acceptance open. Systembuch 423 Seiten, 215 Diagramme.

DOS2v isolated CPU-domain grant echo: authenticated host offer boot/
opaque lease/owner/epoch must match current armed live transport.
CPU scoped read-only boot/owner/epoch, no lease exposure or transport
arm; revoke/fence/reset hide and clear, same-boot epoch replay denied.
224 directed tests, 4,096 random CPU edges / 8,192 comparisons,
15 compiling omissions rejected. Generic synthesis 399 LUT6/274 FF,
zero SCCs; not Cyclone V ALM/Fmax. No new address allocation, CDC,
production witness, firmware integration or physical media. Next
actual AFSB/host offer and prepared native BEGIN in a single fixture,
then trusted transaction/receipt. Separate source-only candidate.

Systembuch 424 Seiten, 216 Diagramme.

DOS2w explicit opt-in: actual ATX3 app native BEGIN, prepared marker3,
coherent read-only grant echo twice, descriptor/owner/mode/IRQ checks,
native AFSB and real C durable supervisor in one simulated core.
Retained state/owner/boot/epoch/Tx/name/total/result RAM3659..3681.
No app-supplied authorization or fixture typed descriptor injection.
14 actual end-to-end cases and 7 compiling omissions rejected; exact
wire/receipt, owner/lease rejects, retained uncertain state, blocked
exit/toggle. Synthetic images unchanged (BEGIN does not write).
24,490 common words, 86 free; native normal BEGIN+render 118,200
retirements, not board timing. All 1,690 loader/7 START, 16 generic
stage, 24 local BEGIN, 43 scene and 6 legacy C-peer regression outcomes
retained; cold loader +10, scene/legacy call +6 retires each, START
unchanged. Next recover shared ROM for native CHUNK/COMMIT/ABORT/
RELEASE; independent production CDC/witness, public SDK, FPGA and
USB/FAT32 acceptance still open. Systembuch 426 Seiten, 217 Diagramme.

### DOS2x/y — bounded native application SAVE (opt-in)

DOS2x banks the cold write dispatch/reply on page 7: 23,491 common ROM
words (1,085 free), 999 recovered versus DOS2w. DOS2y extends the protected
application stage with SYS44/EV19/type5, 56-byte header and 0–456 payload
bytes. One native event drives actual BEGIN, optional CHUNK, COMMIT,
RELEASE through the trusted C peer on a synthetic regular image. Native
transaction ID and verified receipt are retained; invalid/uncertain result
is fenced, no automatic retry. Private scratch 3682–3706, 3720–3731;
SYS43 remains BEGIN-only. No default profile change, bulk guest API,
physical ARM/FPGA/SD/USB/FAT32 or power-loss acceptance. See
Spec/atlas_atx3_file_save_v1.md and associated executable test reports.
Systembuch 427 Seiten, 218 Diagramme.

DOS2x: all 14 native BEGIN transport scenarios passed. DOS2y: all six
one-shot SAVE cases passed, 22 exact wire exchanges, four verified
commits, one verified unchanged, one commit with corrupted response
fenced and independently reconciled. Model retirements: 215,269
(3 bytes), 225,661 (456 bytes), 183,046 (empty). Common 23,781 words,
795 free. Prior banked loader rejects SYS44. Test oracle explicitly
allows replace and expects DIGEST_MISMATCH. No physical media touched.
Under the same DOS2y ROM all 14 previous actual native SYS43 BEGIN cases
also pass (including absent, foreign, lost or revoked grant, corrupt
reply, exit and toggle fencing). Normal 118,793 retired instructions
versus DOS2x 118,683. See separate regression JSON ledger.

### DOS2z — native multi-event file stream (opt-in)

Native SYS45 continues the existing owner-bound SYS43 BEGIN using
1–510 bytes per CHUNK; COMMIT/ABORT and verified RELEASE, native
32-bit byte position at RAM3707–3710, no guest-supplied offset/ID.
Verified no-request local denials, fail-stop on invalid grant/reply,
receipt and diagnostics with C service, exact synthetic persistent
images including 515 and 1,020 bytes. 16 integration cases with
69 exact wire exchanges, 1,095 assembled arithmetic cases and
two rejected arithmetic mutations; 14 prior BEGIN and six SAVE
regressions plus 12 C-store tests. Blocked read/write and read/write
timeouts retain unchanged image, LBA and diagnostics; timeouts three
attempts. Common ROM 23,889 words (687 free), bank7 6,399. Full
large-file RTL test is separate; 4 MiB is a checked limit, not a
physically proven file transfer. No public SDK, production ARM/HPS,
SD/USB/FAT32 or board acceptance. Systembuch 428 Seiten, 219 Diagramme.
Next: guest-visible owner-bound receipt/status query and public API
integration, actual HPS witness/production end-to-end media path.

DOS2z model retirements 1,013,627 (515 bytes) and 1,439,159 (1,020 bytes),
including application events and repeated text render. Candidate ROM
5104d677ad0daad6947976e74ae7f9f97f3b1ad17e9fcf74298c3cea30f471b9.
Earlier exact SYS43/SYS44 ROMs retained; result reports in
Spec/atlas_atx3_file_stream_{tests,boundaries,begin_regression,save_regression}_v1.json.
Terminal receipt, scrub, generation and digest independently rechecked
for maximum, abort, and after-release. No physical timing claim.

### DOS2aa — owner-scoped file status query (opt-in)

Native VM SYS46 pops an index 0–11 and pushes only static status fields:
transaction state, result class, error/outcome, position/total, LBA,
phase/attempt and errno. Valid current KEY/ACTION scope, current grant,
retained owner/mode; invalid index, foreign or unavailable scope denied.
No raw transaction/grant/boot/epoch or arbitrary kernel memory, no
transport operation. Tested 13 VM-model cases, three rejected compiling
mutations, three actual native C-peer cases with 180 app comparisons and
15 wire exchanges, six prior SAVE regression cases and representative
STREAM. Common 24,174 words (402 free); bank7 unchanged. Systembuch
429 Seiten, 220 Diagramme. Public API bindings, production HPS/SD/USB/
FAT32 and FPGA acceptance remain open. Next: native public API and
cycle/ROM optimization, HPS witness/daemon and reliable real-media path.

DOS2aa exact ROM 9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b.
All 14 BEGIN and 6 SAVE regression results and measured post-key
retirements identical to DOS2z; the wider STREAM sequence with no
query measures +156 instructions (1,013,783 vs 1,013,627). Three
actual status-query cases, 180 app comparisons and 15 wire exchanges.
13 VM record-fixture cases and three rejected compiled mutations.
See Spec/atlas_atx3_file_status_*_v1.json ledgers.

### DOS2ab/ac — coherent HPS-only file grant bridge and C binding

Relative AFGE HPS-only port transfers an immutable complete offer through
a single asynchronous mailbox to the CPU-domain echo, actual C supervisor
bind/ARM epoch, exact accepted CPU tuple/epoch checked twice. STOP,
reset inhibit, malformed stage/ACK and HPS access loss fail closed,
no offer or file mutation replay. Integrated AFSB+AFGE blocks guest
commands without an active grant and withdraws after grant loss.
7,465 RTL checks across six clock ratios; nine compiling mutations
rejected. Exact unchanged ROM; ten native application scenarios, 44
file exchanges and ten bind/lifecycle cases (nine faults plus fresh
rebind) passed with actual C+RTL and synthetic regular images. No direct
fixture grant offer in this profile. Previous echo/AFSB/native regression
passes; same normal model retirements 1,013,783, slow case +12.
Generic structure 1,332 LUT6/1,602 FF versus prior 399/274, zero SCC.
Not Cyclone V timing/ALMs, physical SD/USB/FAT32 or ARM hardware.
Independent CPU native owner/mount witness and ordered privileged
physical HPS mapping still need production integration. Systembuch
430 Seiten, 221 Diagramme. Next: independently derived native owner
scope and real board HPS storage service.

### DOS2ad — derived native owner/scope witness (opt-in)

Fixed authenticated ROM monitor mirrors actual CPU retired writes to
17 documented kernel words and checks current owner/mode, protected
gate, bank/PC, stage/transaction and IRQ scope. No testbench calling or
guest-supplied scope in this candidate. 32 directed checks, 13 rejected
compiling mutations; eight real CPU/ROM/AFSB/AFGE/C-peer scenarios
(34 exact wire exchanges, 8,219,859 independent observation checks)
retain wire results and model retirements exactly. Same ROM SHA/profile;
generic structural 178 LUT6/272 FF, zero SCC. Independent authenticated
ROM and CPU-local RAM ownership, HPS boot/lease/mount witness and
physical device mapping remain production requirements. No SD/USB/
FAT32 or FPGA/ARM hardware acceptance. Systembuch 431 Seiten,
222 Diagramme. Next: actual top-level board-ready protected profile
and privileged HPS/Linux storage daemon, exchange media.

### DOS2ae: eight-bank logical system top
Actual atlas16_top overlay now parameterizes 4/8 pages with 16/17-bit
physical loader address/count, 3/4-bit page count and 2/3-bit selector;
default unchanged. Full RTL load and verify, corrupt final word denied,
every bank executed, timer IRQ in final bank returned, highest physical
word retired, warm and board reset checked. 721,063 (4-page) and 1,114,355
(8-page) checks; prior top 624,548 and invalid selector 45, isolated
8-page store 1,990,788 and CPU 270,568 checks; CRC collision 12x16.
No native file MMIO physical allocation or board fit. Next protected
fixed-ROM file aperture routing and HPS/Linux integration.

### DOS2af: protected file transport in actual logical top
Explicit eight-bank pinned ROM candidate, CPU AFSB/CRC/AFGE echo
read/write mux, separate relative HPS ports, actual retired native
scope, fresh held post-verification ROM-trust edge and independent
HPS owner inputs. Default off, incompatible selector/config blocked.
Eleven RTL cases, 2,713,161 checks, six rejected compiled mutations,
three clock ratios, 282 request and 62 response words exchanged via
actual CPU/HPS top, CRC32 and grant echo exact, revoke on trust/owner/
HPS loss or CPU reset. Fixture ROM qualification TEST ONLY; prior
pinned native/C-peer verification separate. No real digest admission,
physical Qsys/board/ARM/SD/USB/FAT32 proof. Native polling retained;
actual timer/IRQ qualified wait, trusted HPS service and mount
identity next. System book 433 pages.

### DOS2ag: pinned Linux mount identity and guarded regular-image store
Private root FD, exact dev/inode/mount ID/namespace, no symlink path
components, sticky revoke and exact FD guard. Actual C durable store
with ACCESS/UNKNOWN on mount loss (no unverified UNCHANGED, persistent
pending journal), original/replacement images checked; eight witness
groups, six guarded cases, five rejected compiling mutations, 12 store
and 14 durable regression tests; previous 29 store mutants. Bounded
32-transfer proof + phase/flush/commit checks, 4 MiB host byte oracle;
paired host guarded timing 1.0283 s per-sector versus 0.0871 s batched
(different samples, not HPS cycles). Private regular images only, no
physical media mount/USB/FAT32 or ARM hardware proof. Next: trusted HPS
supervisor/boot/lease/live witness and safe drain/eject.

### DOS2ah: trusted HPS Linux regular-image service lifecycle
Owned guarded journal and volume FDs, separate configured roots, actual
inspected receipt, authenticated external owner ingress, AFSB and AFGE
coherent relative windows, explicit startup/finish/retained recovery.
Before non-SNAPSHOT GO/enable/AFGE ACK and grouped payload, independently
recheck roots and both live callbacks; drain control remains available
after loss. Actual pinned ROM/CPU + C service: 515-byte native save,
five exact wire pairs and 1,013,783 retires identical to prior, 1,029,720
witness checks; corrupt COMMIT recovery identical (1,032,244 retires),
lost AFGE STOP prevents early recovery/close. Synthetic path loss during
response staging: zero post-loss PUBLISH GO, exact proposed image
recovered on explicit fresh service boot, no replay. Six lifecycle
cases, four guarded journal cases, eight configuration checks,
five compiled mutations rejected; prior regressions. Source-only
regular images, board identity fixture, no real ARM daemon/MMIO,
SD/USB/FAT32/eject or FPGA acceptance. Next: trusted physical board
adapter/boot authority and actual FAT32 exchange path.

### DOS2ai: real FAT32-format regular-image PC interchange reference
Strict root 8.3, FAT mirrors/chains and backup/FSInfo validation,
bad/missing/blocked cluster handling, copy-only create/replace,
explicit AtlasFS import/export with exact content, exclusive new
regular-image CLI. Actual mkfs.fat 4.2 64-MiB volume, mtools 4.0.48
independent read/write and six fsck.fat-clean generated images including
4 MiB; 19 negative cases and seven rejected executable mutations.
Verified extracted German PC ZIP test kit with real FAT32/AtlasFS
images and CLI, originals retained. Physical Windows mount, HPS
Linux vfat, native AtlasDOS mount/eject, SD/USB/FPGA remain unqualified.
Source and generator public; actual test archive delivered separately.

### DOS2ao verification (source candidate, not physical hardware)
26 whole-device scope and 17 ordinary-unmount-adapter fixture groups;
12 and 10 compiling mutants rejected respectively. Seven exact
x86/Cortex-A9 QEMU results (same actual C sources and disposable
regular directory metadata; actual ordinary unmount syscall wrapped
and independent administrator guard test-only). Real ARM cross compile
of mount witness, prior 34+7 mount checks, 21 exchange groups, 16
syscall injection, 6 interchange, 31 release parser, 9 release lifecycle
and 34 previous mutants passed. Unresolved real admin authority and
board HPS/FPGA/USB acceptance still prevent production deployment.

### DOS2ap verification
17 broker cases (6 namespace gates, 11 actual native C/ROM RTL service
composition) and 4 release lease cases, 7 existing native service and
8 config cases, 31 prior release parser + 9 lifecycle + 26 scope +
17 prior admin groups. Real C ARMv7 compilation of five source modules;
7 prior x86/ARM QEMU ordinary-unmount-adapter results identical.
14 compiling service/broker defects rejected.
Kernel namespace/propagation/umount were wrapped, synthetic media
metadata only; no physical operation or production HPS authority claim.

### DOS2aq verification
Six managed C/native CPU RTL owner lifecycle groups; two integrated
administrator broker cases. Managed native actual guest 515-byte
commit and release: 1,013,783 retirements, 1,029,719 independent witness
checks; corrupt COMMIT: 1,032,244 retirements, 1,044,989 witness checks,
no new proposal before actual recovered/final-drained journal. Exact
prior guest retire counts preserved on both. Seven compiling managed-
owner mutants rejected. ARMv7 Cortex-A9 C compile.
No actual board/MMIO or physical USB.

### DOS2au isolated dynamic hash
Verilator 5.032: 106 independent messages (0..4 MiB), 8,826,349 checks;
8 executing RTL mutants rejected; 4 KiB exactly 6,404 clocks and 4 MiB
exactly 6,422,660. Existing block engine 15 messages/108 blocks/7,145
checks; existing 8-bank overlay transport 10,863,535 checks with exact
prior cycle/response budget. Pure-memory reference EVP API matches
independent hashlib for same 4 KiB/4 MiB streams. Mapped estimates and
simulation details: Spec/atlas_sha256_stream_mapped_v1.json. No production
MMIO, DDR, Quartus fit/STA or real HPS/FPGA/USB operation.
Mapped external regression: 11 messages including padding boundaries and
all lifecycle cases, 3,928 external checks / 4,742 clocks identically
on indexed RTL, fixed-slot RTL, and both mapped normal/no-BRAM netlists.
Normal 3,428 ALUT primitives / 2,123 FF / 1 M10K; no-BRAM 3,612 /
2,155 / 0. Existing compressor-only estimate 2,525 ALUT primitives.
The uncorrected 40-bit M10K simulation enable failed; temporary model
syntax and polarity matched the bundled techmap, and the independent
no-BRAM map passed without that model. This is not a vendor simulation.
Actual static ARMv7 Cortex-A9 benchmark QEMU with GCC 14.2/OpenSSL
3.5.9: 2 exact x86/ARM/hashlib digest pairs, same source and data.
Static library linkage warns on dlopen/getaddrinfo/gethostbyname;
the hash-only run completed. QEMU timings are host observations, not
HPS cycles. System book 450 pages/241 diagrams, prior 449 page texts,
links/outline and six raster samples unchanged; new page visually checked.

### DOS2av actual Quartus generation and analysis kit
Actual vendor Qsys generation exit 0, 45 modules/113 reported files;
all 136 ports, 36 AXI, native DDR 256 bits, 119 QIP refs and eight own RTL
files inspected. Reset grouping accepted only by independent fabric
child wiring evidence. 18 synthetic shared-reset + 8 grammar + 9
private actual-tree faults rejected. All previous synthetic 14/21/15
tests pass. 52 reviewed FPGA pins vs board manual and 120 HPS pins,
304 unchanged HPS electrical assignments; actual 136-port declaration
stub and exact 72 Atlas sources elaborate. Actual vendor Tcl not
executed by reviewer. Private kit dry-copy verified all 133 local
generated inputs, fake map exit 0/7 reports, rejects missing/changed/
symlink and existing outputs. Old board-project regression exposed
standalone SHA source entering glob; exclusion restored exact prior
full/wide/native QSF tests. Actual map/fit and physical acceptance pending.

### DOS2aw Quartus parser compatibility
First actual map exit 3: three 10170 syntax errors, all localparam in
SV2005 module parameter lists (atlas16_top, atlas_instruction_overlay,
atlas_overlay_transport). 32 warnings; no resource estimate. Refactored
only derived widths to expressions in ports and local constants inside
the module body, not overrideable parameters. Lexical RED then all three
PASS. Isolated eight-bank store 1,990,788 checks, actual CPU 270,568
checks/105 retires; typed protocol profiles 4/8 3,342,944/10,863,535
checks with exact versioned cycle budgets. Actual system top 4/8
721,063/1,114,355 checks, 32,885/32,949 retires (one IRQ each).
Actual 136-port Qsys header stub + 72 Atlas sources and package
entry-point fake exit 0/7/missing/changed/symlink tests pass. R2
analysis-only kit issued. Actual R2 Map pending; no Fit/programming.

### DOS2ax: actual R2 Map, fit gate and BRAM ownership
Real Quartus 25.1 R2 exit 0, both exact source/Qsys manifests; report
0 errors/205 warnings. Actual Map estimates 14,314 ALMs (summary N/A),
20,386 ALUTs, 19,092 dedicated plus 186 I/O registers, 1,924,128 BRAM
bits and two DSPs. No fitted utilization/time or physical approval.
Read-only evidence parser R1/R2 and 10 malformed cases. Separate
Fitter/STA-only kit requires exact successful Map, fake fit/STA exit
0/0,7/0,0/9, no overwrite, four modified input cases, unsuccessful
Map rejected. No assembler. Owner received kit; real evidence pending.
Mixed-clock RAM read/write monitor tested 10 independent clock cases:
90,026 ownership edge checks, 19,650 functional checks, 687 actual
different-bank read/write overlap checks; two compiled mutations
rejected by ownership checks. No change to production memory RTL.

### TimingFix R1 — actual R2 fitter and simulated correction
Exact R2 source/Qsys and report gate admitted. User Fitter exit 0:
0 errors/132 warnings, 13,800/41,910 ALMs, 19,388 registers, 172 pins,
1,924,128/5,662,720 RAM bits, 265/553 RAM blocks, 2/112 DSPs. Exact
172 intended pins and four dedicated reference JTAG pins. TimeQuest
exit 0, 0 errors/138 warnings, but actual setup fails: cold -4.074 ns
and hot -3.187 ns; all four HPS DDR margin model tables nonnegative.
Detailed post-fit paths: RTC data delay 23.789 ns and ROM pin to data
mover 22.538 ns. No full timing admission based on Fmax or tool exit.
Exhaustive Gregorian predicate/actual calendar 165,782+104 checks.
Authority 42 checks/12 compiled mutants, AFSM 259/21 compiled mutants.
Full actual top RTL: exact ROM 5,322,432 checks, wrong but independently
consistent ROM 5,322,428; 180,228 transactions each, 102 vs zero retires.
Registered digest equality invariant monitored through all clock states.
ATO1/ATO2 3,342,944/10,863,535 checks with exact prior cycle budgets.
TimingFix R1 source kit, 81 exact hash entries; only four production RTL
files changed. Actual R1 Fitter/STA pending; no SDC exceptions or
physical commissioning.

### DOS2ay immutable document source
Semantic RED fixture -> actual C capture, 16,450 checks, maximum 4 MiB,
8,192 append/read chunks each; exact Python SHA and byte copies.
Actual existing FWR C transaction with independent synthetic regular-image
backend 515-byte save committed once and exact result. Eleven compiling
mutations rejected. Allocator/digest linker fault injection denies stale
reuse and partial output. Static Cortex-A9 under QEMU user-mode matches
native x86 and independent Python hashes for 0/515/4 MiB. Standard static
OpenSSL glibc resolver/loader link warnings; pure memory only. Existing
15 FWR RPC groups remain green. No installed guest/FPGA/hardware changes.

### TimingFix R2 — exact R1 physical evidence and logical correction
R1 actual Fitter 0 errors/132 warnings, STA 0 errors/138 warnings;
13,586 ALMs, 19,425 registers, 265 RAM blocks, 2 DSPs, 172 exact pins.
Slow cold setup -0.757 ns (TNS -181.983), slow hot -0.928 ns (TNS
-273.073), worst hold +0.076 ns; all 32 dedicated HPS DDR margins
nonnegative. Same-clock Fmax 48.18/47.78 MHz (not interclock signoff).
The four detailed reports match the previously bound clock/manifest;
80 worst same-domain paths per slow corner originate supervisor
last_lease and reach owner-enabled CPU/file/sector traffic.
Grouped exact comparison: 1,440 Icarus checks including every bit of
the 144-bit identity in both matchers, immediate loss before clock,
and no regrant after restoring fields; 4 compiled omission mutants
rejected. Legacy authority 42 checks/12 mutants; AFSM 259/21 mutants.
Source kit uses two production HDL changes, 81 exact hash entries,
unchanged QSF/SDC/Qsys and 50-MHz target; no physical access.
Additional R2 regression: 393,216 local truth-table checks exhaust every
six-bit group in both comparators and compare their reductions to the
full independent equality. Full board services simulation: 5,322,432
checks/102 retires for the exact ROM, 5,322,428/zero for wrong but
self-consistent ROM. Native AFSM integration (direct payload, CDC lease
and actual supervisor): 5,322,592 checks/125 retires exact, 5,322,572/zero
wrong, 180,228 typed operations each. R1 evidence rejected for R2 kit;
fresh parser shape synthetic fixture passes. Read-only CDC detail kit
generator tested on accepted R1 report; bash/Tcl syntax checked only,
not yet run on a vendor database.

### TimingFix R3, source candidate
R2 exact report archive review: all four exit codes zero; setup hot
-1.354 ns / TNS -275.990 ns; cold -1.314 ns / TNS -232.436 ns;
worst hold +0.076 ns; 13,640 ALMs, 19,422 registers, 265 RAM blocks,
2 DSPs, 172 correct pins, 32 nonnegative HPS DDR margin entries.
R3 `tb_atlas_cpu_pure_store` actual CPU: 32,768 checks across all 64
ALU control encodings, 128 A/D pairs, changed memory data, M-source
selection and hold. Missing port test failed before implementation;
mutant selecting memory instead of A rejected at first comparison.
Actual top synthetic file transfer: 271,798 checks with ROM-trust
withdrawal and 271,797 checks with owner withdrawal. Both check every
282 request words and 62 response words as well as native CRC and
same-edge withdrawal. Exact R3 source ZIP validated; only two production
HDL files differ from R2, plus readme/script; QSF, SDC, Qsys manifest
and ROM remain identical. No physical timing claim.
Full board-services simulation: exact pinned ROM 5,322,432 checks and
102 retires; self-consistent different ROM 5,322,428 checks, zero retires.
Actual native AFSM integration (direct payload, CDC lease and actual
supervisor): 5,322,592 checks/125 retires exact, 5,322,572/zero wrong;
180,228 typed operations each. All counts match R2 exactly.

### DOS2az isolated native snapshot
Actual synchronous CPU 84 cases, 3,911,272 cycles, 1,955,636 retires,
427,013 reads, 280,810 writes, 43,008 independently compared packed
words; maximum 54,417 successful retires, 414 assembled ROM words. Two
actual Writer reference app states included, not a full native app
scheduler integration. Red empty implementation failed executable
assertion; five compiled mutants fail (version, owner, bank, busy,
padding). Register-only doubling measured 2,048 fewer retirements for
full document versus prior memory-backed version; four extra entry
instructions for busy guard. Existing C capture/FWR 16,450 checks pass.
Neither physical media nor existing R3 pin changed.

### R4 source candidate
Exact R3 report: all four exit codes zero; actual hot setup -0.612 ns,
TNS -91.941 ns; cold -0.579 ns, TNS -71.789 ns; hold +0.076 ns;
13,588 ALMs, 19,425 registers, 265 RAM blocks, 2 DSP, 172 intended pins,
all 32 dedicated HPS DDR margins nonnegative. R4 paired actual MMIO:
102,066 edges, 825,236 checks including 1,691 accepted CPU stage writes,
512 accepted host words, full directed sector transactions, random
CPU/HPS overlap, resets and invalid inputs. Optimized vs generic
reference output, bitmap, state, RAM address, data and access agree
at every comparison. Missing-parameter red and two independently
compiled mutants (wrong index, missing stage check) rejected.
Generic sector transport 6,612 checks, real indexed MMIO 1,320,
actual C/Avalon RTL sector service 15,329 checks, ordinary-folder
snapshot via same real service 28,463 checks and denied guest write,
exact immutable SHA. Existing single-addressed RAM inference shape
preserved. Two production HDL sources only in exact R4 kit; all
QSF, Qsys, SDC, clocks and ROM bytes remain unchanged.
Full actual top board services pinned/wrong ROM: 5,322,432/5,322,428
checks, 102 vs zero retires. Actual AFSM native integration with direct
payload and separate CDC lease: 5,322,592/5,322,572 checks, 125 vs zero
retires, 180,228 typed operations each. All counts match R3 exactly.

### TimingFix R4 additional native file-data regression
Actual CPU/HAL/sector test: 32 cases, 1,438,397 checks, 63 requests,
15,360 indexed reads, 2,635,005 retires, 14,342 stage writes,
14,113 write-protected reads. Physical R4 timing still unqualified.

### DOS2ba test-only same-invocation Writer YIELD capture
Actual synchronous CPU/bank/bridge/delayed backing: 22 real unseeded
Writer events including invalid phase and injected bank write fail-stop;
10 captures, 5,120 exact packed words, 52,506 serializer retires.
5,159,671 simulated clocks, 2,149,161 retirements, 42,641 external reads,
45,527 writes. Capture-disabled mutation rejected. Existing instruction
reference passes 1,684 loader cases and 654 banked events. Ordinary
production ROM and current Quartus kit unchanged. Test fixture only,
not persistent storage or 50 MHz physical verification.

DOS2ba unchanged-default actual banked RTL regression subsequently passed:
41 images / 100 events, 29,231,410 clocks, 13,766,681 retires,
78,998 external reads and 93,936 writes, including injected fail-stop.

### DOS2bb actual cold read-only bank snapshot
22 ordinary native Writer event retirements match independent reference
exactly. Ten successful captures (5,120 packed words), one delayed read
failure, 57,813 serializer retirements including failure; 5,269,853
simulated clocks, 2,192,435 retirements, 42,776 reads, 47,635 writes.
Local work explicitly poisoned and accesses denied. Three negative
builds rejected (stale work, WP, restore). DOS2ba YIELD regression passed
unchanged (22 events, 10 captures, 5,120 words, 52,506 serializer retires).
No actual HPS authority or physical media verification.

### DOS2bc native dump to C ingest/FWR synthetic volume
Cold RTL unchanged: 22 retirement-matched events, ten captures, one
read-fault fail-stop, 5,120 independent word checks. Actual DUT dump
fed to C private ingest: 114 typed results, 29 fault variants, ten
native captures, full 1024-byte boundary, 8 compiling mutations denied.
Final native snapshot saved via existing real C FWR, exact image
compared independently; capture regression 16,450 and RPC 15 test
groups passed. Provider is synthetic; no production MMIO/SD/USB.

### DOS2bd exact native SDK Writer identity
Actual native loader/synchronous CPU: 3 valid images, 1,493 cases
including each of 1,480 words altered; 9,396,206 clocks, 4,698,103
retires, 1,508,964 bounded reads. Successful 6,346 retires, 2,077
code reads. Omitted OR/AND negative implementations rejected. Actual
linked DOS2aa candidate: 22 cold gate cases, 6,813 genuine retires,
12 normal key/render pairs identical instructions and banks; common
24,314, page6 7,389. No public guest entry or physical qualification.

### DOS2be exclusive native lease, linked CPU RTL and live C FWR
Actual linked reference: two committed Writer versions plus real owner
revoke/relaunch, native version/cold-init/overflow, identity, seven
fault/timeout variants, scrub mismatch, live revoke, six ordinary key
pairs exact. First cold ready 12,429, release 10,809, second ready 12,473
retires. Five linked mutations denied. Actual CPU/bridge/window RTL
4 cases, 174,420 clocks, 87,292 retires, 60 external reads, 3,584 checked
words. Live native model+C ingest+FWR: 11 typed results, two document
versions, exact synthetic image, prior snapshot immutable, changed mode
host refusal with native timeout scrub. Physical transport fixture only.

### DOS2bf capture wire and actual RTL mailbox route
132 typed ADC1/ADR1 results, 27 faults, two actual linked native model
versions; 26 real mailbox supervisor results (6 cases), real C durable
synthetic image. Nine compiled functional wire/route mutations rejected.
15 FWR regressions pass; exact ordinary supervisor wire SHA unchanged
2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e.
Provider/native frames fixture; no real physical HPS or ROM changes.

### DOS2bg–DOS2bi private capture transport
DOS2bg: 22 actual native frames, 19 ACKs, five captures and four fault
cases, six functional mutations and unchanged ordinary retirements.
DOS2bh: 50 directed RTL and 7,267 trace checks, ten RTL mutants rejected;
141 typed wire results, 31 real mailbox supervisor results/seven cases.
DOS2bi: 3,708 dedicated CDC checks across six clock ratios; 13 rejected
RTL source mutants; 17,796 linked native/real RTL mailbox trace events
with 42 coherent CDC queries and 7,435 witness checks. Actual source
is paused between trace events; no full CPU RTL/physical HPS or CDC
timing claim. ROM and R4 configuration unchanged.

### R4/R5 timing and DOS2bj
Actual R4 report: worst setup -0.101 ns, TNS -1.355 ns hot;
actual Fitter Seed 1. R5 package changes only QSF Seed 2 and
wrapper/docs/checksums; checksum and shell syntax verified, previous
actual R4 report with substituted R5 manifest rejected. R5 outcome open.

DOS2bj: 3,838 relative HPS window checks/six ratios, 54 typed client
checks/24 fault classes, 8 RTL and 11 C functional mutants rejected.
69 real ADW1 RTL/CDC queries in actual linked native instruction-model
and AFSB RTL/C supervisor composition; five successful captures, six
fault cases, exact synthetic same-supervisor FWR saved/readback. No
normal event retirement changes; physical HPS and board scope excluded.

### DOS2bm and R6 verification
- Actual R5 CDC reports: 1,108 automatically detected possible chains;
  MTBF uncalculated, 19,637 of 19,766 unconstrained input paths from KEY0.
  R6 candidate qualifier: 172 RTL checks; three executable mutations
  rejected; exact wrapper elaboration without generated Qsys and exact
  manifest checks. Actual R6 fit and independent timing/CDC remain open.
- Private native document save: 16 coherent transport/provider fixture
  cases using the actual C route, FWR, journal and regular-image store.
  Empty, odd, 513-byte and 1,024-byte saves, replacement/no-op, existing
  name and path rejection, wrong context, ACK/draining, withdrawal,
  contradictory native return, queued guest, expiration, blocked
  sector, actual uncertain pointer cutover and postcommit snapshot loss.
  Six executable coordinator mutations rejected (transport race,
  commit uncertainty, unknown fencing, chunk offset, expiry, pre-delivery gate).
- Exact same linked ROM in actual synchronous CPU/guest frontend RTL,
  actual grant/retirement/AFSB and ADW1 CDC/window with C witness and
  supervisor: four cases, 6,395,726 simulated clocks, 7,070 explicit
  checks, 25 coherent queries. The specific new native host-selected
  SAVE case also verified no save while retired DRAINING and exact
  regular-image persistence after the native return: 1,941,733 clocks,
  1,971 checks, 9 coherent queries. No physical time claim.
- Existing durable suite 14 tests; native C store 12 tests (6 valid,
  102 rejected independent parser cases); actual RTL supervisor suite
  17 cases; existing ADC1 route 31 outcomes across seven cases. All
  passed. Host witness admission and real board are still separate.

Actual R6 Quartus Fit/STA/targeted paths all completed with 172 pins
matched, no negative timing or HPS DDR margins. 13,643 ALMs, 20,864
registers, 265 RAM blocks, 2 DSPs. Unconstrained input path count
reduced by 99.33% to 132; 3 clocks and 39 output ports still require
review. Exact R6 QSF version metadata only; verified read-only CDC
package generated. Not a physical FPGA acceptance.

R6 complete independent CDC: 41,923 unique returned timing-register
nodes; 5 automatic possible chains at all four corners, no computed
design MTBF. Each of the 132 input and 328 output paths matches
setup/hold inventory; raw KEY0 only three qualifier registers.
All HPS paths are HPS boundary paths; separate peripheral timing review
still needed. R7 exact assignment-only delta and integrated CDC script
verified, four altered evidence archives rejected. R7 actual fit pending.

### R7 actual fit/CDC and R8 QSF correction
Exact R7 sources and both delivered evidence archives authenticated by
source manifest and four fitted report SHA256s. Actual Map/Fit/STA and
CDC exit zero, 0 negative reported timing rows; cold/hot setup +0.232/
+0.311 ns, hold +0.076 ns; 50.59/50.79 MHz same-clock Fmax. 13,643
ALMs, 20,864 registers, 265 RAM blocks, two DSPs; 172 pin matches and
zero negative HPS DDR interface margins. CDC inventory 41,923 nodes;
132 input and 328 output paths, three unconstrained clocks remain.
All five chains automatic, no calculated design MTBF at all corners.
Actual fit report explicitly rejects `ADV_NETLIST_OPT_METASTABLE_REGS`
and `ANALYZE_METASTABILITY` with error 136021 for every braced node name.
The earlier Tcl lexical test was insufficient: Quartus QSF parser treats
braces literally. The new QSF target test fails on R7 for that exact
reason and passes on R8: 14 literal targets corresponding to seven
actual fitted names. Package generator checks both R7 archives and
all 14 warnings, removes exactly 28 brace bytes, otherwise changes only
README, refit paths and source manifest; archive CRCs, extracted source
SHA256s and bash syntax pass. Actual R8 toolchain validation outstanding;
no physical programming authorization. Official assignment reference:
https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/identifying-synchronizers-for-metastability-analysis

### DOS2bn job-only host route
Test-first new job API initially unavailable; trusted job fixture now
passes seven groups: exact grant, prior, epoch, native version, filename
and overwrite policy; unsanctioned capture, pre-capture withdrawal,
wrong version, guest AFW isolation, known blocked-sector result and
uncertain store pointer cutover. Repeated reads preserve exact terminal
bytes; wrong IDs, old request ID after rebind and direct legacy save/
route take fail; one actual durable generation per successful job. No
ack before complete result, no clearing pending journal before explicit
recovery. Eight executable route mutations rejected (replay, job ID,
ID high-water, guest AFW admission, unpinned save, bypass drain,
version and prior mismatch). Actual native CPU + retired guest frontend
+ AFSB + independent ADW1 CDC + C witness + durable C store: new job
case 1,937,827 simulated clocks, 1,973 checks, nine coherent queries.
The idle mailbox while native gate drains remains INCOMPLETE; exact
native return permits verified save, no replay, journal cleared only
by exact job ack. Existing 16 C save fixture groups and six save
mutations, 141 ADC1/ADR1 results and nine wire/route mutations, 14
durable groups and 12 store groups (6 accepted/102 rejected parser
cases), RPC/journal and 17 RTL supervisor cases pass. Icarus existing
constant-select diagnostics remain; no new RTL or ROM bytes changed.
Physical mount/witness authority and initial Writer launch are fixtures.
Job request high-water lasts only as long as route; no persistent
issuer, public native SAVE or actual FAT32/USB test yet.
Full five-case CPU/guest + ADW1 + C regression rerun: normal, legacy
save, destination job, CRC fault, and witness loss all pass; 8,333,553
simulated clocks, 9,043 checks, 34 coherent queries. Previous four
case counts remain exact. No physical latency or bus timing claim.

### R8 actual fit and CDC evidence
Exact R8 kit, two report archives, source/fit hash binding and independent
reviewers pass. Zero negative timing rows, worst setup +0.585 ns, hold
+0.076 ns, max frequency 51.66 MHz cold and 51.51 MHz hot at sys_clk.
All 172 pins match; HPS DDR margins nonnegative. 13,591 ALMs, 20,889
registers, 265 RAM blocks and two DSPs. No ignored synchronizer assignments.
All seven explicit intended chains (two stages, board KEY0 three) included
in MTBF at all 4 PVT corners; each worst-case and typical value greater
than one billion years, minimum settling 34.622 ns. Two vendor-generated
HPS automatic chains remain uncomputed, 3 HPS external clocks and
132/328 input/output paths remain classified, no unexpected HPS boundary
paths. Exact eight open FPGA input paths match intended synchronizer/
reset qualifier only. The new review check rejects actual R7 and seven
altered checks (negative timing, missing corner, automatic chain, missing
MTBF, wrong chain length, extra open input, ignored assignment). Physical
IO and driver acceptance not inferred from calculated MTBF.

### DOS2bo managed service and R8 board-pin review
Combined actual AFSB and AFGE dual-clock RTL bench with real guarded C
service, journal and regular-image store, independent native provider
fixture. Five cases: actual save and joint drain, ambiguous AFGE STOP
preserves resolved journal and result until separate recovery, actual
AFGE observation loss after commit retains UNKNOWN through recovery,
AFGE access loss before write leaves original unchanged, pre-capture
withdrawal blocks release or new owner until exact acknowledgment.
Final test-first targeted failures reproduced old AFSB-only journal
release and terminal pump; corrected tests pass. No production RTL
or native ROM changes. 32,839 relative/guest fixture transactions
(6,541 + 6,370 + 6,756 + 6,602 + 5,989 + 581); nine independent native witness
observations in successful job (fixture here). Real physical ADW1
mapping and reset/nonce proof are absent from this profile.
R8 pin reconciliation: all 41 hard HPS open-path ports match Terasic
manual pin/voltage and actual fitted .pin report. Separate 79 input,
133 output classified hard HPS path counts, three external clock
identities; six corrupted audit variants denied. No timing waiver.
A second managed lease performs a replacement with fresh request ID;
replay of old ID is denied and the actual replacement image matches.
Zero Writer pin is denied before journal creation. Seven compiled
managed-document mutants rejected: outer finish bypass, discard on
failed drain, missing actual AFGE live check, terminal pump, premature
journal release, release despite pending job, close with pending job.
Existing managed-service pinned native ROM regression (17 cases), eight
service config cases, seven prior job groups and sixteen prior save
fixture groups passed; three compiling release-gate mutations and
startup-gate mutation rejected. Additional managed-owner mutation suite
completed separately before publication as recorded below.
All seven compiling managed-owner mutations also rejected, including
lease reuse, stale boot, owner/receipt substitution and pending release.

### DOS2bp managed ADW1 lifetime and HPS handoff
Actual ADW1 window+CDC with independent context/reset witness fixtures:
11 named lifecycle groups, including exact GO/ACK 1,2,3 across three
leases without hardware reset, initial stale/faulted/unverified proofs,
changed reset generation, lost GO, failed first activation, and reset
change after ACK/before query. Six executable C mutants rejected.
Original actual ADW1 C witness tests: 54 typed checks, 24 fault classes.
R8 exact owner-generated Qsys archive matched all 133 source hashes;
seven hard pinmux groups, 50 MHz bridge configurations, 400 MHz memory
configuration, 72 generated hard peripheral exceptions, 93 hard F2SDRAM
register exceptions and three vendor reset controllers reviewed. Six
corrupted config/constraint/reset checks rejected. No boot/runtime/IO
or physical driver acceptance inferred; no vendor source copied.
Full existing ADW1 window (six clock ratios), eight RTL mutants and
11 C mutants rejected; actual linked native sender/coherent C composition
regression passed. Full five-case actual CPU/guest+ADW1+C rerun retains
the exact DOS2bn total 8,333,553 clocks, 9,043 checks, 34 coherent queries.
Existing constant-select simulation diagnostics remain; default native
ROM and physical RTL bytes unchanged. The additional test-first invalid
ingress case verifies zero external proof/IO calls before rejection.

### DOS2bq managed ADW1 and joint release
Actual opt-in WNS1 AFSB relative RTL: 21 cases across 3:5, 7:2,
2:9 clock half-periods, including two independent exact snapshots,
partial capture/response, nonzero tag/ID/word, and default-disabled.
Exact request and reply bytes preserved; denied commands do not
advance sequence. Actual C service + AFSB, AFGE and ADW1 RTL peers:
18 scenario groups, eight startup rejections, two exact committed
versions on two independently issued leases and GO/ACK 1..16,
six missing proof/status failures retaining journal and job until
explicit recovery, ambiguous GO no retry/new owner, two permanently
fenced reset faults. Eleven compiling C/RTL mutants rejected.
Original managed-doc (incl. 7 mutants), packed bulk (3 ratios),
and managed ADW1 lifetime suites passed. No physical target, media,
new guest API or unbounded streaming changes.

### DOS2br actual linked CPU and authenticated three-port service
Four actual linked native CPU/retirement/AFSB+AFGE/ADW1/C cases:
normal document 1,951,453 clocks/1,984 checks/9 GO;
drain loss 1,956,591/1,980/9;
witness read loss 1,204,588/1,536/3;
bad response CRC 1,321,462/1,598/4.
Total 6,434,094 clocks, 7,098 checks, 25 GO queries. Exact
ROM identity and request/reply bytes, scrubbed native buffers,
file generation and error result tested. Four exact pre-withdrawal
supervisor tests and five compiling mutations passed. Original
DOS2bq 18 cases, supervisor 17 cases, managed DOC and packed AFSB
three-ratio regression passed. The HPS association, initial boot
authority and declared reset generation remain explicit fixtures.

### DOS2bs actual host-context association
Six real AFSB profile/clock cases include context zero before ACK,
stage-only invalidation, default disabled, exact 176-bit tuple
before response, after idle SNAP and zero on STOP. Five compiling
context/grant mutants rejected. AFGE directed 7,687 checks at six
clock ratios, nine existing mutants rejected. Four linked native
CPU + authenticated ports + C cases with actual HPS-local association:
normal 1,951,532/1,984/9; drain-loss 1,956,680/1,980/9;
witness-loss 1,204,658/1,536/3; bad CRC 1,321,532/1,598/4.
Total 6,434,402 simulated clocks, 7,098 checks, 25 GO queries.
Existing WNS1 21 cases, packed bulk default request/reply hashes and
C service regressions including 11 mutants pass. Added 18 modified
R8 .sopcinfo map rejections; no generated or actual ADW1 map.

### DOS2bt actual reusable document-only component
Same four native RTL cases through source component: 6,434,402
clocks/7,098 checks/25 GO queries, exact prior result and request/
response checks. Actual host-synchronized ADW1 CPU drain used,
component joint HPS drain checked. ROM trust, code protection and
owner admission each denied independently before ADW1 query or
store mutation. Distinct source-only Qsys derivation preserving
prior components/exports/clock/reset/global metadata; five mutated
sources rejected. No Qsys vendor generation, board shell, fit,
driver or physical programming.

### DOS2bu mutually exclusive actual top
Seven route cases: enabled document, enabled legacy, disabled
document/file, invalid selector, unknown document profile, fully
disabled, and separate ADW HPS access denied. Actual relative
capabilities/status zero by default; no untrusted owner admission.
Four compiling route mutants rejected. Existing actual synthetic
legacy full-top 271,798 checks passed. Icarus elaboration assertion
on pre-existing packed-struct port `c.comp` worked around by temporary
equivalent six-bit wire alias; no production CPU modification or
claim of exact tool fit.

### DOS2bv actual Writer code guard
25 directed guard checks (exact range, bank/retirement/policy,
sticky fault, partial reset, independent withdrawal), 9 compiling
mutants rejected. Actual source document top synthetic CPU
load/attempted code write 270,402 checks pass; removing RAM filter
in compiling mutation fails exact readback. Prior document route
7 cases, exact native four CPU/three-port C cases 6,434,402 clocks,
7,098 checks, 25 GO and 3 trust denials pass. Icarus-only
equivalent temporary CPU pure-store alias for full top unchanged.

### DOS2cb–cc: actual lifetime source route and relative client
- Actual v3 AFSM 117 checks, invalid profile 2+2, 11 compiled mutations.
- Actual top outputs seven route cases, four earlier mutations; new
  shell actual synthetic-Qsys elaboration and six binding defects denied.
  Prior delivered v2 Qsys ZIP is byte-identical.
- Actual combined pinned ROM readback + AFSM v3 + real document top:
  180,228 typed loader operations, 5,322,468 assertions and 130 retires.
  Owner admission consumes actual composite freshness and explicit
  withdrawal does not restore it. Wrong internally consistent legacy ROM:
  180,228 operations, 5,322,445 assertions, zero retires. Combined
  10,644,913 assertions.
- Explicit C v3 read-only stable double sample and real opaque managed
  owner plan with actual AFSM guard, 11 compiled C mutations rejected.
  Legacy v1/v2 clients and all seven v2 client mutants rerun; v1 AFSM
  260 checks, 21 compiled mutants; v2 AFSM 105/106 with prior nine
  independent compiled mutations retained. Source-only test stimuli
  never qualify physical reset identity or storage access.

### DOS2cd–ce: current reset event bound to durable native service
- ABR1: nine disposable POSIX tests, twelve compiled defects rejected;
  seven journal publication failure boundaries, no replay, unsafe or
  missing sidecar, independently changed platform receipt, retained
  pending old receipt. Existing journal regression: 12 tests plus
  four guarded cases pass.
- Actual pinned CPU/three relative RTL ports and managed epoch C service:
  normal save 1,951,588 clocks/1,984 checks/9 queries; lost drain after
  save 1,956,736 clocks/1,980 checks/9 queries; independently changed
  platform epoch blocks the native job with no query or image mutation.
  The protected platform receipt is a test fixture, not a Linux driver.

### DOS2cf: actual independent v3 owner lifecycle and durable release
- Pinned native CPU/three relative file ports + independent actual AFSM
  v3 guard + C bridge and actual durable journal: 1,980,335 simulated
  clocks, 1,984 functional checks and nine witnessed queries; disk
  record is still RESOLVED at actual typed STOP, CLEAR only after the
  independent owner is withdrawn. No guest ROM changes.
- Protected event change denies native job with no query or mutation;
  independent fixture revoke delivered exactly once. Lost actual STOP
  acknowledgement after commit retains the on-disk RESOLVED record,
  fences live service, retains the exact committed data and never
  repeats STOP. Three compiled bridge/finish defects rejected.
- Two independent RTL processes use a verified identity and raw
  observation fixture; periodic typed heartbeat maintains the fixture
  lease. This is not real HPS/FPGA bus, not a Linux kernel driver and
  not power-loss testing of a physical device.
- Prior unbound native service: normal 1,951,560 clocks, 1,984 checks;
  epoch-only drain-loss rerun 1,956,736 clocks, 1,980 checks. Both pass.

### DOS2cg1–2: protected transport policy and Linux host adapter
- Real portable policy compiled with strict warnings and UBSan:
  16,764 functional checks including 4,800 register-direction cases,
  immutable event/session/image/map, wrong credentials/token, lost
  reply, nofault copy failures and closed/revoked session. 22 compiled
  policy defects rejected. Separate C device client 77 checks, 11
  compiled defects rejected; no user device opened.
- Compile-only Linux character wrapper and policy Kbuild: generic Debian
  6.12.117+deb13 x86-64 and ARM (`armmp`, EABI5) with GCC 14.2.0; static
  fixed-width ioctl layout assertions on both architectures. x86 BTF
  generation skipped (no pahole); ARM module produced. No module loaded,
  no node registered, not the actual DE10-Nano/MiSTer kernel. No target
  kernel API/driver runtime claim. Reproduce with prepared headers:
  `python Tools/test_atlas_hps_kmod_build.py --headers KDIR` (optional
  `--arch arm --cross-compile PREFIX --cc COMPILER`).
- Actual protected C core/device client -> pinned native CPU with three
  actual native relative ports, independent actual AFSM guard and actual
  ATB2 capability probe: normal 1,980,405 simulated clocks, 1,984 checks,
  nine witnessed queries. 12,430 relative client ioctl calls, 10,906
  register reads, 683 writes, 24,862 protected snapshot samples in this
  fixture; these are neither CPU instruction counts nor physical ARM
  timings. Durable resolved journal still held at actual typed STOP, then
  released only after independent withdrawal. Platform epoch loss blocks
  the document job, unchanged image and one independent revoke. Lost
  STOP response retains committed exact image and on-disk resolution;
  never replay. Two actual native failure cases independently exercised.
- Actual typed ATB2 via same protected C client/Python adapter and real
  ATB2/ATO2 RTL: HALT, BEGIN, two words and ABORT (5 GO/5 ACK, 659 KIO
  calls); lost actual HALT ACK (one GO/one ACK, 112 KIO calls) immediately
  revokes and never resubmits; CPU remains held, incomplete image never
  published. The actual AFSM observed loader lease is mirrored into the
  separate fixture. Full pinned ROM write/readback remains the separate
  earlier actual-board-RTL test; not repeated over this mock ioctl route.
- Previous ABR1 journal tests (9) and exact native bridge baseline
  (1,980,335 clocks/1,984 checks) rerun following toolchain recovery.
- Existing ATB2 split-status/staged-boundary unit regression: 72 groups.

### DOS2cg3a: exact QMR1 kernel resource descriptor
- Full synthetic v2 generated inventory reused only into separately
  derived canonical v3 shell after byte-identical Qsys/IP and every
  QIP reference SHA independently verified; both full reviews pass.
  Five map defects and two generation-reuse defects rejected; coherent
  physical LW aperture shift independently denied against Stage A.
  Old document/admin review regression: 10 and 14 defects rejected.
- Canonical 160-byte QMR1 bytes from actual Python review fixture
  consumed by compiled C validator with matching actual descriptor
  tuples, rejecting changed resource and wrong pin. Separate real C
  validator 66 checks and 11 compiled defects rejected (UBSan).
- Actual kernel SHA-256 and exact MEM-resource name/count/length/base
  validation now precede Linux misc device registration. Both generic
  Linux x86-64 and ARM EABI5 modules compile with resource gate. These
  are synthetic generated evidence and build tests only, not actual
  vendor Qsys or configured bitstream evidence. No hardware accesses.

### DOS2cg3b: boot-owned lifetime anchor
- `Tools/test_atlas_hps_lifetime_core.py --mutations`: 743 host
  C/UBSan checks, 26 compiled executable defects rejected, including
  stale/reused event, wrong owner, boot reinit, wrap, bad entropy,
  stage order, missing observation, map/image mismatch, unknown flags,
  bind/freshness, duplicate effect, revoke, detach and retirement.
- Actual C anchor + transport + client, independent simulated AFSM v3,
  ATB2 and native CPU/AFSB/AFGE/ADW1, with explicit synthetic manager,
  reset continuity, kernel entropy and fitted identity: normal
  1,980,405 logical clocks (identical to DOS2cg1–2), 1,984 checks, 9
  witnessed queries, 12,430 KIO calls, 10,906 reads, 683 writes,
  24,870 anchor observations. Epoch-loss blocks save with no queries
  or image mutation; lost actual STOP response preserves committed
  bytes and resolved journal, never retries.
- Actual typed ATB2 through C anchor: 5 transactions / 5 ACK / 659
  KIO calls, and lost ACK 1/1/112 calls; never replayed, no published
  partial loader image. Previous transport 16,764 checks/22 mutants,
  QMR1 66/11, client 77/11 and 9 ABR1 journal tests rerun.
- Generic Debian 6.12.117 kernel sources/headers: ARM EABI5 and
  x86-64 compile-only built-in archives retained real kernel RNG
  calls; both out-of-tree module builds verified claim-inert (no RNG
  references). No kernel link/boot/device registration, no DE10-Nano
  target module load or actual reset/configuration/mmio/storage.
- No RTL, guest ROM or userspace ioctl ABI change. Host mutex/
  syscall costs still need actual Cortex-A9 measurement.

### DOS2cg3c1: protected exact full-image manager load
- `Tools/test_atlas_hps_image_core.py --mutations`: 253 C/UBSan
  checks using OpenSSL SHA-256 and synthetic manager; 20 actual
  compiled mutants rejected. Exact separate size/hash, one-shot load,
  pre/post independent safety, actual state contract, posthash,
  forged IMAGE flag/digest, and no retry. Coupled with the actual
  boot lifetime core (no stage advance without loaded witness,
  post-load drain loss and later state or continuity loss fence).
- `Tools/test_atlas_hps_lifetime_core.py --mutations`: 780 checks,
  28 compiled mutations; added preprogram phase and repeated actual
  reset/isolation/drain witness fault matrix.
- `Tools/test_atlas_hps_kmod_build.py --built-in --fpga-api`:
  generic Debian 6.12.117 x86-64 and ARM EABI5 actual API object
  builds in isolated copy, explicitly enabling FPGA/OF macros since
  generic configuration lacks required framework. Readelf checks
  require real `fpga_mgr_load`, lock/unlock and OF get references.
  Generic inert out-of-tree module builds pass separately. This is not
  a linked or running target kernel. No target board/real programming,
  MMIO, storage, UAPI, guest ROM or RTL changes.

### DOS2cg3c2a: bridge declaration audit
- `Tools/test_review_hps_bridge_topology.py`: 17 synthetic cases,
  exact compatible roles, missing/disabled, default vs explicit
  status, malformed NUL strings, duplicate/combined role, unavailable
  parent/root, manager disabled. All review-only, physical flags false.
- `Tools/test_review_hps_boot_evidence.py`: 9 prior archive and
  memory reservation cases pass. Prior real diagnostic archive
  privately re-reviewed: FPGA-to-SDRAM declared disabled; the three
  HPS/FPGA bridge nodes declared available; manager default available.
  No proof of runtime state, ownership or port reset/bridge isolation.

### DOS2cg3c2b–d: actual target kernel/source DTB compilation
- Pinned official 5.15.1 target source commit 5fcfae36975b217f6ab82b501065f3b13173ae15;
  exact SHA-256 archive and source patch. 104 staging/config negative
  groups, 8 source patch groups. Linux 5.15 kvmalloc/kvfree include
  fixed; GCC14 hard-float default ARM architecture probe corrected
  by explicit soft-float. Initial full link duplicate WiFi modules
  and wireless-dongle undefined reference resolved by explicitly
  selecting wired Ethernet profile. LZ4 tool required to finish zImage.
- Actual target kernel **5.15.1-Atlas16-protected** ARM vmlinux linked;
  7,118,072-byte zImage SHA256
  32329d0e77e4e553525d38c1963593afdafe9bde5f60d5db6f965927a127e97e.
  Linked symbols verify actual protected manager, chrdev and target
  bridge readback functions. Source driver inventory and resolved
  config independently checked. No module/raw memory/alternate
  FPGA region path, wired Ethernet and core storage/HID built in.
  Old-source warnings remain visible. Exact hashes and provenance
  in `Spec/atlas_hps_protected_target_build_v1.json`.
- Bridge readback portable 49,175 C/UBSan checks, 19 compiled mutations
  rejected; exact target driver patch compiles/links. No actual
  enable, disable, reset, owner claim or physical bridge read.
- Actual source DTS candidate compiled with pinned kernel DTC,
  raw-byte comparison of entire resulting property/tree inventory;
  14 altered DTB copies rejected. Candidate DTB SHA256
  f491f2189c211de3af58f8c24a3e7361d1f042648fea5cca90d78b8d2bbac3e3;
  DDR owner disabled, all four drivers declared available, no
  automatic bridge action; existing diagnostic media unchanged.
- Prior lifetime 780/28 mutants, image 253/20, transport 16,764/22,
  map 66/11, client 77/11 and topology/archive 17+9 checked again;
  generic x86/ARM compile-only paths and inert modules pass.
  No physical board, kernel boot, Qsys generation, reset, MMIO or storage.

### DOS2cg3c2e1: isolated configuration-lived reset continuity guard
- `Tools/test_atlas_fpga_continuity_guard.py --mutations`: 30 actual
  Icarus checks, 10 compiled mutations rejected. Both actual reset
  witnesses and overlap, explicit fresh arm, pre-arm loss after
  release, raw immediate inhibit before sticky NBA, host/CPU/external
  short pulses with monitor clock stopped, no rearm after loss.
- `Tools/test_atlas_fpga_continuity_synthesis.py`: generic Yosys 0.52,
  initial set-only implementation inferred 3 level-sensitive latches;
  corrected with synchronized sampled sticky path. 53 generic cells,
  exactly 3 init-zero positive async-preset FFs with expected raw
  event connections, zero latches, zero comb SCCs. No Cyclone V fit,
  actual reset timing/CDC/pulse width, or physical board qualification.
- Standalone source only: previous AFSM v1–v3 and Qsys board mapping
  unchanged; no authority or hardware action.

### DOS2cg3c2e0: actual document v2 Qsys reset/handoff review
- Generated by Quartus Prime Lite 25.1: exit code 0, 45 modules,
  113 generated files. `review_full_file_qsys --document` PASS:
  119 referenced files, 8 exact custom RTL, 36 native AXI nets,
  DDR 256 bits, mailbox ABI 1.1. No vendor Tcl executed.
- `Tools/test_review_document_reset_handoff.py <extracted-evidence>`:
  actual top, SOPC XML, handoff XML and HPS primitive: three reset
  controllers, combined KEY/HPS reset for both admin and ADW, distinct
  HPS-only DDR guard reset; F2SDRAM 1 command, 4 reads, 4 writes,
  0x1FF generated reset mask; 26 modified inputs rejected. Only
  the expected command, byte/data slices and shared clock were accepted.
- Static source evidence, not actual boot-time handoff, physical
  reset/drain, STA, AXI completion or authority. No hardware access.

### DOS2cg3c2f0: upstream SPL/U-Boot source audit
- Actual official revision 8dcc3484aac6f07314538e82530d446083085e12,
  seven exact source files verified; eight changed/missing files
  rejected. Source-only hazards: early reset release, FPGA-ready SDRAM
  port enable, old 0x3FFF handoff, environment-driven menu RBF/bridge
  enable, bridge disable branch writing zero to bridge reset.
- No running binary verification, boot, commands or board interaction.

### DOS2cg3c2f1: isolation-only SPL/U-Boot source and ARM build
- Exact pinned archive staged into a separate candidate; 11 changed or
  invalid inputs rejected. Source-only no alternate release, all ports
  reset/checked, handoff explicit, known HPS bridge bits asserted.
- Both first GCC14 build after explicit soft-float fix and fresh wrapper
  ARM build linked; resolved config disables raw FPGA/memory/import/
  script paths. EABI5 soft-float, actual linked main calls `puts,hang`
  only, actual reset and SDRAM init linked; disassembly guards checked.
  Combined 458,413 bytes (DO NOT FLASH); hashes in Spec JSON. Warnings
  from legacy source/build tools remain. No board/SD/FPGA interaction.

### DOS2cg3c2e2: distinct AFSM v4 actual native reset and loader integration
- Full real native RTL: 90,112 words written and independently read
  back for each of the pinned and intentionally different image.
  Pinned 5,322,466 checks/180,228 typed operations/129 CPU retires;
  different image 5,322,447 checks/180,228 operations/0 retires.
  Native verified RUN releases reset, manager denied before precise
  fresh arm; actual loader lease loss asserts CPU reset and permanently
  revokes all permissions. Total 10,644,913 checked observations.
- 169 smaller real AFSM/authority RTL checks, 6 invalid-profile checks,
  8 executable integration mutants rejected. 9 shell mutations and 3
  generated profile confusions rejected, prior generated inventory
  byte-identical in synthetic v4 shell review; no actual new fit.
- Yosys generic 0.52 structural cells v1/v2/v3 373/379/384 exact old
  type histograms; v4 508 and 3 init-zero positive async-preset FFs
  on expected nets, zero latches/SCC. Not Cyclone V ALM timing data.
- v1/v2/v3 supervisor regressions 260/106/117 checks and 21/9/11
  compiled defects; 1,440 + 393,216 identity comparator observations
  and four defects; v3 protected transport 16,764 C checks /22 defects.
- Icarus existing constant select/unique-case warnings retained; no
  physical STA, bridge/clock/watchdog or actual HPS operation.

### DOS2cg3c2e3a: private kernel v4 arm policy
- `test_atlas_hps_continuity_policy.py --mutations`: 6,243 actual
  C/UBSan checks, nine compiling defects rejected, full 11-bit status
  space, undefined high bits, exact profile/sequence, loss/replay.
- `test_atlas_hps_continuity_policy_rtl.py`: C/actual AFSM v4 RTL
  normal one-shot/repeated manager, real arm write with reply loss,
  changed external receipt before action. All pass, fixture receipt
  not physical event evidence. No write retry after ambiguity.
- Actual target 5.15.1 ARM kernel object compiled, three private
  symbols verified. Existing v3 client/transport tests and 104 staging
  config groups pass; 16,764 C checks, 22 compiled defects. No full
  updated linked target kernel or physical provider yet.

### DOS2cg3c2e3b: explicit protected registration and client
- Canonical QMR2 checks: 68 rejected mutations for both synthetic and
  actual returned generation inventory (source-generated, not fitted).
  Old QMR1 map test: 66 C checks, 11 mutants and seven synthetic
  generation defects rejected.
- Private v4 transport: 80 C dispatch checks, five compiled mutants;
  raw CFG4/ARM4 never exposed in the public allowlist. No pre-arm
  data access, no second arm, wrong profile/nonce/reply rejected.
- Actual C boot anchor, protected C transport and client connected
  to distinct actual AFSM/ATB2 RTL: manager stop/restart one arm;
  external loss, lost arm reply, v3/v4 mismatch in both directions
  (five scenarios). Physical witness remains explicit test stimulus.
- Legacy v3 client 11 compiling mutants rejected; previous protected
  v3 ATB2 abort/lost acknowledgement paths retain 659/112 KIO calls.
- Complete target Linux 5.15.1 ARM zImage built, 7,119,952 bytes;
  vmlinux linked all protected profile, continuity and bridge symbols.
  See Spec/atlas_hps_protected_v4_target_build_v1.json for exact build
  provenance. No device reconfiguration or boot executed.

- Actual native CPU + managed C/three relative RTL ports via v4
  protected core and boot anchor: writer SAVE completes with 1,980,405
  guest clocks, 1,984 checks, nine witness queries, durable synthetic
  image readback, acknowledged owner withdrawal and one independent
  shutdown request. 12,420 KIO calls, 110,269 reads, 683 writes and
  74,531 continuity samples; these are fixture counts, not real-time
  throughput. No physical SD/USB/FPGA or power-loss claim.
- Paired legacy v3 normal run after the change: exactly 1,980,405
  guest clocks, 1,984 checks and nine queries (identical guest work),
  12,430 KIO calls, 10,906 reads, 683 writes and 24,866 samples.
  v4's extra safety observations increase host-level read and sample
  counts substantially; do not infer equal physical latency from
  identical guest clocks. Measure on a qualified board; optimize
  observation aggregation only when it preserves every safety check.

### DOS2cg3c2f2a: embedded isolated diagnostic rootfs
- GNU ARM assembler/linker 2.44: two standalone builds produce
  identical 4,604-byte ELF and 5,120-byte newc archive. Exact ARM
  instruction words, static RX mapping, non-executable stack;
  independently parsed archive paths, permissions, console 5:1.
- 26 invalid archive, ELF, segment, configuration and overwrite
  variants rejected; eight actual pinned upstream boot source
  mutations rejected. All eight hashes independently matched the
  original pinned archive, not merely the staged source.
- Full separate Linux 5.15.1 ARM zImage, 7,178,112 bytes, hostname
  Atlas16, forced command line and embedded initramfs with external
  initrd ignored. Exact archive bytes verified through linked
  symbols, raw Image (offset 15,159,568), and the unique LZ4 payload
  at zImage offset 26,492. The trailing 32-bit original-size word is
  independently verified before decompression; decompressed bytes
  match Image exactly. Four altered linked/compressed artifacts
  rejected. See Spec/atlas_isolated_embedded_kernel_build_v1.json.
- No ARM execution, physical boot, FPGA or mutable disk tested.
  This candidate does not include the full service root filesystem,
  Linux fallback patch, approved DTB/firmware, or physical provider.

### DOS2cg3c2f2b1: no-alternate-init/root source and target build
- Exact upstream init/main.c SHA is accepted only for the ordinary
  profile. New isolated patched SHA must match for explicit
  --no-init-fallback mode. Seven source defects and both cross-profile
  selections rejected; patch attempted twice rejects.
- Actual ARM object: one init_eaccess call and one kernel_execve
  call, no prepare_namespace or try_to_run_init_process; three
  panic diagnostics in compiled read-only string data. Two altered
  object variants rejected.
- Full separate ARM target zImage 7,177,968 bytes, linked vmlinux
  and independent compressed-image/archive verification pass.
  Repeat 26 archive/config/ELF, eight upstream source integrity,
  four linked/compressed image negative cases. See
  Spec/atlas_isolated_nofallback_kernel_build_v1.json.
- No physical boot or peripheral qualification, no final firmware
  or data filesystem. The source change forbids only this selected
  Linux init path's root/executable fallback.

### DOS2cg3c2f2b2a: v4 analysis kit and QTS/BSP inventory
- Exact v4 shell and actual prior generated Qsys match all 144 ports
  including unchanged hard-I/O bindings: 79 RTL files, 133 generated
  Qsys input pins. Icarus declaration-stub structural elaboration
  and exact local Qsys copying pass; no actual Quartus execution.
- Repaired stale automatic legacy source list: seven newer
  document/reset modules are explicit v4 opt-in. Checked-in default
  and native AV QSF/SDC reproduce byte-exactly; 52-pin manifest,
  304 hard-HPS assignments and 13 native SDC Tcl fixture groups pass.
- 23 malformed/incomplete collector/archive, ten Qsys-copy and eleven
  malformed Map evidence variants reject. Actual prior generated
  Qsys inventory lacks twelve BSP/Quartus project components.
- Exact delivered ZIP tested against actual owner-provided original
  archive with mock Map success, exit 7 and source change; correct
  result archives, immutable input checks and refusal to overwrite.
  This is not a vendor Map result, fit, STA or physical permission.

### DOS2aj2a: guarded existing-file replacement
- Pinned actual target Linux vfat accepts RENAME_NOREPLACE only;
  verify new stage, preserve old under backup, publish new under
  original name without overwrite, verify/flush both before removing
  exact backup. No power-loss atomicity claim.
- 14 behavioral checks/groups, 22 syscall-injection cases, two
  competing-name cases, 11 compiling defects rejected. At any
  uncertain first or second move or late failure, no session replay.
- Existing create: 21 POSIX groups, 16 fault cases, 15 compiled
  legacy defects; 34 mountinfo and seven ordinary-path refusals,
  six interchange groups, 31 release mountinfo and nine lifecycle
  groups pass. No ARM execution, physical vfat mount or media touched.

### DOS2aj2b: recovery observation and exact export replacement
- 19 read-only observation cases, six injected read/fault cases, no
  mutation syscalls or atime change, ten compiling defects rejected.
  All 24 actual interrupted replacement/competing-entry cases
  re-observed and preserved. Fenced writable sessions stay fenced.
- Nine actual C interchange groups, eight compiling defects including
  stale/blocked source, wrong expected old bytes, external loss.
  Exact immutable source receipt, result digest and image preserved.
- 4 MiB logical backend counters: create 128 reads/8 MiB, 64 writes/4
  MiB, guard 207 vs replace 448 reads/28 MiB, 64 writes/4 MiB, guard
  556; read-only inspect 128 reads/8 MiB and zero write/rename/flush.
  Not measured ARM, guest or physical media.

### Actual v4 Map R1 and R2 source correction
- Exact actual R1 Map review: 0 errors, 1,071 warnings, 4,865 total
  registers, 140,608 total memory bits; overlay 32 bits, CPU and
  ATB2 bridge zero registers. Three 18010 power-up HIGH warnings
  under ignored 18061. Structure FAIL, no fit/physical permission.
- R2 actual Icarus: 31 isolated checks, ten mutants including
  stopped-clock pre-arm/after-arm losses; pre-release unobserved pulse
  conservatively not proof. AFSM MMIO 51 checks per repeated scenario,
  16 pre-arm loss, three invalid-profile cases and eight mutants.
  Five protected C/RTL cases and three kernel-private C/RTL arm flows
  pass. Yosys generic standalone 56 cells, AFSM v4 511, one matching
  async-clear register, no async init conflict, latches or SCC.
- Exact R2 kit structural stage and actual original archive copying,
  mocked Map success/error/source-rewrite; evidence reader rejects
  three missing-retention/power-up cases. Full native ROM rerun
  underway, actual R2 vendor Map not yet returned.

### Actual R2 Map / Fitter / TimeQuest
- Exact owner-generated evidence, independent kit/hash/report reader:
  retained 1,441,792 overlay memory bits; CPU 96 and bridge 443 registers;
  0 Map errors and no ignored power-up warnings. Fitter 0 errors;
  15,691 ALMs, 22,264 registers, all 172 pins correct. 2 DSP blocks.
- Complete STA summaries: sys_clk slow 100 C setup −0.692 ns, TNS
  −135.069 ns; slow −40 C setup −0.669 ns, TNS −80.829 ns; worst hold
  +0.076 ns. HPS margin table complete, but independently review raw
  HPS and unconstrained/CDC paths. Physical permission false.
- Exact R2 native pinned and legacy ROM cases completed, 5,322,466 and
  5,322,447 checks; pinned native path accepted, legacy refused. Targeted
  TimeQuest kit gated on actual fit and exact project. No actual targeted
  result yet; no inferred signoff.

### DOS2aj2h durable no-replace creation
- 9 record groups, 11 composition groups, 11 actual journal/external
  syscall fault groups, six immutable-source export groups including
  4 MiB and empty files; seven compiling defects rejected.
- Existing replacement, exact recovery, immutable-source, volume receipt,
  diagnostics and syscall fault groups pass. No physical FAT32, power loss
  or guest IO qualification.

## 2027-01-01 — Document v4 R2/R3
- PASS independent full R2 source/report/archive postchecks (exact observed version-only QSF append), 35 targeted timing reports. Changed QSF or timing report and failed postcheck rejected. 19 guard registers, one continuity marker, all 16 marker timing reports nonnegative. System slow setup FAIL remains.
- PASS `test_atlas_file_mmio_read_stability.py`: 24 checks, six compiling mutants rejected. Exact native pinned ROM: 180,228 words, 5,322,466 checks, 129 retires. Managed native Writer SAVE: 1,980,993 clocks, 1,984 checks, 9 queries; direct baseline 1,980,405 clocks. +588 clocks (0.02969%).
- PASS R3 package exact source-delta whitelist, unchanged SDC/pins/Qsys and stub elaboration, synthetic gate and malformed evidence refusals. R2 fit reader regression PASS. R3 real vendor synthesis/fit/STA and board admission NOT RUN here.
- CV25 handoff prerequisite inventory: RED missing HIOF preservation, GREEN five modern input inventory scenarios and five previous read-only scenarios. No vendor converter execution or actual handoff qualification.
- `test_atlas_cv25_handoff_xml.py`: 18 groups PASS against actual R3-pinned Qsys evidence (133 files, 230 HPS and 179 EMIF named rows, four sequencer source hashes); synthetic final inventory, reordered attributes, changed bridge/PLL/unknown/missing/duplicate XML, changed or missing sequencer, malformed XML/DTD, unrelated gate, corrupted archive and changed source refusals. Prior CV25, bounded preflight and actual R2 timing postcheck regressions pass. Real final HIOF/BSP/board NOT RUN.

### Actual R3 / R4 package, 2027-01-01
- R3 actual integrity Map, Fit/STA PASS (0 errors each); retention 1,441,792 overlay bits, CPU 96, bridge 443 registers. Fitter 15,618 ALM, 22,284 registers, 265 RAM blocks, 2 DSP blocks, 172/172 pins. Slow/cold setup −3.166 ns / TNS −2909.047 ns; slow/hot −2.866 ns / TNS −2795.003 ns; hold +0.076 ns. Timing FAIL, not adopted. R2/R3 actual seed 1 independently read from Fitter reports.
- R4 package PASS exact better R2 source whitelist, seed-only QSF delta, full manifest verification and script syntax, wrong source/evidence and wrong or ambiguous actual seed refusals. R4 actual Fit NOT RUN here.
- R3 targeted timing package actual fixture PASS, exact observed Quartus append variant accepted only by pinned hash, other metadata/report/profile refused; R2 targeted and postcheck regressions PASS. Actual targeted R3/R4 reports not yet available. R4 CV25 preliminary audit confirms same 133 Qsys and identical XML/sequence hashes despite different source pins.

## DOS2aj2i — x86 / emulated Cortex-A9
- PASS `test_atlas_vfat_intent_arm.py`: 9 operation scenarios + 11 injected journal/external syscall failure scenarios per architecture, 40 executions, exact output fields, canonical independent 184-byte journal and external data digests. Includes 4 MiB and empty creation, competitors, receipt drift, replacement, EIO/ENOSPC, rename unsupported/uncertain, flush/readback failures. Wrong identity observation zeroed; no replay. Full cross report Spec/atlas_vfat_intent_arm_results_v1.json. Actual HPS/physical media NOT RUN.
- Existing 9 record / 11 create / 11 syscall faults / 7 compiling defects, six new AtlasFS export + eight replacement export groups, descriptions/observation tests all pass.
- R4 combined reader separately tested by synthetic R4 packet constructed from prior R2 report: refuses copied actual seed-1 report even with new source manifest, accepts only the seed-2 fixture as unqualified evidence; actual R4 report remains pending.
- Actual exact R4 Map/Fit/STA review PASS integrity, retention and pin fit, zero errors (208/132/137 warnings). Verified actual placement seed 2. 15,701 ALMs, 22,282 registers, 265 M10K RAM blocks, 2 DSP blocks, 172/172 pins. Sole system setup violation slow-hot −0.488 ns / TNS −1.808 ns, worst hold +0.051 ns; sys_clk Fmax cold 50.17 MHz/hot 48.81 MHz. Timing FAIL remains; 3 unconstrained clocks, 35/39 input/output ports. Targeted kit generated from actual evidence; no actual detailed result yet.
- Actual R4 targeted timing integrity PASS, complete 35 reports: 14/80 slow-hot setup paths negative, slow-cold +0.066 ns, fast setup and reported hold paths nonnegative; all 16 continuity-marker path groups positive. UCP 22,361/327 paths per setup/hold; 22,232 raw KEY0; four malformed/duplicate inventory refusals. R5 seed 3 exact R4 source whitelist and wrong evidence refusal PASS; no actual R5 result yet.
- R6 exact board reset candidate: 172 qualifier checks, 31 guard checks, 99 composition checks incl. 19 pulses and sticky no-rearm, five structural mutations rejected, legacy 9 binding defects still rejected. Exact R4 source/Qsys package stub elaboration PASS; no vendor R6 result or physical acceptance.
- CV25 pinned converter preflight: exact nine vendor files Git blob/SHA-256 and three interpreter package SHA-256 pins; new temporary extraction, actual help/version smoke PASS, four wrong input refusals. No vendor handoff conversion, boot image or hardware operation.

## DOS2aj2j — real VFAT kernel (QEMU TCG guest)
- PASS `python3 Tools/test_atlas_vfat_virtual_kernel.py <extracted-qemu-root> <extracted-fat-tools-root>`; QEMU 10.0.13, Linux 6.12.117+deb13-cloud-amd64, dosfstools 4.2. Isolated no-network guest; new regular 64 MiB raw image only, no physical media or host mount. Fixture refuses direct host invocation (exit 2).
- Real VFAT mount admission and real device/volume receipt each code 0; create/inspect 515 bytes, guarded replace/inspect 4096 bytes, create 4 MiB all code 0. Existing target refused (code 5); three guest byte comparisons and normal unmount. Actual readonly mount refused (code 4); executable mount refused (code 7). Independent mtools extraction: three exact files, 4,198,409 bytes total; SHA-256 in `Spec/atlas_vfat_virtual_kernel_results_v1.json`; `fsck.fat -n` exit 0 (3 files, 8202/129022 clusters).
- Test-only C fixture and Python runner; production C unchanged. Guest journal is in volatile initramfs; actual target ARM kernel, power loss, USB hotplug/eject and physical SD/USB NOT RUN. Static OpenSSL linker emits glibc dynamic-resolution warnings; actual isolated execution completed.
- DOS2aj2k PASS same runner with `--persistent-journal`: second synthetic 64 MiB ext4 image; four retained 184-byte records independently extracted using debugfs 1.47.2 before and after the second boot, byte-identical. Both cross-boot observations refused (AVX_VERIFY 12, AVI_INTENT_MISMATCH 7), zeroed report and no replay. e2fsck -fn and fsck.fat -n exit 0; three FAT files unchanged. Clean restart only. No physical target or abrupt power failure tested.
- Document v4 actual R5 combined Map/Fit/STA: integrity/retention/pin fit PASS, zero errors (208/132/138 warnings), seed 3 verified. 15,716 ALMs, 22,282 registers, 265 M10K, 2 DSP, 172/172 pins, all reported HPS margins nonnegative. Worst setup −0.279 ns hot, −0.201 ns cold, TNS −5.124/−3.035 ns; hold +0.076 ns. R4 had one cold-pass/hot-fail corner and total TNS −1.808 ns, retained for R6. 3 unconstrained clocks and 35 input/39 output ports remain. `Spec/atlas_document_v4_fit_observed_r5.json`. R6 kit generated using exact R4 fit/detail and all 133 Qsys source hashes (PASS); physical fit still pending.
- DOS2aj2l PASS reproducible virtual cut experiment with `--virtual-cut`: QEMU process terminated at exact pre-eject marker after successfully verified writes, reboot actual VFAT/ext4; 4 retained records and 3 files byte-exact from independent extraction; 2 boot receipt mismatches and zero report. e2fsck -fn 0. **FAIL writable FAT admission gate**: mount guard returns 0 despite actual dirty FAT after abrupt stop; fsck.fat -n 1, offset 65 differs 01/00 between primary and backup, dirty bit remains; no repair, whole raw image unchanged by fsck. No user/physical media. Repeated clean-boot journal regression PASS. No physical or mid-operation power interruption claim.
- DOS2aj2m RED absent classifier returned INVALID for real mkfs clear case; GREEN 52 bounded read-only real mkfs/header mutation cases, eight diagnostics, all 52 native/emulated Cortex-A9 result pairs exact. Actual QEMU pre-mount dirty refusal RED reproduced legacy mount admission; GREEN classifier returns DIRTY 1 before any second FAT mount, entire raw image SHA unchanged. Three independently read files and four retained journal records; ext4 fsck -fn exit 0, FAT fsck -n exit 1 dirty, no repairs. Prior clean restart and dirty-mount reproduction tests repeated PASS. Header classifier alone is not full check or writable authority. `Spec/atlas_vfat_clean_header_v1.md`, `Spec/atlas_vfat_clean_header_results_v1.json`.
- DOS2aj2n RED missing unmounted scope / actual guest refused initial selection; GREEN 43 independent scope and real QEMU guest with exclusive read-only exact node FD. Competing exclusive claim and mounted device are BUSY; incorrect disk generation, wrong/linked/replaced node refused, replacement sticky after restoration; actual dirty refusal and raw SHA unchanged. Clean restart regression PASS. ARM EABI5 objects compile (Cortex-A9/64-bit offsets). Prior 31 release, 26 scope, 17 receipt groups, 13 release and 12 scope compiling defects rejected; admin broker regression prior checkpoint PASS with correctly pinned FreeSans. No physical target, full consistency check or verified mount transition.
- Document v4 actual R6 seed 2: Map/Fit/STA zero errors (208/132/137 warnings), integrity, retention and 172/172 pins verified, all reported HPS margins nonnegative. 15,677 ALMs, 23,816 Fitter registers (1,534 additional vs R4), 265 RAM, 2 DSP. Setup slow-hot −0.232 ns / TNS −14.392 ns; hold +0.076 ns; Fmax sys_clk cold 50.29/hot 49.43 MHz. Unconstrained input paths 132 (R4 22,361), outputs 328; 3 clocks and 35/39 inputs/outputs still unconstrained. `Spec/atlas_document_v4_fit_observed_r6.json`. Targeted evidence pending; no timing signoff.
- Actual R6 timing detail integrity PASS, all 35 reports; 80/80 slow-hot setup negatives from file transport req_lease into sector transport, 75 control and 5 RAM data endpoints. Worst data delay 19.655 ns; slack −0.232 ns. Cold +0.117 ns, all displayed marker/hold groups nonnegative. UCP exact 132 input paths, raw KEY0 exactly three intended hold regs; 328 output paths, 3 clocks unchanged. MTBF not calculated; no raw asynchronous pulse-width qualification. R7 package RED missing standalone profile symbol, GREEN exact source whitelist, seed-only difference, four cores, source hashes and wrong prior evidence refusal. Actual R7 fit remains pending.
- DOS2aj2o RED pinned full result rejected by stub and actual guest check invalid; GREEN 27 exact result parser cases and actual isolated Linux pinned fsck.fat 4.2 under seccomp on held exclusive read-only FD. Clean image 1 file/2 clusters, fsck exits 0; corrupt image with unchanged clear FAT header and freed referenced data cluster returns refusal, independent fsck -n exit 1. Whole-image SHA unchanged in both, no FAT mount. Approved guest test probe demonstrates EPERM on 7 prohibited syscall classes, wrong digest, timeout (kills only spawned child), excessive output; sticky fence and unchanged image. Actual abrupt-cut preflight regression PASS. ARM EABI5 objects compile with warnings-as-errors. Current target kernel config has SECcomp disabled; cannot release writable target, requires new qualified build and ARM checker, mount transition.
- DOS2aj2p kernel config prerequisite: exact prior no-fallback config SHA256 6539337fe6173f9264856ecf7cb8e31c40389d8287944e22784dc0bda4ee963e; two enabled options SECCOMP/SECCOMP_FILTER, new disabled cache-debug option only. Resolved config 7e5eb82144115875369edeb64666b9621b698c7c7dc5a23a125c3683447ca335; BPF_SYSCALL remains n. Initial local build lacked m4 environment then hardfloat default made Kbuild cc-option fall back; corrected to exact prior soft-float compiler, no source changes. Actual ARM EABI5 kernel/seccomp.o SHA256 99257980f310e3a36fd2b025d67ce1efb8b5b15638e1909cc391e98709e85f39, __secure_computing present. No full link/boot/board. Spec/atlas_hps_seccomp_config_candidate_v1.json.
- DOS2aj2q actual pinned Debian armhf fsck 4.2 (SHA f4439e6e63753374a60320f94ecc20c14e8802fa2e956e5fc844075380f428cb) and x86 6 exact read-only image results including 4 MiB and four corruption scenarios, SHA unchanged. Actual QEMU vexpress-a9 Cortex-A9 armmp Linux kernel 6.12.117 clean/corrupt/sandbox: RED ARM TLS allocation refused (exit 127), GREEN narrowly allow ARM EABI set_tls; actual blocked syscall probe, digest/timeout/output fences, clean positive and clear-header corrupt refusal, independent host fsck 0/1 and all raw hashes unchanged. x86 sandbox and 27 parser tests PASS. Generic ARM system, not target SoCFPGA kernel or physical execution.
- Protected exact no-fallback 5.15.1 seccomp config fully linked, original initramfs SHA unchanged in ELF and raw/compressed boot images, no alternate init/root calls, original eight protected symbols plus __secure_computing/sys_seccomp linked. vmlinux SHA 055c606758994cc96d5403f1ad515bfd54a3bda54c138b1e5171367b2f246f7c, zImage SHA 08e056cb934b3431c1f61eb415ffd856234f8b4fc17018a02191212aa2820010. Exact config delta and six wrong baseline/delta refusals. Vendor/HPS boot NOT RUN. Spec/atlas_hps_seccomp_kernel_linked_v1.json.
- DOS2aj2r RED missing provisional implementation and incorrect test wrapper (ARM uses fstatvfs64), GREEN all seven actual Cortex-A9 ARM system cases: clean/corrupt/sandbox plus detached readonly handoff, corrupted precheck refusal, injected lost RO witness, injected second-check refusal. Correct fstatvfs64 fault hook proves observed missing readonly closes detached mount; second checker fault closes too. Fresh exclusive scope after handoff or fault cleanup, no namespace attachment, raw SHA unchanged all cases. Actual same-device and id/geometry checks, successful read-only VFS claim and paired fsck. No namespace attach, RW or physical acceptance; Spec/atlas_vfat_provisional_ro_results_v1.json.
- DOS2aj2s: actual packaged ARM checker CLI 3 original system cases, 13 invalid CLI requests and 6 package pin/path tests PASS; no automatic mount, raw image unchanged.
- DOS2aj2t: detached 512-byte reads from actual 1025-byte FAT file, cross-sector boundary, EOF, regular-only, invalid name and injected sticky loss PASS. Earlier seven ARM cases and packaged CLI cases rerun; hash unchanged.
- DOS2aj2u: exact linked 5.15.1 target ABI 23 config flags, 13 symbols, five ARM syscall numbers and nine pinned source files checked; 40 mutation refusals. No target execution.
- DOS2aj2v: complete actual 4MiB read-only capture, empty/small, bad digest/cap/oversize and loss mid-read; no partial output. Seven earlier ARM system tests and three CLI cases rerun. DOS2aj2x counted exactly 130 scope witnesses over 64 × 64 KiB reads versus 16,384 for individual 8,192 × 512-byte operations. Counts, not physical timing.
- DOS2aj2w: real ARM system 8,194 AFW1 frames, full 4MiB from FAT32 into immutable AtlasFS generation, independently computed Python image SHA exact, original and restored bytes exact, journal resolved then drained. External whole-image SHA unchanged, fsck -n 0. First run failed safely with getrandom EAGAIN; bounded entropy readiness in synthetic virtio RNG VM, explicit production pre-BEGIN gate and host fault check. 9 host groups incl lost/corrupt reply, unknown commit and no replay; prior 12 C Store tests/102 invalid parser corpus and 9 interchange groups PASS. Internal initramfs is volatile. Spec/atlas_vfat_native_import_results_v1.json.
- DOS2aj2x: 5,114 independent mask comparisons, actual ARM root catalog ten entries, six eligible, recovery/directory/unsupported/oversize counts, capacity/fault refusal no partial data. 5 packaged ARM CLI system cases and 20 invalid CLI invocations PASS. No physical target, no namespace attachment or writable external release. Spec/atlas_vfat_detached_dir_results_v1.json, Spec/atlas_hps_media_probe_system_results_v1.json.
- DOS2aj2y actual Cortex-A9 VM same-superblock RO→prepared RW with per-mount RO, raw primary FAT dirty bit=1, attempted create EROFS, return RO/full checker clean and whole raw image unchanged. Second isolated raw image attached RO preserving exact mount ID; original pre-mount disk inventory comparison; explicit fixture-only RW, guarded create/read-back/flush/unmount, full offline checker exit 0, independent host mtools confirms exact old/new files and directory. 68 synthetic scope cases (25 new), 26 device scope, 9 release lifecycle, 17 receipt, 31 release parser, 5,114 mask cases PASS. 18 linked target symbols, 8 ARM syscall numbers and 45 mutations; no physical kernel execution. Spec/atlas_vfat_same_mount_transition_results_v1.json. No production write admission.

## 2027-01-01 — Document v4 R8
- `test_atlas_cpu_sector_store.py --mutations`: 21.585 Flanken, 294.593 Vergleiche, 10.517 Sektorschreibzugriffe, 4.869 RMW; drei Mutanten abgewiesen.
- `test_atlas_sector_store_top_decode.py`: 65.617 Prüfungen mit exakt gepatchtem R6-Top, alle 32.768 Adressen, Classic/Hold/Reset/Overlay/Bank.
- `test_atlas_sector_store_formal.py`: SAT-Beweis für alle binären Werte beim ausgewählten Sektor; keine negative Belegung.
- `test_atlas_file_document_board_services.py --continuity --sector-store`: PASS 5.322.466 Checks/129 Retirements pinned, PASS 5.322.447 Checks/0 Retirements falsches ROM, je 180.228 typisierte Worte; Exit 0.
- `test_hack_rtl.py`: 76 PASS-Zeilen, Exit 0 (Standardparameter). R7-Reviewer byteidentisch. R8-Kit Source-Whitelist, 133 Qsys-Dateien, Hash- und falsche Evidence-Prüfungen PASS. Nur RTL/Host, Quartus-Fit und Hardware offen.

- DOS2aj2z: 147,482 exact four-sector synthetic cases (all single-bit changes in both 512/4096-byte profiles, sticky refusal, baseline and I/O errors); 52 original header cases. Actual ARM staged success/explicit rollback, direct EIO before/after reconfigure, RO witness loss; all four VM raw images unchanged after teardown, independent host checker 0. Direct O_RDONLY|O_DIRECT four-sector comparison in previous stage fixture; same-mount pre/post enable and original whole-disk inventory after guarded write/flush, names/data confirmed independently. 125 original/transition scope cases, 26 device scope, 9 release lifecycle, 31 release parser. 7 previous ARM offline/handoff cases and 5 rebuilt read-only CLI VM cases, 20 invalid CLI invocations, staged symbols excluded, 22 target linked symbols and 49 configuration/symbol/digest mutations PASS. Exact target kernel not booted; no physical media or FPGA acceptance.

- DOS2aj3a: actual ARM fixed-target checks (root 01777 correctly refused, unsafe ancestor/mount root/symlink/hidden files/missing CLOEXEC/changed identity/namespace propagation), attached RO same-root witness and EROFS, repeated attach refused; explicit ordinary rollback and exact original target/scope clean direct witness; replacement before move refusal, live scope loss, moved ancestor sticky after restored path, actual EBUSY ordinary unmount without retry. Six new ARM VM cases plus prior staged rollback, independent host fsck 0 and whole raw images unchanged; uncertain cleanup only deliberate synthetic fixture action. 154 independent scope cases, 26 device scope, 9 release lifecycle, 31 release parser, 7 preceding ARM system regression, 1 x86 offline case, 20 malformed and 5 packaged ARM CLI cases; no attach/stage candidate symbols in normal CLI. Exact linked target 24 symbols, 9 syscall numbers and 51 mutations passed; target unbooted, physical media untouched. See `Spec/atlas_vfat_attached_read_only_results_v1.json`.

- DOS2aj3b: 74,010 active header witness cases; prior 147,482 exact transition and 52 header cases. Eight actual ARM writer system cases (create/replace/readback/finish; pre-alias; postpublication alias UNKNOWN; enable direct I/O fault; list fault no output; read alias no output; busy unmount; full 4 MiB create/readback). Independent fsck 0 all cases, exact original and written files/directory in four changed images; other four whole images unchanged. 34 mountinfo and 7 live ordinary-path refusals; target unbooted, no physical media writes or release. No durable intent integration yet. `Spec/atlas_vfat_active_writer_results_v1.json`.
- DOS2aj3b regression: 7 previous ARM offline/handoff cases, rebuilt normal read-only CLI with stage/attach symbols absent, 20 malformed invocations and 5 ARM CLI system cases PASS.

- DOS2aj3c: original scope 185 groups, 17 legacy receipt groups, 14 replacement and 11 creation groups, 26 device scope, 9 release lifecycle, 31 release parser. Actual ARM original-bound intent create/replace with independent legacy receipt byte-equivalence and exact file readback; alias after durable intent before external publication retained intent and no external mutation. Eight prior writer cases (including 4 MiB) post-receipt regression, rebuilt normal read-only CLI 20 malformed + 5 VM cases. Three actual QEMU Cortex-A9 abrupt kills with separate synthetic 96 MiB ext4 persistent ledger, next boot dirty FAT refused, retained intent and changed boot UUID, external image untouched by recovery. Host checked unchanged original and absent new before publication; exact 9,000-byte new after publication+sync; exact 9,000-byte backup and 12,000-byte stage at replacement boundary. 27 target built-in flags, 31 symbols, 13 ARM syscall numbers, 62 mutant checks: linked ABI only; not booted. No physical media or FPGA programming. See `Spec/atlas_vfat_original_intent_results_v1.json`.

## DOS2aj3d retained-intent summary (2027-01-01)
- 401 host cases with exact create/replace metadata, no receipt/transaction export, complete zero on refusal, no record/atime edits. All 368 single-byte modifications across both wire types refused.
- 30 durable intent, 9 creation-type, 9 old and 11 new intent-fault groups; 11 old and 7 new compiled mutations rejected; 14 replacement / 11 new composition groups; 8 composition mutants; 6 new and 8 replacement exports, 5 export mutants.
- 11 summary messages; existing 17 diagnostics and 4 creation status descriptions plus outcome scenarios; 6 unsafe diagnostics mutants rejected.
- 9 actual normal and 11 actual injected-fault intent operations each on x86 and emulated Cortex-A9, exact matching results.
- Three Cortex-A9 QEMU whole-process interruptions at retained-intent/create-publish/old-backup boundaries followed by successful journal-only inspection and independently verified external content; dirty media unchanged through reboot. Generic ARM Linux only, not target SoCFPGA kernel or physical media. See `Spec/atlas_vfat_retained_summary_results_v1.json`.

## Document v4 actual R8 Fit, 2027-01-01
Exact delivered source/Qsys and report integrity PASS; Map/Fit/STA exit 0, all 172 pins match; HPS margin table complete, no negative margins. 15,637 ALMs, 23,871 registers, 265 RAM blocks, 2 DSP. Slow hot setup WNS −0.391 ns/TNS −1.145 ns, slow cold −0.004 ns/TNS −0.004 ns; hold +0.076 ns. Remains a failing 50-MHz timing candidate. R8 actual-source/report detail-kit gate, narrow known QSF metadata variant, changed source/report/profile refusal PASS; Tcl path coverage 35 reports across four PVT corners, four evidence scenarios and six malformed refusals PASS. See `Spec/atlas_document_v4_r8_actual_fit_v1.json`. No physical board qualification.

## ROM720 independent native visible boot, 2027-01-01
24 verified package members; real native unbanked 12,814-word AtlasOS ROM (padded 32K), 95 core checks / 5,000,020 cycles, 47 board RTL checks / 37 I2C operations, actual native HELP/VERSION cells, real raster output, cold restart and PLL-loss blanking. Both exact packaged-source RTL runs PASS; 5 malformed report variants refused by preliminary reviewer. Icarus constant-select sensitivity notice only. Real vendor PLL, Quartus and physical board unverified. See Spec/atlas_rom720_visible_boot_v1.md.

2027-01-01 ROM720 actual: fit-only archive passed reviewer; actual vendor PLL 74.242424 MHz and system clock 50 MHz; 44 nonnegative timing rows, minimum setup +1.472 ns/hold +0.165 ns, exact 40 active pins. Assembler success, JTAG usercode 0x035B5008; compared 32,768 instruction-ROM words and 8,192 font-ROM words exactly against original kit. Temporary isolated JTAG test allowed; actual board result pending. Full HPS system not qualified.

ROM720 JTAG physical observation: 0 blinking; 1,2,4,5 on; 3 off. Monitor no signal; no visual acceptance. New independent ADV7513 I2C register read/write test 55 checks passed (not connected to the released bitstream). Next HPD, power-state and transmitter PLL status integration.

ROM720 on-board recovery: actual text mode and VERSION via KEY1 confirmed by operator after initial no signal. Recovery mechanism unconfirmed. Cold R2 source: 55 access, 90 policy, 903 combined wire, 405 integrated actual ROM/top checks PASS = 1,453; 43 actual I2C transfers in top, native text and version, loss of FPGA PLL immediately blanks. R1 ZIP reproduced byte-identically and preliminary 44 timing rows unchanged. R2 exact original ROM/font and vendor PLL, 32 package files, no Quartus/physical proof yet.

2027-01-01 Document45: exact source Qsys/ROM delta and independent native clock instruction tests PASS; 8 actual UART/MIDI/RTC/timer checks. Native top 45/50 at independent 720p ratio 2,457,143 / 2,670,750 checks, equal 28,898 native reads, 16 sprite reads, 446,431 video beats. Typed readback at clock-profile 45: exact candidate 180,228 transactions, 5,322,466 checks and 129 retirements; original 50 image 180,228 transactions, 5,322,447 checks zero retirements. Both actual C witness builds 56 checks and 25 fault classes. 144 OLD Qsys port declaration elaboration, no actual 45 generated Qsys/PLL. Metadata and PLL source review tested against synthetic mutations; no physical approval.

2027-01-01 reverse clock pin: 50 profile rejects exact 45 image, 180,228 typed operations, 5,322,447 checks, zero retirements. Protected HID source-only: 86 keyboard projection and 13 explicit path validation cases each x86/ARM QEMU, outputs identical; 271 actual RTL key/mouse gate checks incl subcycle permit withdraw/three clean release and no stale replay. No hardware input accessed; real AFSM/driver/core integration pending.

2027-01-01 AFSM5: typed HID gate 271, independent AFSM5 extension 58 (9 fault classes), AFSM4 baseline 52, AFSM5 integration 68 normal +72 malformed, C/RTL client 28 (7 fault classes), portable kernel dispatch 80 v4 + 36 v5 and 5 compiling v4 defects rejected. Profile map synthetic QMR2 68/QMR3 66 checks. Four changed real ARM kernel objects compiled (not linked/booted). Generic AFSM5 synthesis 657 cells, 16 async FF groups, zero latches/SCC/problems. Exact 45 source profile delta and structural elaboration against old Qsys port declarations passed; actual old 50 MHz Qsys rejected for new 45 fit packaging. No device timing or physical input proof.

2027-01-01: actual native Hack+ source fixture passed 40 HID checks, actual one-page overlay write/verify/publish and CPU readback from KBD and pointer MMIO. No full authenticated OS image claim. Full native 45/HID initial 600-second run timed out (no pass/failure of logic inferred); longer run started with pixel clock paused only during held loader. Portable C ATB2: UBSan PC and Cortex-A9 QEMU exact fixture compare, held 180227 commands and RUN 180228, 25 checks including 10 fault classes, zero retries; real AFSM5 admin/KIO C adapter through synthetic ioctl full 180228 commands and three terminal faults, live heartbeat retained. No actual C/RTL full-loop or physical boot proof.

2027-01-01: 37 atomic native relative pointer + 13 explicit path validation cases passed both x86 and emulated Cortex-A9 (keyboard 86+13 unchanged). No physical device opened; actual evdev mouse integration and service lifetime pending.

2027-01-01 exact OS/HID: no-DDR direct full 90,112-word fixture reproduced precisely 2,945 retirements, PC 0x0219, addr 0x7000, write bank word zero and one bank error; key read not reached as expected. Actual sparse DDR model peer 11 readbacks (collisions, byte lanes, reset, edge) and one out-of-aperture fault check passed. With DDR, first 2M-cycle direct run cleared/read back 8,192 words, zero bank fault/errors; timed out while waiting for graphics boot, not input. Instrumented longer run observed real VGA ack plus two VBlank poll phases; no keyboard acceptance claim until final pass. Full AFSM/ATB2/HID long run pending. Serialized protected session/selected Linux nodes: 10 lifecycle and 10 explicit selection test cases identical PC UBSan and Cortex-A9 QEMU, prior ATB2/protected loader and keyboard/mouse checks passed. Synthetic ioctl/DDR models only.
Extended direct DDR run: 16,384 bank transactions after boot clear, then 16,532 by 2.3M cycles; graphics wait returned through 0x2468, 0x2480 and 0x248a. At 2.4M cycles the PC is unknown, 995,253 retired, zero bank errors. Test stopped; do not use this as a keyboard pass. Earlier 2M-cycle full-authenticated DDR run likewise reached actual graphics poll but exceeded its bound; extended full rerun stopped to isolate the later unknown PC. Trace captures preceding 128 retired instructions, operands, overlay/IRQ state in next diagnostic.
2027-01-01 physical native AFSM5 cold-boot marker: independent instruction oracle red asserts uninitialized marker read, actual full direct DDR trace red from PC 73f2 M=xxxx, D=xxxx, conditional jump at 73f7; independent four-state X detected at 995252 retires, zero bank errors. One-word exact physical image correction at word 29682; seven marker inputs (unknown/zero/three magic values and arbitrary stale values) pass, three wrong inputs rejected. Host witness compile-time HID-only pin verified 58 checks/26 faults incl same-clock predecessor; original 45 MHz clock profile tests pass unchanged and source-only old 144-port Qsys elaboration passes. Exact corrected direct and full-authority RTL pending.
Profile parameter smoke: four separate exact SHA pins and three unsupported-HID-profile lease denials, actual transport AUTHORITY_SHA binding checked (constant/elaboration only, not hash execution). Prior 50 MHz and 45 MHz host C/ADW1 witness suites each 56 checks/25 faults passed; new native HID suite 58/26.
Corrected exact 45 MHz/720p RTL direct-overlay boot with guarded synthetic DDR: 8 checks PASS, 995254 native retired instructions, 1 actual typed keyboard read, 16532 bank requests/8266 writes, zero bank errors. All 90112 corrected words verified before release. Not actual ATB2 auth or board proof. VERSION input/console shadow and full authenticated integration runs ongoing.
2027-01-01 full corrected exact 45 MHz AFSM5/ATB2/guarded synthetic DDR native 720p integration: lifetime=2 wrong=0 typed=180228 checks=5322485 retires=995079 HID=1 key_reads=1 PASS; actual pointer sample, neutralization, legacy injection ignored and terminal continuity/manager/owner tests passed. Exact previous same-clock image: lifetime=2 wrong=1 typed=180228 checks=5322448 retires=0 HID=1 key_reads=0 PASS; rejected actual ROM authority despite internally valid readback. Separate corrected direct-overlay native VERSION input PASS 65 assertions, 1047472 retires, bank requests=16532/8266 writes, key sample + seven letters, Backspace and Enter, exact "ATLAS OS 0.1" in real console shadow. No physical monitor, HPS, USB or vendor timing proof.
2027-01-01 source CLI: 18 PC UBSan/ARM QEMU cases each target-enable=0 and =1, exact outputs, 36 total. Explicit check mode accesses only regular exact ROM and syntax; invalid ROM/pins/path/FD and default target-disabled policy passed. Compile-enabled run tested only against nonexistent inherited descriptor. No physical target accessed.

### 2027-01-01 — actual linked AFSM5 ARM kernel
PASS actual separate Kbuild zImage (ARM GCC 14.2.0, four jobs, soft float), 7,185,064 bytes; config exact R7 SHA-256 7e5eb82144115875369edeb64666b9621b698c7c7dc5a23a125c3683447ca335. Whole staged source diff seven driver files + manifest only, four changed ARM objects; exact linked/decompressed isolated initramfs and nine AFSM5/transport functions verified. SHA-256 zImage dad20318354e0a53c5f46d464babcaf35d7a4efa11eea68f1eb682e32860f5f3; details Spec/atlas_hps_afsm5_kernel_linked_v1.json. 47 build warnings, including unchanged R7 RWE init load segment; live memory permissions not established. PASS 35 review gate cases; 12,417 v4/v5 continuity checks + 11 compiled mutants, 66 QMR1 checks + 11 mutants, QMR2/3 synthetic map 68/66 checks, 16,764 transport checks + 22 mutants, 80/36 v4/v5 dispatch checks. No target execution, boot, programming, physical access or qualification.
- Document45 AFSM5 Fit report-only gate: 30 synthetic scenarios including malformed archive/manifest/QMR3, wrong/missing generated clock, negative/incomplete timing and HPS margins, missing retention and pins, failed Map/Fit and contradictory status; legacy AFSM Fit review 7 malformed cases plus positive/negative/pin/corner/gating regression passed. No actual 45 MHz Fit received; no timing closure claim.
- Direct source-only exact physical 45 MHz ROM DESKTOP after native VERSION: three repeat RTL failures at 1,052,524 retires, unknown PC toward 0x2b03, first unknown RAM3832 at PC2a87; 17 uninitialized scene guard values observed, no DDR error. Independent poisoned-RAM oracle proves separate experimental clear-loop change 256 -> 16384 (word 9 only): 2,164 -> 147,316 retired instructions, SP unchanged, no screen/MMIO writes. Full experimental desktop RTL run pending, production pins unchanged.
- 2027-01-01 exact 45-MHz model blitter full 854x480 FILL: actual blitter/shared arbiter/DDR bridge/guard/backend, 204,960 checked logical+raw Avalon writes per mode (819,840 total), exact masks/data, four modes PASS. Idle 1,708,002 clocks; saturated 11,158,939; periodic uniform 2,854,805; native-sized periodic 3,111,504. Mean source demand models, not physical or raster deadline proof. Spec/atlas_blitter_ddr_budget_45mhz_v1.json.
- 2027-01-01 experimental cold-clear actual copied-pin full ATB2/AFSM5: 180,228 operations, 5,322,485 checks, 1,371,111 native retirees/real key; previous same-clock marker-only ROM rejected 180,228 operations/5,322,448 checks/zero retirees. Actual C/RTL ADW1 witness experimental 60 checks, 26 failures; older profiles 56/58 checks. Offline PC UBSan/ARM HID CLI 19+19 candidate and 18+18 legacy paired cases; including exact prior image rejection. Candidate direct desktop first 54 guard reads known, initial full FILL and later drawing observed. First long run host timeout after 6.2M desktop cycles; extended native run still pending. No production trust or hardware authorization.
- Cold-clear local experimental evidence aggregation: 21 synthetic positive/partial/negative scenarios. Actual snapshot binds new accept 5,322,485 and old reject 5,322,448 checks, 38 paired CLI/60 witness checks and 54 defined scene-guard reads; desktop presentation incomplete and source-pin review withheld. No real device or boot permission.
- 2027-01-01 test-only sparse DDR generation metadata optimization: positive 11 readbacks and bad-aperture reject; independent previous exact peer differential 8,120 completed commands, 4,080 reads, 21 reset epochs incl. interrupting pending reads and 18,806 sampled comparisons PASS. All four blitter budget cases exactly unchanged cycle/count results. Simulator wall 30.665→28.160 s, no hardware change.
- Full-raster evidence gate now requires 921,600 active pixels, zero actual scanout misses, PPM digest/color checks (28 synthetic test cases PASS, actual partial review remains blocked). Icarus binary PPM 921,600 known pixels with zero/high bytes verified, complete actual desktop full-frame run started, not yet passed.
- Existing software regression: M11h Atlas C 15 tests, BASIC 7 tests, Python 3 tests, frozen SDK 256 cases unchanged, APP STR/VAL 65 valid/5 invalid/139 native events (11,403,923 instructions), beginner book 12 native programs (180,410 instructions), 6 APPs/18 native events (722,777 instructions), all PASS; legacy ATX2 reference queries passed. No new ROM language code.
- FAT32 synthetic/ordinary-file regressions: 147,482 transition and 74,010 active witness cases, 401 retained intent summary observations, 9 release lifecycle groups PASS; no actual media access or eject.
- Exact historical marker-only vs experimental cold-clear ROM functional scene model: each 1,302,245 retires, all 204,960 final source words byte-identical; RGB332 SHA e8b7d9100872acfb7efb62e2716c980b1b08ee2daa1cb6f54cacd965317c4ed9. Independent rational scaler + RGB expansion produces expected 921,600-pixel PPM SHA 8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a. Comparator self-match PASS; actual frame comparison still pending. Evidence reviewer now rejects even a coherently rehashed wrong scene (29 synthetic scenarios).

### Protected desktop menu source experiment (2027-01-01)
- Baseline exact protected Document ROM e9c0523f… RED: actual native execution of Escape wrote TEXT from the desktop.
- Explicit experimental linked 8-page candidate 2d8a2fa020f946ae0a5e46e5035e5d1c6a640357b0f27e258ae673a7ed253953: actual native command/keyboard/pointer instruction model proves Escape, former X, two Terminal hit regions, three boundary cases and drag-out do not request TEXT; a deliberate click of the visible menu requests TEXT, then confirmed mode ACK clears the interactive Desktop guard.
- Independently rendered 854×480 visual scene vs all 409,920 pixels from native instruction-driven draw: identical. All 45 original protected staging gate fields independently refuse entry with the entire 2,048-word staging range poisoned; no writes or selector change. Six paired ordinary real Writer key/render events retain exact retirements and complete modeled bank state.
- Common 24,451 words unchanged, page7 staging table uses 30 fewer literal instructions; all eight pages fit. Existing default Document profile remains byte-identical; no change to physical HPS/ROM trust pins. Unsupported Terminal has no popup in this experiment, legacy app/file launch still needs direct GUI migration. No RTL-frame/physical acceptance or RC1 release claim.

### Independent randomized two-state RTL full-frame and actual HID (2027-01-01)
- Debian Verilator 5.032 (5.032-1+b2), package SHA256 238ab4ca84cddd371f113cd549f16f2d65c43e7b4962a763bea1d259158dd3b2. Actual existing native system/DDR/HID bench, --timing --x-initial unique --x-assign unique, randomized initial state +verilator+rand+reset+2; isolated single reserved identifier rename in witness CDC source copy, no production RTL modifications. The test is two-state and cannot detect unknowns the way Icarus can.
- Baseline isolated cold-clear pin 5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a: seeds 1 and 3 each 119 checks, 7,651,118 guest retirements, 364,966 graphic DDR writes, real 921,600 active pixels, zero misses; exact independent PPM SHA256 8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a. Seed3 reproduced using the new scripted entry point.
- Experimental menu 45 MHz pin 509bb8ea6eb02903c7700e44416663bbfafbbf7af76ea2714ab836992dc9e73f (explicit same four clock instruction contexts, marker and cold clear checked): seed2 119 checks, seed5 actual typed HID 144 checks; both full frames exact independent PPM SHA256 49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b. Zero missed pixels and 364,965 graphic DDR writes. Seed5 proves inactive former X, Escape, drag-out, one actual TEXT mode MMIO write following deliberate native mouse click, actual TEXT ACK and cleared desktop guard. Fixture initial sequence comparison mistakenly omitted metadata high bits; corrected to observe full 0xc000|sequence (no guest/RTL change), rerun passed. Seed5 8,025,206 total retired including final HID steps.
- Negative old marker-only exact pin 7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43 seed4: RAM3832 value 0x74e2, scene guard D=0xffff at original branch, zero blitter writes throughout 30,000,000 bounded scene command cycles; actual fixture refuses presentation. No bank fault; separate Icarus unknown reproduction remains valid.
- Existing strict evidence reviewer: 29 synthetic scenarios PASS; deliberately not supplied with two-state results as four-state evidence. Exact native DOS2t eight selector scene, full paired frames and four live-stage denials PASS. Actual native document wire sender normal 6 frames/ACKs 964,390 retirements, two captures, exact prior Document SHA unchanged.
- Verilator measured runtime about 108–116 s per complete frame run (host-only, not FPGA timing or instruction throughput). The full baseline Icarus four-state run remains separate and pending. No new trusted ROM/board/HPS access.

### Protected Terminal native dialog functional experiment
- RED prior protected-menu prototype: Terminal inert. Separate explicit opt-in native scene modal table candidate 72ca19450341b170b00f43caae1b11df01f6d1805d19c7a478b7398bb31db461: both Terminal hit regions open an actual native graphical unavailable message; underlay Text menu/editor clicks and drag-out suppressed; mouse OK or fresh Escape restores normal 409,920-pixel scene. No TEXT MMIO writes.
- Full scene including modal tail staged through the same exclusive DOS gate with fixed validated data bounds; 45 original guard fields and three invalid modal phase tests pass with whole staging aperture poisoned. Six Writer key/render events retain exact retirements and complete bank state. Normal complete native scene 1,345,894 -> 1,347,978 retirement (+2,084 / 0.155%); accepted cold cost for staged alert capability, not a hot event or Writer cost. Common 24,551 words, page7 6,684 words. Physical SHA unchanged, this is functional only, remaining real GUI launch/return paths and modal RTL still open.

### Protected GUI renderer relocation (2027-01-01)
- Baseline modal prototype common ROM 24,551; RED: requirement for at least 1,000 free words not met. Opt-in checked successor 7448cdc39d974954eb702bc203f56a09518aaef5603af1a45326b5b19fb6c838 common 23,254 (-1,297), page0 7,184/8,192.
- Renderer body relocated to existing editor page0 with exact external-reference audit. AG_RECORD stays common for pointer-hit caller and editor lex call/indirect return is page-local. Existing native render algorithms unchanged. Common gate checks fixed caller, idle exclusive scratch and data-bank scope, IRQ, bounded original page and redundant token; verifies selector restore before fixed continuation. Classic returns unavailable without touching selector.
- Eight actual native instruction-model cases for all eight original selectors, both simple button and text-view frames: all 409,920 back-surface pixels identical to independent raster and predecessor; original frame bank/data selector preserved, exactly two page-select writes and four gate scratch words cleared. Hot rendering cost: 64,044 -> 64,265 (+221, 0.345%); 89,897 -> 90,102 (+205, 0.228%).
- Eight bad contexts (caller, all four scratch fields, native BASIC/modal/data bank busy), failed restore, malformed record, Classic and two distinct IRQ cases correct. Combined native Terminal modal tests still exact; same normal scene retirements 1,347,978, 45 original guards + three malformed phases, six protected Writer key/render pairs still identical. RTL and actual full source/ROM qualification not claimed.

2027-01-01 protected GUI/source-only: actual native functional verified sector reads for three app starts/close, twelve precise error lifecycles, eleven invalid metadata, 24 fail-closed direct/owner guard cases, exact dual F1 Editor state. Verilator seed6 Terminal: 139 checks, three exact frames, zero TEXT; seed7 cold Editor: 210 checks, 17 actual RTL HPS sectors/4352 words, 22,003,636 retirements, three exact 720p frames, zero TEXT. Writer reference 7 native full +7 deterministic +151 accepted randomized frame comparisons, 593 actual isolated RTL masked-word operations (repeat exact ledger), maximum 38,423 helper clocks/event. Actual native partial renderer not installed or timed. Allocation audit exact pin and 179 direct address references in old receipt range. See Doc/Atlas16-Desktop-Protected-GUI-Experiment.md.

2027-01-01 actual independent Icarus four-state baseline cold-clear run: 119 terminal checks, 7,651,118 retired, 921,600 exact active RGB pixels, zero pixel misses, sha256 8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a. Full exact review accepted for source pin review only; prior copied-pin typed loader + host CLI and witness tests preserved. Four-state test fixture disables rolling debug history only; unknown-PC and frame assertions remain active. No actual provider, board programming or physical qualification.

2027-01-01 exact source pin rebind: actual new typed loader 5,322,485 checks/180,228 operations/1,371,111 native retirements/key read, old exact marker-only image 5,322,448 checks/180,228 operations/zero retirements/key reads. Matching actual production-source PC/ARM CLI ×38, actual witness ×60, static profile ×4+3 denials, exact old generated port inventory ×144, actual 45-clock source/profile and 30 synthetic fit-only reviewer scenarios pass. `Spec/atlas_hid_coldclear_source_review_v1.json` binds independent reviewed logs. No source physical qualification.

2027-01-01 sealed boot disk: 2,108 PC UBSan/ARM-QEMU checks and corrupt internal copy rejected by independent post-seal SHA (injected defect before repair accepted; now correctly rejected), 8,137 generic PC sector checks, 664 typed source guard PC/ARM tests, actual PC/ARM RTL 24,704 direct /24,708 Avalon checks per combination; seven intended invalid legacy subwindow variants reject. No physical access, real provider remains pending.

2027-01-01: immutable boot-media lifecycle composition PC UBSan/ARM QEMU parity 2,167 checks; four intentional mutations rejected (stale continuation, missed FD close, generic arm, ignored stop). Existing guard 664, immutable disk 2,108 + corrupted copy, sector service 8,137 all pass. Real ARM-Avalon/sector RTL shared 27-sector image with lifecycle wrapper: 123,891 checks, 79,921 reads, 14,484 mailbox writes, exact SHA, guest WRITE denial, fresh read, revocation closes FD and rejects new local begin/poll without bus access. Previous direct mode: 123,888 checks with identical transactions. Test-only fence; no physical access.

2027-01-01 Writer proposed bank scope and compact format: exact protected GUI model runs 17,163,393 native retirements across cold launch/close of Editor/Writer/Calc and three Writer keys; all 61,884 reads, 43,423 writes in explicit fixed ranges, bank222 not selected. Isolated actual RTL bank-window test 418,070 checks, 16,395 accepted backend requests; bank222 is ordinary selectable memory, write-protect can be cleared, not authority. 139 compact 3-word list checks including 593 exact existing plan ops, 100 randomized lists, malformed/reserved fields, order, padding and valid-but-different semantic mutation distinguished by independent equality. Prior 7 deterministic +151 random full-frame reference comparisons pass. No reservation/native integration.

2027-01-01 protected GUI shared-disk real two-state RTL: Editor seed10 210 checks/22,004,076 retires/17 sectors; Writer seed8 214/21,993,670/18; Calc seed9 210/19,056,900/17. Nine complete 720p rasters exact, 8,294,400 active pixels, no TEXT fallbacks and owner revoke. Initial fixture wrongly assumed Editor origin=1 for all apps, correct test ordinals 1/2/3 verified from exact ROM and functional CPU; identical Writer/Calc ROM/disk/seeds rerun green. Writer key seed11 221 checks/28,651,191 total retires/18 sectors; actual A through HID, four exact frames 3,686,400 pixels, key-to-confirmed-present 266,689,384 ns in modeled 45 MHz regime, 5,907,149 retires (incl. wait polls), no physical rate promised. Icarus elaboration passes, long four-state result not yet established. No production pin change.

2027-01-01 Writer capture-only cache: 36 source reference cases and three intentional defects rejected. Nine actual functional native Writer full-frame receipts with independent raster/owner comparisons, seven existing reference repairs byte-exact. Isolated RTL masked word re-run 593 operations, unchanged exact cycle ledger and maximum 38,423 helper clocks. Capture witness in this experiment is a fixture, not physical owner/drain authority; no native receipt write or partial redraw.

2027-01-01 Writer receipt hook inventory: exact experimental GUI pin, 22 labels, four complete actual functional frame/owner/selector/ack checks (launch, first edit, warm edit, F1 graphics), F1 text and desktop restore exact. Full renderer actual lower graphics counts 581/598/600/600 FILL and 76/77/78/78 GLYPH; generic execute absent in these cases. Reproduced exact pinned Spec/atlas_writer_receipt_hooks_v1.json. No native capture hook inserted or bank allocation.

2027-01-01 Writer warm key baseline: actual Verilator seed11 two-key case, 228 checks/35,307,157 total retires/18 sectors/five exact frames 4,608,000 pixels. First A reproduced exactly at 266,689,384 ns/5,907,149 retires; second T after both app buffers fully rendered 266,689,017 ns/5,906,747 retires. Edited AT independently exact, no TEXT and owner revoke. Measured modeled 45 MHz key-to-acknowledged-present, not board timing.

2027-01-01 Writer packed decoder actual native pure arithmetic: 7,891 cases (3,936 valid/3,955 denied) matched independent reference and real four-state Hack RTL, 386,917 checks, max 213 clocks; every 204,960 legal address and all 65,536 flag words functional exhaustive, four actual native mutations rejected. Synchronous actual CPU/atlas_cpu_bank/atlas_bank_window packed decoder plus old masked-word helper: 600 cases 45,879 checks, 593 exact ops and 7 invalid no selector/write; same 512 backend reads/593 writes/1186 selector writes, max 83,795 modeled helper clocks, reproducible exact ledger. Old standalone 593-op ledger max38,423 unchanged. No physical or integrated partial authority.

2027-01-01 isolated native capture-store: 84 functional cases/40 successes, four mutants rejected; 83 actual synchronous Hack CPU/atlas_cpu_bank/atlas_bank_window four-state cases 489,501 checks, max 9122 clocks/4001 retired. Exact 64-word slot write/readback and unchanged other bank words; bad metadata/context before selector; readback mismatch status4, synthetic response errors fail-stop before successful return. No validity publication, no physical access, no actual allocation.

2027-01-01 isolated native exact font snapshot/compare: 39 functional cases (4 successes) and 39 actual synchronous CPU/bank RTL cases, 1,051,521 checks, four mutation failures. Both source slots exact; capture 403,268 modeled clocks/159,448 retirements, 4014 source reads/2003 target writes/4006 target reads/317 selects; compare-only 164,015 clocks/65,441 retires, 2011 source reads/zero writes/2003 reads/128 selects. Injected post-copy source change, compare mismatch, and bus response faults correctly deny/failstop. No physical or integrated receipt authority.

## 2027-01-01 Writer isolated native glyph and row plan
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_glyph_row.py --mutations`: 3193 functional and actual four-state Hack RTL cases, 3044 valid, 149 denied, 250,231 checks, 181 ROM words, max 259 retires/pure CPU clocks. Four mutations rejected.
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_damage_row.py --mutations`: actual functional glyph helper to row handoff 204 calls, 39,408 retires, identical seven event vectors; row planner independently 789 cases, 744 valid, 45 denied, 955,954 four-state RTL checks, max 3975 retires/pure CPU clocks, 368 ROM words. 593 mask/value reference operations identical, four mutants denied. Ledger `Spec/atlas_writer_damage_row_v1.json`. Both scratch ranges are test-only, no native allocation, actual memory writes, display present or physical validation.

## 2027-01-01 Writer native logical dirty-row address
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_damage_address.py --mutations`: actual native functional and four-state RTL 9898 vectors, 9178 valid/720 rejected, 1,057,881 checks, 364 ROM words, max 383 retired/pure clocks. Every Y and all X values at multiple boundary rows; stride/extent/carry/parity mutations rejected.
- Re-run `Tools/test_atlas_writer_damage_row.py --mutations`: native geometry handoff for 102 rows/30,424 retires, native glyph handoff unchanged, all 593 operations unchanged; 789 independent RTL cases/955,954 checks. No external writes, no physical evidence.

## 2027-01-01 Writer native single-ROM row packets
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_damage_row_pack.py --mutations`: 285 functional and actual 4-state RTL cases, 278 valid/7 denied, 642,775 checks, max 6298 clocks/retires; 948 combined ROM words. Actual native calls to address and row mask helpers, exact packed and independently decoded all 593 operations across seven event groups and 102 rows. Cross-65535 case, canonical zero padding, four actual defect mutations rejected, late synthetic invalid mask clears even a prior packet. Pinned per-event retired count in `Spec/atlas_writer_damage_row_pack_v1.json`. Not integrated with font-reader, bank/lease/capture or present; no physical evidence.

## 2027-01-01 Writer candidate staging liveness
- `PYTHONPATH=Tools:Software/tools python Tools/audit_atlas_writer_scratch_lifetime.py --check Spec/atlas_writer_scratch_lifetime_v1.json` and `--poison` repeat: exact pinned functional GUI ROM/hook trace, four DRAW→GUI_OK scopes, zero reads/writes RAM5500..6011 in each; no observed first-after-read, 188 addresses first overwritten on close. Subsequent cold/launch/close use explicitly observed. Synthetic poison at draw entry and scrub after successful GUI_OK leave complete independently compared GUI/TEXT frames unchanged. This is bounded functional evidence, not proof of global ownership or save/error/IRQ paths. No production code change.

## 2027-01-01 Writer candidate linked helper overlay
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_damage_overlay.py`: exact baseline pin, candidate SHA256 00455aa9c1d839a9d8b40daf049df4ea0b1d2503b8abab81c04455edba33be0b, unchanged common/old labels/gates/words outside append; page4 5398/8192, common 23746/24576. Unknown relocation rejected. Linked native functional pack 285 cases max6296 retires, glyph 3193 cases max257. Actual four-state CPU linked pack 285 cases/642,775 checks, max6298 clocks including synthetic two-instruction jump to exact linked PC. Existing ordinary native GUI hook lifecycle and exact frame/dual-mode checks unchanged on candidate. No actual application invokes new entry, no active reservation or physical evidence.

## 2027-01-01 Writer actual render-only exact identity gate (opt-in)
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_render_identity.py`: candidate SHA256 7f32136a8c3ded21a4aa33e4d46c1b7d4de62e8dd4565e2839dda5e7374dbe42. New GUI_OK gate calls shared exact 1480-word proof under its own token, four genuine frames successful with 7161 retires; second genuine lifecycle yields true,false,skipped,true (mutated executable rejected at 4637 retires, pending doc skipped at 76 retires). All external state/frames preserved, no document lease or data bank write, 20 bounded local/gate writes on entered route, every transient gate word cleared. Actual Editor/Calc launch/raster skip proof. Existing Writer-save exact/wrong image continuation and bank/code/state identical against predecessor. Common 24070, page6 8043. No new proof RTL/IRQ/physical claim.
- `Tools/test_atlas_writer_damage_overlay.py` rerun after optional builder addition: previous exact candidate hash, linked actual RTL pack cases and normal full native GUI lifecycle unchanged.

## 2027-01-01 Writer actual-shape read-only extractor, isolated timer IRQ
- `PYTHONPATH=Tools:Software/tools python Tools/audit_atlas_writer_frame_shape.py`: four actual GUI frames raw headers/records/used payload independently match generator, including physical VM order. Full raster/F1 unchanged.
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_frame_capture.py --mutations`: 301 native functional cases (114 valid/187 denied), 300 actual synchronous CPU/bank RTL (includes two early/late actual backend faults), 735263 checks, 1343 ROM words, max8908 modeled clocks/3562 retires. No external writes; strict static data + length/caret/ASCII, selector restore before success; four actual mutations rejected; IRQ disabled or exact timer mask/vector/in-service guard.
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_frame_irq.py`: actual synchronous CPU, bank window, IRQ controller and actual Timer ISR. Two actual timer interrupts precisely accepted at bank-read pressure; exact carry, all 55 chars/padding, selector restored, 3019 checks, 9362 clocks/3588 retires. No physical measurement or actual GUI hook in this isolated test.

## 2027-01-01 Writer actual linked GUI frame extraction (opt-in functional)
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_render_frame.py`: candidate SHA256 0bccb421036b2ef9544385294ea999be34511da11e172a98c3314a0fbe2a27c1. Four actual GUI_OK protected Writer frames text lengths 0/1/2/2; exact 153/154/155/155 frame reads and 11318/11350/11382/11382 additional retires including proof+read+scrub. Actual native selector restored, no external data writes, all candidate transient words scrubbed; complete independent GUI/TEXT/F1 frames match. Static metadata mismatch injected after actual render denied and scrubbed (78 reads), busy doc no gate/scratch writes, real multiline declines capture with exact full rendered frame. No receipt publication or accelerated draw. Page4 7359/8192, common24102, page6 8100. Existing physical profile unchanged.

## 2027-01-01 Actual linked eight-page Writer read-only frame gate
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_live_frame_rtl.py`: full 90112-word exact candidate instruction overlay write/readback and publication; actual synchronous Hack CPU+overlay+IRQ controller+bank window and fixed synthetic GUI_OK entry/context. Exact linked ROM verified on every ordinary retired instruction; seven cases/409947 checks. Normal 24514 clocks/11410 retires, 155 reads, 2/2 timer IRQs. Wrong code 9282/4641, no bank reads. Static mismatch 23363/11272, 78 reads, 1/1 IRQ. Active doc marker 156/78, no reads/writes. Multiline 25510/11908, 155 reads, 2/2 IRQ. First/late actual bus faults 16189/8083 (1 read) and 19969/9145 (155 reads), sticky failstop. Real TIMER_ISR carry, accepted/returned counts, exact source words, selectors and bounded scrub. Synthetic entry replaces only execution of PC0/1, the instruction store image itself remains exact. Not physical boot or persistent capture.

## 2027-01-01 Writer font change and candidate phase-local marker audit
- `PYTHONPATH=Tools:Software/tools python Tools/audit_atlas_writer_queue_lifetime.py --check Spec/atlas_writer_queue_lifetime_v1.json`: actual functional protected live frame candidate, five observed successful render proof scopes, 16 inactive queue words untouched, flags all zero, synthetic marker poison/restore preserves complete independently compared frames. Three actual font menu switches Mono/Serif/Sans, nine sector transfers each, exact native protected font bank resource and full raster; F1 TEXT/GUI and close exact, marker observed invalidated at Writer fontpoll, TEXT select and app restore while owner still8. Both runs 45 sector transfers. Static request state is not global memory allocation; real save/error/raw paths still open.
- `Tools/package_atlas_writer_font_reference.py`: separate 43-sector read-only AtlasFS image SHA256 5485caf62269d749f19e24701006c2441a07f4416432103641ae0736897d0190, pinned three font resources, original source fonts in compressed source archive, copyright/GPL, exact member and image readback. Original 27-sector disk unchanged; no physical media.
- Long actual four-state protected Writer fixture experimentally ROM SHA256 47106483e61c383392fb6187692ad678d90a07353ead6f9d54f3bdc1bf0dbc9d, actual desktop frame SHA49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b and Writer initial frame SHAb0492212071a1c840f40217f5304a3769b7de1a12d265260537e9e298f57ac14 independently pixel-exact to `terminal_input('writer')` (two full 921600-pixel frames). Actual read-only sector adapter transferred 18 sectors. Close/restore capture not yet completed; no full lifecycle or board claim.

## 2027-01-01 Proposed pure Writer receipt marker
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_marker_state.py`: 1437 functional checks, 500 deterministic mixed commit/abort transitions, exact pack/parse roundtrip, canonical states, stale/wrong/unverified commit rejected, no overflow or invalid/reused pair, exact font/drain/trusted witness independent. Reference design only, no native or physical grant.

## 2027-01-01 Pure native Writer receipt marker validation and transition
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_marker_native.py --mutations`: 1393 native functional and actual four-state CPU cases, 686 valid/707 denied, 59187 checks, max193 retires, 275 words, four mutations denied.
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_marker_transition.py --mutations`: 1169 functional plus actual four-state CPU cases, 646 valid/523 denied, 350513 checks, combined831 ROM words, max743 pure clocks/retires. Begin/prepare/commit/abort/pair/invalidate compared exact independent 16-word model; old/input preserved, output zero on denial and scratch scrub, four actual defect mutations denied. No real memory allocation, native UI hook, persistent receipt or external write.

## 2027-01-01 Native Drop/Rebind semantics and actual marker overlay
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_marker_state.py`: 1442 pure checks; confirmed-present/no-receipt Drop and same-owner/epoch new-font Rebind invalidate all receipts and retain generation.
- `Tools/test_atlas_writer_marker_transition.py --mutations`: 1797 actual native and four-state cases (958 valid/839 rejected), 548630 checks, 885 words max755 retires, five injected defects including stale Drop denied.
- `Tools/test_atlas_writer_marker_overlay.py`: exact opt-in linked marker code SHA ac47f06845fd14a90a9a745e5dee702459808267f466bac706d1fc2bb762e600, actual page2 4410/8192 common24102/24576, old words/labels/gates preserved, relocated 1797 genuine actual linked CPU cases and separately functional, ordinary GUI exact full-frame lifecycle unchanged. No actual marker entry or memory reservation.

## 2027-01-01 Actual source-only live Writer marker lifecycle, no valid receipt
- `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_writer_marker_live.py`: exact candidate SHA8c41b7fac6a9c5970325811e6c3a246378713b431293e8dfc852c62daa668428, common24527/page2 5085. Actual full native GUI/TEXT lifecycle and injected pending doc marker, before-draw prepare and after-proof Begin/Rebind, canonical marker generation monotonic, validity always zero; all real fonts, F1, restore, full reference frames exact. Deliberately forged pre-launch marker with generation999 removed; actual start generation0. No external storage, no bank222 write, bounded local marker/scratch/gate instrumentation. New marker path functional-only, prior exact ROM and physical source unchanged.

### Writer RTL-Lebenszyklus und isolierter, timerverträglicher Speichertest
- Tatsächlicher Vierzustands-RTL-Lauf: Desktop/Writer/Restauriertes Desktop mit 921.600 aktiven Pixeln je Bild, unabhängige Bytevergleiche vollständig bestanden. SHA256: Desktop/restauriert `49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b`; Writer `b0492212071a1c840f40217f5304a3769b7de1a12d265260537e9e298f57ac14`. 18 read-only Sektoren, 4.608 Wörter; 214 CPU-/Bootprüfungen, 21.993.670 Retirements. Unverändertes Quellenexperiment, keine Boardmessung.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_storage_irq.py`: 15 tatsächliche Vierzustandsfälle, 593.777 Assertions. Je zwei echte IRQs in den qualifizierten Font-Capture-, Compare- und Receipt-Store-Fällen, exakte Daten/Selector/IRQ-Rückkehr, keine Schreiboperation im Compare-Pfad. Echter Timer: Capture 435.837 Takte/159.493 Retirements, Compare 176.657/65.491, Receipt 9.565/4.053; modelliert bei 45 MHz ≈9,69/3,93/0,21 ms, nicht gemessene reale DDR-Latenz. Unqualifizierte IRQ-Konfigurationen (Maske, Vektor, laufende ISR) ohne Bankzugriff abgewiesen. Vor Änderung erwarteter RED bei eingeschaltetem Timer; nur synthetische Quellvariante angepasst.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_storage_trial.py`: tatsächliche Interpretations-/Draw-/Present-/Proof-/Extract-/Capture-Kette mit opt-in ROM SHA256 `61ce45597680fa05d731557942c73bafa8f6ead8f85b0c963dbf61e822f73b33`, Common 24.527/24.576, Page4 8.062/8.192. Drei Lebenszyklen mit jeweils zwei realen Zeichenereignissen: ohne/falscher Testzeuge 0 synthetische Reads/Writes; gültiger Testzeuge 4.134 Writes/8.140 Reads, exakte AFN1-Wörter und zwei 64-Wort-Receipts. Vollständiges RGB-Raster bleibt exakt, Marker-Gültigkeit bleibt null, sonstige Bankwörter unverändert, Transientscratch geprüft. Dieses Modell allein beweist weder eine physische Bankreservierung noch IRQ-Verhalten des vollständigen verlinkten ROMs; hierfür separate Tests erforderlich.

### Verknüpfte synthetische Capture/Commit-Kette
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_storage_commit.py`: RED vor Commit-Implementierung, GREEN mit exakt gelinktem SHA256 `92f79f3c8c9e27a5cf93ee6519a615ac83eb146cd33a8f1eca87539408549deb`, Common 24546/24576, Page4 7924/8192, Page2 5122/8192. Vier echte native Writer-Lebenszyklen: kein Zeuge, nach erstem Commit fehlender Folgezeuge, gültige Paar-Generation 1/2, beschädigte Fontkopie. Exakte volle RGB-Raster, nur synthetische externe Speicherbank. Gültiges Paar insgesamt 2131 Schreib-/6137 Lesezugriffe; warmer Frame schreibt nur 64 Receiptwörter und liest 2003 Fontwörter zum Vollvergleich. F1 und Close löschen Gültigkeit; beschädigte Kopie fail-stop ohne neues Receipt, Scrub nachgewiesen.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_storage_commit_rtl.py`: tatsächliche 90.112-Wort-Load-/Readback-Prüfung, jede ausgeführte Instruktion aus tatsächlichem Overlay überprüft, sechs Fälle und 1.305.475 Vierzustands-Checks. Kein/falscher Zeuge 29.706/29.730 modellierte Clocks, null synthetische Zielzugriffe. Erste Capture-/Commit-Kette 482.112 Clocks/181.023 Retirements, 4.014 Font-Source-Reads, 4.070 Target-Reads/2.067 Writes. Warme Compare-/Commit-Kette 222.988 Clocks/87.067 Retirements, 2.011 Source-Reads, 2.067 Target-Reads/64 Writes; jeweils drei echte Timer-IRQs akzeptiert/zurückgekehrt. Beschädigter Vergleich 116.923 Clocks, keine Writes; tatsächlicher Backend-Fehler beim ersten Schreibversuch 22.730 Clocks, kein Erfolgspublish. Exakte Markerzustände einschließlich negativer Fälle, keine anderen synthetischen Bankwörter geändert. Dies ist ein gezielt initialisierter realer Gate-/CPU-/IRQ-Test, kein vollständiger Boot und keine physische Speicher- oder feste Hardwarefreigabe. Etwa 10,71/4,96 ms modellierte Nach-Present-Kosten bei 45 MHz, keine vollständige Tastenlatenz.

### Lesender nativer Receipt-Paarprüfer (isoliert)
`PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_receipt_pair_read.py`: 51 native Funktionsfälle einschließlich fehlerhafter Selector-Auswahl/Wiederherstellung, 50 tatsächliche CPU-/IRQ-/Bankfenster-Vierzustandsfälle mit 123.320 Prüfungen (realer Antwortfehler beim letzten Read), 522 isolierte ROM-Wörter einschließlich Timer-Service, maximal 6.596 native Retirements. Erster positiver Fall 11.901 modellierte Takte/5.207 Retirements einschließlich zweier echter Timer-IRQs; ≈0,264 ms bei 45 MHz unter synthetischer Latenz. Beide 64-Wort-Quellrecords unveränderlich; bei unbekanntem Kontext kein Bankzugriff, bei falschem Header/Text/Padding oder Selectorfehler alle Ausgabewörter null. Actual bus fault beendet die Ausführung ohne Erfolgsrückkehr; keine produktive Speicherallokation.

### Synthetischer read-only Paarabruf vor normalem Draw
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_receipt_pair_live.py`: RED vor tatsächlichem Live-Read, GREEN mit SHA256 `42b3df04d47b90105b38632e096d2ac3385d3ffd72c5d21fbe4a349197675d23`, Common 24546/24576, Page2 6144/8192. Drei tatsächliche native Launch/3-Zeichen/Close-Pfade, volle unabhängige Raster jeweils exakt: qualifiziertes Paar 128 Reads vor Prepare; ohne Zeugen keine Pair-Reads; beschädigtes Padding im alten Front-Receipt → beide bisherigen Validbits verworfen, abgesicherter neuer Vollbild-Capture setzt nur neues Target. Keine externe Schreiboperation im Leser.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_receipt_pair_live_rtl.py`: fünf tatsächliche 8-Seiten-Overlay/CPU/IRQ/Bankfenster-Gate-Fälle, 348.756 Checks inklusive aller 90.112 ROM-Wörter. Kein/falscher Zeuge 5.416/5.440 Modellclocks, null Reads; gültiger Paarabruf 24.209 Clocks/11.364 Retirements, 128 exakte Reads und zwei reale IRQs; beschädigtes Receipt 26.481/12.500, beide alten Validbits verworfen; Fehler in tatsächlicher letztes-Read-Antwort 9.567/4.046, CPU hält ohne Draw-Freigabe an. Vollständiger Scrub der temporären Reader-/Marker-Scratch bei regulärer Rückkehr, unveränderte gespeicherte Records. Bei 45 MHz ≈0,54 ms für den gesamten qualifizierten Pre-Read-Gate-Test. Noch keine Wirkung auf Vollbild-Renderer oder physische Freigabe.

### Aktueller vollständiger nativer PRE-Code-/Fontbeweis
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_predraw_fullproof.py`: RED vor aktuellem Beweis, GREEN mit exakt gelinktem SHA256 `425b664833cd3ebb0f8748d813cbfce4da73ae315ea77ddffc59343d386adfe4`, Common 24562/24576, Page2 6771/8192, Page6 8124/8192. Aktueller Native-Codebeweis liest alle 1.480 Imagewörter, voller Compare liest 2.011 aktuelle Fontwörter (Header + alle 2.003 Daten), anschließend 128 exakte Receipt-Wörter. Falsches aktuelles Codewort erkannt, 0 PRE-extern Zugriffe, beide alten Validbits verworfen; beschädigte Fontkopie stoppt vor jedem Draw/Store. Drei native Funktionstest-Lebenszyklen.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_predraw_fullproof_rtl.py`: fünf tatsächliche 8-Seiten-ROM/CPU/IRQ/Bankfenster-Gate-Fälle und 901.132 Vierzustandschecks; sämtliche 90.112 ROM-Wörter geladen/verifiziert. Ohne Zeuge 5.424 Modellclocks; gültiger Code-/Font-/Pair-Beweis 216.109/84.464 Retirements, drei reale Timer-IRQs; falscher Code 22.028/11.014, keine externen Reads; beschädigter Font 112.963/44.906, kein Pair-Read/Draw; echter Antwortfehler letzter Receipt-Read 199.347/76.086, fail-stop. ≈4,80 ms PRE-Proof bei 45 MHz synthetischer Latenz, kein realer Board- oder End-to-End-Benchmark.

### Tatsächliche native Writer-Tail-Ausgabe
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_tail_blit.py --guard`: ursprünglicher RED ohne schnellen Pfad; Quellen-Pin Startvariante `2344d3a9f7336629359df2a3afc5a891e76c27e0b19d88889f8c1fb4ec2bf60f`, Schutzvariante `e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d`; Common 24566/24576, Page2 7771/8192, Page4 8082/8192. Tatsächlicher dritter Tastendruck (A, T, L) mit vollständigen Proof-/Capture-Pfaden: 799.608 native Retirements im vorherigen Vollrenderer gegenüber 290.293 für den geschützten Tail (−63,696 %). Exaktes vollständiges Back-Raster vor Present und unabhängig exaktes Front-Raster danach; Backspace und Newline fallen zum identischen Vollrenderer zurück. Kein physischer Taktvergleich.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_tail_guard.py`: RED reproduzierte Trap bei 32-Bit-Generationserschöpfung. GREEN verwirft Plan, zeichnet normal, keine alten Validbits; deterministischer Fehler nach Paper-Fill stoppt ohne Present, saubere Scratchdaten und invalidiertes Ziel.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_tail_continuous.py`: 26 echte native Zeichenereignisse, 18 exakte Tail-Frames, 20 Pair-Reads und 26 Captures. Sans/Mono/Serif, tatsächlicher Fontwechsel und Backspace, konservative Initialisierungs-/Fallback-Ausgaben, exaktes vollständiges Raster nach jedem Ereignis und vor jedem schnellen Present, korrektes Schließen.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_tail_blit_rtl.py`: 2 tatsächliche Vierzustands-8-Overlay-Gatefälle mit echtem Blitter und CPU/IRQ/Bankfenster sowie unabhängiger synthetischer Speicherschnittstelle; 1.648.141 Checks inklusive 90.112 geladener/verifizierter ROM-Wörter, drei realer Timer-IRQs pro Fall, alle 204.960 Backbuffer-Wörter unabhängig exakt vor Present. Gültig 246.823 Modellclocks/100.296 Retirements, 44 CPU-Pixelwort- und 390 Blitter-Pixelwort-Writes, 6 DMA-Starts. Bei 45 MHz synthetisch ≈5,49 ms für PRE/Draw, nicht gesamter Tastendruck oder reale DDR-Latenz. Tatsächlicher erster Blitter-Antwortfehler: 226.079 Modellclocks/90.441 Retirements, 17 CPU-Edge-Writes/1 fehlgeschlagener Blitter-Write, kein Erfolgs-/Present-Token, alte Front unverändert und Target invalidiert. Weder produktive Bankfreigabe noch Vollsystem-/Board-Freigabe.

### Hardware-Schutzrange (experimentelle Arbiterkopie)
`python Tools/test_atlas_writer_reserve_arbiter.py`: RED am zuvor ungeschützten reservierten Bereich, GREEN für den neuen Bereichsprüfer in tatsächlicher bestehender registrierter CHECK-Stufe. Fünf Master, 42.994 Vierzustandschecks, 446 Grants, 98 Backendkommandos, 1.036 Beats, 193 lokale Fehler. Ein-Wort-CPU-Zugriffe ausschließlich mit beim Grant eingefrorenem Scope; fehlender/X Scope, DMA-Master und grenzüberschreitende bzw. mehrwortige Reserve-Anfragen werden lokal vor Backend abgewiesen. Ursprüngliche Arbiterprüfungen einschließlich Backpressure, Fairness, Seitenzerfall und malformed-response bleiben bestanden; keine zusätzliche CHECK-Stufe. Kein produktiver Anschluss, keine echte Scope-Quelle, keine physische Timingbehauptung.

### Vollständige 720p RTL-Tastenlatenz: direkter A/B-Vergleich (synthetische Freigabe)
`Tools/test_atlas_writer_tail_verilator.py` reproduziert mit Verilator 5.032, random-reset Seed 991, denselben exakt geladenen und rückgelesenen 90.112 ROM-Wörtern und demselben 27-Sektoren-AtlasFS-Testdatenträger beide Läufe. Der retimed Ausgangsversuch (vor separater deterministischer Fehlerbereinigungsvariante) SHA256 `29f8880461ed82cd5f741e12d492706f28ba58682ff03711994b3e2489f7d0d2` ist **kein Produktionspin**. Synthetische Post-Capture-Fixture-Zeugen nur an drei festen ROM-PCs; beim A/B-Vergleich wird ausschließlich PRE-Zeuge für den dritten Tastendruck aktiviert/deaktiviert. Beide Läufe öffnen/edieren/schließen ausschließlich in Grafik, 18 read-only Sektoren/4.608 Wörter je Lauf. 245/242 Boot-/Lifecycle-Checks; sechs 1280×720-Frames pro Lauf, vollständig unabhängig pixelgenau und A/B bytegleich, 11.059.200 Pixel insgesamt, jeweils null Scanout-Misses. Retirements/Simulationsns:
- Erster Key A: 6.088.790 / 279.448.234 (beide identisch).
- Zweiter Key T: 5.993.927 / 272.567.514 (beide identisch).
- Dritter Key L: Vollbild 5.993.577 / 272.575.125; Tail 1.125.518 / 55.909.047. 4,875× kürzere modellierte Latenz; 79,49 % weniger Zeit und 81,22 % weniger CPU-Retirements. Das sind tatsächliche Zyklen in der vollständigen RTL-Fixture, nicht gemessene reale DDR-/FPGA-Latenz.
- PPM-SHA256 dritter Frame (beide): `db689d9c787f82b70845df9c7683924b116aecba589c89dd722dd804e04c54f0`. Desktop/restauriert `49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b`; Writer-Start `b0492212071a1c840f40217f5304a3769b7de1a12d265260537e9e298f57ac14`, A `856438c6321a8ed2ca44d24288b3592599beca25ab2ad289916d69a4206606eb`, AT `2ab570878bc57dff1953916f332fc0410d9f69346eca6f69f908e3a1aa66dfeb`.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_writer_tail_verilator.py --out <beide Laufordner> --compare` prüft erneut identisches ROM, Disk, alle sechs PPMs, tatsächliche PRE-/Tail-Fixture-Zähler und erste zwei Tastenzeitpunkte sowie die dreifache A/B-Paarung. Separat echte Vierzustands-Gate-Prüfung einschließlich Blitterantwortfehler, nicht vollständiger Vierzustands-Boot dieses beschleunigten Kandidaten.

### Document45 reale PLL/Qsys-Ausgabe und synthetische CDC-Nachprüfungen
- Tatsächliche Generatorberichte und PLL-Quellpaarung überprüft; standalone HDL explizit in QSF registriert, acht Mutationen abgewiesen. 250 Manifest-Einträge des erzeugten Fit-Pakets vollständig verifiziert. Kein Vendor-Fit dieses Pakets im Cloud-Rechner.
- `Tools/test_package_atlas_document45_cdc.py`: vier falsche Fit-Eingaben, fünf lokal veränderte Source-/Report-Dateien, exakt beobachteter QSF-Metadatenanhang, negatives Timing nur Diagnose, Tcl-Stubs 43 Operationen und vier Corners, tatsächlicher Fehlerpfad und mehrdeutige Clock-Auswahl verweigert.
- `Tools/test_review_atlas_document45_cdc.py`: zehn manipulierte/fehlende Detailberichte abgewiesen, fehlgeschlagener Postcheck sperrt; MTBF-Ketten/Registernamen und UCP-Zusammenfassung an vorherigen Fit gebunden. Synthetische Belege, keine gemessenen MTBF-/Boardwerte. 30 vorherige Fit-Reviewer-Szenarien erneut bestanden.

- Reales erstes Document45-HID Fit geprüft (exakter Source-/Evidence-Hash in `Spec/atlas_document45_hid_actual_fit_v1.json`), HID-Entitäten aus tatsächlicher Hierarchie erkannt, 172 Pins exakt, echte 45- und 74,242424-MHz-Takte im Bericht. Alle zwölf negativen Timing-Zeilen dokumentiert. Fit/STA selbst erfolgreich, Timing-/CDC-Abnahme nicht erfolgreich. CDC-Paket revalidiert (vier synthetische Ablehnungen, fünf lokale Mutationen, negative Diagnose, beobachtete QSF-Metadaten, 43 Tcl-Operationen und Fehlerfälle; zehn Reviewer-Mutationen; 30 Fit-Szenarien). Tatsächliche Detailanalyse auf unverändertem Projekt offen.

- Tatsächliche CDC-Ausgabe (43 Operationen, 46.824 Register) plus eigener 322-Dateien-Hashcheck nach exakt einzigem Quartus-QSF-Metadatenanhang bestätigt. Keine tatsächliche Timing-Abnahme, Design-MTBF nicht berechnet. R2 Sprite-Capture RED altes RTL, GREEN fünf Clock-Verhältnisse je 1.168 Checks; fünf Line-Slot-Verhältnisse und zwei Besitzverletzungs-Mutanten ebenfalls bestanden. Vollständige native 854→720p Raster/Atomic-Tests 9.280.573 + 9.280.575 Checks, je 12.122 skalierte Sprite-Pixel; tatsächliche Quellpaket-Prüfsumme erhalten. Generische Yosys IR: 1.056 Bits mit Pixel-RD_CLK und System-WR_CLK, null kombinatorische SCC. CDC Tcl 28 gezielte Steuer-/Reset-Gruppen, neun Max/Min/Skew-Bündel und drei falsche Clock-Domain-Mutanten vor Anwendung verweigert. Kein realer neuer Fit/STA aus diesen Simulationen abgeleitet.

- Reales R2 Map-Evidence (SHA256 43afa47253735f2cf181bc5185ec22aa9f5da7f6a2d985fd7d6b93c3162c0530) bestätigt 52 Fehler 125036: Alias ADV_NETLIST_OPT_METASTABLE_REGS wird auf SYNCHRONIZATION_REGISTER_CHAIN_LENGTH abgebildet, ON ungültig. R3-Paket auf exakt diesem Fehler aufgebaut; Änderung nur QSF (26 erste Stufen mit Länge 2), Manifest/Starttext/Build-Ergebnisname und Review-Metadaten, alle anderen 246 Dateien unverändert. 250 Source-Hashes und 30 synthetische Fit-Reviewer-Fälle bestanden. Tatsächliches R3-Timing steht aus.

## 2027-01-01 — Document45 R5/R6 pixel path analysis (fit-only)

Actual R5 Quartus 25.1 Lite: Map and Fit and STA exit 0; strict pre/post-fit clock proof 28 control/reset groups, 9 bounded bundles, 2,822 buffered endpoints, zero deferred. 172 matched pins, 16,850/41,910 ALMs, 294/553 RAM blocks, 2 DSPs. System setup positive (Fmax 47.29/47.33 MHz at slow cold/hot, actual clock 45 MHz). Pixel clock 74.242424 MHz: worst setup −0.128 ns, recovery −7.688 ns, hold globally +0.076 ns. Four actual recovery violations originate at the system-clock copies of saved_data[6] and lock_sync[1], ending only at the two asynchronous assertion conditioner stages each. Coverage: 206 report invocations passed, 74 ignored vendor HPS constraints (not the strict custom endpoint proof), 3 unconstrained HPS interface clocks, 134 input paths and 364 output paths. Exact postcheck flagged the Quartus-appended LAST_QUARTUS_VERSION only; canonical input manifest passes. Sprite bundle maximum skew independently violates unchanged bound by 0.107 ns slow hot and 0.040 ns slow cold. No physical release.

R6 diagnostic candidate: isolate row-offset arithmetic after the pixel-side descriptor capture, before match/read/release, with ownership signal unchanged. R5 same-domain path from pixel_line[4] through multiple add/carry stages and selection to rd_tag enable measured −0.128 ns; second rd_valid-to-scan-RGB path −0.062 ns remains measured R5. RED: exact descriptor qualification test rejected original combinational logic. GREEN: 3,354,195 row pool checks, 925,440 actual raster outputs, 480 row releases, all 3 slots reused, stale/duplicate/wrong-address/aborted/reset checks; generic synthesis retains three independent 427×16 dual-clock RAMs, no multiply/divide/latch/SCC. Tcl fixture based on real R5 register inventory proves 30 control/reset pairs and 9 unchanged bounded bundle groups; rejects four deliberately missing/wrong-clock reset sources before any cut. No blanket false paths, no relaxed skew, no clock/ROM/PLL/Qsys/pin changes. R6 actual Map/Fit/STA and four-corner coverage pending; strict independent postfit checks mandatory. Full shared DDR/sprite raster regression launched separately. No assembler, programmer, or physical media access.

## 2027-01-01 — R8 internal and isolated HPS evidence
- Actual Fit and STA successful; 202 canonical reports independently accepted, all four skew scopes positive with zero full-report violations, same normalized logical reset and bundle endpoints. Full R8 technical evidence summarized in Spec/atlas_document45_r8_fit_observed.md.
- Assembler/CPF success, 308 payload hashes, final XML/seq exact vs Qsys; 5 mutations. Exact offline QTS conversion reproduced; 3 mutants. Two isolated ARM preloader builds; direct pinned Linux-boot chain built and ELF verified; 8 host gate failures, 6 media structure mutations, 10 UART marker mutations. No physical action.
- Minimal bridge register classification 131,076 exhaustive cases plus 49,175 prior observations. New bridge transition host tests for ordered opens/closes, every missing witness and stale/lost post-state/refusal. Actual ARM built-in object retains exact Linux bridge APIs and policy, no mapping/registration introduced. No physical qualification.

### 2027-01-01 — R8 window lease, source-only
- `test_atlas_r8_window_lease.c`: PASS exact five-window acquisition, ten rollback points, two eligibility failures, bounded ordered lease. No real mappings.
- `test_atlas_hps_kmod_build.py --built-in --fpga-api`: PASS actual ARM Linux 5.15 built-in object/archive compilation; verifies request/release, ioremap/iounmap, QMR3 validator and lease calls, no registration/readl/writel references. Existing C90 mixed declaration warnings remain. No linked boot image or physical read/write.

### R8 first physical isolated cold start and R2 trace source
- Real UART: four SPL banners, no main U-Boot, no isolation or Linux marker. Existing UART sequence reviewer returned false. Cause unknown; not qualified.
- R2 source: 33 marker-only diff/order tests, actual four-banner trace classified without root-cause claim. Exact original pinned source/QTS reconstructed; real ARM build and isolation verifier passed. New image retains exact original MBR, FAT, kernel, DTB and main U-Boot; only 4 redundant SPL images change. Five corrupted SFP mutations rejected. Output SHA256 `fd220d424869fe8ba5fcbc507787cd914a012dedb10240061d8533975913a6ba`. No new hardware access or admission.

- R2 actual isolated UART: 20/20 complete attempts through twelve stage markers, none to MMC message; no cause/protection claim. Known-good control UART: U-Boot, 1 GiB DRAM, Linux startup observed. R3 source reverse equality, 32 synthetic trace/source checks and actual ARM build/disassembly verified; image only four SPL copies differ. No actual R3 result.

- R3 physical capture verified 20/20 complete attempts: exact 1073741824-byte HPS DDR size, handoff marker 21, no marker 22. R4 actual ARM linked verification, marker-only source reverse checks, exact original U-Boot/FAT/kernel/DTB media retained. R4 physical test outstanding.

- R4 physical: twenty complete UART traces stop after successful FDT setup, root bind/probe, before static driver info scan return. Real map and old ARM disassembly prove equal boundaries but unconditional first loop entry. R5 actual ARM guards verified in both SPL/main, seven host function checks PASS. Real R5 isolated cold-start UART (20,279 bytes) strict review PASS, 1 SPL, 2 exact readbacks, fixed pinned kernel and DTB, isolated userspace. This is not full RC1 or provider qualification. No FPGA image loaded.

- Post-R5 isolated kernel observer source: 107 staging/config negative groups, explicit opt-in ARM object built and inspected. Required read-only reference/snapshot/classifier calls present; no bridge-enable/disable, fabric mmap, device registration or FPGA loader call. No new linked kernel or hardware observation yet.

- 2027-01-01 R6: 128-GB SDXC isolated Linux boot passes; post-probe observer refuses admission (roles 1–3 reset API 0, F2SDRAM ports 0). R5 SPL unchanged, R6 image readback exact; 2 valid/12 rejected UART variants. Investigating reset API polarity vs raw BRGMODRST before any provider admission.

- 2027-01-01 R7 source: exact exclusive Cyclone V BRGMODRST raw witness; general reset API unchanged; 24 raw states, 12 refusals, eight source profile tests and eight raw UART refusals. Actual ARM object checks +12 register load and two API reads, no reset/write/map calls. Physical evidence pending.

- 2027-01-01 R7 hardware: strict actual UART replay PASS, six raw BRGMODRST values 7/raw1/API0, three reset bits asserted, SDRAM ports zero, scope ISOLATED (2), rc=0. R6 status hypothesis confirmed. Isolated cold-boot register-inventory gate closed; no FPGA load or provider admission, next qualified board-lifecycle stage.

- 2027-01-01 passive FPGA-manager observer source: exact R8 RBF 7,007,204 bytes independently reverified; 41 state classification cases, 110 staging/config groups, four pinned-source cases, 10 UART refusals and actual ARM object verified. No provider or programming action; full isolated image compilation in progress.

- 2027-01-01 manager physical readings stable STAT 0x50/CTL 0x200/MON 0xb01, MSEL 0xA, original scope0 refusal. Twelve raw isolation measurements correct. Separate opt-in first configuration candidate (no bridge release/provider), exact cold tuple 194 negative cases, actual compiled pin required; static pin typo corrected before programming.

- 2027-01-01 explicit one-shot isolated FPGA config candidate: exact 7,007,204-byte private RBF embedded/linked and compressed kernel verified; corrected ARM pin and exact manager enum state waits 1/2/4 (24 host checks and real ARM comparisons), 115 config groups, 11 UART refusals. No bridges released and no live provider. Physical trial pending.

- 2027-01-01 R8 first isolated FPGA trial: write-complete failure after transfer, guard0 only, rc=-5/image witness0; no provider or bridge release. Explicit completion polling diagnostic now logs raw CONF_DONE/nSTATUS/error, DCLK and USER modes; separate bounded test candidate, no physical retry yet.

- 2027-01-01 R8 second isolated configuration measured CONF_DONE low in all 100 polls, nSTATUS high and all bridges still reset. Quartus verified original uncompressed RBF vs MSEL 0xA compression-enabled FPP32; exact compressed RBF generated from unchanged SOF, new guarded diagnostic candidate built offline. No physical retest or provider admission yet.

- 2027-01-01 physical R8 isolated configuration PASS with compressed FPP stream: CONF_DONE first poll, DCLK/USER rc0, two guards, image witness1, raw reset 7 and ports zero throughout. Strict UART replay passed with no issues. R8 fitted logic unchanged; HPS/fabric transaction, clock/drain/continuity and RC1 device qualification remain open.

- 2027-01-01 R9 GP diagnostic source and Map PASS: preserves R8 fallback, 304 existing generated Qsys connections byte-identical, 43 RTL and 61 portable C checks, hard-manager ARM objects compiled. Map 0 errors/217 warnings; GP witness entity 9 logic cells/31 registers, both stages retained. Exact 252-source manifest verified after Map. Fit/STA in progress at unchanged 45 MHz and 74.242424 MHz; GP physical timing and board observation not yet qualified.

- 2027-01-01 R9 Seed3 Fit/STA exit 0; 16,886 ALMs, 26,041 registers, 294 RAM blocks, 172 pins. Standard four-corner timing nonnegative (hot slow setup +0.838 ns). Independent 202-report scope rejected hot Sprite Cache max skew −0.005 ns (two violations); all old logical endpoint counts remain 2,648/472. New GP exact hard paths all four models passed: 28 responses each, maximum 7.254 ns vs four 45 MHz cycles; one request path, sync setup ≥21.045 ns, hold ≥0.256 ns, MTBF >1B years. No physical release. Seed4 fit-only in separate directory, identical constraints. R9 kernel profile and exact-pin source derivation validated in offline fixture only.

- 2027-01-01 R9 Seed4 (placement only) Fit/STA exit 0; pin report byte-identical to R8; DDR timing margins all positive (minimum +0.076 ns), hot slow setup +0.690 ns. Independent full check rejected sprite-cache max-skew in slow cold (−0.010 ns) and hot (−0.075 ns), two violations each. Logical CDC/reset endpoints 2648/472 and physical reset pairs 496. GP all-model checks PASS, maximum response 7.932 ns, 28 paths per model, setup >=20.981 ns, hold >=0.293 ns. No assembly or physical operation. Evidence SHA-256 6740cd601e9b1747fca6cc1e746a79ca3e1366c9e88b86f2a87f7fa3df2665bd. Seed5 identical constraints, only placement seed changed; fit/STA/detail checks pending.

- 2027-01-01 R9 Seed5 45 MHz file-only diagnostic: Fit/STA exit 0, standard minimum +0.076 ns, max skew all four models positive (slow cold +0.107 ns, hot +0.094 ns), all 202 detailed reports verified, exact normalized prior CDC and reset endpoint sets (2648/472), 172 identical pins, 16,863 ALMs and 294 RAM blocks. GP exact four-model paths pass, maximum response 7.852 ns, synchronizer setup >=21.059 ns / hold >=0.258 ns. Assembly on verified copy (646 DB files) exit 0; FPP compression exit 0, 3,406,608-byte RBF SHA-256 49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d. All 15 final HPS handoff files byte-identical to R8; prior exact converter inputs and pinned QTS outputs reverified, no claimed rerun. Fit and assembly proof hashes 418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7 and 67e5d4a4a2e445c49a57544d5e77f8c00a86b52b1f7219e63e331dbfc29719d7. ARM kernel linked; exact RBF and protected initramfs independently read back, GP hard-offset instructions verified. Four exact physically proven R5 SPL copies, re-pinned U-Boot, regular 70,254,592-byte FAT/A2 image verified (FAT fsck/readback + six mutations), image SHA-256 7209d1970adab5fb7bf99ffe75aac793fca545b276379a1398f51407280ed237. No physical programming, bridge or provider admission. R9 physical GP result pending separate user approval; UART replay verified only with synthetic GP extension (six mutations refused). R8 fallback remains intact.

- 2027-01-01 DOS2aj3e: read-only host status adapter binds retained FAT32 intent summary to the already admitted internal directory witness (exact matching descriptor; sticky loss), redacted versioned 16-byte C fields, always unknown outcome/do not retry, no names/receipts/digests or replay authority. 12 actual unprivileged Linux observations; 8 mount-witness groups, 9 creation-intent groups, 11 summary descriptions and existing diagnostic groups PASS. Independent internal storage provisioning, ARM/target integration and native presentation still open; no real media touched. See Spec/atlas_vfat_retained_status_v1.md.

- 2027-01-01 media layout proposal (file-only): from exact R9 diagnostic prefix, preserve existing 64 MiB FAT/A2 entries/payload and plan aligned 8 GiB internal ext4 + 108.09 GiB FAT32 for 243,597,312 × 512 sector geometry. 3 planner groups (10 altered boot bytes and 6 invalid geometries rejected), exact FAT32 sparse volume (3,541,052 clusters, 60 sector tail padding) and exact 8 GiB ext4 sparse volume both pass independent 4 MiB readback and read-only fsck. Root-owned 0700 empty internal intent directories, explicit ext4 feature masks 0x2c/0x2c2/0x46b verified with pinned tools. No actual media, partition table, mount, journal admission, target or release changes. See Spec/atlas_sd_data_partition_plan_v1.md.

- 2027-01-01 DOS2aj3f: pure internal ext4 mount scope reuses strict complete-table parser with exact trusted device/id, fixed internal path, root, rw/nosuid/nodev/noexec, no aliases/nested mounts or propagation. 26 cases, 6 compiling mutations rejected; external release/device/admin regressions (31/9/26/185/17 groups; 13+12 mutations), actual native broker enter/native RTL regression using exact pinned FreeSans PASS. Existing retained-status C adapter + internal scope now yields exact x86 / emulated Cortex-A9 results, 12 actual regular-directory observations and 6 synthetic scope cases, SHA-256 4eda4a37a7d2944c6002435a01e23cc83b7f56074525c3d2dafa1414bf7ee1dd. QEMU explicit exact ARM loader and real root directory semantics, no witness bypass. Target provisioning/live journal admission/native status presentation remain open. No physical device or mount acted on. See Spec/atlas_internal_mountinfo_v1.md.

- 2027-01-01 DOS2aj3g: live read-only privileged internal ext4 journal scope binds root inode2, private UID/GID0 0700, exact independently supplied mount/device ID, fixed root/child mount witnesses and complete private proc mount table on every status guard; identity loss sticky. Host real identity pin and ordinary refusal, existing 8 mount and 12 status groups and paired Cortex-A9 userspace replay PASS. Actual QEMU vexpress-a9 Linux 6.12.117 mounted disposable ext4 regular volume: wrong device/owner refused; actual durable retained creation read, real bind alias/nested mount/permission loss/read-only remount fenced; clean unmount/e2fsck and independent 184-byte record SHA-256 8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb. Three compiling mutants refused in actual VM. No host/physical media access, external write authority or target admission. See Spec/atlas_internal_journal_scope_v1.md.

- 2027-01-01 DOS2aj3h: pure C canonical 512-byte MBR/partition evidence check independently matches the Python R9 data layout, all four measured partition start/count and parent/device IDs, sector geometry and disk sequence. x86 and emulated Cortex-A9 outputs identical (512 one-bit mutations, 36 identity/geometry refusals, aligned tail, 5 compiling weakening mutations; SHA-256 3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45). Existing 3 planner groups and live scope host test pass. Synthetic evidence only; actual privileged boot descriptor/sysfs capture and recheck still required; no physical media or mount authority. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-01 DOS2aj3i: actual generic Cortex-A9 Linux 6.12.117 VM with three read-only sparse 128GB-class regular-file layouts, two identical and one altered MBR. Live descriptor check duplicates read-only FD, confirms block device major/minor, diskseq, sector size and capacity, raw MBR + canonical complete kernel inventory twice; actual matching internal/exchange partition IDs pass, wrong identical disk, wrong sequence/device, partition/regular/invalid descriptors and altered MBR refused. All three boot prefixes unchanged; 2 compiling VM mutants rejected. Existing whole-device 26 groups/12 mutations, unmounted 185 and privileged unmount 17 groups pass. Target Linux 5.15.1 source contains diskseq ioctl/sysfs, no target execution claimed. Independent actual boot source binding, provisioning and mount admission remain open; no physical media accessed. See Spec/atlas_sd_layout_evidence_v1.md.

- DOS2aj3i additional regressions: 17 scoped receipt/recovery groups, 6 broker-entry and 13 native broker groups passed, simulated unmount only. Icarus constant-select/unique-case notices; exit 0.

- 2027-01-02 UTC / 2027-01-01 Natal: approved physical R9 Seed5 isolated trial passed. Exact 70,254,592-byte start prefix read back after bounded FAT/A2-only update (MBR and remaining card unchanged); target boot reports 1 GiB DDR3 and SDXC p1/p2. CONF_DONE first poll/DCLK/USER rc0; two config guards, image witness1. GP 3 challenge responses result0 flags 0x0006fb each, 47 safe snapshots / total 165 raw reset rows; independent UART replay 0 issues, no protocol fault, both file domains remain reset and several quiescent flags false, no bridge/provider/DDR access. Raw private log SHA-256 119d7146002ee3939379bf90cc0f6a1d09f63b04d69023b984c361d84a662d18; public redacted observation Spec/atlas_r9_gp_physical_observation_v1.json. Observer-reported power cycle only, parser cold_power_proven false. Next: separately qualified bounded HPS transition; full RC1 still open.

- 2027-01-02 R9 continuity follow-on: experimental GP epoch policy preserves unmodified physically tested fresh observer, accepts exact 0x6fb held profile, verifies prior ack and 3 fresh alternating challenges on each continuation with same callback/context and 47 guarded callbacks. 104 x86/emulated Cortex-A9 groups identical SHA-256 1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857; all 23 status-bit changes per initial/continued profile, six compiling weaknesses, original 61 fresh protocol tests pass. Sticky failure, no automatic retry, no bridge/window/provider authority. Target scope integration and actual full drain remain unqualified. See Spec/atlas_r9_gp_continuity_v1.md.

- 2027-01-02 proposed R10 one-shot LW-only control diagnostic policy (no aperture mappings/read/write, DDR/full H2F/F2H never enabled): independent 8-prerequisite check around 4 fresh held GP epochs and exactly simulated open/close; 795 x86/emulated A9 groups, 195 independent observations, 188 GP callbacks, paired SHA-256 1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4, six compiling weaknesses rejected. Existing full R8 transition policy tests unchanged. Sticky fence, no retry/unsafe forced close; actual boot-source/owner/no-other-master/no-aperture/empty-LW prerequisites remain unqualified. No physical operation or target release. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 source-only candidate DTB derived from exact R9 (15 optional active nodes disabled including AMBA DMA/MMC/USB/Ethernet, original reserve map and disabled providers preserved), SHA-256 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2; exact compiled tree check + 12 mutants pass. Actual ARM kernel adapter/epoch/policy/owner/image objects compile using pinned R9 5.15.1 headers; explicit opt-in object SHA-256 309f12988ba457e5a33851448a4beab9fae4d1538b8f5b70cdce354784fc9aa1, disassembly single bridge[0] enable/disable calls, no aperture/load/provider. Default stub inert. Runtime marker and disabled-node checks, owner/image hold prevents ordinary release or full transition on uncertain diagnostic. Existing 795 groups / 6 mutations pass unchanged. Independent boot qualification issuer, actual alternate-master/empty-LW/no-aperture proof and linked candidate remain open. No physical effect. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 independent source audit: exact U-Boot final SD/MMC read clears historical DMA_EN but may retain IDMAC enable indicators; DTB disable alone not physical master idle. Official Altera RC11 register archive SHA afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805 privately checked for 42 fields and exact PERMODRST mask 0x1040001f. Pure stable MMC idle classifier distinguishes internal DMA enabled vs disabled; separate raw peripheral-reset evidence excludes SDR/UART/watchdog/timer effects, all 8 DMAIF and bridge reset bits and ports zero. 72 native x86/emulated A9 groups identical SHA b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac; six compiling mutations rejected. ETR/DAP/MPU and actual controller idle/reset/alternate-master proof still open; no registers accessed or reset. See Spec/atlas_r10_master_idle_v1.md.

- 2027-01-02 user-requested Hack Classic audit: exact fitted R9 Seed5 GP binding, R8 source kit, post-fit source verification show INSTRUCTION_OVERLAY=1 deliberately gates CPU reset on !hack_plus, disconnects legacy flat ROM writes and resets typed HID in Classic. Classic CPU and 720p scanout source present/unchanged, but integrated R9 Legacy is NOT runnable. Fresh reference 12, CPU 41,155 x2, RAM/Screen/KBD 73,769, sync classic frame 864,581, normal/stallable fetch 677/1,726, 3 generic mode tests 285,718/285,714/285,718, native 720p Classic scanout 3,712,503 checks all passed. Separate required integrated SW0 Classic protected loader/keyboard/flat execution and physical acceptance before full 1.0; R9/R10 diagnostic preserved. See Spec/atlas_classic_mode_rc1_gate_v1.md.

- 2027-01-02 Classic release correction first RTL step: default-off ALLOW_CLASSIC_FLAT opt-in reuses exact 32,768-word physical page0/common overlay, mode-bound verified publication and blocked/revoked mode changes, no duplicate ROM or extension IRQ/bank side effects. Actual original Hack CPU fixture 98,356 checks / 13 retirements including high PC, KBD-to-SCREEN, RAM marker and PC wrap. Six compiling mutants rejected. Opt-in Hack+ eight-page + IRQ actual CPU 270,568 checks/105 retires pass; prior four-bank 762,205 and eight-bank 1,990,788/270,568 checks unchanged. Full preceding generic Hack RTL regression exit 0. Still no fitted board opt-in/protected Classic host loader/typed keyboard or hardware mode qualification. See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic package: `python3 Tools/test_atlas_classic_rom.py` four
groups including all 65,536 instruction encodings; exact 65,536
bytes, padding, invalid syntax and digest rejection.
`python3 Tools/test_atlas_classic_flat_overlay.py` actual
assembled and packed fixture: SHA-256
2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931;
98,356 Classic checks/13 retirements, 270,568 Hack+ checks/105
retirements incl. IRQ, six compiling mutants rejected. Source
only; no physical authorization.

Classic ATC1: `python3 Tools/test_atlas_classic_transport.py`
RED missing ATC1 wrapper, GREEN actual ATO2 SHA engine + opt-in
store + real CPU 721,057 checks / 131,088 typed responses /
13 retirements. Same wrong legal word on both passes fails hash.
Eight compiling unsafe mutations rejected; original ATO2 source
unchanged. No board or HPS I/O.

Classic full-core opt-in `Tools/test_atlas_classic_top.py`:
RED missing parameter and raw mailbox HALT; GREEN 328,025
checks / 65,540 typed commands / 101 real CPU retirements.
Classic KBD/Screen, extension isolation, native loader
ignore, reset-latched SW0, revoke and native mode begin/write/
abort. Default and opt-in `test_atlas_hid_guest_native.py`
40-check native typed HID fixture PASS. Icarus emits existing
timer initial-X/constant-select notices, no assertion failures.

Complete generic `Tools/test_hack_rtl.py` regression after the
full-core Classic opt-in changes: exit 0 through 13,158-check
blitter DMA fixture; no behavioral regression reported.

R10 early source-only SPL isolation: `test_prepare_atlas_r10_spl_isolation.py`
9 groups (exact five source pins/constrained config, no overwrite);
`test_atlas_r10_spl_objects.py` exact pinned R9 compile vectors,
three separate ARM objects compiled and disassembled. SDMMC-only
release selector 0x116; handoff mask 0x1000001f, no PL330
release, both DMA-interface checks. No image linked or board touched.

R10 bounded final MMC quiesce: `test_atlas_r10_mmc_quiesce.py`
54 groups x86 and emulated Cortex-A9, identical output
82566cd0641f6973f5438f7b91b1e13d3bd0b4abc0593757bf0798633c1462fe;
8 compiling unsafe mutations rejected. Original 72-group
master classifier also PASS. Simulated callbacks, file-only.

R10 final MMC U-Boot object check: three real ARM relocatable
objects compile and disassemble; five read barriers, one
conditional store instruction, only prescribed CTRL/BMOD
addresses/enable masks. Existing CONFIG_SHA256 warning.
54/72-group host and A9 policies PASS unchanged.

R10 final boot reset `test_atlas_r10_final_reset.py` 55
groups each x86/Cortex-A9 (equal output SHA
3f28a8e7e42dacb98680a047c804192119754b7c6bc68350615cd89327cf0b34),
8 compiling mutants. Five true ARM objects in
`test_atlas_r10_mmc_uboot_objects.py` with verified reset
effect disassembly, 5 barriers, single peripheral register
store exclusively setting SDMMC bit 22; file-only.

R10 actual linked kernel/bootloader and offline disk verified:
zImage 8,687,568 bytes, SFP 462,053 bytes and exact 70,254,592
byte image; FAT/fsck/readback and six structural mutations.
New UART parser passes synthetic enabled/disabled fixtures and
9 corruptions; actual physical DE10-Nano transcript 32,421
bytes independently replayed with zero issues. Six final
reset samples, two paired kernel reset observations, three
GP flags 0x6fb, 47 GP bridge snapshots. No bridge release or
provider admission. See sanitized R10 observation JSON.

R11 DTB inventory PASS, six mutated trees refused. Pinned
Kconfig olddefconfig and complete resolved configuration
PASS; 73 enabled/removed configurations rejected. Exact R10
config fails, R11 single-core/perf-off remains file-only.

R11 actual linked ARM zImage PASS, 7,371,736 bytes; exact five
official MPU reset fields independently confirmed, R10 source
unchanged. No secondary boot or hardware-breakpoint registration
symbol and no observer-to-LW call. Exact R9 fitted map/assembly
archive checks and four mutated maps PASS. No hardware operation.

R11 actual SPL/U-Boot and regular-file SD candidate PASS;
CPU1 paired checks, pinned kernel/DTB, SD shutdown unchanged,
no boot shell/bridge release. 70,254,592 byte image, FAT fsck
exit 0 and six mutations. Synthetic UART R11 parser eight
corruptions refused; no physical-origin claim.

R11 combined ETR preflight PASS offline: 443 equivalent x86/A9
pure cases and eight compiled mutants, 11 log corruptions.
Actual 7,372,944 byte zImage, exact ETR 4 KiB mapping/eight
read offsets and no mapped-address stores; 462,165 byte SPL/
U-Boot; 70,254,592 byte image, fsck/readback/six mutations.
No physical hardware or bridge access.

R11 actual physical 36,067 byte UART capture passed independent
parser (12 synthetic corruptions), CPU1 reset=2 at every
witness, ETR status=0x0c/capture=0, 30 exact extra bridge
reset rows, 47 GP snapshots, 3 held-profile flags=0x6fb.
No bridge release, no provider or RC1 qualification.

R12 offline PASS: 16,415 aperture checks, 303,700 short-description
walk cases, 299 receipt cases, 89 independent authority cases,
and 27 compiling mutations rejected; native and Cortex-A9 outputs
equal. Actual ARM mapping hooks, walk, receipt/control adapter and
fixture kernel linked; actual pinned SPL/U-Boot linked and checked
for exact scope/launch ordering. Final hashes and sizes in
Spec/atlas_r12_lw_control_v1.md. Existing 795 LW and 104 GP epoch
groups also passed both architectures; twelve further mutations
rejected. Fixture is NOT-FOR-BOOT, no physical authorization.

Atlas BASIC batch crosscompiler 0.3 multiplication PASS. Ten
host tests (including 256 seeded word cases); five previously
accepted SDK batch sources byte-identical. Actual guest and
CPU RTL 231 cases each; 1,777,485 retired RTL instructions.
Separate 16-case RTL cycle report reproduced byte-identically
(418,995 instructions), with six multiplication profiles.
Existing OS SDK, APP, APP case/compare/concat/conversion/MOD/
slices/strings, control flow, numeric print, graphics API and
Jack regressions passed. Existing ROM and interpreter unchanged.

BASIC batch 0.4 PASS: 13 host groups, 256 seeded dynamic-left/literal
right comparisons and 256 fully dynamic checks, branch-target and
CLI switch tests. Actual native guest/RTL 231 cases; optimized RTL
1,506,455 retired instructions. Baseline 0.3 cycle report unchanged;
paired 22-case RTL report independently replayed with 565,451
retirements, all six pairs lower CPU/VM counts and identical outputs.
No physical performance claim.

BASIC batch 0.5 PASS: 18 host groups, 276 signed quotient/remainder
result tests, contextual MOD and conditional EXIT, capacity and
transaction faults. Six previously accepted SDK batch sources
byte-identical. Native guest/CPU RTL 244 cases, 3,301,223
retirements, 19-case division profile 1,676,831 retirements.
APP MOD parity (97 valid/4 invalid, 198 native events), APP compiler,
SDK, control flow, numeric print, graphics, Jack passed;
0.4 paired multiplication ledger byte-identical.

BASIC batch 0.6 PASS: 21 host groups, 128 signed small-range
reference cases; nested capacity, overflow boundaries, exact
frozen values, arithmetic/print slot separation and zero-step
atomic faults. Actual guest/CPU RTL 261 cases, 4,377,375
retirements; independent 25-case FOR profile 1,062,958 retirements.
0.5 division profile byte-identical.

BASIC compiler 0.6 PC kit: deterministic archive
69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad,
84 original SDK32 entries preserved and 7 ATX2 additions,
manifest/overwrite checks passed. Actual Chrome offline guest
test repeated twice (second via exact stored test runner):
all seven examples plus CLI-compiled WELT.BAS PASS, original
and copy immutable, no page errors, external requests or
unmodeled accesses. See Spec/atlas_basic_compiler06_testkit_v1.md.

R12 UART parser offline PASS: synthetic minimum 197 observations
and valid extra poll groups, exact bridge scopes 7/5/7 and ETR
guard row counts, 19 corruptions plus invalid poll count rejected.
R10 nine, R11 CPU1 eight, and R11 ETR twelve existing synthetic
corruption checks still pass; actual R10/R11 captures still pass.
No physical R12 run or permission.

R12 supervised candidate offline PASS: nine source substitutions,
five exact LZ4 payload/ELF mutations and 45 image receipt corruptions
refused; earlier fixture U-Boot manifest unchanged. Actual linked
candidate ARM zImage/SFP and regular-file image exact pins in
Spec/atlas_r12_lw_control_v1.md; six structural mutations refused.
No operator qualification, physical boot or hardware access.

Classic ATC1 C loader PASS: x86 UBSan and Cortex-A9 emulation
output identical (SHA 81a5f90f9679ec6681833893f2eb7f314eff8ccc893f07e677c168e4ca558c94),
synthetic/exact Hack images, 65,539/65,540 command paths,
17 faults, 10 compiling mutants rejected. Initial input/ownership,
held old counts, exhausted epoch and running-state refusal tested.
No actual device access.

Classic ATC1 C host -> real RTL/ROM/Hack CPU PASS:
65,540 submits/ACKs, 524,322 observations, 428,148 RTL clocks,
13 actual retires. Actual mode and pin losses each after 33
commands and pending RUN lease loss before ACK rejected;
zero CPU retirements on all three. Fixture uses exact old Hack
ROM SHA and simulated typed connection, no physical access.

Optional mode-bound transport: 1,081,449 assertions and 180,240
commands; all eight Native pages, seven compiling gate mutations
rejected. Shared direct and optional board Classic actual C/RTL:
65,540 requests/ACKs, 524,322 snapshots, 428,148 RTL clocks,
13 original retires, four actual lease/mode/pin fault cases with
zero retires. Optional Native ATB2 board path: 720,986 assertions,
180,228 real commands, checked held hash and RUN, real instruction
fetch, manager/owner grants, full register masking and readiness
loss. Same-clock simulation only, no Fitter/resource or physical
board claim.
Board adversarial mutations cover fabricated fresh lease on board-ready
restoration, removal of both Native read fences and prior owner
identity leaking into Classic.
Classic board C/RTL stale-counter mutation also rejected during the
mode-loss half-cycle before synchronous store drain.

BASIC batch 0.7 host 23 unit groups, four compiling array mutations
rejected; prior scalar bytecode and 0.6 ZIP SHA match. Independent
guest and actual RTL 279 scenarios; 5,961,145 CPU RTL retirements.
Array cycle ledger: ten successful programs, verified fixed output
and exact cycles; ARRAY.BAS 489,458 RTL CPU clocks, 3,311 VM steps.
No physical timings or new guest opcode.

BASIC 0.7 kit: identical independent ZIP builds, altered base and
overwrite refused, 91 prior entries unchanged, two additions.
Exact packaged JS native core tests verified nine compiled examples,
fresh 248-instruction WELT.BAS array program, safe transaction fault
recovery, original and copied disks immutable; 29,401,239 CPU steps.
No browser DOM/hardware claim. See Spec/atlas_basic_compiler07_testkit_v1.md.

DOS2aj3j composite internal journal guard: exact x86 UBSan/A9
host callback oracle, eight compiling mutations refused. Actual
generic Cortex-A9 VM two synthetic 128-GB-class cards with 8 GiB
p3 ext4; wrong card/mount/sequence, owned descriptor, pre/post
MBR and journal-mode loss; exact sticky fence and redacted status.
Both boot prefixes match, both ext4 filesystems clean and only one
retained record SHA 8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb.
No host/target device access.
Both actual VM mutations (ignore ongoing layout; ignore current
internal scope) rejected after valid admission.
Existing canonical SD layout (512 byte mutations, 36 identity/geometry
cases, five compiling mutations), actual live SD layout VM and prior
independent internal-journal VM regressions all passed.

DOS2aj3k: CID grammar 513 accepted / 7,968 byte/length refusals,
exact x86/A9 paired SHA 366e595eeafebf25a66e77b2e218dd74bb510b085a20e0c39df813aded90e25e;
five parser mutants rejected. Actual generic ARM SDHC two VM
runs (canonical/changed MBR), equal virtio raw layout refused
as non-MMC; actual CID and p3/p4 identities, 16 wrong CID bytes
and sequence/device refusals, input regular files unchanged.
Three actual VM weakening mutants rejected. No real board.

DOS2aj3l optional CID-scoped journal: x86/A9 paired SHA
bc7dab9e016ca3a19c7581deb4463665c1151633f4ef3a4a58da4873700bf9bd;
nine compiling host mutants rejected. Actual generic Linux MMCI
SDHC 16 GiB and identical virtio disks, real ext4 p3 scope, wrong
CID and non-MMC mount refusal, MBR and permission loss sticky,
both p3 filesystems clean, one retained record at prior exact
SHA. Three actual card-VM guard mutants rejected; earlier
128-GB-class virtual generic regression passes. No target.

DOS2aj3m future SD receipt pure source: 232 altered structure/
length refusals plus state/identity and replay failures; exact
x86/A9 SHA af3f7f451db8296c6945d7005b1a7cf700b343b91d5d502c59fb5449ea47eea9,
eight compiling mutants refused, freestanding Cortex-A9 object
with no unresolved symbols. No actual firmware integration or
permission.

DOS2aj3n receipt composition: prior exact x86/A9 host oracle with
receipt mismatch/size/drift cases, 10 compiling mutants refused.
Actual generic ARM SDHC synthetic receipt + ext4 p3 status, wrong
challenge and capacity denied; both virtual boot prefixes restored
and p3 ext4 clean, exactly one retained record. Four actual VM
weakening mutants rejected; generic 128GB-class regression passes.
No actual bootloader receipt, hardware or media authority.

Sheet 0.1: 51 native functional events (34,136,851 instructions)
and 46 overflow/dependency events (39,496,163). Real four-state
RTL verifies seven images/90 events/35,609,216 retires and the
additional overflow case (46 events/39,592,659 retires).
Synchronous banked CPU/bridge/window: 22 focused Sheet events,
31,822,603 clocks, 15,837,726 retires, 5,487 external reads and
9,368 writes. Actual packaged JS core: 45,035,642 CPU steps;
native GUI value pixels verified, immutable disk/no unmodeled
accesses. Five compiling bounds/shared-draw weaknesses refused;
12 previous app images and earlier kits remain byte-identical.
No real browser or FPGA claim.

SheetX1: actual native ATX3 active state with signed formula,
cycle, stale-cache exclusion and recovery; 3,000 seeded graph
models matched fixed-point oracle. All binary prefix truncations,
reserved fields, invalid image/layout/cache/flags/refs refused.
Independent ZIP/XML inspection checks stored mimetype, manifest,
all nine ODS values and formulas across row boundaries. Official
schema and actual office open remain untested.

SheetX2: real native snapshot -> existing durable C FWR storage
in regular-file fixtures; 3 committed files, duplicate commit
idempotent, exact generation contents/receipt and prior retained,
existing name and blocked sector refused without mutation. No
guest file-save API, physical media or actual office test.

SheetX3: bounded core ODS import; 200 seeded exact model roundtrips,
deflated XML, valid lexical formula prefix alias and pretty-print
accepted. Invalid scope/namespace, CRC/deflate, archive count/
duplicate/trailing data, malformed/oversize XML and unsupported
cell/formula/cache refused. No general office or guest claim.

SheetX4: exact ODS model and cyclic ASH1 reconstructed from fresh
native guest (54/17 keys, 44,718,118/11,760,356 instructions).
Banked synchronous RTL cyclic: 18 events, 25,121,606 clocks,
12,508,790 retires, 3,398 reads and 7,044 writes. Combined
four-state test reached host 300-second timeout; 600-second
stage-only rerun passed: 2 images, 74 events, 56,671,412 retires.
No physical timing claim.

AtlasDB 0.1/DBX1: native 1,016-instruction ATX3 image, 62 actual
functional events and 5,373,332 instructions; independent
four-state RTL 62 events/5,467,371 retires, synchronous banked
62 events/12,061,144 clocks/5,909,182 retires, 9,869 external
reads and 14,617 writes. Exact immutable kit JS runtime
16,313,461 CPU steps with committed native front surface,
TEXT/GUI mouse and join results. 1,000 model roundtrips and
independent filtered joins; 3 file commits through real C
journal fixture, prior retained, invalid foreign key refused.
No guest save/open, general SQL, ODB, physical or DOM claim.

BASIC App 0.12 formatter modes: 180 native compact-vs-default
events, aggregate image 42,840 -> 32,520 bytes / 16,980,025 ->
20,352,237 native instructions. 84 fast-vs-default events,
19,992 -> 19,656 bytes / 5,719,995 -> 5,355,898 instructions.
Actual application pairs retain frame/user state; Sheet
10,696,907 -> 10,216,509 fast; DB 1,528,890 -> 1,472,304
fast. Compact 3,744 bytes from 4,088, fast 4,064 bytes.
All three formatters roll back insufficient STR$ destination.
Six executing weakened variants rejected. Old kit/default
byte preservation and 23 batch tests pass.
Independent four-state CPU RTL: compact/default 12 images/36
events/6,780,278 retires; fast/default 12 images/36 events/
5,989,352 retires including loader/trampolines.

DB0.2 final image: native CRUD 62 events/7,024,188 instructions,
query 46 events/5,513,502. Independent four-state 108 events/
12,725,412 retires; banked query 46 events/12,177,095 clocks/
5,996,835 retires, 7,510 reads and 10,990 writes. Exact native
JS package 14,118,869 CPU steps, NO MATCH and joined values
visible on actual committed front surface, disk unchanged.
DB2 snapshot and DB1 regression CSV model verified.

AppStateC1: host and ARMv7 Cortex-A9 QEMU actual C results
identical to Python oracle in 2,391 native/synthetic state
cases (921 valid canonical outputs, 1,470 refused; zero output
on errors). Six compiling C weakening variants rejected:
executable, literal pool, formula status/cache, missing
parent and absent-child preservation. No actual HPS I/O.

AppStateC2: three actual native source snapshots sealed via
existing real C owner/receipt lifetime and journaled FWR
regular-file storage, prior retained. Stale scope rejected
even malformed input, immutable captures and ticket/busy
handling; codec/append/alloc/seal failure injection on host
and ARM QEMU, four compiling admission/cleanup mutants
rejected. Existing 16,450 capture checks/4 MiB and FWR pass.

OfficeStateN1: 6,180 actual native loader/identity cases across
three pinned profiles (all single low-bit word mutations,
selected high bits, split/tail/wrong code/revoke). Two compiling
identity reduction mutants caught. Exact projection RTL
50 unmodified event retirements, 13 captures/6,656 checked words,
seven compiling projection weakenings rejected; coherent owner/
bank/version and code drift, busy and backend read fault.
Actual RTL dump -> typed C capture -> durable file x86/ARM
fixture, exact 33 response frames and original generation
retained. No production gate or board timing claim; per-app
proof too large for available overlay budget.

OfficeIngest1: three actual native RTL code/state streams; 42 ordered
irregular chunks. Wrong offset/replay, incomplete seal, altered code or
state, and changed owner/boot/lease/generation are rejected. Six compiling
receiver weakenings rejected. Host/Cortex-A9 QEMU/Python output byte
identical; streamed native fixtures through the existing real C durable
regular-file store yield matching 33 wire frames and image SHA256
e72f9b23fdaf36f17ea092c0ab6b173f6266e842a664bcc3cd8512afefa8cfab.
No production sender, device, media, MMIO or board claim.

OfficeSliceN1: synchronous CPU RTL, actual split loader, 62 fixed
slice cases including boundaries and signed/out-of-range requests,
9,427 sequential bounded reads. Poisoned discard/tail, short chunk
zeroing, six additional busy/withdrawn-loader cases. Each isolated
copy routine 128 words. Fixture supplies frozen state; no full sender.

OfficeSenderN1: real CPU RTL split loader, fixture frozen projected
state, 321 sender operations (107/profile), 12,492 sequential
bounded reads. Busy/invalid ACK, duplicate ACK/session, fixed
scope, stale context, mid-copy freeze withdrawal, abort and sticky
revocation checked. Four compiling sender mutants rejected.
27 actual staged chunks -> C receiver -> durable file fixture,
exact x86/ARM QEMU 33 response frames; same image SHA
e72f9b23fdaf36f17ea092c0ab6b173f6266e842a664bcc3cd8512afefa8cfab.
No actual native scheduler freeze or physical board/transport.

OfficeFreezeN1: 35 ordinary real CPU/bridge/window events (7/14/14),
exact +4 guard retirements. Six cold projections, 3,072 checked
words, 54 complete actual stream chunks, 6 frozen loader and 6
event denials, 6 active-thaw denials, three real delayed state
read fault fail-stops. Stale marker/active phase/shape/metadata
refused; six compiling weaknesses rejected. Three final actual
streams -> C durable x86/ARM fixture, exact 33 frames, unchanged
expected image SHA e72f9b23fdaf36f17ea092c0ab6b173f6266e842a664bcc3cd8512afefa8cfab.
Exact protected GUI build pin unchanged. 1,243 isolated routine
words/profile; gate/relocation/conflicting RAM and physical
qualification outstanding.

OfficeSharedN1: shared unpadded ROM SHA256
7d2bd4cff1492c4e2ff561860d910ec790922d615d32d4982abd60c0dbbaa0ce,
1,381 shared routine words plus 60 loader classifier words.
35 actual ordinary events exact +4 guard retires, six full streams,
six active shape-drift revoke/restart and three delayed state read
faults. Two compiling shared gate mutants rejected. Final three
actual streams repeated exact 33 C durable host/ARM wire responses.

Typed restore codec: 2,730 canonical/malformed file and image cases
on host/ARM/Python; 1,224 canonical candidate states, 1,506 refused,
all valid re-encode exactly, all errors zero output except status.
Four compiling import mutants rejected. Existing export 2,391 cases
(921 accepted) exact host/ARM match. No actual native OPEN publication.

OfficeRestoreN1: three actual C candidates, 27 CPU/bridge/window
events (9/profile), six same-mode TEXT/GUI imports with exact
independent frame/state and unchanged canonical model, six
invalid-length/dirty-scratch refusals, three delayed inactive
state write fault fail-stops. Active pair remains protected.
Actual ordinary START/KEY cycle counts unchanged; MODE +6
retirements. Three compiling restore mutants rejected. Isolated
172-word entry/profile + six-word MODE guard; no production
allocation or user-facing OPEN operation.

OfficeRoundTripN1: 27 actual native CPU/bridge/window import
events; 6 same-mode restores followed by 6 complete native
committed-bank streams / 54 chunks byte exact. Two directions
of stage mutual exclusion tested, two compiling mutants refused.
6 invalid restore requests and 3 actual inactive state write
faults fail closed, ordinary START/KEY +4 and MODE +10
retirements versus original. Actual final three streams feed
durable x86/ARM C fixture, 33 exact replies, same image SHA
e72f9b23fdaf36f17ea092c0ab6b173f6266e842a664bcc3cd8512afefa8cfab.
One unpadded ROM SHA
82a77352527d6a0c244c0c458668988bb2eb807c4caacc42bd39e7d50df54709.
3,989 isolated linked words, office span 1,641. No production
RAM/ROM allocation, actual UI command or physical I/O.

OfficeWire2/Route2: 963 ADC1-v2 wire exchanges from actual native
round-trip streams, eight compiling wire weakenings rejected.
Exact host/Cortex-A9-QEMU/Python 30 replies/3 typed results SHA
45ca8249398e1652663adf52ebf1e37b6d34aad147facc60d9af6c4ad1a04d89.
Real synchronous RTL AFSB + C supervisor regular-file durable
fixture 93 results, three exact Office saves, rebind/replace,
persistent sector IO known unchanged, wrong/no job, ordinary AFW
blocked, lost release revoked, UNKNOWN retained through recovery
and no replay; seven compiling route mutations caught. Independent
native witness provider is a synthetic fixture; no actual device.

OfficeNativeWireN1: actual native assembler sends 564-byte ADC1-v2
and receives 124-byte ADR1 replies through CPU/AFSB guest frontend
RTL. Three source profiles with independent expected frames, corrupted
CRC, semantic offset/digest errors and nonzero scrub injection.
Witness monitor observes exact retired source/owner/phase/ACK and
768 zero reads, distinct draining/delivered states. Live C supervisor
and durable regular-file store: no save before native delivered
return, exact successful Sheet and both Database payloads (three
10-frame live transfers, 3,440 word checks and 23 witness reads each;
6,644,165 / 6,649,664 / 6,669,478 modeled clocks respectively).
Corrupt reply and witness loss preserve prior file generation. Two
compiling native weakenings (offset and release digest) are caught.
When native scrub readback is removed, the independent retired
witness still blocks release and the injected nonzero stage case
fails closed (9 frames, no release).
Full 32K-word fixture SHA256
2f3733ef752476bbf0e7b92968ba29b0ac7b518e7ad0814a10ba3a8207920e7a. No physical trust root, common
ROM allocation, or actual media; modeled cycles exclude real HPS
computation and arbitrary I/O delay.

OfficeNativeCompactN1: same 30 actual live request/reply frames,
10,320 exact word checks, 69 independently observed witnesses and
three durable typed results; modeled clocks 6,638,533 / 6,644,032 /
6,663,846 (each 5,632 fewer). Nonzero scrub injection blocks release
(9 frames, 6,030,264 clocks, 3,436 checks). Stage 512 words instead
of 768, exact fixed transport unchanged. The pinned GUI inventory
reports numeric references/obvious writes; not an actual lifetime
or production allocation proof.

OfficeLinkN1: full exact protected GUI image SHA256
abb0e864761b57bd3c5ab82f65b7416ada54a15fe7b7846153810e1a31f206e3.
Three native TEXT and three GUI cold SAVE profiles from actual linked
OS/ATX3 events and native GUI sector reads, actual synchronous AFSB
RTL and C supervisor/durable store. 30 exact frames per mode, 23
model witness calls per successful save. Same-owner versions 1/2 and
actual owner revoke/relaunch owner9/version1 succeed. Predecessor
normal event counts and banks exactly match; GUI surface unchanged.
Sixteen adverse entry contexts and unsupported Writer profile deny
before touching stage; two compiling guard weakenings caught. Real
reply CRC corruption fences after second frame, prior store unchanged.
No physical ROM/hardware access, model witness is not the RTL proof.

OfficeLinkRTL/AOW2: exact whole protected GUI ROM
abb0e864761b57bd3c5ab82f65b7416ada54a15fe7b7846153810e1a31f206e3
loaded/read back through actual overlay RTL, actual linked gate and
bank/selector return, C provider through actual dual-clock AOW2.
Three successful 10-frame tests (10,320 wire checks, 49,062 scrub and
non-stage RAM checks, 69 independent coherent queries); DB TEXT
6,648,083 modeled clocks, Sheet GUI 6,647,056, DB2 GUI 6,659,601.
50 actual precise timer IRQ accept/return pairs each GUI case.
Compared to direct CPU-domain observation, each coherent query set
adds 3,801 modeled clocks. Corrupt reply and witness read loss abort
and retain previous generation (4 and 3 queries respectively).
Three unrelated CDC ratios × 672 directed checks = 2,016; actual
C provider/window 78 observations including 30 fault classes, no
retry, three compiling C weakenings (epoch, torn read, poisoned retry)
and one compiling CDC epoch weakening caught. Cortex-A9 QEMU/host/
independent Python decode agree on 48 exact AOW2 observations (27 valid,
21 refused), SHA256 03fac7a8bd689b5f8ab0499e0de2322be1cbaeba61d4e34823955f69bd550faf.
Not actual target execution. Linked RTL wrong independent profile is
refused before any AFSB request or durable write. Managed actual-window
lifetime tests preserve nonces across 3 leases and reject stale boot,
lease/epoch, live grant, reset drift and nonfresh creation. No board
or physical address/CDC timing report; prior RAM and independent
owner/ROM/reset authority are explicit fixtures.
Final full managed repeat passes: the same actual loaded ROM and
CPU complete two captures, version/epoch 1/1 and 2/2, with exact
terminal ACK and joint drain. 20 actual request/reply exchanges,
46 monotonic coherent queries, 13,296,528 total modeled clocks.
Identical replacement is a successful no-op: the first filesystem
generation remains unchanged, as expected; no redundant sector write.

### OfficeOpenWire1 (host inverse direction, 2027-01-02)

- Exact three canonical Office projections from prior CPU/RTL SAVE tests:
  666 ADC1-v3 wire exchanges; 198 rejected frames; independent witness
  drift, invalid CRC, replay, staged cancellation and terminal state tested.
- 58 actual synchronous AFSB RTL frames through the compiled C supervisor
  and guarded dedicated regular-image store. Six read-only OPEN jobs
  (two on each profile and independently rebound leases), exact payload,
  unchanged volume and generation; real mailbox ACK required.
- Missing/malformed files, unguarded store, wrong job version, wrong
  wire version, guest AFW, lost reply, absent job, lost source guard and
  incorrect native delivery rejected. Native commit/scrub/bank witness is
  modeled at this level, not a CPU or physical-board acceptance test.

### OfficeOpenN1 (2027-01-02, offline)

- Full exact 90,112-word protected ROM SHA256
  `07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a`.
  Common 24,405/24,576; page2 6,907/8,192. The six Text/GUI profiles
  completed 36 actual synchronous RTL AFSB frames and 90 host-model
  observations with the C guarded read route; exact state/frame, original
  bank contents and filesystem generation preserved. Three GUI redraws
  changed raster output through the ordinary scheduler without TEXT
  fallback. Full overlay scope observations here remain modeled.
- 18 gate context/exhaustion/direct-entry refusals left stage and
  published banks untouched. Previous native DB SAVE on the exact new
  ROM retained 3,326,061 native instructions, 23 observations and
  3,223,341 ordinary-event instructions in the regression sequence.
- x86, Cortex-A9 (QEMU) and independent Python match 18 exact ADC1-v3
  replies plus three typed delivery results, SHA256
  `479936ace5c337537c09dbf7de55e15265862231d68a0c9bf6a99de997a8d013`.
- The independent isolated RTL retired witness was exercised on native
  receive/commit/ACK/import paths in the synchronous CPU and AFSB.
  The owner and profile drift cases each denied after one actual frame
  and required outer withdrawal; no external bank access.
- Same full linked ROM repeated the GUI sheet opening with native
  versions 1 and 2 (separate guarded fixture binds); 12 AFSB frames,
  30 observations, 5,171,524 native instructions. Both normal redraws
  completed, no TEXT fallback.
- The first isolated sheet pair with the final owner/profile witness:
  10,424,731 modeled clocks; 5,206,265 retired instructions; 37,222
  checks. The earlier DB02 pair with the same receive checks before
  adding the explicit owner latch: 8,414,978 clocks and 37,222 checks.
  Final DB01 fault-suite and DB02 owner-latch reruns then passed.
  DB01: eight cases, 36 frames, 24,248,572 modeled clocks, 96,352 checks.
  DB02: two cases, 12 frames, 8,414,978 modeled clocks, 37,222 checks.
  Including owner/profile drift, 14 isolated native cases and 62 frames,
  44,128,587 modeled clocks, 188,814 checks. Faults covered bad reply
  CRC, offset/count/commit CRC, corrupt staged data with valid reply CRC,
  and a post-publication scrub verification fault correctly classified
  uncertain. Outer withdrawal proves idle-or-fenced, unarmed and empty.

### AOW3 offline Office OPEN
- Real overlay, full load/readback, CPU, AFSB, C route and independent
  bank/retirement witness. Sheet TEXT: 5,116,468 clocks, 40,682 bank/scrub
  checks; DB1 GUI repeat: 8,321,981 clocks, 63 IRQ returns and 30 queries
  across two jobs; DB2 GUI: 4,209,806 clocks, 40,663 checks, 32 IRQ returns.
  Each success transfers 2,064 AFSB words, 15 coherent queries; disk unchanged.
  The second managed cold entry uses a scheduler-completion fixture.
- CDC 2,079 checks over three clock ratios; actual window/C 88 observations,
  35 fault classes; 49 Cortex-A9/x86/Python parity vectors; managed three
  lease/epoch observations; separate route six jobs/58 RTL frames.
- Faults: bad CRC and witness loss fail closed; possible post-commit loss
  reports uncertain native delivery without disk mutation. No board test.

### OfficeIntent1
Three real full-overlay GUI scheduler tests, 106,797 checks each
(320,391 total), 839,874 modeled clocks combined. Unit scope 38 negative
and positive checks; native text and GUI model checks confirm unchanged
ordinary cycles, ten context refusals per profile, no app data/mode
change or external file access. New ROM identity deliberately distinct
from AOW3; no board test.

### AOI1 independent read-only HPS observation
- 540 CDC checks across three clock ratios; stop/reset/drain, context
  mismatch, source withdrawal, replay and held-sample checks.
- 70 C/actual window observations, 22 fault classes, eight malformed
  bus sequences; 35 exact Python/x86/Cortex-A9 QEMU vectors.
- Actual keyboard+ROM+scope+CDC tests: 3 x 106,834 checks; additional
  end-to-end real input/ROM/retired scope/window/C tests: 3 x 106,641
  checks. No file access; protected app RAM unchanged. Independent app
  identity and generation are fixtures; no hardware test.

### OfficeSelection1
43 guarded catalog/selection checks (empty/full 256 entries, stale mount
and generation, blocked read, wrong name, overwrite, cancellation and
replay). Existing native store 12 tests and parser 6 valid/102 rejected
pass. Real complete ROM + keyboard + retired source + independent
AOI1/window/C + guarded AtlasFS catalog + trusted choice: all three
profiles 107,057 checks each, 321,171 total; immutable on-disk image.
The human-choice/admission sources are explicitly test fixtures.

### OfficeDialog1
196 guarded pager cases, 151 exact byte-vector matches; 97 Python/x86/
Cortex-A9 QEMU page matches (portable pinned-FD guard fixture, not target
mount authority). Native validator 1,823 cases, 2,297,217 retires;
full synchronous protected overlay actual validator 36 cases,
702,465 checks, 70,460 retires, 411,373 clocks. Actual complete-ROM
functional native visual file chooser with real C guarded page and
independent RGB332 oracle for sheet/DB1/DB2, held keyboard, selection,
empty, SAVE cancel, malformed/unowned/owner-loss and closing-loss cases.
Exact app restoration, unchanged bank/data and no TEXT fallback.
Distinct experimental ROM, page0 8,191/8,192; no actual device or job.

### OfficeDialogChoice1
35 RTL scope checks; seven actual protected-ROM functional retirement
traces, 4,949 scope-visible events, 4,033 checks, five decisions
(one revoked while closing, four surviving). Four resulting vectors
replayed with exact issued-page SHA-256 through actual guarded catalog
C binder; 64 tests, no disk mutation. Actual SAVE row Enter refuses
overwrite. Cortex-A9 cross compile clean, no hardware test.

### ADP1 protected catalog page (2027-01-02)
Icarus stage 10,291 checks / 1,063 transactions / 7,911 cycles; CDC three
ratios 25,014 checks / 2,529 exchanges; C + real RTL window/CDC/stage RAM
59 checks, 13 fault classes and seven malformed sequences, including exact
readback, immutable source, context loss, scrub and new serial/ticket.
Source-only simulation, no timing or native capture proof.

### ADPC1 native capture (2027-01-02)
Native full ROM/stage/CPU: nine cases, 246,285 checks. C/dual-clock register
window/stage/actual CPU/GUI parser: 13 cases / 1,395,821 checks at 7:5,
3:11, 11:3. All 90,112 ROM words read back per test; all 104 words moved,
read back, and compared in every good case. Independent scope 618 checks.
Host and Cortex-A9 QEMU callbacks identical for full capture (4,209 each,
108,303 RTL checks each) and an ambiguously lost ACK (146 each, 106,908
checks each, no native copy/publish). No actual GUI presentation in this
co-simulation; it stops at the native DRAW entry. Exact ROM pin 887d70af...

### ADM1 admission scope
440 unit checks; seven real functional OfficeDialog1 trace replays,
4,508 events and 3,498 jointly wired choice/admission checks.
ADPC1 normal trace scope alone passes (1,018 events/676 checks), but
the full renderer's close/restore pixel assertion fails (90,077 pixels
differ). Old OfficeDialog1 profile passes unchanged; restoring original
gate locations in an isolated experiment did not cure the new failure.

### ADPC1 renderer oracle correction
RED: before opening, assertion failed: framebuffer oracle overwritten.
GREEN: separate ROM-word references and 409,920-byte original pixel
snapshot; exact original framebuffer restored in all successful cases
on existing ROM 887d70af...; eight renderer cases pass, 5,526 actual
events / 4,174 joint scope checks. Firmware unchanged.

### ADPH1 ordinary GUI key admission
Exact ROM 8630e6b6...; 6 native functional scheduler vectors, 48 compact
context/text/selector checks, printable cycles invariant. Joined real
intent/hot scope replay 158 events/116 checks, 107 unit checks. Actual
C AOI1 + C ADP1 + independent CPU/clock domains/actual overlay and GUI
parser: ten cases 1,073,771 RTL checks, three ratios, with stage scrub
after ambiguous/faulted transactions, unrelated RAM invariant. Actual
functional GUI result traces: 2,511 events/1,485 checks, exact cleanup
and display restoration. Host/ARM-QEMU parity 4,250 or 187 callbacks;
old C APIs regression 70 + 59 checks. Test profile only, no board.
ADPH1 selected-row binding: 65 guarded C checks including three actual
native hot GUI/RTL result vectors (B.ASH OPEN plan, B.ADB SAVE EXISTS,
empty cancel ABORTED), exact reissued page SHA and no filesystem change.
Repeated resolution denied. No file dispatch.
Final host/ARM with explicit fault-stage scrub assertions: full 4,250
callbacks and 108,261 checks each, lost ACK 187 callbacks and 106,492
checks each; exact host/ARM transcript SHA256
403d0392c1f9e76eaa4000c78d35f5cfbdfba6a0f48f992a4f24345e4cd1fe86 /
1ff29e7c937df1317d815d2a2f91f099a51fea1020c3eba92f1f7472a0b3ab01.

### ADR1 lifecycle supervisor
106 unit checks; seven actual render/retirement traces (three ADPH1
ordinary positives, four ADPC1 refusal/revocation) into combined
admission/choice/supervisor: 4,238 events / 7,479 checks. Early or
ambiguous ACK/rearm denied; two synthetic sessions without reset. Stage
release/drain and intent-clear are modeled in this trace replay; actual
physical and integrated repeated lifecycle remain unverified.

### ADR2 repeated actual native dialogs (source-only)
Lifecycle unit checks 2643+97+643=3383; legacy 618+107+440=1165.
ADPC1 CPU capture 9 cases 246285 checks; ADPH1 C/RTL/CPU 10 cases
1073771 checks. Full native CPU and actual C clients, 2 repeated
dialogs per profile, no reset: Calc 7:5 1635398 checks/2118341 retires;
DB 3:11 1619598/1595463; DB2 11:3 1620492/1578619. Total 4875488
checks and 5292423 retires. Exact independent pixel comparisons,
all application/font bank words and native cleanup pass. Actual
CPU revealed pre-scrub protected close-context reads at owner/bank
PCs; narrow read exception rejects wrong PC/value, read after scrub,
epoch mutation and stale context. Functional video MMIO only; no
physical GPU, board or file operation. ROM SHA256
8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02.

### ADR3 guard/binder full consumer fixture
Actual ADR2 chain plus persistent C guarded catalog and choice.
Calc 1635458/2118533, DB 1619642/1595527, DB2 1620588/1579099
(checks/retires). Six independently observed results, three exact
read-only OPEN plans, three EXISTS refusals, six stale replay denials,
unchanged regular image and receipt. 56 legacy binder checks PASS.
Result observation/scheduler hold is a test fixture, not production
CDC; no native job or physical file action.

### AOR1 exact result crossing
3 x 3621=10863 CDC checks, seven compiled mutants rejected;
3 x 87=261 actual C/window cases, optional result closure/drain
supervisor 131 and default 106, unchanged AOI1 540+70 and choice 56.
Host/ARM QEMU identical 762 callback/trace events per architecture,
including lost ACK and denied replay. Full actual native repeated
guarded chain with separate result CDC: Calc 1635560/2118533;
DB 1619798/1595527; DB2 1620682/1579099 (checks/retires).
Total 4876040 checks/5293159 retires. AOR1 client exact 4 nonces per
profile, no reset, native result held after transport ACK, closure
and both drains before independent terminal ACK. Exact ROM unchanged;
functional fixture, no file payload access or physical test.
Legacy ADR2 actual repeat (default option) also passes unchanged
1,635,398 checks/2,118,341 retires at 7:5.

### AOD1 cold receiver and guarded job controller
Exact ADPH1 cold GUI OPEN real synchronous CPU/AFSB/C on all three
profiles: 2064 AFSB words, 40682/40669/40663 bank/scrub checks.
Managed AOW3 actual CDC C two jobs each: 30 queries per profile,
78/63/64 timer IRQs, 10366555/8321981/8417317 modeled clocks.
Bad CRC 688 words/8685 checks, witness loss 626/8685,
postcommit scrub loss 2064/8685, correct uncertainty/fencing.
Old exact pinned GUI cold OPEN 2064 words/40669 checks.
Old and hot C witness each 90 checks, 36 faults, managed lifetime
three monotone queries; explicit cross-pin refusal.
Dispatcher binds real guarded C choice to actual OPEN route:
3 exact jobs, 18 real AFSB frames, 2 non-OPEN refusals and
24 proof/fault/replay cases; 7 compiling mutants rejected.
Legacy actual C route 58 frames passes. Cortex-A9 ARM EABI5
dispatch/route/witness objects compile -Werror; no physical timing.
Native dialog→AOR1→AOD1→actual same-volume guarded C/AFSB split
receiver chain: Calc 1635562/2118533, DB 1619797/1595527, DB2
1620684/1579099 (checks/retires), totals 4876043/5293159. Three
actual selected read-only jobs, 18 AFSB frames, typed payload/CRC,
actual result closure/rearm, three existing SAVE refusals, receipt
and images unchanged. Cold receiver event proof modeled in this
chain; real cold CPU separately tested on exact same ROM.
Legacy AOR1 optional result-CDC DB repeat after fixture extension
also passes unchanged 1,619,798 checks/1,595,527 retires.

### AOD2 same-CPU continuous OPEN
Three exact ADPH1 native CPU/AFSB/AOW3/C paths from real guarded
selection through exact imported banks, scrub, delivery/drain and
ordinary pixel-exact app redraw: 4855043 checks, 10331460 retires,
18 real AFSB frames (6192 words), 45 coherent AOW3 queries.
Calc 7:5: 1666323 checks/4164097 retires.
DB 3:11: 1593510 checks/3086047 retires.
DB2 11:3: 1595210 checks/3081316 retires.
Three further 7:5 development runs passed all 18 frames and native
state/visible redraw. Split DB ordinary two-session regression passes
1620282 checks/1599815 retires and existing SAVE refusal. Exact ROM
pin unchanged. Synthetic cold PC/file grant and functional video bank
model only; no production scheduler/authority/board validation.

### AOL1 source-only exact read-to-entry
245 RTL unit checks and 23 compiling mutants rejected. Exhaustive
131072 range-equivalence comparisons; exact linked ROM
197eceb1003b8452b6b2e5448e1307e031898e050aa6039a44c617448ea17a4b
three actual synchronous CPU runs: 90127/6 inactive, 90127/5 accepted,
90128/6 refused (checks/retires). Exact 90112-word overlay readback
each. Real scheduler branch only; no cold operation, no file write,
no production grant/CDC or physical timing.

### AON1 current result
Calc 7:5 1666333/4164096, DB 3:11 1593524/3086046, DB2 11:3
1595220/3081315 checks/retires. Total 4855077/10331457, 18 actual AFSB
frames, 45 AOW3 queries, no forced cold PC or legacy grant writes,
pixel-exact app redraw. 98 actor checks, 10 compiling mutants;
12 context model checks. Fixed pin C tests AOI1 70, ADP1 59, AOR1
261, AOW3 90, dispatcher 24 fault/replay, 18 frames; old variants
pass, all five new ARM objects compile. Prior exact 3 AOL1 branch
cases and 245 checks/23 mutations unchanged. Old ADPH1 split DB
1620282 checks/1599815 retires including existing SAVE refusal.
Source-only synthetic host offer and functional bank/video model.

### AOF1 selected-job offer crossing
Unit 412/267/716 checks across three ratios (1395 total), nine
compiling mutants. Actual C atomic offer export 3 selected jobs,
18 frames, 24 prior fault/replay cases, 2 terminal non-OPEN cases,
3 added native identity refusals and legacy factory rejection. Old
route passes and ARM object warning-as-error. Final full CPU chain
4855092 checks/10331457 retires, 18 real AFSB frames, 45 AOW3 queries.
Calc 7:5: 1666338/4164096.
DB 3:11: 1593529/3086046.
DB2 11:3: 1595225/3081315.
Wrong owner negative 1191481/794288, no actor/file action, old
app pixel/bank exact. Exact AON1 ROM remains unchanged.

### AOG1 selected offer relative register path
Actual stage window checks 1378/414/3373 at 7:5/3:11/11:3, total
5165, eight compiling mutations fail. Actual C selected job + mocked
relative register fault suite: 11 faults and one additional successful
six-frame job; 24 total actual AFSB frames including prior C regression,
warning-free Cortex-A9 compile. AOF1 unit 1395/9 regression passes.
Exact full native single jobs:
Calc 7:5 1666396 checks/4164096 retires, 16 register reads.
DB 3:11 1593622/3086046, 35 register reads.
DB2 11:3 1595279/3081315, 14 register reads.
Total 4855297/10331457, 42 register writes, 6192 actual AFSB words
and 45 AOW3 queries, pixel-exact redraw. Malformed staged owner
1191505/794047; no GO, no actor or AFSB, revoked terminal, cleared
journal and unchanged application/files. Exact AON1 ROM unchanged;
no physical mapping/programming.

### AOP2 repeated native OPEN without reset
Calc 7:5 2823284/8040574, DB 7:5 2679151/5896641, DB2 11:3
2683841/5889402 cumulative checks/retirements for two imports each.
Total 8186276/19826617, 36 actual AFSB frames/12384 words, 90
continuous witness queries, 93 AOG1 reads/84 writes. Two different
canonical file states from actual projection data; both imported
pairs and exact screens, old bank/font retention, scratch cleanup,
new lease/epoch/version and withdrawal without reset. Exact AON1
ROM unchanged. Three managed lifetime test variants and ARM compile
pass. Old split DB SAVE refusal regression 1620282/1599815; single
AOG1 DB 1593617/3088190. Functional models only; no physical acceptance.

### AST1 / ASV0 SAVE proposal and fixed-token branch fit
83 private actual C guarded proposal checks incl empty catalogs,
all three profiles, new-name collision and explicit overwrite/reject,
11 compiling weakenings caught. Old ordinary row binder 56 checks,
Cortex-A9 object warning-clean; immutable synthetic test media.
ASV0 exact fixture SHA
54e51590e7a22415c9ed33247a0c3ee65501f0b7d75b513b126d832b6f4693ce;
196608 exhaustive comparisons and 540768 actual CPU/overlay checks
in six runs/50 retirements. Normal keyboard path six retires,
OPEN six, SAVE eight, invalid token ten (keyboard only).
Common 24575/24576, page0 8191/8192, all overlay sizes and 67 gates
unchanged. Entry target reached only, no cold gate execution,
new actor permission, physical timing estimate, file write or
ROM release qualification.
