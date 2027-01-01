# DOS2aj — Mounted Linux vfat exchange candidate

## Boundary and supported profile

This is a distinct, administrator-owned exchange session, not the internal
AtlasFS generation store and not a guest-callable storage API. The Linux
kernel owns the allocation table. The image reference in DOS2ai proves
actual FAT32-format interchange separately; Linux's `vfat` filesystem name
and MSDOS superblock magic do not distinguish FAT12/16/32. The volume's
on-disk FAT32 format still needs independent qualification on the board.

The administrator must choose an exact absolute root mountpoint, expected
kernel mount ID and major/minor device number, from trusted evidence in the
service's mount namespace. No guest can supply paths, callbacks or device
numbers. The candidate requires a writable mount with `nodev,nosuid,noexec`,
root `/` in mountinfo, and exclusive service ownership (no simultaneous
host or guest writers). These requirements are checked independently of
the original directory path. A full-root bind with its own mount ID is
not intrinsically distinguishable from the original mount by root field
alone; the trusted expected ID is therefore mandatory. Non-vfat directories,
subdirectory bind mounts, path symlinks, mismatched identities and a
read-only volume are denied. A read-only admission policy is a separate
future extension.

Only conservative ASCII 8.3 root entries are accepted. Names are compared
case-insensitively; DOS device aliases and the internal `ATLASNEW.TMP`
name are reserved. Up to 256 regular files, each up to 4 MiB. A long name,
directory, duplicate case alias, link, oversized file or other unsupported
entry rejects the bounded profile rather than silently hiding it. This is
not general FAT filesystem compatibility; in particular Linux directory
enumeration cannot establish the exact on-disk short/LFN entry encoding.
The current file service reads and creates new files only; **no replacement
or delete**. Root directory lookup, byte I/O and metadata are done through
an already pinned directory descriptor.

## State and error semantics

1. Open mountpoint component by component without following symlinks.
2. Pin it, cross-check Linux fstatfs, fdinfo mount ID, mountinfo exact record,
   device, inode, mount namespace and live named path. Any loss fences the
   witness permanently.
3. Scan the root through a separately opened directory stream. Guard the
   actual pinned root before operation, each 64 KiB transfer and phase.
4. Stage exclusively under `ATLASNEW.TMP`. Write exact bytes; limit
   consecutive EINTR to eight attempts, report ordinary I/O errors, fsync,
   and independently reopen/read/compare while holding the staged inode.
5. Publish only by `renameat2(..., RENAME_NOREPLACE)`. No plain rename
   fallback; unsupported kernel/filesystem means no creation. A competing
   destination remains untouched. Sync directory + filesystem, independently
   reopen/verify final bytes; check root identity again.
6. Before publication, a failed operation may clean only its own pinned
   temporary inode if the root remains authorized. If provenance, cleanup,
   or mount is uncertain, retain evidence and require explicit inspection.
   Existing temp on admission is a blocker, not automatically removed.
7. After an ambiguous rename or any failed post-publication verification,
   report UNKNOWN, permanently fence session; do not retry. Linux cache
   readback and sync are not proof of survival of sudden physical power loss.
8. Eject preparation is only a flush and session closure. The owner must
   release the separate mount witness and other outstanding descriptors;
   privileged filesystem unmount and independently confirmed device removal
   are separate and have not yet been implemented. Never equate this call
   with successful USB eject.

Read stages data in bounded memory and returns zero bytes on any failed
verification; it never exposes a partial read. The live vfat wrapper
requires a real mount witness. The lower-level guarded root interface is
solely for trusted composition and the ordinary-directory reference tests.
It must not be exposed as a guest authorization bypass.

## Reproduction (unprivileged Linux host)

```sh
python3 Tools/test_atlas_vfat_mount.py
python3 Tools/test_atlas_vfat_exchange.py
python3 Tools/test_atlas_vfat_exchange_faults.py
python3 Tools/test_atlas_vfat_mutations.py
```

