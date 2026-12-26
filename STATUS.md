# Status / Arbeitscheckpoint
## 2026-12-25 — M0
Upstream natalnetwork/atlas-16, main, b9b0691738ced7fb15be28039f76f7418383c522. Lokaler Branch local/atlas16-mission. Öffentliches Repo: keine Veröffentlichung, keine Pushes ohne Sebastian.
Vorhanden: Stage A Quartus-Projekt, nackter Hack CPU/ALU, ROM, RAM, VGA, UART/HPS-Loader; zweite Top-Level-Skizze mit Peripherie; Python und Java Toolchain; VS Code Erweiterung. Kein Beleg funktionierender neuer Synthese/HW in diesem Lauf.
Projektquellen inventarisiert: Lehrbuch, Board-Manual und technische Referenzunterlagen. Der Projektauftrag bleibt separat dokumentiert.
Host-Test: Tools/m0_smoke.py bestanden, einschließlich sechs bekannter Maschinenwörter, VM-Stack 7+8 in begrenztem Referenzfixture, negative A-Adresse; zwei C-Tools kompiliert ohne Ausführung. Bekannter Fehler PAD_CONNECTED und Warnungen siehe TEST_REPORT.md.
FPGA-Simulator, Quartus, javac und Maven fehlen im aktuellen Rechner; Java Runtime 21 vorhanden. Keine Hardware validiert. M0-Inventur abgeschlossen, Toolchain-Vervollständigung offen; unabhängige Referenzarbeit M1 beginnt.
Nächste Schritte: (1) CPU/Memory-Referenzmodell als eigenständiges Host-Werkzeug und Testvektoren. (2) bestehende RTL-Testbench fehlersicher machen, Simulator beschaffen, Screen-Readback/KBD prüfen. (3) Assembler-Symbolbereich konsistent absichern (Python und Java). Registermap nicht erweitern, bis M1-Grundlage stabil.
