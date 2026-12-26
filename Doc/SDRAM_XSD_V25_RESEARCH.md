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

### M3e12 — isolierter Init-/Refresh-Scheduler

`atlas_xsd_maintenance.sv` arbeitet auf einer logischen 50-MHz-
Kommandoschnittstelle, ohne FPGA-Pinbindung. Power-Wait 10.000 Takte,
NOP mit DQM=11; jeder Chip separat PRE ALL, REF, REF, MRS 0x0233,
mit tRP 2, tRFC 4 und tMRD 2 Takten. Erst nach beiden Initialisierungen
wird der Worker zugelassen. Nach 220 Takten seit Wartungsabschluss
werden keine neuen Aufträge gewährt. Ein bereits angenommener
maximal 96-Takt-Worker darf seine geschlossene Transaktion beenden;
anschließend je Chip PRE ALL und REF. Bei überlangem Worker (Alter
330 Takte) Sticky Deadline Fault; niemals Wartungsbefehl gegen den
Worker erzwingen. Row-closed-Vertrag und vom Antwortstau unabhängiger
Worker-Busy sind **verbindliche Voraussetzungen**, noch nicht integriert.
Das Testmodell überwacht die tatsächlichen Kommandotakte und
≤350 Takte pro Chip zwischen Refresh-Kommandos, sowie beide
Initialisierungen, Grenzlast, Fehler und Reset; kein SDRAM-Silizium-
oder PHY-Timingmodell.

### M3e13 — nächster isolierter Worker

`atlas_xsd_transfer.sv` soll die bereits definierte logische 26-Bit-
Wort-/Burst-Schnittstelle auf ACT, READ BL8, WRITE single, PRE und NOP
abbilden. Taktvertrag auf der logischen Ebene: READ bei T; CL3 treibt
erste SDRAM-Daten nach T+3, der später zu implementierende PHY
liefert sie zum Abtasten auf T+4. Acht Musterworte am Stück empfangen,
32x16 Ergebnisbuffer, keine wartende Client-Antwort hält den
physischen Worker busy. Für jede aligned BL8-Teiltransaktion
getrennte ACT/PRE, so dass Adressbit/DQM-Alias und Chipwechsel keine
noch laufenden Daten stören. Höchstens 5 Teilbursts, <=96 Takte
Worker-Busy. Tests: unabhängiges SDRAM-Kommandofixture, tRCD/tRP/tRAS/tWR,
DQM während Daten, zwei Chips/Banken/Rows, unaligned/1..32 Wörter,
Fehler/Backpressure. Erst anschließend Maintenance+Worker-DUT gemeinsam
mit korrekter Besitz-/Refreshprüfung testen, dann PHY/Quartus und
Hardware-MemTest.

M3e13 umgesetzt und simuliert: `Hardware/atlas_xsd_transfer.sv`
liefert alle Längen 1–32 bei beliebigem Startoffset, schreibt exakt
ein Wort, splittet Row-/Bank-/Chipgrenzen durch je einen geschlossenen
ACT/BL8/PRE-Zyklus, verarbeitet Response-Backpressure vollständig
außerhalb der physischen Busbelegung. In Kommandofixture maximal 80
Busy-Takte, kleiner als 96-Takt-Reservierung. Physischer CL3/PHY-
READ+4-Vertrag ist noch nicht verifiziert. Der Worker und
Maintenance sind bisher separat getestet.

M3e14 `atlas_xsd_backend.sv` kombiniert Maintenance und Worker,
Busbesitz ohne GPIO-Bindung, NOP/DQM=11 außerhalb beider Besitzer,
DQ nur bei WRITE. Wiederverwendbares simulations-only Modell
`Hardware/sim/xsd_command_model.sv`: 264 logische Requests, 4263
Responses, 189 Ref-Zyklen je Chip, max Refresh-Abstand 314 von 350
Takten, max Worker-Busy 80 von 96. Antwort-Backpressure über viele
Refreshperioden hält physische Busbelegung frei. Modellprüfungen
deutlich enger als bisheriger synthetischer Burst-Backendvertrag;
kein tatsächlicher PHY-/Board-Nachweis.

