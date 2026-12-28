# Native Atlas16-Fit: Auswertung ohne Programmierung

Der erste reale Fit des nativen 720p-/Audio-/Zeiger-Profils ist die
nächste Hardware-Abnahme. Der Ablauf setzt das passende Quellpaket und
die in Quartus erzeugten Pixel- und Audio-PLLs voraus. Er ändert
keine FPGA-Konfiguration, keine SD-Karte und keine HPS-/DDR-Register.

1. Quelldateien in einen neuen Ordner entpacken; siehe START-HIER.txt.
   Originales PLL-Verzeichnis mit beiden QIP-Dateien und Unterordnern
   übernehmen bzw. fehlende Audio-PLL erzeugen.
2. Ohne angeschlossenes FPGA `bash BUILD-NATIVE-POINTER-FIT.sh` ausführen.
3. Den ZIP mit `output_files_HPS_NATIVE_POINTER`, vollständigem
   `pll`, `qsys/qsys-generate.log`, `qsys-review.json` und
   `compile.log` gemäß START-HIER.txt zurückgeben.
   Bei Generierungs-/Kompilierfehlern sind die Logs ausreichend.
4. In der Atlas16-Entwicklungsquelle, nicht im Fit-Paket, ausführen:

   ```sh
   python3 Tools/audit_hps_ddr_fit.py Atlas16-Native-Pointer-Fit-Ergebnis.zip --native-pointer
   ```

Der Prüfer liest das ZIP, ohne Dateien daraus auszuführen oder
zu extrahieren. Geprüft werden Revision/Top-Level/Device/Assembler,
120 HPS- und 52 FPGA-Pins anhand der vorhandenen Referenz,
die unabhängigen PLLs mit 74,25 MHz und 12,288 MHz (nominal),
Clock-Quellen/Phase/Tastverhältnis, der invertierte Video-Ausgangstakt,
Audio-MCLK und daraus abgeleiteter SCLK sowie die Setup-/Hold- und
Reset-/Pulsbreiten-Zusammenfassungen in allen vier Temperaturmodellen.
Der aus dem gemeldeten MCLK-Periodenwert berechnete Sampletakt ist MCLK/256.
Hinzu kommen die 32 HPS-DDR-Timingzeilen aus genau dem STA-Bericht,
SOF-SHA256 und die Qsys-ABI-1.1-Quellhashes. Das Qsys-Receipt belegt
allein keine Zusammengehörigkeit mit dem kompilierten SOF.

**Auch bei PASS keine SOF/RBF laden.** Der automatische Prüfer ist
eine notwendige erste Sichtung, keine Freigabe. Die konkrete
Quartus-Ausgabe kann weitere relevante Clock-/Timingzeilen enthalten
oder ein anderes Reportlayout haben; fehlende/unklare Evidenz hält den
Vorgang an. Vor der Programmierfreigabe müssen u.a. die folgenden
Punkte unabhängig überprüft werden:

- tatsächliche generierte Qsys-HDL-/SOPCINFO-/QIP-Dateien und
  Übereinstimmung des Sourcepakets, keine Rohzugriffe auf DDR;
- tatsächliche PLL-Konfiguration, Taktbeziehungen, DDR-Margins,
  HDMI-Quellen-/Ausgangstiming, alle relevanten CDC- und Resetpfade;
- Fitter-Report, RAM-Integration/Initialisierung, ignorierte
  pin-/clock-/SDC-Zuweisungen, unconstrained/illegal paths,
  gegebenenfalls begründete zielgenaue Overrides;
- bestätigte HPS-Boot- und DDR-Reservierung für diesen Stand.
  Ein alter RAM-PASS ist nützlich, ersetzt aber nicht die Freigabe
  dieses Bitstreams und der zugehörigen Boot-Konfiguration.

Erst danach folgt ein getrenntes, kontrolliertes Hardwaretestprotokoll:
Video/ROM/Console, Bildaufbau unter DDR-Buslast, Blitter und Sprite,
HDMI-Audio und Maus. Jedes Ergebnis wird getrennt dokumentiert.
Ein fehlgeschlagener Softwaretest darf nicht durch Programmierung
eines anderen SOF umgangen werden.
