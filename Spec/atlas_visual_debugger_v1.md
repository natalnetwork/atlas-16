# Atlas16 – visueller Baustein-Debugger (VID1)

Ziel: Ein gemeinsames Lehr- und Debugwerkzeug für die sechs Buchbände.
Ein Lernender kann einen Haltepunkt im Quellcode setzen, die tatsächlich
ausgeführten Gastinstruktionen ansehen und den Datenfluss über gekapselte
Bausteine bis zur logischen Gatterebene nachvollziehen. Der normale Simulator
und das FPGA-Produktionsprofil bleiben unverändert.

## Lernansichten
1. Programm: Quellzeile, ausgeführter Maschinencode/VM-Opcode, PC und ROM-Bank.
2. Computer: CPU, ROM, RAM, Adress-/Datenbus, MMIO, IRQ, Grafik und Blitter,
   Paging, HPS-Bridge. Nicht instrumentierte Geräte sind ausdrücklich markiert.
3. CPU: A/D/PC, alte/neue Registerwerte, Decoder, ALU und RAM-Zugriff.
4. ALU: zx/nx/zy/ny/f/no, 16-Bit-Zwischenwerte, Addierer/AND, Negation,
   später hierarchisch auf Multiplexer, Volladdierer und NAND.
5. Später: RTL-Zyklen inkl. Waitstates, Busarbitration, Interrupts und DMA
   bei separat verifiziertem Integrationsmodell. Auf FPGA nur ausgewählte,
   tatsächlich erfasste Signale (z.B. SignalTap), niemals erfundene Gatterwellen.

## Compiler und gemeinsamer Debugvertrag
- Atlas BASIC: der vorhandene Interpreter bleibt. Der vorhandene PC-Compiler
  für die eingeschränkten BASIC-/APP-Profile (ATX2/ATX3) ist ein Ausgangspunkt,
  keine vollständige Compiler-Abnahme. Ziel: vollständiger definierter Dialekt,
  gleiche Ergebnisse und Fehler wie Interpreter, Bibliotheks-/GUI-Bindungen,
  messbare Laufzeit; direkter Hack+-Maschinencode gesondert untersuchen.
- Einheitliche optionale Debug-Map für BASIC, C, Python, Jack und Assembler.
  Empfohlen: `--debug-map` erzeugt externe Metadaten, keine zusätzlichen
  produktiven Maschinenbefehle. Annotationssyntax pro Sprache (z.B.
  BASIC `REM @TRACE addition`, C `// @trace addition`) und GUI-Breakpoints.
- Vollständige Identität: Hash des Programms sowie der ROM-/ABI-Version,
  Codebereich, ROM-Bank, Gast-PC oder VM-Opcode/Offset, Quelldatei und Spanne.
  Bei VM-Compilern muss die Zuordnung zwischen Quellzeile, VM-Opcode und
  tatsächlich ausgeführten ROM-Routinen getrennt erhalten bleiben.
  Die Map gilt nur für das genaue erzeugte Programm; keine Ausführung von Text.
- Trigger stoppt vor Ausführung, danach Einzelschritt oder Fortsetzen mit
  begrenztem Budget. Optional Daten-Watchpoints, IRQ-/MMIO-Ereignisse,
  begrenzter Ringpuffer und exportierbare Trace-Datei. Reset in der Bedienoberfläche/ROM-Wechsel
  invalidiert die Sitzung. Keine zusätzlichen Gast-I/O-Reads zur Beobachtung.
- Produktions-Byteidentität und identischer Gastzustand mit/ohne Trace
  sind explizite Abnahmekriterien; Host-Aufwand des Debuggers separat messen.

## Abnahmestufen
- VID1a: isolierter funktionaler PC-CPU-Trace, PC-Haltepunkt, Register,
  ALU und tatsächliche Speicheraufrufe der bestehenden CPU. ALU-
  Zwischenwerte werden aus der funktionalen Logik rekonstruiert.
  Keine physische Timing-, NAND-Netzlisten- oder Vollsystemabnahme.
- VID1b: Assembler-Debug-Maps automatisch generieren, Hash prüfen,
  frei ladbare Programme, adversariale Maps und Speicher-/IRQ-Tests.
