# HDL-Kompatibilität: reservierter Instanzname und CDC-Hierarchie

Ein zusätzlicher Verilator-5.032-Lauf über sämtliche für die
bestehende native Grafikanzeige ausgewählten Designquellen hatte
vier Syntaxfehler gemeldet. Die Ursache war nicht der Datenpfad,
sondern der Instanzname `mailbox`. SystemVerilog verwendet dieses
Wort für einen Testbench-Datentyp. Dass Icarus 12 den Namen in
diesen vier Deklarationen toleriert, macht ihn nicht portabel.

## Kontrollierte Änderung

| Modul | Neuer Instanzname |
|---|---|
| atlas_hdmi_audio_bridge | mailbox_inst |
| atlas_ne2000_bulk_launch_cdc | mailbox_inst |
| atlas_ne2000_bulk_stage_cdc | mailbox_inst |
| atlas_ne2000_bulk_tx_cdc | mailbox_inst |

Die Modulnamen, Parameter, Ports, Datenbreiten und sämtliche
Logik bleiben gleich. Der neue Bezeichner ersetzt ausschließlich
die vier alten Instanznamen. Durch die umgekehrte Ersetzung lassen
sich die exakten vorherigen Bytes aller 19 betroffenen bestehenden
Dateien wiederherstellen (vier RTL-Quellen, acht Tcl-Dateien,
sieben Python-Strukturtests).

Eine reine RTL-Umbenennung wäre unzureichend: Timing-Constraints
selektieren konkrete hierarchische Register. Für Quartus/TimeQuest
ändert sich genau das Segment
`atlas_ne2000_cdc_mailbox:mailbox|` zu
`atlas_ne2000_cdc_mailbox:mailbox_inst|`.
Die 18 Segmente in Kandidaten und unabhängigen Tcl-Mock-Hierarchien
werden zusammen mit den 162 entsprechenden abgeflachten
Yosys-Netzpfaden in den Python-Tests aktualisiert.
Beispielsweise wird `staging.mailbox.request_sync` zu
`staging.mailbox_inst.request_sync`.

Kein breiter Wildcard-Ersatz, keine zusätzlichen False Paths,
keine Änderung an Clock-Zuordnungen, Synchronisationsketten,
Resetfreigaben, Launch/Capture-Paaren oder Datenbudgets.
Bestehende Quartus-Kandidaten bleiben ausdrücklich nicht produktiv
eingebunden; nur ihre Namensselektoren werden korrigiert.

## Prüfung und Grenzen

- Der neue Test `Tools/test_hdl_mailbox_compat.py` reproduziert
  den ursprünglichen Syntaxfehler ohne Änderungen (vier Meldungen).
  Nach der Änderung werden alle 135 ausgewählten Design- und
  Fixture-Dateien geparst; die gewählte bestehende native Grafik-
  Testhierarchie wird erfolgreich elaboriert. 385 nichtfatale
  Verilator-Warnungen bleiben (101 PINMISSING, 139 TIMESCALEMOD,
  1 UNOPTFLAT, 33 WIDTHEXPAND, 111 WIDTHTRUNC).
  Dies ist keine warnungsfreie oder vollständige Quartus-Synthese.
- Statischer Test auf exakt 180 umbenannte Hierarchie-Referenzen
  und keine alten Namen in den Kandidaten und Strukturtests.
  Vier separate Stale-Name-Mutanten (je ein alter Selektor in
  einer Kopie des Kandidaten) müssen mit der ansonsten korrekten
  Mock-Hierarchie **vor Ausgabe irgendeiner Timing-Ausnahme**
  scheitern.
- Icarus-Audio-Bridge, sieben NE2000-CDC-Tests mit unabhängigen
  Clock-Verhältnissen und Yosys-Strukturprüfungen, sowie alle
  acht Tcl-Constraint-Profile werden vor und nach der Umbenennung
  mit denselben Fixtures ausgeführt. Die Prüfer vergleichen
  vollständige PASS-Texte und simulierte Finish-Zeitpunkte.
  Der feste maschinenlesbare Ledger hält SHA256 der normalisierten
  Ergebniszeilen und die Anzahl expliziter RTL-Prüfungen fest.
- Die Yosys-Tests greifen direkt auf die real elaborierten,
  abgeflachten Registerpfade zu. Sie prüfen Uhrendomäne,
  Synchronisations- und Resetkette, die gesamte Breite der
  gekoppelten Datensignale, Speicherformen und unzulässige rohe
  CDC-Verbindungen. Die größte autorisierte Zusammensetzung
  bleibt bei 9.388 FF-Bits, 2.391 gekoppelten Capture-Bits,
  28 Kontrollpfaden und 20 Reset-Ketten-Namen. Das ist eine
  logische Strukturprüfung, keine Hersteller-STA.
- Die Tcl-Mocks prüfen exakt ausgewählte Register und
  Clock-Zuordnungen. Der spätere tatsächliche TimeQuest-Lauf
  muss die Namen der synthetisierten DE10-Nano-Netzliste und
  alle Zeitbudgets bestätigen. Der bestehende Schutz bleibt
  geschlossen, wenn eine Auswahl fehlt oder widersprüchlich ist.

Reproduktion (offizielle Werkzeuge müssen lokal vorhanden sein):

```sh
python Tools/test_hdl_mailbox_compat.py --verilator <path>
python Tools/test_hdl_mailbox_compat.py --verilator <path> \
    --full --iverilog-root <root> --yosys <path>
```

Der zweite Aufruf vergleicht den erneut ermittelten Ledger direkt mit
[atlas_hdl_mailbox_name_paired_v1.json](atlas_hdl_mailbox_name_paired_v1.json).
Dies ändert weder AtlasOS-ROM, SDK noch physische Hardware.
