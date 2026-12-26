# Blocker und offene Prüfungen
| ID | Problem | Nächste Aktion |
|---|---|---|
| B01 | TEILGELÖST: Icarus 12.0 lokal lauffähig; Quartus fehlt | Isolierte RTL-Tests fortsetzen; Quartus-Synthese weiterhin offen |
| B02 | TEILGELÖST: Screen-Readback logisch simuliert, KBD-Port RO | Stage A Top weiterhin KBD=0; Eingabe integrieren, Vendor-MLAB und Fit/Timing prüfen; DMA-Kohärenz offen |
| B03 | GELÖST: A-Operand-, Symbol-, ROM- und Variablengrenzen beider Assembler | Gemeinsame CLI-Regression dauerhaft ausführen (TEST_REPORT.md M1b) |
| B04 | Externes 128-MiB-SDRAM-Modell/Schematic/Busbreite fehlen; Lehrbuch inkonsistent | Interface und Modell ohne Pinouts; exaktes Modul und Timing erst vor Hardwarebindung klären |
| B05 | Research-MMIO-Vorschlag kollidiert mit Bankfenster; fehlende kanonische Map | reservierte Bereiche und Wort-/Byte-Einheiten klären, maschinenlesbare gemeinsame Karte |
| B06 | TEILGELÖST: Java-21-Compiler-Modul nutzbar, alle Quellen kompiliert | Maven/JAR und Java-17-Release weiterhin ungetestet |
| B07 | keine physische DE10-Nano-Hardware im Ausführungsrechner | nach Simulation/Synthese bring-up Plan; tatsächliche Validierung durch Sebastian, keine Kauf- oder Flash-Aktion |
| B08 | TEILGELÖST: ROM/CPU-Phasen und Avalon-Loader-Reset simuliert | VGA-Clockdivider uninitialisiert, Board-Reset/CDC und Vendor-Wartezyklen separat verifizieren |

M1e: B08 synchroner ROM-Lesepfad mit CPU und Avalon-Loader logisch getestet. B02 Stage-A-KBD-Top bleibt offen; VGA-Clockdivider/CDC und Vendor-Code nicht geprüft. Nächster Schritt KBD-Pfad und Reset-/Taktgrenzen.
