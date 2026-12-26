# Atlas-16 M3e17 — XSD v2.5 RAM-Diagnose (DE10-Nano)

Dieses **eigenständige** Projekt prüft das vorhandene Alexey-Melnikov-
SDRAM XSD v2.5 am DE10-Nano. Controller und PHY arbeiten mit einem
50-MHz-Entwicklungsprofil; es verwendet weder HPS noch HDMI. Die
Hostsimulation ist bestanden. Der erste reale Quartus-Fit gelang,
aber alle 16 DQ-Eingänge verletzten Setup (Minimum -3,842 ns).
Diese Revision verschiebt die DQ-Abtastung auf die steigende Flanke
(READ+5 statt READ+4); erneuter Quartus-Fit, Timingfreigabe und
physischer Test stehen aus.

## Wichtige Voraussetzungen

- Ausschließlich XSD v2.5 an **GPIO0 / JP1**, wie in
  `Spec/XSD_V25_GPIO0.csv` dokumentiert, nicht GPIO1/JP7. Vor Nutzung
  vorhandenen Anschluss anhand der Platinenbeschriftung verifizieren.
  Nicht im eingeschalteten Zustand an- oder abstecken.
- Der Test überschreibt ausgewählte **flüchtige SDRAM-Worte** in beiden
  Chips. Vor Laden bestehende FPGA-Anwendung ordnungsgemäß beenden.
  Kein HPS-/SD-Karten-/Massenspeicherzugriff.
- Es handelt sich um einen schnellen Adress-, Datenbit- und Burst-
  Stichprobentest über die gesamte Adressweite, **keinen vollständigen
  128-MiB-Zelltest**.

## Zunächst nur kompilieren

Quartus 25.1 Lite und Cyclone-V-Gerätesupport. Das Projekt
`Hardware/sdram_selftest/xsd_memdiag.qpf` öffnen und Processing → Start
Compilation bzw. im Projektordner:

```bash
quartus_sh --flow compile xsd_memdiag
```

**Nicht die .sof laden, bevor folgende Punkte geprüft sind:**

1. Gerät 5CSEBA6U23I7, alle 36 SDRAM-Signale auf den exakt dokumentierten
   GPIO0-Pins, keine separaten CKE-/DQM-Pins, unbenutzte Pins hochohmig.
2. Fitter erfolgreich, keine ignorierten Pin-/IO-Zuweisungen, ALTDDIO
   Clock-Forwarding und die falltaktigen Ausgangs-/OE-Register und steigertaktigen Eingangsregister nachvollziehbar.
3. TimeQuest-Bericht mit 50 MHz und weitergeleitetem SDRAM-Takt, Setup,
   Hold, Pulse Width, Recovery/Removal, keine negativen Slacks.
   DQ-Eingangs-/Ausgangs-/Enable-Timing separat prüfen. Die SDC
   enthält einen **provisorischen, nicht gemessenen** ±2-ns-
   Board-/Leitungsbudget-Ansatz zum Datenblatt; die tatsächliche
   äußere Clock-/Datenlaufzeit und Skews müssen im Review validiert werden.
   Auch ungetaktete Pfade und Board-Reset-Freigabe prüfen.
4. Fitter/Timing-Reports zur gemeinsamen Prüfung schicken, bevor
   eine .sof in den FPGA geladen wird. Kein Flash-Persistieren nötig.

## Erwartete LEDs bei späterem freigegebenen Lauf

| LED | Erwartung / Bedeutung |
|---|---|
| 0 | beide SDRAM-Chips initialisiert |
| 1 | langsamer Pass-Zähler-Heartbeat |
| 2 | mindestens ein vollständiger zweipoliger Test bestanden (sticky) |
| 3 | Fehler/Refresh-Deadline-Fault; muss aus bleiben |
| 5:4 | Fehlergruppe (01 Adressalias, 10 Boundary-Burst, 11 Datenbit, 00 Backend) |

KEY0 zurücksetzen, LED0 und LED2 sollten angehen, LED1 sollte blinken,
LED3 aus bleiben. Bei Fehler beobachtete LED-Zustände notieren. Keine
Aussage über alle Speicherzellen oder maximale Boardfrequenz.

Hosttest ohne Board: im Wurzelordner `python3 Tools/test_xsd_rtl.py`.
Optional im vollständigen Repository `--graphics` für den langen
Vier-Frame-Lasttest. Der schnelle RAM-Test prüft beide Polaritäten,
alle 26 Wortadressbits, vier 32-Wort-Fenster über Row-/Bank-/Chipgrenzen
sowie alle 16 Datenbits; erkennt künstlich eingespeisten DQ-Fehler.