All tests use disposable directories and fixtures, no mount/umount, raw
device, real removable media or privileged operations. Observed: 34
mountinfo fixture cases, 7 actual non-vfat/path rejection cases, 21 real
POSIX directory groups (including byte-exact 4 MiB and collision/lost
mount/cleanup/eject preparation), 16 syscall injection cases (I/O,
ENOSPC, fsync/syncfs, unsupported/uncertain rename, short I/O, bounded
EINTR), and 14 compiling negative mutations rejected. The generated
FAT32 images and independent mtools/fsck oracle from DOS2ai remain a
different layer, not a substitute for kernel vfat acceptance.

## Remaining integration and real acceptance

- Real trusted Linux vfat admission on a designated disposable FAT32 test
  medium, kernel/API feature inspection and media qualification. No physical
  test or command to alter any device is authorized by this source candidate.
- Independent ARMv7 target build/actual HPS test and physical endpoint
  register mapping/transport, session/owner authorization, guest file API,
  controlled unmount/eject and explicit reconciliation of retained artifacts.
- Native AtlasFS import/export with exact receipts and safe commit; no
  direct reuse of the internal journal's CURRENT/generation semantics on
  FAT. Add explicit replace only with independent recovery contract.
- Verify on actual Windows/Linux exchange and deliberate removal/fault
  scenarios using designated disposable media, including safe handling of
  unknown results. Hardware M10 and RC1 still open.

### DOS2aj2s: explizite ARM-Prüfkomponente (kein Boot-Image)

Die separat gebaute Administrator-Komponente `media-preflight` verbindet die
bereits geprüfte exklusive FAT32-Geräteauswahl, Header-Prüfung, eingeschränkte
Offline-Prüfung und optional den zweifach geprüften, abgekoppelten
Schreibschutz-Mount. Sie verlangt Gerätename, Major/Minor, Diskseq und
Zeitlimit explizit. Es gibt keinen automatischen Gerätescan, kein Autostart,
keine Reparatur, keine Anbindung eines Mounts an einen Namensraum und keine
Schreibfreigabe. Die Meldungen unterscheiden Auswahl-, Header- und Prüffehler
und empfehlen keine automatische Wiederholung oder Reparatur.

Der Build erzeugt ausschließlich ein ARM-Userspace-Fragment mit fest
gebundenen Prüfsummen für Checker und seine Bibliotheken. Das Fragment ist
kein bootfähiges System; die Fremd-Binärdateien werden nicht in dieses
Repository aufgenommen. Die Manifestwerte stehen in
`Spec/atlas_hps_media_probe_fragment_v1.json`.

Verifikation: 13 ungültige CLI-Aufrufe auf Cortex-A9-Emulation abgelehnt,
sechs Paketprüfungen (Pin und Zielpfad), drei unabhängige System-VM-Tests
auf Cortex-A9 mit Linux 6.12.117-armmp (gültige Offline-Prüfung, abgekoppelter
RO-Mount, beschädigter Cluster trotz scheinbar sauberem Header).
Die Rohabbilder blieben in allen drei Fällen bytegenau unverändert; nach
jedem CLI-Aufruf ließ sich der exklusive Scope erneut öffnen. Die Ergebnisse
stehen in `Spec/atlas_hps_media_probe_system_results_v1.json`. Das ist noch
kein Test des SoCFPGA-Kernels oder physischer SD-/USB-Medien.

### DOS2aj2t: erste Dateidaten vom überprüften RO-Mount

