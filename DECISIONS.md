# Architekturentscheidungen
- D001: Upstream b9b0691 als reproduzierbarer Ausgangspunkt; Branch lokal, kein Remote-Push, keine destruktiven Git-Operationen.
- D002: Hack-Kern zuerst verifizieren; Erweiterungen nicht in klassische Semantik mischen. 16-Bit-Worteinheiten explizit.
- D003: Zwei weiterhin getrennte FPGA-Tops erkennen: Stage A ist das vorhandene Quartus-Projekt; erweiterter Top ist Integrationsentwurf bis zu Tests.
- D004: Bestehende MMIO-Lage und Bankfenster vor neuen Vorschlägen schützen. Keine stillschweigende Adresserweiterung.
- D005: HPS und externes SDRAM sind verschiedene Speicher. SDRAM-Pin/Timings nur aus konkretem Modul und geprüfter Dokumentation. Bis dahin abstrakter Buspartner/Testmodell.
- D006: Keine fremde IP, Musik, Fonts oder Software ohne Lizenzprüfung und erforderliche Freigabe. Vorhandene Hinweise behalten; GFA-inspirierte eigene Sprache, eigene GUI und eigener Writer.
- D007: Statusstufen: implementiert, simuliert, synthetisiert, auf realer Hardware validiert. Ein Host-Test ist kein RTL-PASS.
- D008: Klassischer Hack-Referenzvertrag unabhängig vom RTL und Assembler; vollständige 16-Bit-Arithmetik, alte A-Adresse bei gleichzeitigen Zielen und Sprüngen, 15-Bit-Adress- und PC-Semantik. Strikte Hostdiagnose auf reservierte Speicheradressen und ungültige C-Präfixe; Hardwareverhalten dort nicht behauptet. Nullinitialisierung ausschließlich für Fixtures.
- D009: Beide Assembler prüfen dieselben A-Operand-, Symbol-, Label-, ROM- und Variablen-Grenzen. Keine stillschweigende Umwandlung eines Überlaufs in C-Wort oder Variable; PAD_CONNECTED als Datenmaske erhalten. Compiler-Fallback über vorhandenes JDK-Modul gilt nur als Host-Build für die tatsächliche Java-Runtime.