- VID2: BASIC-Compilerparität und Debug-Map für ATX2/ATX3; danach C,
  Python, Jack; Quell-/VM-/Maschinenebenen und Bibliotheksaufrufe.
- VID3: RTL-Signale/eigentliche Gatterhierarchie und Busprotokolle,
  getrennte funktionale/zyklusgenaue/physisch gemessene Darstellung.
- VID4: didaktische Übungen, Offline-/Webauslieferung, Dozentenbegleitband;
  Veröffentlichung erst nach Rechte-/Lizenzprüfung und Versionsbindung.

Das laufende Dateisystem- und Hardware-Abnahme-Gate wird nicht durch
diesen separaten Lehrwerkzeug-Track ersetzt.

## Physischer Transport (Ergänzung 31.12.)
Bevorzugt: ausgewählte tatsächliche FPGA-Signalereignisse → begrenzter
Trace-FIFO/dual-clock CDC → HPS-Dienst → lokale Weboberfläche über
WebSocket/Ethernet. USB-UART als alternativer, langsamer Direkttransport
über denselben versionierten Ereignisvertrag. DE10-Nano USB-Blaster
bleibt für JTAG/SignalTap und ist kein allgemeiner Datenstream.
Trace-Zugriff zunächst nur authentifiziert/auf lokalem Rechner; kein
ungerichteter MMIO-Zugriff, kein Remote-Schreiben in Gast-RAM, keine
öffentliche Debug-Schnittstelle. Trigger, Filter und Ringpuffer im FPGA;
Zeitstempel/Sequenz, Überlaufzähler und explizite Lücken. Kein Backpressure
in die produktive CPU: volle Puffer verlieren markierte Trace-Daten.
Gezielte Pause nur im aktiv gewählten Debug-Modus. Ein 16-Byte-Beispiel-
satz bei 25 Mio. Retirements/s ergäbe 400 MB/s; weder USB-UART noch
gewöhnliches GbE kann alle ungefilterten Ereignisse dauerhaft übertragen.
Zunächst selektive Trigger/kurze Ausschnitte erfassen, getrenntes
Debug-Profil mit Quartus-Ressourcen-/Timingbudget und CDC-Abnahme.

## VID1a – aktueller Nachweis
Das eigenständige Beispiel wird durch den vorhandenen Assembler gebaut.
1280 vergleichende Prüfungen (64 ALU-Codes × 4 Eingangspaare × 5
Assertions) sowie Trigger, IRQ, alter A-Adresswert und Fehlerpfad-Tests
bestanden. Regulärer funktionaler CPU-Test mit zwei Shell-ROMs bestanden.
Die eingebettete HTML-Bedienlogik besteht den Node-DOM-Vertragstest;
der echte Chromium-Test ist vorbereitet, aber auf diesem Rechner fehlt
das Browser-Binary. Keine Behauptung einer geprüften Browserdarstellung.

## Lehrszenario VID2/4 – AtlasWriter und AtlasOS live
Tracepoints im Anwendungs- und ROM-Quelltext markieren nicht nur einzelne
Rechenbefehle, sondern die tatsächlichen Übergänge zwischen Anwendung,
System-ABI und Geräten. Erste kurze Szenarien: Writer-Tastendruck,
Textänderung und nutzbare native Grafikoperation; danach Öffnen und
Speichern (nur sobald der betreffende native Dateipfad abgenommen ist).
Zeitleiste und verschachtelte Aufrufansicht: Gast-Anwendung → OS-API →
ROM-Bank/Routine → Treiber/MMIO → Gerät bzw. HPS, soweit jeweils
tatsächlich beobachtet. Ergebnis, Rückkehr und Fehler werden getrennt
erfasst; Ereignisse erhalten Korrelation, Sequenz und klare Herkunft.
Keine simulierte HPS-Dateioperation als echte FPGA-Ausführung darstellen.
Bei fehlenden Debugdaten explizit „nicht erfasst“ statt erfundenem Ablauf.
Produktion: keine zusätzlichen Gastbefehle; Marker per Sidecar auf
existierende Instruktionsadressen/ABI-Einstiege auflösen. Optionaler
expliziter Hardware-Trigger erst im separaten, vermessenen Debug-Profil.
