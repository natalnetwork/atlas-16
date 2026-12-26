# Atlas-16 Architektur — Baseline, keine Abnahmespezifikation
* Ziel: Terasic DE10-Nano, Cyclone V 5CSEBA6U23I7, 50 MHz Boardtakt, SystemVerilog-2005. Manual Kap. 2 nennt 110K Logikelemente, 5570 Kbit eingebettet, HPS-seitiges DDR3. Externe FPGA-seitige 128 MiB nicht mit HPS DDR3 gleichsetzen.
* Hack: Harvard, 16-Bit Wörter, 15-Bit PC/A-Instruktionsliteral; A-Register 16 Bit. Adressbit 15 am bestehenden mem_addr-Port muss für klassische Hack-Adresssemantik überprüft werden. A-, D-Register und ALU bestehend; keine unangekündigte ISA-Erweiterung.
* Stage A: Hardware/stage_a/hack.qsf TOP_LEVEL_ENTITY hack_top_a; HPS Platform Designer + ROM-Loader; UART-Fallback. Bildschirmfenster mit MLAB, 512×256 bei 1 bpp eingebettet in 640×480; aktuell CPU-seitig write-only, KBD an Null, keine Schalter-Moduswahl. Das ist kein bestätigter vollständiger Hack.
* Erweiterter Entwurf: Hardware/atlas16_top.sv verbindet MMIO-Teilmodule, aber SDRAM-Acknowledges sind Platzhalter und Framebuffer-Schreibsignale nicht vollständig mit einem Lesepfad verbunden. Nicht als funktionsfähiges System deklarieren.
* Boot: HPS kann ROM/SD/Dateitransfer und Eingabe vermitteln; später OS, Writer, Desktop, BASIC auf Hack+ ausführen. HPS unterstützt Druck, PDF-Rendering/Glyphenkonvertierung, nicht versteckte Ausführung der Atlas-Software. ABI versionieren.
* Sichere Hardwaregrenze: keine GPIO-SDRAM Pinbelegung, Spannung, Busbreite oder Timing annehmen. Board-Manual und exaktes Zusatzmodul/Schematic prüfen. Hardware-Abnahme erst nach nachvollziehbarer Quartus-Synthese und sicheren Constraints.

## M1a — klassische Referenzsemantik (Host)
`Tools/hack_ref.py` ist ein instruktionsgenaues Modell unabhängig von FPGA-RTL und Assemblertabellen. 16-Bit-A/D/ALU-Werte, niedrige 15 Bit als Speicheradresse sowie Sprungziel; simultane C-Ziele referenzieren altes A. 15-Bit-PC inkrementiert modulo 32768. A-Literal nur 0–32767; striktes Diagnoseverhalten für ungültige C-Präfixe. Das Modell unterstützt alle 64 ALU-Steuerwörter, nicht nur die dokumentierten Mnemonics. RAM/Screen sind lesbar und schreibbar, KBD nur lesbar. Initialwerte Null sind Testkonvention, keine physische Zusage. `reset_pc()` ist ein Host-Helfer, keine Aussage über Hardwareflanken oder A/D-Reset. Bounded ROM execution besitzt keinen erfundenen HALT-Befehl.

## M1b — Assembler-Vertrag
Keine neuen Opcodes oder MMIO-Adressen. Jeder A-Operand (Literal, Label, Variable, vordefiniertes Symbol) muss 15-Bit-unsigned bleiben; Symbolgrammatik `[A-Za-z_.$:][A-Za-z0-9_.$:]*` und Dezimalliterale aus ASCII-Ziffern. ROM maximal 32768 Instruktionswörter, Label bei 32768 ungültig. Implizite Variablen ausschließlich RAM 16–16383; reservierte Register und Screen/KBD/MMIO bleiben geschützt. Die Erweiterung PAD_CONNECTED bleibt als 16-Bit-Maske definiert, ist aber nicht direkt als A-Operand kodierbar. Legale Befehlsfolge unten (D erhält 0x8000):

```asm
@32767
D=A
D=D+1
```

## M1c — verifizierter CPU-Kern (isolierte RTL-Simulation)
CPU-Portbreite 16 Bit bleibt zur Integration erhalten, Portwert mem_addr = {0,A[14:0]}; ALU und A-Register bleiben 16 Bit. PC/Sprungziel unverändert 15 Bit, Speicherwrite während synchronem Board-Reset unterbunden; vorhandener Board-Reset löscht A/D/PC. Referenzmodell ist instruktionsgenau, kein Flankenmodell; Reset-Sperre wird separat in RTL-Bench geprüft. Nicht mit Reset-PC-Helfer des Hostmodells verwechseln. Der Vektorvergleich ersetzt weder Speicher-/ROM-Testbench noch FPGA-Synthese.

## M1d — Speicherpfad (logische RTL-Simulation)
Stage A erhält zweites Spiegelarray mit identischem CPU-Schreibport: ein unabhängiger Lesepfad für CPU, einer für VGA. Nutzinhalt 16 KiB Screen, physisch im Entwurf zwei Kopien (zusätzlich 131.072 Bits); RAM 32 KiB. Ressourcen- und Timingbeurteilung erst nach Quartus-Fit/Timing, insbesondere MLAB-Adressregister und Read-during-write. `ATLAS_BEHAVIORAL_RAM` ist nur für die logische Simulator-Fixture gedacht, nicht als Ersatz für Vendor-Simulation oder Synthese. Der bestehende erweiterte Decoder besitzt ein CPU-Mono-Screen-Array und meldet Schreibzugriffe wie zuvor; spätere gemeinsame Grafik-/DMA-Speicherung und Kohärenz noch zu entwerfen. Reset sperrt Schreibfreigaben, löscht aber keine RAM-Wörter. KBD-Port liefert Eingabewert unverändert und ist read-only; Stage A Top muss noch aus dem HPS mit Eingabe versorgt werden. Nicht mit fertiger Tastaturhardware verwechseln.

## M1e — synchroner Instruktions-ROM
Bestehender `hack_rom` behält synchronen Leseport. `hack_cpu` hat optional `SYNC_ROM=1`, aktiviert in Stage-A- und erweitertem Top. FETCH-Flanke liest ROM[PC] und hält CPU-Zustand; nach der Flanke ist EXECUTE freigegeben. Nächste Flanke übernimmt geladenes Wort, inkl. Sprung; während FETCH erneut lesen und keine Speicherwrite-Freigabe. PC-Änderung wird erst in folgendem FETCH gelesen. Damit keine unbedingte oder bedingte Branch-Delay-Slot-Instruktion. Reset verwirft anstehenden EXECUTE, sperrt Speicherwrites und setzt Phase/A/D/PC zurück; ROM-Loader-Schreibstrobe wird in beiden Tops zusätzlich in CPU-Reset einbezogen. Instruktionsdurchsatz maximal ein Wort je zwei Boardtakte; Timing/Fit nicht gemessen. Isolierter direkt gespeister CPU-Modus bleibt Standardparameter 0, um Kern- und ALU-Tests unabhängig zu halten. Diese Phasenlogik betrifft den Instruktions-ROM, nicht die bislang nur logisch verifizierten asynchronen MLAB-Datenports.
