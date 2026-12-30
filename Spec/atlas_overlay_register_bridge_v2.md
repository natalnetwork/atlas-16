# ATB2 — relative 32-Bit-Registerbrücke für acht ROM-Bänke (ROMBANK9e)

Die bestehende ATB1-Registerbrücke bleibt byteidentisch. Ihre
16-Bit-Adresse und 3-Bit-Seitenanzahl reichen für den explizit
genehmigten Acht-Bank-Ausbau nicht aus. ATB2 ist eine neue, separat
instanziierbare logische Brücke für ATO2 mit MAX_PAGES=8.
Sie ist zunächst gleichgetaktet, nicht in der produktiven
Atlas16-Top-Hierarchie oder dem Qsys-Projekt eingebunden.
Die CPU-Sicht bleibt 32 KiW: 24 KiW gemeinsam plus eine von
acht 8-KiW-Bänken. Der physische Instruktionsspeicher enthält
90.112 Wörter (176 KiB), die höchste Adresse ist 90.111.

## Erweiterte Register ohne stilles ATO1-Fallback

Der äußere Bus behält sechs relative Wort-Adressbits, vier
Byte-Enables, eigene Read/Write-Strobes und 32-Bit-Wörter.
Die neue Instanz gibt die explizite Kennung ATB2 aus. Der
tatsächlich angeschlossene Typ muss ATO2 sein; sonst sind
die lokale Lease-Anzeige, Request und Response-ACK maskiert,
und der nächste Takt löscht den lokalen Transaktionszustand.
Die Kennungen ersetzen nicht den vertrauenswürdigen Supervisor.

| Wort | Byte (relativ) | R/W | ATB2-Inhalt |
|---:|---:|:---:|---|
| 0 | 0x00 | R | 0x41544232 (ATB2) |
| 1 | 0x04 | R | Status, siehe unten |
| 2 | 0x08 | R | angeschlossene ATO-Kennung, erforderlich 0x41544f32 |
| 3 | 0x0C | R | aktuelle volatile Epoche |
| 4 | 0x10 | R | nächste Sequenz |
| 5 | 0x14 | R | geschrieben [16:0], [31:17] Null |
| 6–13 | 0x18–0x34 | R | verifizierter SHA-256, MSW zuerst |
| 14 | 0x38 | R | 13-Bit-Stagingmaske, [31:13] Null |
| 15 | 0x3C | R | verifiziert [16:0], [31:17] Null |
| 16 | 0x40 | W | Opcode [3:0], Seitenanzahl [7:4], [31:8] Null |
| 17 | 0x44 | W | Request-Epoche |
| 18 | 0x48 | W | Request-Sequenz |
| 19 | 0x4C | W | Adresse [16:0], [31:17] muss Null sein |
| 20–27 | 0x50–0x6C | W | erwarteter SHA-256, MSW zuerst |
| 28 | 0x70 | W | GO, 0x474f2121 |
| 29 | 0x74 | W | CLR, 0x434c5221 (nur lokales Idle-Staging) |
| 30 | 0x78 | R | Reply-Epoche |
| 31 | 0x7C | R | Reply-Sequenz |
| 32 | 0x80 | R | tatsächliches Wort [31:16], Code [3:0], [15:4] Null |
| 33 | 0x84 | W | ACK-Epoche |
| 34 | 0x88 | W | ACK-Sequenz |
| 35 | 0x8C | W | ACK, 0x41434b21 |
| 36 | 0x90 | W | Instruktionswort [15:0], [31:16] muss Null sein |
| 37–63 | 0x94–0xFC | — | reserviert |

Statusbits 0–12 behalten die bisherige Bedeutung: Lease aktiv,
Kommando offen, Antwort sichtbar, lokaler Busfehler, Host-Hold,
CPU blockiert, Bild veröffentlicht, Upload aktiv, Verifikation
ausstehend und Phase [12:9]. Die veröffentlichte Seitenzahl
steht in [16:13], Loaderfehler in Bit 17, noch nicht akzeptierter
Request in Bit 18; [31:19] Null. Status und beide Zähler sind
live und separat zu lesen; der zukünftige Host-Client muss
die vollständige Identität/Statuskonsistenz vor und nach
mehrteiligen Abfragen prüfen.

Stagingbits 0–3 sind Control, Epoche, Sequenz und Adresse. Bits
4–11 sind die acht Digestwörter. Bit 12 ist das neue getrennte
Instruktionswort. Ein unvollständiges Staging (auch ein
fehlendes explizites Null-Wort) oder falsche/reservierte Bits
setzen den lokalen Fehler. GO verlangt 0x1fff, richtige
Kennung, aktive externe Lease, keine ausstehende Antwort, kein
offenes Kommando und keinen Fehler. Steuer-/Staging-Writes
während des offenen Kommandos können dessen Payload nicht
verändern. Die tatsächliche ATO2-Engine prüft Seitenanzahl,
Reihenfolge, Kapazität, Identität, Digest sowie Phase weiter
selbst; keine akzeptierte relative Busoperation beweist einen
gültigen Upload.

