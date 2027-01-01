# Atlas16 – unveränderlicher SDK-/Startdatenträger (HPS-Quellkandidat)

Stand 1. Januar 2027. Der physische Atlas16 soll Anwendungen und Fonts aus einem eindeutig ausgewählten Startmedium lesen können. Der bisherige vollständige Editor-RTL-Test besitzt einen unabhängigen read-only Sektordatenträger, aber keine reale HPS-Medienfreigabe. Dieses Zwischenmodul verbessert die Medien- und Protokollsicherheit, ohne das FPGA, Qsys, die Kernel-Ressourcenkarte oder einen physischen Datenträger zu verändern.

## Unveränderliche Eingabe

`atlas_boot_disk_open` öffnet nur ein ausgewähltes reguläres Image über die vorhandene read-only `atlas_image_open`-Prüfung. Das Image muss exakt den extern vorgegebenen SHA-256 besitzen; maximal 32.768 Sektoren (16 MiB). Die Wörter werden in einen neuen internen Linux-Memfd kopiert; Originalinhalt und der tatsächlich versiegelte Memfd werden unabhängig gehasht. Schreib-, Größen- und weitere Seal-Änderungen werden durch die Linux-Seals gesperrt. Der zurückgegebene Deskriptor ist ausschließlich lesbar. Nichtkooperierende Änderungen am Original nach der Kopie werden nicht weiter sichtbar. Kein Ersatz durch ein veränderliches Original, wenn Memfd, Seals, Größenprüfung oder Hash scheitern. Keine Rohdatenträgerzugriffe.

`atlas_sector_service_arm_readonly` ist eine separate opt-in Variante der vorhandenen zustandsgebundenen Host-Sektorschnittstelle. Ein Gast-WRITE wird erst mit dem aktuellen geprüften Session-/Request-Token angenommen und anschließend mit READ_ONLY abgeschlossen, ohne die vom Gast bereitgestellten Nutzdaten einzulesen oder irgendeine Medien-Schreibfunktion aufzurufen. Nach einem ordentlichen Fehler-ACK kann der nächste READ verarbeitet werden. Die herkömmliche beschreibbare Sektorschnittstelle bleibt unverändert. Dieses Bauteil liefert selbst keine Transportberechtigung.

## Reproduzierbare Ergebnisse

- `python Tools/test_atlas_boot_disk.py`: identisch PC UBSan und Cortex-A9/QEMU. 2.108 Prüfungen für Hash, Grenze, falsche Quellen, nichtkooperierende Quellmutation, read-only Handle, Seals, Lesegrenzen und Neustart; zusätzlich absichtlich verfälschter interner Kopiervorgang nachgewiesen und durch den zweiten Hash vor Rückgabe abgewiesen. Die Tests verwenden ausschließlich temporäre reguläre Dateien.
- `python Tools/test_sector_service.py`: 8.137 Prüfungen einschließlich read-only WRITE ohne Transfer und nachfolgendem erfolgreichen READ; bisherige allgemeine Schreib-/Abbruchtests erhalten.
- `python Tools/test_sector_service_cosim.py --avalon --arm` und ohne `--arm` (sowie direkte Variante ohne `--avalon`): C-Dienst mit realer clocked RTL-Sektor-MMIO/Avalon-Agent, 24.695 bzw. 24.691 Prüfungen je Variante. Der versiegelte Startdatenträger bleibt trotz Mutation des Originals vollständig lesbar; Gast-WRITE beantwortet READ_ONLY ohne eingelesene Nutzdaten; nächste READ-Anfrage liefert weiterhin dieselben Bytes. Kein tatsächlicher HPS- oder USB-Zugriff.
- R7-Konfigurationsbezug: SHMEM, TMPFS, PROC_FS und MEMFD_CREATE aktiv; dies ist eine Konfigurationsprüfung, kein tatsächlicher Zielkernel-Boot.

## Noch offen: HPS-Lebensdauerbindung

Die bisherige generierte QMR3 schützt die fünf benannten ATB2/AFSM/AFSB/AFGE/ADW1-Bereiche; die ältere Sektor-Mailbox befindet sich im Legacy-Hostfenster. Das unabhängig verifizierte Sektor-RTL und dieses sealed Image erlauben **nicht** das ungeprüfte Öffnen dieses Fensters oder `/dev/mem`. Für den realen Startdatenträger muss ein begrenzter, an den qualifizierten HPS-/FPGA-Boot und dieselbe Transportlebensdauer gebundener read-only Adapter den geordneten Sektorvertrag anbieten. Vor der Bestätigung von Reset/Bridge-/Providerzustand, Ressourcenkarte und physischer Qualifikation werden keine externen Geräte oder Adressen freigegeben. Der vorhandene dauerhafte AtlasDOS/FAT32-Schreibdienst behält seine eigenen Transaktions-/Recovery-Sicherungen; kein stiller Legacy-Fallback für Schreiboperationen.
