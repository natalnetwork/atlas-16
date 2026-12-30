# ROMBANK9f — expliziter ATB2-Hostclient

ATB2/ATO2/IR2 ist ein eigenes Profil für acht 8-KiW-Bänke und
24 KiW Common ROM. Die CPU sieht weiterhin 32 KiW. Dieser Client
verwendet nur einen injizierten, vertrauenswürdigen, geordneten
relativen 32-Bit-Wortregisterbus. Er enthält keinerlei MMIO-Adresse,
Netzwerkzugriff, Qsys- oder Boardbindung. Der bisherige ATB1-Client
und das vierseitige SDK bleiben unverändert.

## Status und Transaktionsgrenzen

`RegisterTransportV2.read_status()` prüft ATB2 und ATO2 explizit,
lehnt offene Transaktionen, reservierte Felder und widersprüchliche
Statusbits ab und liest die beiden getrennten 17-Bit-Zähler (Register
5 und 15) sowie acht Digestwörter zweimal. Identität, Epoche,
Sequenz und Status müssen vor, zwischen und nach beiden vollständigen
Snapshots unverändert sein. Nach höchstens drei Versuchen wird eine
unklare Abfrage verworfen. Die Zähler dürfen 90.112 Wörter nicht
überschreiten, der Prüf-Zähler nie größer als der Schreib-Zähler sein.
Das ist eine konservative Konsistenzprüfung unter exklusiver
Eigentümerschaft, keine atomare physische Mehrwort-Leseoperation.
Ein solcher Snapshot ist allein keine Lade- oder Ausführungsberechtigung.

Vor GO prüft `exchange(Request(...))` die exakten Profilkennungen,
gültige Lease, Leerlauf, aktuelle Epoche/Sequenz, kanonische Felder
und leeres Staging. Adresse 0–90.111 und Instruktionswort 0–65.535
werden getrennt übertragen. Alle 13 Felder einschließlich explizitem
Null-Wort in Register 36 sind obligatorisch. Der Client liest
Stagingmaske 0x1fff, Profil und Live-Identität vor GO erneut; eine
Abweichung darf keine Operation starten.

Danach gibt es höchstens 256 Poll-Lesevorgänge; ein eingereichter
Request wird nie automatisch wiederholt. Bei sichtbarer Antwort
vergleicht der Client zweimal die drei stabilen Reply-Register,
umgeben von kontrollierten Profil-/Status-/Identitätsabfragen.
Nur ein fehlerfreies erwartetes Epoch-/Sequenzpaar, passender
Antwortcode, vollständig geleerte Readback-Verifikation und korrektes
Wort darf ACK erhalten. HALT muss seine
Epoche genau um eins erhöhen und die nächste Sequenz auf null
setzen; die übrigen Requests erhöhen die Sequenz genau um eins.
Ein ACK bindet die überprüfte Identität ausdrücklich. Anschließend
werden Profil, Lease, geleerter Transaktionszustand und Live-Identität
erneut kontrolliert. RUN muss die laufende Phase, veröffentlichtes
Bild und aufgehobenen Hold liefern.

`load_pinned(..., profile=8)` bindet diese Transaktionen an ein
vorher unabhängig gepinntes, unveränderliches IR2-Image. Es prüft
jedes geschriebene und zurückgelesene Wort, den vollen SHA-256 und
die exakten Phasen/Extent-Zähler. COMMIT bleibt gehalten. Ein
bloßes gelesenes RUN-Reply lässt die CPU nicht laufen. Erst das
bestätigte, identitätsgebundene RUN-ACK erlaubt die Freigabe.
Fehler/Timeout/unklarer ACK bedeuten keine Wiederholung: der
übergeordnete Loader entzieht die externe Lease und prüft tatsächlichen
Hold, unveröffentlichtes Bild und geleerte Übertragung. Wenn dieser
Nachweis fehlt, meldet er ausdrücklich unbestätigte Revokation.
Aufrufer, die statt `load_pinned` unmittelbar `exchange` verwenden,
müssen nach einer unklaren Transaktion ebenfalls revokieren und
den Zustand nachweisen. Der relative Client ist keine unabhängige
Revokationsinstanz.

## Logische Abnahme

Das separate Test-Top `atlas_overlay_reg2_cosim_top` verbindet
die tatsächliche ATB2-Brücke mit der isolierten ATO2-CPU-Instanz,
synchronem Acht-Bank-Store und echter Hack+-CPU. Der C++-Adapter
führt ausschließlich simulierte relative 32-Bit-Zugriffe aus.
Das Python-Hauptprogramm lädt das echte gepinnte 90.112-Wort-IR2,
führt COMMIT/RUN aus und prüft alle acht native Signaturen sowie
den erhaltenen D-Wert beim Bankwechsel. Vor dem RUN-ACK sind
keine CPU-Retirements und Bankwechsel erlaubt. Ein fehlerhafter
Antwort-Read sowie ein tatsächlich konsumierter, aber hostseitig
verlorener RUN-ACK dürfen kein Retrying auslösen.

Die erste vollständige erfolgreiche RUN-Probe benötigt 180.228
Requests und exakt ebenso viele ACKs, 7.125.011 Wortregister-Reads,
3.063.876 Writes und 10.189.904 logische Takte (einschließlich
Statusabfragen und 1.000 nachgelagerter CPU-Takte); 49.152
Adressübertragungen oberhalb 65.535, davon 24.576 CHECKs.
Diese Zahlen sind ein reproduzierbares Kaltladebudget, keine
Anwendungsgeschwindigkeit oder physische HPS-Bandbreite.
Siehe [festes Budget](atlas_overlay_register_client_v2_budget.json).

Insgesamt 540.684 GO, 540.681 ACK, 21.375.051 Reads,
9.191.619 Writes und 30.568.015 logische Takte, einschließlich
der Fehler- und Wiederanlaufversuche. Falsche Antwort-Identität,
verfälschtes letztes CHECK-Wort und tatsächlicher verlorener
RUN-ACK wurden kontrolliert revokiert; ein verweigerter
Supervisor-Entzug wurde ausdrücklich als unbestätigt erkannt,
danach im Test explizit tatsächlich bereinigt. Keine
Retirements nach bestätigter Revokation. 72 gezielte
Boundary-Testfälle und 13 semantisch mutierte Clients
prüfen auch falsche Profilkennungen, getrennte Zähler und
ausstehendes Readback. Alte ATB1-Hostprobe und ATB2-RTL-Budget
bleiben exakt unverändert. Die achtseitige Test-CPU hat hier
keinen angeschlossenen IRQ; die früheren IRQ-Fälle sind getrennte
Abnahmen.

```sh
python Tools/test_atlas_overlay_register_client_v2_unit.py
python Tools/test_atlas_overlay_register_client_v2_mutations.py
python Tools/test_atlas_overlay_register_client_v2.py --verilator /path/to/verilator
python Tools/test_atlas_overlay_register_client.py --verilator /path/to/verilator
```

Der nächste Schritt ist die getrennte asynchrone geschützte
ATB2-Registertransport-/Supervisor-Integration mit Reset- und
Leaseverlusttests. Die Qsys-/HPS-Integration, Quartus-Fit/Timing,
physische 8-Bank-ROM-Verteilung und Hardwareabnahme bleiben offen.
