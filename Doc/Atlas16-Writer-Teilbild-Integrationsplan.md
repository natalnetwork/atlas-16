# AtlasWriter: geschützte Teilbild-Integration in den Document-ROM

Entwurfsstand 01.01.2027, keine neue physische Freigabe. Die Referenz und der isolierte Wort-Helfer sind bereits verifiziert (`Tools/atlas_writer_append_damage.py`, `Spec/atlas_writer_append_word_rtl_v1.json`). Die Integration muss die bisherige geschützte Datei-/Dokumentarchitektur erhalten.

## Ressourcenentscheidung

Exakte Ausgangsfassung `d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e`: 830 freie gemeinsame ROM-Wörter. Freie Overlay-Wörter: Bank 0: 923; 1: 916; 2: 4669; 3: 346; 4: 5239; 5: 1991; 6: 641; 7: 1242. Der eigentliche Planner/Replay gehört daher in eine geprüfte Overlay-Seite (vorzugsweise 4), nicht in den heißen gemeinsamen Scheduler. Sprung, Rücksprung, IRQ- und Datenbank-Sicherung bleiben in einer kleinen gemeinsamen Schnittstelle.

Die ältere GFX2c-Receipt-Prototypbelegung RAM3616–3839 kollidiert mit dem inzwischen entwickelten geschützten DOS-/Dokumentdienst: 179 der 224 Adressen haben in der aktuellen Quellassemblierung direkte Referenzen (1.930 Referenzen insgesamt). Manche sind Konstanten, viele aber sichtbare Datenzugriffe. Beispiel RAM3616/3617 gehört bereits zum Schreibdienst, RAM3776 zum Dokument-Wire-Protokoll. Kein einfaches Kopieren oder Überlagern des alten Scratchbereichs. Bestehende Datei- und Dokumentbesitzverträge haben Vorrang.

## Vorgeschlagene Struktur (noch keine Reservierung)

Ein zusätzlicher geprüfter, exklusiver 4096-Wort-Datenbankbereich im reservierten Atlas-DDR genügt für zwei kleine Surface-Receipts, gemeinsamen exakten Font-Snapshot (2003 Wörter), Maskenliste und Status. Die zunächst nur erwogene Bank 222 liegt außerhalb bekannter App-/Font-/DOS-Bänke 208–221 und der Bildflächen, muss aber vor Vergabe gegen sämtliche sonstigen Speicherverbraucher und die realen Bank-Zugriffsregeln geprüft werden. Keine Annahme über freien physischen Speicher allein aus einer fehlenden Quellreferenz. Mit 128 MiB ist der Platz nicht das Problem; der Nachweis exklusiver Zuständigkeit ist entscheidend.

## Reihenfolge

1. Den gemeinsamen Frame-/Font-Eingang und die vorhandene native Present/Drain-Kette exakt identifizieren. Alle Pfade erfassen, die eine vollständige Fläche, Font, Modus, Cursor oder Besitzer verändern könnten. Der geschützte Writer muss weiterhin seine bisherige exakte Executable-Identität nachweisen.
2. Einen neuen Bankbereich mit enger Zugriffsliste und separatem Rückgabe-Token entwerfen. Vor jedem Schreibzugriff den Zielbankindex, Bereich und Front/Back-Identität prüfen; kein Zugriff auf den aktiven Scanout. Alle Receipts beim Wechsel der App bzw. eines Fonts, beim Reset, bei Schreibdienstfehlern oder ungewissem Displayzustand widerrufen.
3. Zunächst ausschließlich vollständige Frames rendern und nach erfolgreichem Present die erwarteten zwei Receipts erzeugen. Capture-only darf keine neue Reparaturberechtigung erzeugen. Tests: stale Owner, fehlender Drain, alte/gleiche Generation, fehlerhafter Font, falsche Zielbank, verlorenes ACK, unterbrochener Speicherdienst, Rückkehr aus TEXT und BASIC.
4. Erst danach die eng begrenzte Append/Backspace-Reparatur zulassen, ausgelöst nur vom geprüften Writer. Das alte Back-Frame und neue Ziel-Frame bestimmen die geänderten Bytes; die sichtbare Frontfläche wird nicht als Quelle verwendet. Alle nicht qualifizierten Fälle nehmen unverändert den vollständigen Renderer. Jeder einzelne maskierte Schreibzugriff muss erfolgreich abgeschlossen sein, bevor das vorhandene Present ausgelöst und die neue Generation veröffentlicht wird.
5. Actual RTL: vollständige 1280×720-Frame-Vergleiche mit der bisherigen nativen Version für Einfügen, Zurücklöschen, Cursorbewegung, F1, Fontauswahl und Datei-Speichern. Erst dann echte Taktzahlen vom Tastendruck über Berechnung/DDR bis Present ausweisen. Die bereits gemessenen isolierten maximal 38.423 Helfer-Takte sind nur ein Zwischenergebnis.

Die bisherige 45-MHz-Quell- und Hardwareabnahme bleibt eine unabhängige Priorität; dieser Optimierungsentwurf verändert keine freigegebenen ROM-Pins, keine HPS-Interfaces und keine Qsys-/PLL-Dateien.

Audit reproduzieren: `PYTHONPATH=Tools:Software/tools python Tools/audit_atlas_writer_damage_integration.py`. Der Audit bindet den exakten ROM-Fingerprint und berichtet die direkten Quellreferenzen; indirekte Adressbereiche und deren Lebensdauer sind im nächsten Schritt gesondert nachzuweisen.