Der Administrator kann intern bis zu 512 Bytes einer regulären Datei im
Wurzelverzeichnis aus dem abgekoppelten FAT32-Mount lesen. Der Dateiname
ist auf einen kanonischen ASCII-Basisnamen beschränkt, es wird weder ein
Dateideskriptor ausgegeben noch der Mount in den Namensraum eingebunden.
Der Inode wird zuerst ohne Datenzugriff fixiert, der geöffnete Dateideskriptor
muss auf denselben Inode und dieselbe Mount-ID zeigen. Laufzeitprüfungen
des Geräts werden vor und nach jedem Lesezugriff wiederholt. Bei Verlust
des Schreibschutz-Nachweises werden keine Daten freigegeben; der Handle
bleibt dauerhaft gesperrt. Am Dateiende ist ein erfolgreicher Leerblock
erlaubt. Fehlende Dateien und Verzeichnisse werden separat erkannt.

Der ARM-Systemtest las 1025 Bytes in drei Blöcken und zusätzlich einen
über die Sektorgrenze reichenden Block. Weitere Prüfungen umfassten
Teillesen, Dateiende, ungültige Namen, Verzeichnisse und Verlust des
Schreibschutz-Nachweises. Das Rohabbild blieb unverändert. Alle früheren
Offline-/Mount-Fehlerfälle und die drei CLI-Fälle wurden erneut geprüft.
Nachweis: `Spec/atlas_vfat_detached_read_results_v1.json`. Noch kein
AtlasDOS-Gastzugriff, kein physischer USB-Test und keine Schreibfreigabe.

### DOS2aj2u: Zielkernel-Schnittstellen vorgeprüft

Die System-VM-Tests verwenden Linux 6.12 auf Cortex-A9, nicht den
SoCFPGA-Kernel. In einem separaten, rein lesenden Audit wurde der
bereits vollständig gelinkte 5.15.1-Zielkandidat gegen seine exakten
Konfigurations-, ELF- und Image-Prüfsummen geprüft. 23 notwendige
eingebaute Konfigurationsoptionen, 13 gelinkte Symbole, die fünf
ARM-EABI-Systemaufrufe und die Quellen für Diskseq, Mount-ID und
Mount-API sind vorhanden. 40 manipulierte Konfigurations-, Symbol-
und Pfad-/Digest-Fälle wurden abgewiesen. Das Linux-Userspace-Fragment
ist noch nicht in die absichtlich inaktive, isolierte Initramfs
integriert. Weder Boot noch reale Zugriffsfunktion sind dadurch
qualifiziert; keine Schreibfreigabe. Maschinenlesbarer Nachweis:
`Spec/atlas_hps_media_kernel_abi_v1.json`.

### DOS2aj2v: vollständiger Import-Snapshot vom RO-Datenträger

Die Datei kann jetzt als unveränderlicher, bis 4 MiB großer
HPS-Snapshot mit überprüfter SHA-256-Prüfsumme erfasst werden.
Ein einziger fixierter Inode wird in maximal 64-KiB-Leseschritten
geprüft; Dateigröße, Umfang und Gerät werden vor und nach jedem
Block sowie bei Abschluss verifiziert. Dadurch muss der vollständige
Geräte-Nachweis nicht für jedes einzelne 512-Byte-Teilpaket erneut
erzeugt werden. Der vollständige Inhalt wird erst bei Erfolg
ausgegeben, bei Fehler bleiben Zielpuffer unverändert und Digest
und Länge null. Ein optionaler unabhängiger Digest verhindert
die Weiterverarbeitung unerwarteter Daten. Leere Dateien sind erlaubt.

In der isolierten ARM-System-VM wurden 4 MiB einschließlich aller
8.192 Sektoren, Leerdatei, kleine Datei mit Digest-Alias, falscher
Digest, zu kleiner Puffer, Datei über Limit, fehlender Dateiname,
Verzeichnis, Traversal und ein simulierter Verlust des
Schreibschutz-Nachweises während des Lesens geprüft. Alle 7 früheren
Systemfälle und 3 paketierte CLI-Fälle erneut bestanden.
Rohabbilder unverändert. `Spec/atlas_vfat_detached_capture_results_v1.json`.
Dies ist die verifizierte Eingabe für den nachfolgenden AtlasDOS-Import,
noch keine native Dateitransaktion oder reale USB-Freigabe.

