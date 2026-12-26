# Status / Arbeitscheckpoint
## 2026-12-25 — M0
Upstream natalnetwork/atlas-16, main, b9b0691738ced7fb15be28039f76f7418383c522. Lokaler Branch local/atlas16-mission. Öffentliches Repo: keine Veröffentlichung, keine Pushes ohne Sebastian.
Vorhanden: Stage A Quartus-Projekt, nackter Hack CPU/ALU, ROM, RAM, VGA, UART/HPS-Loader; zweite Top-Level-Skizze mit Peripherie; Python und Java Toolchain; VS Code Erweiterung. Kein Beleg funktionierender neuer Synthese/HW in diesem Lauf.
Projektquellen inventarisiert: Lehrbuch, Board-Manual und technische Referenzunterlagen. Der Projektauftrag bleibt separat dokumentiert.
Host-Test: Tools/m0_smoke.py bestanden, einschließlich sechs bekannter Maschinenwörter, VM-Stack 7+8 in begrenztem Referenzfixture, negative A-Adresse; zwei C-Tools kompiliert ohne Ausführung. Bekannter Fehler PAD_CONNECTED und Warnungen siehe TEST_REPORT.md.
FPGA-Simulator, Quartus, javac und Maven fehlen im aktuellen Rechner; Java Runtime 21 vorhanden. Keine Hardware validiert. M0-Inventur abgeschlossen, Toolchain-Vervollständigung offen; unabhängige Referenzarbeit M1 beginnt.
Nächste Schritte: (1) CPU/Memory-Referenzmodell als eigenständiges Host-Werkzeug und Testvektoren. (2) bestehende RTL-Testbench fehlersicher machen, Simulator beschaffen, Screen-Readback/KBD prüfen. (3) Assembler-Symbolbereich konsistent absichern (Python und Java). Registermap nicht erweitern, bis M1-Grundlage stabil.

## 2026-12-25 — M1a (Host-Referenz)
Eigenständiges instruktionsgenaues klassisches Hack-Modell `Tools/hack_ref.py`, ohne RTL-Abhängigkeit. 12 Host-Unittests inkl. 11.250 ALU-Ausdrucksvergleichen, 256 Rohsteuerwort-Vergleichen, 320 Dest/Sprung-Kombinationen, Speichergrenzen und simultaner A/D/M-Schreiboperation mit altem A als Ziel bestanden. Vorhandener VM-Smoke verwendet nun dieses Modell. M0 vollständig wiederholt; bekannter Symbolfehler und C-Warnungen unverändert. Keine RTL-Änderung, keine Hardware-/Synthese-Abnahme. Nächster Schritt M1b: Assemblerbereich mit konkreten Red/Green-Tests (Python/Java), anschließend deterministischer RTL-Vektorvergleich mit Simulator, RAM/Screen/KBD und Reset/ROM-Timing. M1 insgesamt offen.