Ein bestätigtes RUN-Acknowledge braucht wie ATB1 die exakte
Antwortidentität und das vollständige ACK-Wort; ein bloßer
Antwort-Read beendet nicht den Hold. Externer Leaseverlust
maskiert auch einen gleichzeitig angebotenen gültigen ACK.
Die ATO-Kennung ist bei der realen Instanz konstant. Die
zusätzliche Profilprüfung verhindert eine falsch verdrahtete
lokale ATO-Version, sie ist **keine eigene Revokationsinstanz**:
Eine bereits angenommene Operation wird bei einem simulierten
Namens-/Kennungswechsel nicht zurückgerollt. Ein vertrauenswürdiger
Supervisor muss die darunterliegende Lease entziehen und den
Transport kontrolliert leeren, insbesondere nach jeder
unklaren Antwort.

## Abnahme auf logischem Registerbus

Erweiterung der bestehenden tatsächlichen ATB1-RTL-Testanordnung:
separate ATB2-Instanz, tatsächliche ATO2-Engine und synchroner
Store mit acht Bänken. Kein Host-MMIO, keine HPS-Bridge, kein
FPGA-Programming. Das unabhängige Python-Programm erzeugt
90.112 gepinnte 16-Bit-Wörter im Little-Endian-Format; die RTL
benutzt eine unabhängig berechnete Wertfunktion. Zwei vollständige
Bilder werden Wort für Wort beschrieben und zurückgelesen, der
tatsächliche SHA-256 verglichen, bei COMMIT ausdrücklich gehalten.
Die Testprobe liest beide Zähler bei 65.535, 65.536 und 90.112,
prüft getrennte Zähler und die tatsächlich publizierte Seitenzahl
8. Nach korrektem RUN-ACK wählt der Test von einer zulässigen
Common-PC-Adresse alle acht nativen Bänke und liest jeweils
deren erstes/letztes tatsächlich gespeichertes Wort. Dabei
wird der Store geprüft, nicht ein vollständiges CPU-Programm;
dessen isolierte Ausführung wurde bereits in ROMBANK9d mit
ATO2 gezeigt.

Weitere Tests: neunte Seite, Adresse genau 90.112,
nicht-null reservierte Control-/Adress-/Wortbits, fehlendes
dreizehntes Stagingfeld, Teilzugriffe, doppelte GO-Schreibvorgänge,
Backpressure, ungültige Antwort-ACK-Identität, altes Epochenpaar,
falsches ATO-Profil vor/nach Staging, Leaseverlust vor Request und
gleichzeitig mit exaktem RUN-ACK. Zähler vergleichen je eine
angenommene Transaktion mit genau einem ACK (außer der
ausdrücklich revokierten letzten RUN-Transaktion).
Die Testprobe weist außerdem nach, dass die CPU im Modell
niemals vor Phase RUNNING freigegeben wird.

ATB1-Regression unmittelbar vorher: 4.327.928 Checks,
131.081 Antworten, 1.312.959 Reads, 2.097.349 Writes,
6.820.665 logische Takte, exakt wie zuvor dokumentiert.
ATB2 hat getrennte Datenbreiten und eine zusätzliche Staging-
Operation pro Request. Seine separaten Werte stehen in der
[festen Budgetdatei](atlas_overlay_register_bridge_v2_budget.json).
Das ist kein gleich großer Vergleich zweier Hardwarevarianten:
Die achtseitigen Bilder sind größer, die Busprotokolle haben
verschiedene Stagingzahlen, und es gibt keine physische
Wartezeitmessung.

```sh
python Tools/test_atlas_overlay_register_bridge_v2.py --verilator <path>
python Tools/test_atlas_overlay_register_bridge_v2.py --verilator <path> --mutations
```

Nächste Schritte: expliziter ATB2-Hostclient, geschützter
asynchroner Registertransport, kontrollierte Reset-/Lease-
Rekonziliation, tatsächliche HPS-Integration, Quartus-Fit und
physische Abnahme. Bestehende ATB1-/ATO1- und SDK32-Profile
werden hierfür nicht automatisch umgeschaltet.

Generische Yosys-Strukturprüfung (optional zusätzlich `--yosys <path>`):
ATB1 258 optimierte RTL-Zellen/440 FF-Bits, ATB2 277/443.
Die beiden Netze sind latchfrei und ohne kombinatorischen SCC.
Drei zusätzliche FF-Bits entsprechen den erweiterten
Adress-/Seiten-/Maskenfeldern; keine Aussage über ALMs oder
physische Timingreserve. Standalone-Verilator-Lint der ATB2-Brücke
ist fehler- und warnungsfrei. Die Gesamtquellliste erhält den
zusätzlichen nichtfatalen TIMESCALEMOD-Hinweis wie bei ATB1
und bleibt ohne Syntaxfehler.