### DOS2aj2w: vollständiger FAT32-zu-AtlasFS-Import in ARM-System-VM

Der verifizierte Snapshot wird im HPS über den vorhandenen
durablen AFW1/AFR1-Dateidienst importiert. Die neue
`atlas_file_snapshot_import`-Funktion setzt eine bereits unabhängig
gebundene, exklusive und ruhende Dienstsitzung voraus; sie darf
keinen Owner erzeugen, aktivieren, wechseln oder freigeben. Nur
Neuanlage einer Datei, kein implizites Ersetzen. SHA-256 des
intern kopierten Snapshots wird vor BEGIN erneut geprüft.
Es folgen genau ein BEGIN, 512-Byte-CHUNKs mit CRC32 und genau ein
COMMIT; Echo, Token, Zähler und erwartete Antwortzustände werden
geprüft. Keine Wiederholung von COMMIT, kein automatisches
RELEASE, keine Wiederverwendung einer unklaren Transaktion.

9 Host-Gruppen prüfen echte AtlasFS-Generationen und den unveränderten
Vorgänger, 515 Byte, 0 Byte, 4 MiB, falschen Digest, falsche/aktive
Sitzung, existierenden Namen, gesperrten Sektor, verlorene bzw.
beschädigte Antwort und ungewissen Commit. Bei einem frühen
ARM-VM-Boot wurde `getrandom(GRND_NONBLOCK)` tatsächlich mit
EAGAIN abgewiesen; dadurch blieb der alte Datenbestand erhalten.
Zusätzlicher früher Entropie-Nachweis verweigert jetzt vor BEGIN
mit verständlicher lokaler Meldung, kein unsicherer Zufallsersatz.
Die separate VM nutzt explizit einen gepinnten synthetischen
VirtIO-RNG, die reale Entropiequelle des Zielsystems bleibt offen.

Im vollständigen Cortex-A9-VM-Test wurden 4 MiB von echtem,
schreibgeschütztem FAT32 gelesen, 8.194 AFW1-Aufträge verarbeitet
und über den bestehenden Journal-/Store-Pfad eine neue AtlasFS-
Generation angelegt. Inhalt, alter Dateibestand, neue Image-SHA
(gegen separat erzeugtes Python-Referenzimage) und Journalzustand
stimmen überein. Das externe FAT32-Rohabbild blieb unverändert.
12 native Store-Tests und 9 frühere Interchange-Gruppen erneut PASS.
`Spec/atlas_vfat_native_import_results_v1.json`.
Interner VM-Store ist absichtlich flüchtiges Initramfs; dies
beweist keinen Stromausfall oder physische Persistenz. Keine
Änderung der Hardware, Gast-ROM-ABI, reale USB-Freigabe oder
automatische Einbindung in den AtlasDOS-Launcher.

### DOS2aj2x: DIR-Suchmasken und explizite FAT32-Diagnose

Der abgekoppelte RO-Mount unterstützt nun eine sortierte, begrenzte
Wurzelverzeichnisliste (maximal 256 Ergebnisse, 4.096 untersuchte
Einträge). ASCII-8.3-Dateinamen werden wie in AtlasOS DIR ohne
Beachtung der Groß-/Kleinschreibung gefiltert: `*.BAS`, `W*.*`,
`TEST?.C`; `*.*` enthält auch Dateien ohne Erweiterung.
Verzeichnisse, nicht unterstützte Namen, übergroße Dateien und
reservierte Recovery-Artefakte werden in getrennten Zählern
ausgewiesen. Ungültige Masken, zu kleiner Ergebnispuffer und
Geräteverlust liefern keinen Teilkatalog. Mount-ID und Gerät werden
unabhängig vor, während und nach dem Lesen geprüft.

