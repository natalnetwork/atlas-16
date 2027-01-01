# Dokument-Board v4: R8 – isolierter Sektor-Schreibdatenpfad

## Befund aus TimeQuest
Bei R6 beträgt Setup-Slack im heißen Corner −0,232 ns (kalt +0,117 ns). R7, ein Placement-Versuch, verschlechtert das Ergebnis auf −0,605 ns (kalt −0,029 ns). R6-Detailanalyse: 80 negative Pfade vom Lease-Register des Dokumenttransports über die globale Lesedaten-Auswahl, die CPU-ALU und die Schreibdaten des Sektortransports. R8 baut gezielt auf R6 auf, nicht auf R7 oder der experimentellen R3-Lesepipeline. Quartus bleibt auf vier Kernen, gleicher Takt, gleicher Seed 2 und unveränderte SDC/Qsys-Anbindung.

## Schaltungsänderung
Die sieben Sektor-MMIO-Adressen `0x6480..0x6486` sind disjunkt von Dokumenttransport, CRC, Echo und bankgeschütztem ROM. Bei einem tatsächlich freigegebenen Sektorschreibzugriff gilt daher `Memory[A] == storage_rd`. Die optionale zweite Hack-ALU erhält D sowie A oder ausschließlich `storage_rd` entsprechend dem A/M-Steuerbit; sie nutzt dieselben sechs ALU-Steuerbits. Sie speist nur den bestehenden Sektor-Schreibdatenport. Die globale architektonische ALU, deren Flags und Retirement, die Adressdekodierung, Schreibfreigaben, IRQ, Reset, Bus-Hold sowie Owner-/Grant-/Revoke-/Cancel-Logik bleiben unverändert. Auch alle M-basierten Read-Modify-Write-Instruktionen sind zu erhalten. Kein neuer CPU-Zyklus entsteht dadurch, und der globale read mux bleibt für reguläre CPU-Lesezugriffe erhalten.

Der Parameter `FILE_DOCUMENT_SECTOR_STORE` ist standardmäßig null, wird ausschließlich im exakten Dokument-Board-Kandidaten aktiviert und ist mit der R3-Lesepipeline inkompatibel. R8 hält R6-Reset und die 133 zuvor generierten Qsys-Dateien unverändert. Der zusätzliche ALU-Datenpfad kann Ressourcen kosten; reale ALMs und Timing sind erst nach Quartus-Fit bekannt. Die Änderung ist keine Freigabe zur FPGA-Programmierung oder physischen Mediennutzung.

## Reproduzierbare Tests
- `test_atlas_cpu_sector_store.py --mutations`: 21.585 Flanken, 294.593 Vergleiche, 10.517 Sektorschreibzugriffe, 4.869 RMW-Zugriffe, 512 Host-Wörter, 8.788 Schreibzugriffe auf den echten Sektorpuffer und 157 Hold-Zyklen; drei Mutanten werden abgewiesen.
- `test_atlas_sector_store_top_decode.py <R6.zip>`: 65.617 Prüfungen aller 32.768 Adressen, inklusive aller Sektordecodes, Alias, RMW, Overlay, Bank, Classic-Modus, Hold und Reset; auch mit variierten globalen Lesedaten.
- `test_package_atlas_document_v4_r8.py`: exakter R6-Quellstand, drei definierte HDL-Änderungen, 133 Qsys-Dateien, Elaborierung und Ablehnung falscher Evidence.

## Physische Abnahme
`Atlas16-Document-v4-Rebuild-Fit-R8.zip` entpacken; `bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz` erzeugt `Atlas16-Document-v4-Rebuild-Fit-R8-Evidence.tar.gz`. Nach Rückgabe Fit/TimeQuest für alle Corners, Setup/Hold, DDR, Pins und anschließend CDC-/HPS-Details prüfen. Keine Programmierung, bis die getrennte Freigabekette dies belegt.

Ergänzende Regression vom 01.01.2027: Der kombinatorische SAT-Beweis mit dem originalen `hack_alu` (`test_atlas_sector_store_formal.py`) ist für beliebige Operanden und Steuerwerte bei ausgewähltem Sektor erfüllt. Die exakte native ROM-Prüfung mit `--continuity --sector-store` meldet 5.322.466 Prüfungen und 129 Retirements für das zugelassene ROM; das alte ROM liefert 5.322.447 Prüfungen und null Retirements. Beide Male wurden 180.228 typisierte Worte geladen. Der unveränderte Standardmodus besteht `test_hack_rtl.py` (76 PASS-Zeilen, Exit 0). Der R7-Reviewer liefert byteidentisch dasselbe Ergebnis wie vor R8. Der R8-Kit wurde erzeugt (196.556 Bytes, SHA-256 `413c4a8eeae2f246ff502daa49bfa4042bce9a672583eabb21afaccc27358668`) und zum Quartus-Fit übergeben; hier kein physischer Fit.
