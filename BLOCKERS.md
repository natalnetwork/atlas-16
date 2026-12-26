# Blocker und offene Prüfungen
| ID | Problem | Nächste Aktion |
|---|---|---|
| B01 | TEILGELÖST: Icarus 12.0 lokal lauffähig; Quartus fehlt | Isolierte RTL-Tests fortsetzen; Quartus-Synthese weiterhin offen |
| B02 | TEILGELÖST: Screen/Stage-A-Keyboard-Pfad logisch simuliert; Top-Quelle verbunden | Qsys mit aktualisiertem KBD-Conduit neu generieren, Vendor-MLAB und Fit/Timing prüfen; reale Eingabe und DMA-Kohärenz offen |
| B03 | GELÖST: A-Operand-, Symbol-, ROM- und Variablengrenzen beider Assembler | Gemeinsame CLI-Regression dauerhaft ausführen (TEST_REPORT.md M1b) |
| B04 | Externes 128-MiB-SDRAM-Modell/Schematic/Busbreite fehlen; Lehrbuch inkonsistent | Interface und Modell ohne Pinouts; exaktes Modul und Timing erst vor Hardwarebindung klären |
| B05 | GELÖST für Map v1: 0x7000–0x7FFF exklusives Bankfenster; keine MMIO darin | Map/Generatorprüfung dauerhaft ausführen; neue Geräte nur in kollisionsfreien MMIO-Slots |
| B06 | TEILGELÖST: Java-21-Compiler-Modul nutzbar, alle Quellen kompiliert | Maven/JAR und Java-17-Release weiterhin ungetestet |
| B07 | keine physische DE10-Nano-Hardware im Ausführungsrechner | nach Simulation/Synthese bring-up Plan; tatsächliche Validierung durch Sebastian, keine Kauf- oder Flash-Aktion |
| B08 | TEILGELÖST: ROM/CPU-Phasen und Avalon-Loader-Reset simuliert | VGA-Takt/Pixel-Reset logisch geprüft; FPGA-Initialwerte, generierte Clock-Constraint, CDC und Vendor-Wartezyklen verifizieren |

M1f: B02 Stage-A-Keyboard logisch getestet und Top-/Komponentenkontrakt erweitert; generierte Plattform-Bridge muss vor Synthese neu erzeugt werden. B08 VGA-Clockdivider/CDC und Vendor-Code offen. Nächster Schritt Reset-/VGA-Taktgrenzen und Modus.

M1g: B08 logische Startup-/Pixel-Reset-Prüfung bestanden. Vor Hardwareabnahme Quartus-Initialisierung, Clock-Routing, TimeQuest-Zielauflösung (genau ein Teilerregister), gerätebezogene HDMI-Taktpolarität/I/O-Constraints und alle CDC-/Resetpfade prüfen. Der erweiterte VGA-SDRAM-Fetch (unter anderem 4-Bit-Zähler lädt 4'd16=0) ist B09: M3 mit Daten-/Backpressure-Tests beheben; keine 8bpp- oder SDRAM-Abnahme in M1g.

M1h: Mode-Wahl/Isolation logisch bestanden. B10: erweiterter Top hat keine vollständig verifizierte Quartus-Boardintegration; SW[0] und DOWN=0/UP=1 im DE10-Nano-Manual (Kap. 3, S. 22–24, Tab. 3-6 PIN_Y24, 3,3 V) überprüft, keine ausgeführte Pin-/I/O-Zuweisung. Schalter nicht entprellt; stabil vor/während Resetfreigabe halten. Synchronizer-/Power-up-Implementierung, Schalter-Pin, RAM mit zweitem asynchronen Lesepfad, Ressourcen, HDMI-Polarität, Qsys und Timing per Synthese/Boardtest prüfen. Klassischer Video-Pfad ist jetzt integriert, erweiterter Farbpfad bleibt B09. Keine neue Blockade für logische M2-Arbeiten; B04 und B05 zuerst bearbeiten, konkretes SDRAM-Modul für physische Integration erforderlich.

M2a: B04 physischer SDRAM-Aufbau weiterhin offen. B11: einzelne Geräte-Rechte und Resetwerte noch nicht konform (MIDI-RO derzeit schreibbar, UART-RX-Daten Reset undefiniert, BLIT_HEIGHT 8'd256 trunciert, Bank-/CPU-Mailbox nur reserviert); Schema/status dokumentiert. Peripherietests M3/M4; Bank-Vertrag M2b ohne physische Modulannahme.

M2b: B04 bleibt (Modul/Pin/Timing unbekannt); B11 BANK_CTRL im Standalone-Adapter implementiert, im CPU-Top noch ohne Datenpfad. B12: CPU läuft bisher in FETCH/EXECUTE ohne externe Wait-Cycles; externe RMW benötigt zuerst gültige M-Read-Completion und danach Write-Completion vor Retirement. Loader-Reset muss angenommene Backend-Operation drainen oder mit gemeinsamem Reset sauber abbrechen; kein Doppelwrite, keine verspätete Antwort für neue Instruktion. M2c/d separat testen. Ein bereits akzeptierter Backend-Write kann vor Reset bereits erfolgt sein, kein versprochener Rollback. Shared Board-Reset muss Backend/Arbiter mit zurücksetzen. Physischer Speicher bleibt unangetastet.

M2c: B12 Core-Hold/Retirement logisch gelöst. Beide Board-Tops noch ohne Wait-Cycle-Aktivierung. M2d muss bei Hack+ Bankzugriff den Hold aus instr_valid/Read-/Write-Intent und Handshake steuern, Read-Response für ALU/Write stabil halten, keinen Legacy-RAM/MMIO-Doppelwrite erzeugen. CPU-only Reset gegenüber ausstehender Completion drainen; gemeinsame Board-Resetgrenze und Fehlerverhalten vor Top-Aktivierung prüfen. B04/B11 unverändert; Quartus-/Timing-/FPGA-Nachweis offen.

M2d1: B12 teilweise gelöst: CPU–Bank-Bridge mit echter CPU/ROM/Adapter-Fixture und verzögertem Backend getestet, Read/Write/RMW, Reset-Drain, WP und Fail-stop logisch bestanden. B04 bleibt unverändert; physischer Backend fehlt. M2d2 muss Bank-Mux/Legacy-Write-Unterdrückung und kontrollierte Backend-Nichtverfügbarkeit im erweiterten Top prüfen; keine SDRAM-Pins oder Hardware-Abnahme.

M2d2: B12 logische CPU-Bank-Top-Anbindung bestanden, BANK_CTRL/WP und Fail-stop getestet. B04 physische SDRAM-Spezifikation, Controller/Refresh, DMA-Bus und Quartus/FPGA unverändert offen. B13: fehlende Software-/HPS-Diagnose des internen bank_fault (keine neue Adresse ohne bewusste ABI-Festlegung), mit späterem Boot-/Fehlerstatusvertrag lösen. Aktueller Top ohne externen Speicher scheitert kontrolliert bei echten Fensteranforderungen; kein unendlicher Handshake, kein falscher Speicher-PASS.

M2e1: isolierte Arbiter-Fairness/Backpressure/Owner-/Reset-Simulation bestanden. B04 externe SDRAM-Geometrie/-Timing und physische Refresh-Steuerung weiterhin offen. B14: realer DMA-Bedarf, CDC/FIFO-Vertrag und Bandbreiten-/Worst-Case-Latenz nicht geprüft; Round-Robin allein bietet keine VGA-/Audio-Deadline-Garantie. M2e2 mit speicherinhaltlichem Logikmodell und konkurrierenden Mastern fortsetzen.
