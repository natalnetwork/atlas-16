# Atlas16 – Abnahmecheckliste für den vollständigen 45-MHz-Stand

**Arbeitsstand:** 01.01.2027, vor der physischen RC1-Freigabe. Dieses
Dokument ist die Reihenfolge der Prüfungen, **keine Freigabe zur
Programmierung**. Ein grüner Simulator-Test ist kein Ersatz für die
Abnahme am DE10-Nano.

## 1. Was bereits nachgewiesen ist

| Prüfung | Aktueller Nachweis |
|---|---|
| Isolierter 720p-Textmodus / VERSION per KEY1 | Am realen DE10-Nano beobachtet; nicht das vollständige System |
| Vollständige native ROM-Startsequenz, Tastatur-/Maus-Protokoll | Echtes RTL-Modell; Gate und Kopplung geprüft |
| Korrigierter Kaltstart mit interner RAM-Initialisierung | Korrigierter Quell-Pin: 180.228 typisierte Transaktionen, 5.322.485 Prüfungen, echter Gast-Tastaturzugriff; vorheriger Pin verweigert, erneute Prüfung mit tatsächlichen Quell-Pins bestanden |
| ARM-Kernel 5.15.1 mit AFSM5 | Vollständig gebaut und verlinkt; noch nicht als Zielsystem gebootet |
| Sichere Dateisystem-/FAT32-Operationen | Synthetische ARM-VM und Software-/Media-Tests; noch keine allgemeine Freigabe realer Medien |
| Nativer grafischer Desktop mit korrigiertem ROM | Vierzustands-RTL, vollständige 921.600 Pixel exakt und keine Unterläufe. Erweiterte Desktop-/App-Variante bleibt separat experimentell. |
| 45-MHz-Systemtakt, Fit und vier Temperaturmodelle | Document45-HID-Fit-R8-Seed3: Map/Fit/STA ohne Fehler, alle neun CDC-Bündel ohne Skew-Verletzung. 202 Berichte und logische CDC-Endpunkte unabhängig nachgeprüft; externe HPS-/FPGA-I/O-Qualifikation bleibt separat. |
| Exklusiver HPS-Provider / Boot und physische Abnahme | **Offen** |

Der frühere vollständige 50-MHz-Document-R8-Stand verfehlte die
Setup-Anforderung im heißen Modell. Die neue echte 45-MHz-System-PLL
ist nicht lediglich eine geänderte Timing-Vorgabe. Der separate
HDMI-Pixeltakt bleibt 74,242424 MHz für 1280×720.

## Aktueller Kandidat für RC1

**Document45-HID-Fit-R8-Seed3** ist von dem älteren 50-MHz-Document-R8
zu unterscheiden. Bei identischer R7-Logik, identischem SDC und
identischen Pins wurde ausschließlich der Platzierungs-Seed von 2 auf
3 geändert. Der reale 45-MHz-Fit hat 16.898 / 41.910 ALMs, 294 / 553
RAM-Blöcke, 2 / 112 DSP-Blöcke und alle 172 vorgesehenen Pins.
TimeQuest: Worst Setup +0,282 ns, Worst Hold +0,076 ns. Alle vier
ausführlichen Skew-Berichte enthalten jeweils 1.018 ausgewertete
Pfade, **keine Verletzung**; knappste Reserve +0,021 ns. System-Fmax
49,24 MHz (Slow −40 °C), 50,49 MHz (Slow 100 °C). Das ist keine
Erhöhung des Systemtakts und keine physische Freigabe.

Die exakt quellgebundene 202-Berichte-Coverage ist bestanden; dieser
Stand ist die eingefrorene interne Hardwarebasis. Die verbleibenden
unbeschränkten externen Pfade und Hersteller-HPS-Vorgaben werden
separat qualifiziert. Eine rein dateibasierte, ausdrücklich nicht
freigegebene Assembler-Ausgabe kann dann den tatsächlichen HIOF/
HPS-Handoff und eine Bitstream-Identität für den geschützten
Boot-Vertrag liefern. Sie ist **keine** Freigabe zum Laden per JTAG
oder Schreiben einer SD-Karte.

Die folgenden Abschnitte 2 und 3 dokumentieren den bereits
durchlaufenen Quellgenerierungs- und Fit-Ablauf als Reproduktionspfad;
sie sind nicht erneut auf der aktuellen Hardwarebasis auszuführen.

## 2. Historischer Reproduktionspfad: Quartus-Quellgenerierung

Dieser Schritt verändert **weder FPGA noch SD-Karte**; das Board kann
ausgeschaltet bleiben.

- Das bereits ausgegebene Paket `Atlas16-Document45-Qsys-R2.zip`
  in einem frischen Ordner entpacken.
- Im entpackten Ordner `Atlas16-Document45-Qsys`:

  ```bash
  bash run.sh
  ```

- Beide Ergebnisdateien aus **demselben Ordner** an die Entwicklung
  zurückgeben, auch bei Fehlern:
  - `Atlas16-Document45-Qsys-Evidence.tar.gz`
  - `Atlas16-Document45-SystemPLL-Evidence.tar.gz`

**Soll:** Qsys generiert die 45-MHz-Schnittstellen. Zusätzlich wird
ein eigener System-PLL mit 50 MHz Referenz, 45 MHz Ausgang, Phase 0,
Duty 50 %, `rst` und `locked` generiert. Falls die automatische
PLL-Generierung scheitert, nur der im ZIP beschriebene IP-Catalog-
Schritt, nicht den vorhandenen Pixel-PLL ändern.

