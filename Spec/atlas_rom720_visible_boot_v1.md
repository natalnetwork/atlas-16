# AtlasOS ROM720: isolierter sichtbarer Kaltstart

Dieser bewusst eigenständige Sichttest dient ausschließlich dem
Zwischenschritt zwischen Emulator-Tests und vollständigem HPS-/DDR-/ROM-
Boot. Der gebankte Document-v4-Kandidat bleibt unverändert. ROM720
enthält eine deterministische, nicht gebankte native AtlasOS-Shell
(`build_boot(text854=True,monitor=True)`, 12.814 Wörter) im
32.768-Wort-Instruction-BRAM, die tatsächliche Hack-CPU, internes
synchrones RAM und den realen 106×34-Zellen-Textkanal für 1280×720.
Die CPU setzt und liest ihre eigenen RAM-/Screenwerte, erzeugt
ATLAS16/ATLAS> und schreibt die Textzellen über die MMIO-Adressen
0x6080–0x6083. Die übrigen Peripherie-Lesezugriffe liefern Null:
die echte Bootprobe erkennt somit den Classic-Diagnosemodus.
Keine HPS-Bridge, kein DDR, keine SD/USB-Zugriffe, kein Grafikdesktop.
Die KEY1-Eingabe erzeugt (je nach SW0) eine echte HELP-/VERSION-
Tastensequenz und wartet auf die native Gastbestätigung. Keine
hostseitig erzeugte Bildschirmattrappe.

Das neue Fit-only Projekt übernimmt die zuvor verwendete separate
720p-Pinbelegung, PHY/I2C- und PLL-Qualifizierung, ausgenommen
die ergänzten bekannten KEY1/SW0-Pins und den wirklichen Shell-Core.
50-MHz-Boardtakt und unabhängiger echter 74,242424-MHz-Pixel-PLL
(50-MHz-Referenz). Der kleine Sichttest ist unabhängig von der
noch zu qualifizierenden Systemtaktrate des vollen Boards.

## Reproduzierbare Tests
- `Tools/test_atlas_rom720.py`: erzeugt exakt das ZIP, prüft Manifest
  und ROM-Digest und führt die gepackten Quellen (simulierter PLL nur
  im Boardtest) aus. Native ROM-Kaltstart: 95 Prüfungen, 5.000.020
  Systemzyklen mit HELP, VERSION, drei publizierten Frames und
  erneutem Kaltstart. Board: 47 Prüfungen, 37 echte I2C-Transaktionen
  im RTL, native gelb/blaue HDMI-Pixel, KEY1-Version, kurze
  PLL-Lock-Verlust-Blanks. Keine physische Ausgabe nachgewiesen.
- `Tools/test_review_atlas_rom720_fit.py`: korrekte fehlgeschlagene
  Map-Klassifikation sowie fünf fehlerhafte Archive abgewiesen.
  Der Reviewer ist eine vorläufige Evidenzprüfung, keine Freigabe.
- `Tools/package_atlas_rom720.py`: 24 gepackte, verifizierte Dateien;
  ZIP SHA-256 `82ed9414d27794e17c36042bfcfb3cca666b40a042d186b6cbceb7e2d20ee453`,
  ROM-Textdatei SHA-256 `682697a75bdade90c2e94ba88b533bed9a67377478404bc3f2be86cb50fc4109`.

Echte Vendor-PLL muss im neuen Projekt vorhanden sein; sie wird nicht
aus Simulations-PLL nachgebaut. `bash fit.sh` startet Map/Fitter/STA,
nicht Assembler oder Programmer. Erst exakte tatsächliche Berichte
und ROM/RAM-Initialisierung, alle Pins, Timing, CDC und PLL prüfen.
Keine SD/Flash-Änderung. Die physische Abnahme dieses Sichttests
qualifiziert nicht den vollständigen Atlas16.

## Tatsächlicher Quartus-Lauf, 2027-01-01

Map, Fit, TimeQuest und Assembler unter Quartus Lite 25.1 erfolgreich.
40 aktive Pins entsprechen dem Projekt; alle sonstigen I/O sind
tri-stated. Vier PVT-Ecken, 44 Timingzeilen, Setup mindestens +1,472 ns,
Hold mindestens +0,165 ns, keine negativen Slacks oder illegalen bzw.
unconstrained clocks. PLL tatsächlich 74,242424 MHz aus 50 MHz, 0 ps,
50 % Duty, Integer-N; HDMI-Referenz und Systemfrequenz getrennt.
447 ALMs, 566 Register, 140 M10K-Blöcke und ein PLL. Asynchrone externe
KEY/SW/I2C/LED-Pfade sind weiterhin nicht als synchrone I/O getimt;
MTBF-Schätzungen für 5 von 16 erkannten Ketten fehlen. Die exakten
CDC-Ausnahmen führen zu den ersten Synchronizerstufen oder der
asynchronen Resetassertion; die Textbank-Freigabe erfolgt im VBlank.
Keine Serienfreigabe. Die aus Quartus exportierten MIFs wurden mit
den beiden Original-HEX-Dateien Wort für Wort verglichen: alle
32.768 ROM-Instruktionswörter und 8.192 Font-Wörter stimmen exakt.
SOF-Assembler erfolgreich, JTAG-Usercode 0x035B5008. Ein isolierter,
flüchtiger JTAG-Sichttest ohne SD/HPS wurde freigegeben; Ergebnis offen.
Keine Flash-, DDR- oder vollständige Systemabnahme. Evidenz siehe
`atlas_rom720_actual_fit_v1.json`.
