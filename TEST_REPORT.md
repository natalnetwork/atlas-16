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