Das mitgelieferte ROM des ursprünglichen Quellgenerierungspakets ist
**kein freigegebener Programmierschritt**. Qsys und PLL sind von der
bestätigten Kaltstartkorrektur des ROM unabhängig; das unveränderte R2-Generierungspaket bleibt gültig.

## 3. Historischer Reproduktionspfad: Fit-Paket nach bestätigter Quellprüfung

Die Entwicklung erzeugt `Atlas16-Document45-HID-Fit` erst nach
Prüfung der tatsächlichen Generierungsberichte und der neuen
ROM-Quellen. In dem **dann gelieferten** frischen Fit-Ordner:

```bash
bash build.sh
```

Ergebnis: `Atlas16-Document45-HID-Fit-Evidence.tar.gz`, im selben
Ordner. Auch ein fehlgeschlagener Lauf liefert Diagnosematerial.

Die Fit-/TimeQuest-Prüfung umfasst mindestens:

- tatsächliches Gerät Cyclone V 5CSEBA6U23I7;
- tatsächliche eigene System-/Pixel-PLL und HDMI-Clockbeziehung;
- 172 vorgesehene I/O-Zuordnungen und interne Block-RAM-/CPU-/HID-
  Strukturen;
- Setup, Hold, Recovery, Removal, minimale Pulsbreite und HPS-DDR
  über die ausgewiesenen PVT-Modelle;
- genaue unbeschränkte Pfade, Reset- und CDC-Synchronisatoren,
  nicht lediglich einen erfolgreichen Fitter-Exit.

**Noch kein Assembler/Programmer.** Die Entwicklung prüft den Bericht
und übergibt anschließend erst die exakt zugehörige, freigegebene
Programmierdatei bzw. weitere Korrekturen.

## 4. Erst mit separater Freigabe: physischer Boot und I/O

Eine spätere Freigabe muss das exakte zusammengehörige Image, das
geprüfte FPGA-Bitstream, den HPS-Kernel, die generierte Ressourcenkarte
und den exklusiven HPS-/FPGA-Provider binden. Bis dahin weder neue
Partitionen schreiben noch MMIO mittels `devmem` ansprechen. Die
bereits vorhandene funktionierende SD-Karte bleibt als Rückweg
unverändert.

| Nr. | Prüfschritt | Soll / Nachweis |
|---:|---|---|
| 4.1 | Kaltstart (Board aus, wieder an) | HDMI stabil; definierte LED-/UART-Bootdiagnose, keine Boot-/Reset-/Bridge-Fehler |
| 4.2 | Native Textanzeige | VERSION liefert definierte AtlasOS-Version; Tastaturtexte und Pfeile gelangen an Gast, nicht nur HPS/Linux |
| 4.3 | Kaltstart wiederholen | Text-/Desktop-Präferenz berücksichtigt, keine zufälligen RAM-/ROM-Zustände |
| 4.4 | DESKTOP | Grafikmode wird tatsächlich bestätigt, alle 1280×720 aktiven Pixel sichtbar, keine Scanout-Unterläufe, kein stiller Textfallback |
| 4.5 | Eingabe | Mausbewegung, Klick, Tastatur, Ab-/Anstecken und Neutralzustand ohne alte oder doppelt zugestellte Eingaben |
| 4.6 | Desktop | Menü öffnet/schließt; fehlende App meldet grafisch einen verständlichen Fehler; Rückkehr in Textmodus nur bewusster Menüpunkt |
| 4.7 | Fenster und Apps | AtlasEdit/Writer/Calc und vorhandene Programme öffnen/schließen; Fenster-/Menüsteuerung entsprechend dem implementierten Stand |
| 4.8 | Sound | Digitaler Testton via HDMI, IRQ-/Timer-Verhalten, keine Bildstörung unter Last |
| 4.9 | SD/FAT32 lesend | Nur ausdrücklich ausgewähltes und geprüftes Testmedium; DIR mit Suchmaske, Laden, Dateiintegrität |
| 4.10 | Speichern und Auswerfen | Separat berechtigte Testdatei auf Ersatzmedium; Rücklesen/Flush, Fehlerfälle, kontrolliertes Unmount/USB-Auswerfen und kein Datenverlust |
| 4.11 | Neustart und Shutdown | Definierte Quittierung, keine ausstehenden Schreiboperationen; Medium und Board erst nach sicherem Stop entfernen |

Nicht implementierte Apps oder Funktionen werden als offene Punkte
markiert, nicht als bestanden. Bei einem Fehler möglichst den
genauen Build, den Prüfschritt, die angezeigte Nachricht und
gegebenenfalls einen Screenshot oder UART-Ausschnitt festhalten.
Kein automatisches Wiederholen unsicherer Schreib- oder
Programmierungsvorgänge.

## 5. Messung und Abschluss

Die bisher gemessenen **RTL-Modellwerte** für eine komplette
854×480-Quellfläche (45-MHz-Systemtakt) liegen bei rund 38 ms ohne
Konkurrenz und 69 ms unter modellierter mittlerer nativer Videolast.
1280×720 ist die tatsächliche HDMI-Ausgabeauflösung; der interne
Blitter zeichnet die kleinere skalierte Quellfläche. Das ist keine
Zeitmessung am Board, auch keine Zusage von 60 vollständigen
Neuzeichnungen pro Sekunde.

Die physische Freigabe wird erst nach passenden tatsächlichen
Quartus-, Boot-, I/O-, Grafik- und Dateisystemnachweisen geschlossen.
Bis dahin sind die getrennten Nachweise sichtbar zu halten:
**Modell/RTL**, **Vendor-Fit**, **echtes FPGA/HPS**, **Anwendung**.
