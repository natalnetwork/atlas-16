# Atlas-16 lokaler Entwicklungsbericht
## 2026-12-25 · M0
- Originalrepository b9b0691 geklont, Branch local/atlas16-mission.
- Mission, Roadmap, Architekturbeobachtung, Memory-Map und Blocker dokumentiert.
- Reproduzierbaren Host-Smoke hinzugefügt; ursprüngliche RTL-/Softwarequellen unverändert.

## 2026-12-25 · M1a
- Instruktionsgenaues klassisches Hack-Hostmodell und deterministische Unit-Tests ergänzt; VM-Smoke auf gemeinsames Modell umgestellt.
- Referenzvertrag für alte A-Adresse, 15-Bit-Adressierung, Speichergrenzen und undefinierte Bereiche dokumentiert. RTL und Assembler unverändert; M1 noch nicht abgeschlossen.

## 2026-12-25 · M1b
- Python und Java Assembler härten A-Operanden einschließlich Symbolen, ROM-/Labelgrenzen und Variablenbereich ab.
- Gemeinsame CLI-Regressionen für beide Implementierungen und beide Dateiformate; Java-Compiler-Modul erfolgreich genutzt. M0-Smoke prüft PAD_CONNECTED jetzt verbindlich.

## 2026-12-25 · M1c
- Icarus-Simulator lokal verfügbar, reproduzierbarer CPU-Differentialtest mit 41.155 Vektoren und fehlschlagendem Exit.
- CPU-Datenadresse auf 15 Bit begrenzt (Port unverändert), Schreibfreigabe bei Reset gesperrt; ursprüngliche Abweichung reproduziert und isoliert behoben.
