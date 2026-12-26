# Externes SDRAM: MiSTer XSD v2.5

Bestätigte Hardwarebasis: Alexey Melnikov SDRAM XSD v2.5, am DE10-Nano vorhanden.

## Primärquellen und Befund

- Original-Schaltplan [Hardware_MiSTer, XSD-SchDoc, Revision bbd3619](https://github.com/MiSTer-devel/Hardware_MiSTer/blob/bbd3619620056a0f44476e27f18b442b4f0a5952/Addons/SDRAM_xsd/sdram_xsd.SchDoc):
  Das Dokument trägt die Versionsnummer 2.5 und den Dual-Chip-Titel.
  Die Speicherkomponenten sind mit AS4C32M16SB-6TIN beschriftet.
  Aus Altium-Dokumentmetadaten und sichtbaren Bauteilkommentaren ermittelt;
  generisches Bibliothekssymbol enthält ältere Micron-Metadaten, die nicht
  als tatsächlich bestückter Chip anzusehen sind.
- [Alliance Memory Datenblatt Rev. 1.4](https://www.alliancememory.com/wp-content/uploads/AllianceMemory_512M_SDRAM_Bdie_AS4C32M16SB-7TXN-6TIN-7BIN__Rev1.4_June2024NK.pdf):
  512 Mibit je Baustein, 4 Bänke × 8M × 16 Bit, nominal 3,3 V.
  Zwei Bausteine = 128 MiB zusammen. Typ -6TIN: 166 MHz maximaler
  Datenblatttakt, -7TCN/-7TIN: 143 MHz. 8192 Refreshs pro 64 ms.
  Die real bestückte Speedgrade und mögliche Ersatztypen sind erst
  durch Foto der Chipbeschriftung zu verifizieren.
- [MiSTer MemTest offizielle FPGA-Pinzuordnung](https://github.com/MiSTer-devel/MemTest_MiSTer/blob/master/sys/sys.tcl)
  ist eine unabhängige Referenz für den DE10-Nano-SDRAM-Anschluss, 16 Datenbits,
  13 Adressbits, 2 Bankbits und Steuersignale. Noch keine XSD-v2.5-Netzliste
  gegen diese Pins freigegeben.
- [MiSTer MemTest](https://github.com/MiSTer-devel/MemTest_MiSTer) erlaubt
  unabhängigen Test beider Chips, Größen- und Taktprüfung auf dem realen Modul.

## Implementierungsgates

Keine Übernahme anderer Modulrevisionen (XS/XSDS), keine Treiberfreigabe auf
unbestätigten Pins. Vollständige Schaltplan-Netzverfolgung mit exakter
Chip-Select-/CKE-/DQM-Belegung, 3,3-V-Pinzuordnung, Bus-Tri-State und
Reset-/Refresh-/Read-/Write-Timing; konservativer erster Takt (50 MHz als
Entwicklungsziel, keine bestätigte Boardfrequenz); simulationsbasierter
SDRAM-Befehlstest und dedizierte RAM-Diagnose vor Grafik-Dauerlast.
Burst-Arbiter Q16 und 26-Bit-Wortadressraum bleiben die Schnittstelle.
Kein bisheriger Grafiktest nutzt das physische Modul.

## Zusätzlicher Abgleich auf Signalebene

Originalschaltplan-Label und zugehörige Wire-Koordinaten zeigen CS1 zum
Eingang U3 (LVC1G04-Inverter) und CS2 am Ausgang. Beide Speicher teilen
Adress-, Daten-, Bank-, Takt- sowie RAS/CAS/WE-Netze. A11 und A12 treten
zusätzlich je an beiden SDRAM-Symbolen auf. Die
[offizielle MemTest-RTL-Referenz](https://github.com/MiSTer-devel/MemTest_MiSTer/blob/master/rtl/sdram.v)
verwendet genau dieses DQM/A11-A12-Multiplexing, einen einzigen
externen Chip-Select und separate Initialisierung beider Chips.
Folgerung für den eigenen Controller: Chip-Select ist ein Chipindex,
kein gemeinsames Deassert; Leertakt über RAS/CAS/WE = NOP. Initialisierung
und Refresh müssen für beide Chips einzeln erfolgen. DQM-Planung muss
den gemeinsamen Adressbus während der Datenphase berücksichtigen.
Die Netze und GPIO-Header-Pinnummern werden vor der Pinfreigabe noch
vollständig gegen die Pin-Symbole und das DE10-Nano-Handbuch verfolgt.

CKE auf VCC ist für genau XSD v2.5 durch den ursprünglichen Designer
[im Hardware-Repo bestätigt](https://github.com/MiSTer-devel/Hardware_MiSTer/issues/6).
Ein eigener CKE-Ausgang ist deshalb nicht Teil der XSD-v2.5-Wrapper-Schnittstelle.

## M3e11 — Pin- und Controller-Vertrag (Entwurfsbasis)

Die gerenderte [Original-Netzzeichnung, Revision 2.5 vom 02.02.2020,
Sorgelig](https://github.com/tomverbeure/arrow_deca_retro_cape/blob/main/doc/sdram_xsd.png)
wurde zusätzlich visuell mit dem originalen Altium-Dokument abgeglichen.
P1 hat an Pin 11 (5-V-Header) keine Verbindung, Pin 29 speist 3,3 V,
Pins 12/30 sind GND. DQML=A11, DQMH=A12; CKE beide VCC;
CS1 direkt U1, invertiert U2. Kein separater DQM-/CKE-Ausgang.
Vollständige physische Zuordnung aus Schaltplan-P1 und DE10-Handbuch
Fig. 3-20, GPIO0/JP1 (nicht GPIO1/JP7): `Spec/XSD_V25_GPIO0.csv`.
36 eindeutige FPGA-Pinspads mit offiziellem MemTest abgeglichen.
MemTest permutiert DQ innerhalb der jeweiligen Byte-Lanes; unsere
Zuordnung orientiert sich an den tatsächlichen SDRAM-DQ-Nummern.
Drei separate generische MemTest-Pins für DQM/CKE werden nicht belegt.
`python3 Tools/test_xsd_pins.py` prüft die Paketpins gegen die
Handbuch-PDF-Tabelle. Keine physische Pin-/Timing-Freigabe, noch keine
SDRAM-Ausgänge in einem Quartus-Projekt.

### Zielvertrag des Controllers

- 26-Bit-Wortadresse: Chip [25], Bank [24:23], Zeile [22:10],
  Spalte [9:0]. 128 MiB, linear, ohne Byteadress-Verwechslung.
  26-Bit-Grenze und Länge 1–32 vorprüfen, Schreibzugriff exakt ein Wort.
  Read-Bursts dürfen Row-/Bank-/Chipgrenzen überspannen; niemals ein
  nativer SDRAM-Burst über eine Zeilengrenze. Extern genau N Beats
  mit genau einem Last oder terminalem Fehler; Backpressure via Puffer,
  nicht durch ungeplanten Stopp eines SDRAM-Bursts.
- 50 MHz Startprofil (20 ns pro Controller-/SDRAM-Takt); Datenblatt
  Tabelle 16 Worst-Case -7 (auch -6 abgedeckt): tRC/tRFC ≥63 ns
  (4 Takte), tRCD/tRP ≥21 ns (2), tRAS ≥42 ns (3),
  tWR/tRRD/tMRD ≥14 ns (1, MRS sicher 2), CL=3.
  Physische Setup/Hold/Board-Skew zusätzlich mittels PLL/IO-Registern
  und TimeQuest bewerten; 50 MHz ist Entwicklungsprofil, nicht Board-PASS.
- Init: 200 µs stabiler Takt/NOP, DQM high, DQ high-Z. Beide Chips
  separat PRECHARGE ALL, mindestens zwei AUTO REFRESH, MRS
  (sequenziell BL=8, CL=3, single-word write). CKE ist durch Platine
  fest high, daher strikte Datenblatt-Power-up-Forderung CKE low nicht
  steuerbar; konkret auf vorhandener Platine Kaltstart wiederholt prüfen.
- Refresh: 8192 Befehle pro 64 ms *je Chip*; konservatives periodisches
  350-Takt-Fälligkeitsfenster (~7 µs) bei 50 MHz, keine unbegrenzte
  Verschiebung durch Requests/Responder-Stall. Geschlossene Rows
  vor Refresh; pro Chip PRECHARGE ALL wenn nötig, REF + tRFC
  gewährleisten. Physischer DQ-Speicher ist nicht byte-enable-API.
- Mutationen und unabhängiges SDRAM-Befehlsmodell müssen zeigen:
  beide Chip-Initialisierungen, Refresh auch bei dauerhaft
  blockiertem Antwort-Client, bank/row/chip boundary, read/write
  Rücklesen, Adressalias- und DQ-Lane-Prüfung, kein Buskonflikt
  zwischen FPGA und Chips, Datenhaltung bei Reply-Stall, DQM-Alias
  bei ACT und CL=3-Read-Burst. Danach separate RAM-Diagnose, nicht
  sofort vollständiges Atlas-Top. Qualitativer Lasttest des konkreten
  Controllers ersetzt das abstrakte M3e8-Modell.

Für beliebig ausgerichtete Requests bei BL=8: intern auf eine
8-Wort-Burstgrenze abrunden, ganze physische Bursts nur innerhalb einer
Zeile empfangen; ausschließlich die angeforderten Worte in der richtigen
Reihenfolge in den Antwortpuffer übernehmen. Für einen 32-Wort-Request
sind maximal fünf solcher Bursts nötig. Kein versehentliches SDRAM-Burst-
Wrap an ungeraden Startadressen; keine Read- oder Write-Nachbarwörter
außerhalb des angeforderten Ergebnisbereichs sichtbar machen. Schreibmodus
single word und DQM=00 bei WRITE. Während noch Lesedaten unterwegs sind
darf kein ACT mit A11/A12=1 deren DQM verfälschen; erste Implementierung
konservativ vollständig serialisieren.
