# Atlas-16 M3e10 — HDMI-/Grafikdiagnose für DE10-Nano

Der eigenständige Test benutzt den echten Atlas-Renderer, den Q16-Burst-Pfad
und drei konkurrierende Busmaster, aber einen synthetischen, nur lesbaren
Muster-Speicher im FPGA. Er ist **nicht** der vollständige Atlas-16 und
**kein** SDRAM-Test. Es werden keine HPS- oder GPIO-Erweiterungspins benutzt.
Unbenutzte Pins sind als hochohmige Eingänge vorgesehen.

## Host-Test (ohne Board)

Im Wurzelordner: `python3 Tools/test_video_diag.py` (Icarus Verilog erforderlich).
Die Testbench prüft eine volle 800×525-Rasterperiode, sämtliche 131.072 Pixel der
512×256-Farbfläche mit 256 RGB332-Farben, Sync, Rahmen, Konkurrenz und Fehler-LEDs.
Separater I2C-Test mit modelliertem Slave prüft 31 Registertransaktionen,
NACK sowie einen blockierten SCL. Das Board-Top wird elaboriert.

## FPGA-Build (noch ausstehend)

Quartus Prime Lite mit Cyclone-V-Unterstützung vorausgesetzt; das Projekt
verwendet keine generierte HPS-Plattform. Öffne `video_diag.qpf` oder führe
im Projektordner `quartus_sh --flow compile video_diag` aus.

**Vor Laden einer .sof:** Projekt auf den tatsächlichen Gerätetyp prüfen
(5CSEBA6U23I7), Fitter-Pinliste mit dem DE10-Nano-Handbuch vergleichen,
insbesondere unbenutzte GPIOs als Eingang/hochohmig, keine
unbeabsichtigten SDRAM-Ausgänge. TimeQuest: 50 MHz und erzeugte 25 MHz,
keine negativen Setup-/Hold-Slacks; auch ungetaktete Pfade, CDC,
ADV7513-Ausgangstiming und I2C-Pull-ups prüfen. Die aktuelle SDC ist eine
Ausgangsbasis, kein Timing-Signoff. Die .sof ist noch nicht erzeugt;
es wurde kein FPGA programmiert.

## Erwartung für den anschließenden physischen Test

Einen HDMI-Monitor anschließen. Ausgangsmuster ist 640×480 mit einem
512×256-Feld (16×16 Kacheln, je 32×16 Pixel) und schwarzem Rand.
Schalter vor Loslassen von KEY0 einstellen; KEY0 ist Reset.

| Schalter | unten | oben |
|---|---|---|
| SW0 | 256 Farben | klassischer Monochrom-Test |
| SW1 | exklusiver Video-Buszugriff | zwei konkurrierende Lesemaster |
| SW2 | ohne zusätzliche Verzögerungen | künstliche Wort-/Burst-Verzögerungen |

| LED | Bedeutung |
|---|---|
| LED0 | Frame-Heartbeat |
| LED1 | letzter vollständiger Frame ohne Pixel-Miss |
| LED2 | mindestens ein Pixel-Miss seit Reset (soll aus bleiben) |
| LED3 | Bus-/Pipeline-/I2C-Fehler seit Reset (soll aus bleiben) |
| LED4 | beide konkurrierenden Master bedient (bei SW1 oben soll an sein) |
| LED5 | HDMI-I2C-Konfiguration ohne NACK abgeschlossen |

Zunächst SW0/1/2 unten, nach Reset normales Testbild abwarten. Danach SW1 und
SW2 oben und erneut KEY0: gleiches Farbfeld, LED1/4/5 an, LED2/3 aus.
Bild und LED-Zustände protokollieren. Kein Schluss auf SDRAM-Refresh,
tatsächliche SDRAM-Bandbreite oder nachgewiesene FPGA-Timingreserven.
