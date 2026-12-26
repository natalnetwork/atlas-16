# Atlas-16 AV-Diagnose (Entwicklungsstand, noch nicht zum Laden freigegeben)

Eigenständiger AV-Test ohne CPU, HPS, GPIO0/XSD-Bus oder SD-Kartenzugriff.
Video verwendet den real in Quartus bestandenen HF3-Phasenansatz;
Audio verbindet den digitalen I2S-Transport und genau einen FPGA-I2C-
Konfigurationsmaster, nicht HPS+FPGA zugleich. Die unabhängigen
440Hz/660Hz-Testsignale sind leise (±2048, ca. −24 dBFS), keine Musik.
SW3 unten = stumm (live, synchronisiert), oben = Testsignal. Audio
bleibt bei PLL-/Konfigurationsfehler bis KEY0-Reset stumm.

## Vor dem ersten Compile: tatsächliche Altera PLL generieren

Die Quartus-Projektdatei `av_diag.qpf` referenziert bewusst eine noch
nicht vorhandene vendor-generierte `atlas_audio_pll.qip`. Die digitale
Hostsimulation verwendet ein separates Modell in `Hardware/sim`,
das nie zu Synthesequellen gehört. Nicht durch einen idealen
SDC-Takt oder Logikdivider ersetzen.

In der Quartus 25.1 Lite IP Catalog `Altera PLL` (Cyclone V) wählen,
als Projektvariation `atlas_audio_pll` im AV-Diagnoseordner anlegen:
- Referenz 50.000 MHz; ein Ausgang, Ziel 12.288 MHz, 0° / 50 %.
- PLL-lock-Ausgang aktivieren; Reset `rst` aktiv-high.
- Interface `refclk`, `rst`, `outclk_0`, `locked` überprüfen.
- Fractional mode nach IP-Auswahl; gewählte tatsächliche Frequenz,
  VCO, PFD, Bandwidth und Jitter/Timingdaten prüfen. Eine Annäherung
  muss ausdrücklich dokumentiert werden, nicht intern umetikettiert.
- Generate HDL (Verilog); generated `.qip` in Projekt aufnehmen,
  vorhandene Verzeichnisstruktur komplett erhalten. Falls der Wizard
  die `.qip` in einem Unterordner anlegt, Projektpfad entsprechend
  anpassen; Synthese darf niemals das Host-Fixture verwenden.

Quellen: [Quartus Standard IP-Erzeugung, Version 25.1](https://docs.altera.com/r/docs/683102/25.1/introduction-to-altera-ip-cores/generating-ip-cores-quartus-prime-standard-edition),
[Altera PLL Ausgänge und tatsächliche Frequenz](https://docs.altera.com/r/docs/683359/17.0/altera-phase-locked-loop-altera-pll-ip-core-user-guide/output-clocks),
[Cyclone V PLL Spezifikation](https://docs.altera.com/r/docs/683801/current/cyclone-v-device-datasheet/pll-specifications).

## Timing-Gate und Pinout

Die `av_diag.sdc` enthält den erprobten Videoansatz sowie eine
Ableitung der realen Vendor-PLL-Takte. Noch **keine Freigabe zur
SOF-Programmierung**: Vor erster physischer Nutzung müssen das
konkret generierte PLL/Clock-Netlist, abgeleitete BCLK-Phase und
Audio-Daten/LRCLK-Ausgangszeiten gegen das Datenblatt überprüft und
verifiziert constrainte werden. ADV7513 Rev.B Table 1: Setup/Hold je
2ns für Audio-Daten und LRCLK, zunächst ±2ns externer PCB-/Skew-
Budget-Ansatz; tatsächliche Clockphase und routing prüfen. Das
gekoppelte SCLK-Ausgangssignal entsteht aus I2S-MCLK-Teiler und
Clock-Enable, daher keine erfundene PLL-Frequenz und kein globales
False Path. Keine physische Freigabe bei unbeschränkten Audio-I/Os.

Pinout: die 41 Video-Pins des HF3 plus SW3 W20 und ausschließlich
HDMI_I2S0 T13, HDMI_MCLK U11, HDMI_LRCLK T11, HDMI_SCLK T12 (Terasic
DE10-Nano-Handbuch, Tabellen 3-6 und 3-13). Alle GPIO0/JP1 Pins sind
unbenutzt und müssen als reine Eingänge ohne Pullup reserviert sein.

## Testablauf nach tatsächlicher Timing-/Pin-Freigabe

SW0 unten (Farbe), SW1/2 oben (Bus-Stress/slower), SW3 zuerst unten
(stumm). HDMI-Sink mit 2ch LPCM (48kHz) muss Audio unterstützen.
KEY0 reset, temporäre JTAG-SOF, kein Flash. Erwartete Farbmatrix wie
HF3; LED0 Frame-Heartbeat, LED1 gutes Frame, LED2 underflow (aus),
LED3 Video-/Audiofehler (aus), LED4 qualifizierter Audio-Takt,
LED5 ADV7513-Konfiguration abgeschlossen. Lautstärke am Empfänger
niedrig einstellen, SW3 bei Bedarf oben schalten, wieder unten
zum Stummschalten. Noch keine physische Prüfung behauptet.

Hosttest: `python3 Tools/test_audio_diag.py` führt Kern- und vollständige
AV-Top-Prüfungen mit abstrakter PLL-Quelle und I2C-ACK-Sink aus.