M3e15 tatsächlicher logisch implementierter Backend-Controller
(einschließlich Refresh und BL8) im Q16-Grafikpfad mit zwei
saturierten konkurrierenden Lesemastern: 131.072/131.072 8bpp-Pixel
bei 65.536 Videoworten und 14.750/14.749 Konkurrenzantworten in
einem Standardrasterframe bei 50/25MHz. Alle vier Frames und
unabhängige 6.184.000 SDRAM-Command-Level-Prüfungen PASS.
`python3 Tools/test_xsd_rtl.py --graphics`. Keine Aussage über
analoge Signalqualität, physische Bitfehler oder FPGA-Timing.

M3e16 PHY-Entwurf: Kommandos und Write/OE fallen zwischen zwei
steigenden 50-MHz-Logikflanken; SDRAM übernimmt nächste steigende
Flanke des weitergeleiteten DDR-Takts. CL3-Daten mit tAC(max) 5,4 ns
(-7) nach steigender Flanke werden auf der folgenden fallenden FPGA-
Flanke aufgenommen und am nächsten steigenden Takt (READ+4) an den
Transferworker geliefert. Logische Fixture mit idealem Forwarded-
Clock und 5,4 ns modellierter Geräteverzögerung PASS; falsche Phase
FAIL. [ALTDDIO IP Guide](https://www.intel.com/programmable/technical-pdfs/683148.pdf).
Zielprimitive ALTDDIO_OUT für echte Clock-Pin-Ausgabe ist erst mit
Quartus zu prüfen. Effektive Setup-/Hold-Marge inklusive Clock-,
Board-, Routing- und Tristate-Enable-Skew erfordert TimeQuest und
gegebenenfalls gemessene/konservative verifizierte Boardgrenzen.

M3e17: Eigenständiges Projekt `Hardware/sdram_selftest/xsd_memdiag.qpf`,
36 geprüfte XSD-v2.5 Signale auf JP1/GPIO0 und 8 Board-IOs.
Scratch-Selbsttest überprüft Adresswalking (26 Wortadressbits, null,
max), vier 32-Wort-Regionen (Row/Bank/Chip/Ende) und Datenwalking
(16 bits) jeweils beide Polaritäten. Er überschreibt flüchtige
Testorte, kein vollständiger 128-MiB-Zelltest. Keine HPS-/HDMI-
Anbindung. Vollständiger Simulationspass mit PHY und künstlichem
DQ-Fehler, Top-Elaboration, QSF-Pinprüfung PASS. Ausstehend:
JP1-Bestätigung, echter Fitter/TimeQuest (provisorische SDC-
äußere Delaywerte überprüfen), tatsächlicher Kaltstart und
Speichertest. Ein zuvor geplanter GPIO0-Audiopinpfad kollidiert
mit XSD; keine gleichzeitige physische Zuweisung.


### M3e17b — Korrektur des tatsächlichen Quartus-DQ-Setup-Pfades

Erster Quartus-25.1-Lite-Fit (Cyclone V) erfolgreich, aber Slow
1100 mV / 100 C weist 16 negative Setup-Pfade aus: ausschließlich
SDRAM_DQ[0:15] -> phy.dq_sample, -3,842 bis -3,520 ns. Die
10-ns-Abtastbeziehung reichte wegen Forwarded-Clock-Skew und
externem Delaybudget nicht aus. Ausgangs-OE-Setup min +0,458 ns.
Kein Bitstream geladen.

Korrektur: DQ-Eingangsregister auf die steigende 50-MHz-Flanke,
während Adress-/Command-/Write-/OE-Launch unverändert fällt.
Worker konsumiert READ+5 statt READ+4; Burst bleibt BL8, zusätzliche
Latenz höchstens fünf Takte je Request. 14-ns-DQ-Verzögerungsfixture
reproduziert den Datenfehler im alten RTL, korrigierter PHY liefert
alle Wörter exakt. Worker maximal 85/96 Takte, Refresh maximal
319/350 Takte. SDC unverändert; tatsächliche Setup-/Hold-Freigabe
in allen Ecken und physischer RAM-Test noch ausstehend.

### M3e17c — Burst-Dauer erhalten

Der zusätzliche Lesezyklus in M3e17b erzeugte beim kombinierten
Farb-/PCM-/Konkurrenztest 44.115 fehlende Pixel, obwohl der einfache
Farbtest weiterhin bestand. PRE kann jedoch gleichzeitig mit der
Übernahme des **bereits im PHY-Register gespeicherten** letzten Wortes
ausgegeben werden. Die SDRAM-Burstsequenz bleibt vor PRE vollständig
beendet (READ+12); tRP bleibt unverändert. Damit wieder maximal 80/96
Worker- und 314/350 Refresh-Takte, beide PHY-Delayfälle 5,4/14 ns
und RAM-Diagnose bestanden. Kombinierte Belastungsregression und
tatsächlicher Quartus-Fit müssen separat bestehen.
Vollständiger Regressionstest nach Korrektur: grafische Vier-Frame-
Suite mit zwei Konkurrenten sowie jeweils mit vier PCM-Stimmen und
16 Sprites vollständig bestanden. In jeder Stress-8bpp-Phase
131.072/131.072 exakte Pixel, 0 Misses; im kompletten Sprite-/PCM-
Test jeweils 3215 exakte Samples pro PCM-Kanal, 6444 Audio-Beats,
13.765/13.764 Konkurrenzantworten im Stressframe. Hostseitig
69 weitere RTL-PASS; reale R2-RAM-Diagnose separat ausstehend.

### M3e17b-R2 — real Quartus timing gate

The standalone R2 memory diagnostic (rising-edge DQ capture, READ+5,
precharge still in its separate cycle) was independently compiled with
Quartus Prime Lite 25.1 for 5CSEBA6U23I7. Actual Fitter: 364 ALMs,
273 registers, 512 RAM bits and one M10K. All 44 named placements
and 3.3-V LVTTL settings match the reviewed QSF; exactly 16 DQ
pins are bidirectional. Input/output DQ registers are packed, optional
fast OE packing is ignored (actual OE propagation remains constrained);
there are no unconstrained clocks. The two 50 MHz clocks and
generated-clock forwarding are reported; only the asynchronous key
and the six asynchronous diagnostic LED outputs lack I/O delays.

All 28 setup/hold/recovery/removal/pulse-width summaries are positive
across the four reported corners. Worst setup +0.787 ns (sdram_clk),
worst sys_clk setup +1.841 ns; worst hold +0.165 ns; TNS zero. This
uses the preliminary, not measured, external board delay budget in
the SDC and is not a blanket production sign-off. The limited volatile
RAM scratch diagnostic can be run on the already identified XSD25
GPIO0/JP1 module, JTAG only. A successful LED result must still be
observed. The optimized M3e17c combined controller is a separate fit
and the full Atlas-16 physical bus-load test remains open.

### M3e17d — complete memory scan with independent HDMI result

On the R2 physical LED test, after verifying the correct JTAG chain
and successful programming, the user observed LED0, LED3 and LED4
on. This means controller initialization finished, and the address-
pattern stage reported an error; it is not proof of actual successful
SDRAM initialization of both chips, nor of a specific failed bit.
The previous R2 timing report passed, but physical SDRAM did not.
The first/last mismatch values are needed before choosing a fix.

New separate `Hardware/sdram_selftest/xsd_full_diag.qpf` test uses
`atlas_xsd_full_memtest.sv` with 67,108,864 16-bit word addresses.
Each of four patterns writes the complete target range before verifying
every word (bounded 32-word read bursts): low address XOR A5A5,
its complement, high address XOR 5AC3, its complement. The two
address signatures jointly distinguish all 26-bit words; complements
exercise every data bit both ways. Counts 268,435,456 words written
and verified in a complete four-pattern run. Data mismatches continue
with first/last address/phase/expected/actual and count; transport
faults fail-stop. This is comprehensive address/data coverage, not
exhaustive dynamic memory-fault or analog margin characterization.

The independent 640x480 HDMI text raster and progress bars use
logic, not external memory. Blanking-only immutable snapshot CDC.
74 unique pins: existing 36 XSD GPIO0, 30 proven HDMI, 8 board pins.
50 MHz root, 50 MHz forwarded SDRAM, 25 MHz generated pixel and
inverted forwarded HDMI clocks, real setup/hold constraints retained.
New complete combined fit and physical test required.

Portable package generator pins the exact earlier R2 artifact hash
and preserves the R2 maintenance, transfer, backend and PHY files
byte-for-byte (no M3e17c optimization in this diagnostic). Therefore
the package changes scanner, display and pin wrapper, not protocol
or PHY RTL. The public source project uses the current controller;
`Tools/package_xsd_full_diag.py` reproduces the isolated R2 baseline
package from the known R2 artifact. Both variants passed the complete
reduced-range model/HDMI wrapper test, including injected data
failures. Test suite: 2,451 scanner checks, 400 snapshot checks,
952,815 raster/text checks, two combined 67-word scans (clean and
every read word corrupted), 14 assertions and 1,647,706 model checks
per wrapper variant. No physical RAM PASS; wait for new Quartus pin,
timing and monitor test reports.

M3e17d-HF1: actual Quartus 25.1 parser rejected the adjacent
`27'd32?6'd32` token sequence in the full scanner (error 10170).
Added explicit ternary whitespace only. Corrected portable ZIP is
otherwise byte-identical by member to prior package; all scanner,
snapshot, raster, top and exact-package regression tests pass again.
No new physical fit until the corrected project compiles.

M3e17d-HF1 actual Quartus 25.1 compilation succeeded from the
command line after GUI crash: 1,129 ALMs, 1,078 registers, one M10K
(512 bits), all 74 IO/pins exactly as reviewed. All four clocks are
constrained, 56/56 setup/hold/recovery/removal/pulse-width summaries
positive; smallest setup +0.582 ns (SDRAM), smallest hold +0.164 ns,
TNS zero under stated external delay budget. Async key/I2C/LED paths
remain diagnostic exceptions, not production timing sign-off.
The formatter warning 10036 did not remove the mismatch fields:
map retained 247-bit pixel data and 248-bit hold, 501 snapshot
registers total, 257 scanner registers. Only 12 non-diagnostic
registers removed; fitter reports actual mismatch and pixel-data
paths. Same reviewed HF1 approved for the full standalone,
destructive volatile SDRAM JTAG diagnostic. Actual DONE/display
and memory data result still pending.

### M3e17e — full 50 MHz physical result and controlled 25 MHz diagnostic

The actual standalone HF1 HDMI output showed DONE - ERRORS,
pattern 4/4, final word address 0x03FFFFFF, written = verified =
0x10000000 (268,435,456 each), errors 0x0B800034 (192,938,036
mismatched *comparisons*, 71.875%). First mismatch pattern 1,
word 0x00000000 expected A5A5, actual A1A4 (XOR 0401);
last pattern 4, word 0x0399B877 expected A6A5, actual E6A5
(XOR 4000). The complete scanner and independent real HDMI status
are functional. Physical SDRAM failed. Bit14 in the fourth
high-address pattern is constant across the target address range,
so the last mismatch cannot be explained solely by an address
alias under that pattern; root cause remains undetermined.

The official [MiSTer MemTest source](https://github.com/MiSTer-devel/MemTest_MiSTer/blob/master/memtest.sv)
provides selectable frequencies via reconfigured PLL from 45 to
167 MHz; its [README](https://github.com/MiSTer-devel/MemTest_MiSTer)
recommends zero errors at least at 130 MHz and supports independent
chip selection. Atlas's 50 MHz is deliberately conservative.
An independent MiSTer memory test at 50 MHz for both chips would
distinguish module/connection faults from our controller; actual
module performance still unknown. No reference design RTL copied.

First controlled comparison changes only memory clock to 25 MHz,
keeping the exact four patterns, raw PHY and R2 transfer worker;
HDMI remains 25 MHz and its I2C controller 50 MHz. Existing
FULL-HF1 archive hash pinned by `Tools/package_xsd_slow_diag.py`.
Use the same divider for the memory domain and reset; update actual
forwarded SDRAM clock SDC relationship. The refresh scheduler cutoff
is tightened to 70 cycles and fault cutoff to 160 (unchanged 10,000
cycle initial power wait is more conservative in time). This is
necessary: original 50 MHz refresh profile at 25 MHz fails an
independent 175-cycle (7 us) limit. New 25 MHz package passes two
5.4/14 ns PHY fixtures, 102,890 checks each, max busy 85 cycles,
max per-chip refresh gap 168 cycles (6.72 us), plus combined full
scanner/HDMI top simulation. New actual Fitter/pin/timing review
required; 25 MHz is diagnostic only, no final system-frequency change.
