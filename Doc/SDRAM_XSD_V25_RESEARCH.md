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