5.114 unabhängige Maskenprüfungen gegen Regex-Referenz und tatsächlicher
ARM-Systemtest mit zehn FAT32-Einträgen, sechs portablen Dateien und
vier ausgeschlossenen Einträgen PASS. Der ARM-CLI wurden die expliziten
Administratormodi `--list … MASK` und `--capture-info … FILE`
hinzugefügt; keine Datei wird ausgegeben oder importiert, nur
Dateiname/Größe bzw. Länge/SHA-256. Fünf CLI-Systemfälle und 20
ungültige CLI-Aufrufe bestanden; die Rohabbilder blieben unverändert.

Gezählter Kostenvergleich: 4 MiB wurden in 64 × 64 KiB gelesen und
der tatsächliche RO-Mount-Nachweis 130-mal ausgeführt. Beim einzelnen
512-Byte-Blockzugriff wären für 8.192 Blöcke 16.384 solche
vor/nach-Prüfungen erforderlich (126-fach mehr). Das sind gezählte
Aufrufe, keine physischen Taktzyklen oder Bandbreitenmessung.
Der native AFW1-Transfer bleibt bei 512-Byte-Chunks. Nachweise:
`Spec/atlas_vfat_detached_dir_results_v1.json`,
`Spec/atlas_vfat_detached_capture_results_v1.json`.
Kein native DIR-Gastpfad für das externe Medium, keine echte
USB-Freigabe oder Schreibfreigabe.

### DOS2aj2y: kontrollierte Übergangsexperimente (nur Wegwerf-VM)

Auf einem ausschließlich synthetischen FAT32-Rohabbild erlaubt der
Linux-Mount-API-Aufruf die Vorbereitung desselben Superblocks auf RW,
während der Mount selbst RO bleibt. Der echte Dirty-Bit-Wechsel
wurde unabhängig gelesen; ein Dateierstellungsversuch blieb EROFS.
Der Rückweg RO stellt sämtliche ursprünglichen Bytes wieder her.
In einem zweiten Experiment wurde genau dieses Mountobjekt zunächst
RO in das feste private Testverzeichnis verschoben, das ursprüngliche
ganze Disk-Inventar verglichen, erst im Fixture explizit RW
freigegeben. Der vorhandene kontrollierte Exchange-Pfad schrieb
eine neue Testdatei, las diese und das unberührte Original zurück,
flushte und mountete regulär aus. Unabhängige Offline-Prüfung und
mtools-Verzeichnis/Dateien stimmen exakt.

Die neue Produktions-Hilfsfunktion beobachtet lediglich die eine
erwartete RO-Einhängung mit vorbereitetem RW-Superblock unter
Beibehaltung von Diskseq, Geometrie, ganzem ursprünglichem
Disk-Inventar, privatem Namensraum und nodev/nosuid/noexec.
68 Scope-Fälle (25 zusätzliche) und bisherige Release-/Receipt-
Prüfungen bestanden. Fehlende/abweichende Nachweise bleiben
dauerhaft gesperrt. Der tatsächliche gelinkte 5.15.1-Zielkandidat
enthält die drei zusätzlichen Mount-API-Systemaufrufe und die
FAT-Remount-Routinen; die Zielkernel-Quellen zeigen, dass der
Dirty-Markierungsschreibfehler nicht durch den Remount-Rückgabewert
sicher erkennbar ist. Daher unabhängige Dirty-State-Prüfung zwingend,
kein Schreibzugriff bei fehlendem Nachweis. 45 mutierte ABI-
Nachweise abgewiesen. Vollständiger Produktionszustandsautomat,
Post-Enable-Inventarbindung, Fehler- und Stromausfallpfade,
echter HPS-Boot und physische Freigabe bleiben offen.
Siehe `Spec/atlas_vfat_same_mount_transition_v1.md` und
`Spec/atlas_vfat_same_mount_transition_results_v1.json`.
