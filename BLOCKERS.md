# Blocker und offene Prüfungen
| ID | Problem | Nächste Aktion |
|---|---|---|
| B01 | HDL-Simulator und Quartus fehlen | Portablen Simulator rechtmäßig bereitstellen bzw. Umgebung mit iverilog/Verilator und Quartus identifizieren; zunächst unabhängige Host-Referenz |
| B02 | Screen CPU readback fehlt, Stage A Keyboard ist konstant 0 | M1-Regression für Pixel Read/Modify/Write, KBD und Adresse 15; RTL erst mit Tests |
| B03 | GELÖST: A-Operand-, Symbol-, ROM- und Variablengrenzen beider Assembler | Gemeinsame CLI-Regression dauerhaft ausführen (TEST_REPORT.md M1b) |
| B04 | Externes 128-MiB-SDRAM-Modell/Schematic/Busbreite fehlen; Lehrbuch inkonsistent | Interface und Modell ohne Pinouts; exaktes Modul und Timing erst vor Hardwarebindung klären |
| B05 | Research-MMIO-Vorschlag kollidiert mit Bankfenster; fehlende kanonische Map | reservierte Bereiche und Wort-/Byte-Einheiten klären, maschinenlesbare gemeinsame Karte |
| B06 | TEILGELÖST: Java-21-Compiler-Modul nutzbar, alle Quellen kompiliert | Maven/JAR und Java-17-Release weiterhin ungetestet |
| B07 | keine physische DE10-Nano-Hardware im Ausführungsrechner | nach Simulation/Synthese bring-up Plan; tatsächliche Validierung durch Sebastian, keine Kauf- oder Flash-Aktion |
| B08 | unterschiedliche Reset-/Clock-Domain-Konventionen; clk_div uninitialisiert | M1 Reset und ROM-Lese-Timing prüfen; CDC als separate Tests vor Erweiterung |

M1b: B03 durch beidseitigen CLI-Test gelöst, B06 für Java-21-Host-Build entschärft. B01/B02/B08 bleiben offen; nächster unabhängiger Schritt RTL-Vektoren und Simulator.
