# Blocker und offene Prüfungen
| ID | Problem | Nächste Aktion |
|---|---|---|
| B01 | HDL-Simulator und Quartus fehlen | Portablen Simulator rechtmäßig bereitstellen bzw. Umgebung mit iverilog/Verilator und Quartus identifizieren; zunächst unabhängige Host-Referenz |
| B02 | Screen CPU readback fehlt, Stage A Keyboard ist konstant 0 | M1-Regression für Pixel Read/Modify/Write, KBD und Adresse 15; RTL erst mit Tests |
| B03 | @PAD_CONNECTED (0x8000) umgeht Literalbereich; Java ungetestet | Symbol- und Labelgrenzen in beiden Assemblern einheitlich testen und korrigieren; Maskenlade-Sequenz dokumentieren |
| B04 | Externes 128-MiB-SDRAM-Modell/Schematic/Busbreite fehlen; Lehrbuch inkonsistent | Interface und Modell ohne Pinouts; exaktes Modul und Timing erst vor Hardwarebindung klären |
| B05 | Research-MMIO-Vorschlag kollidiert mit Bankfenster; fehlende kanonische Map | reservierte Bereiche und Wort-/Byte-Einheiten klären, maschinenlesbare gemeinsame Karte |
| B06 | Java-Build-Tools fehlen | später JDK/Maven verfügbar machen; keine Java-PASS-Behauptung |
| B07 | keine physische DE10-Nano-Hardware im Ausführungsrechner | nach Simulation/Synthese bring-up Plan; tatsächliche Validierung durch Sebastian, keine Kauf- oder Flash-Aktion |
| B08 | unterschiedliche Reset-/Clock-Domain-Konventionen; clk_div uninitialisiert | M1 Reset und ROM-Lese-Timing prüfen; CDC als separate Tests vor Erweiterung |

M1a: unabhängige Host-Referenz mit Grenztests vorhanden. B01/B02/B03/B06/B08 bleiben offen; Python-Symbolfehler im erneuten Smoke reproduziert, keine RTL- oder Java-PASS-Behauptung. Nächster unabhängiger Schritt B03, danach RTL-Vektoren und Simulator.
