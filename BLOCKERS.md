# Blocker und offene Prüfungen
| ID | Problem | Nächste Aktion |
|---|---|---|
| B01 | TEILGELÖST: Icarus 12.0 lokal lauffähig; Quartus fehlt | Isolierte RTL-Tests fortsetzen; Quartus-Synthese weiterhin offen |
| B02 | TEILGELÖST: Screen/Stage-A-Keyboard-Pfad logisch simuliert; Top-Quelle verbunden | Qsys mit aktualisiertem KBD-Conduit neu generieren, Vendor-MLAB und Fit/Timing prüfen; reale Eingabe und DMA-Kohärenz offen |
| B03 | GELÖST: A-Operand-, Symbol-, ROM- und Variablengrenzen beider Assembler | Gemeinsame CLI-Regression dauerhaft ausführen (TEST_REPORT.md M1b) |
| B04 | XSD v2.5-Modell und Originalschaltplan identifiziert: 2 × 512-Mibit, 16 Bit; reale Bestückung/Netzzuordnung und Timing noch unbestätigt | Schaltplan-Netzprüfung, Chip-Aufdruck, Pin- und Timingbindung, SDRAM-Controller und Board-MemTest |
| B05 | GELÖST für Map v1: 0x7000–0x7FFF exklusives Bankfenster; keine MMIO darin | Map/Generatorprüfung dauerhaft ausführen; neue Geräte nur in kollisionsfreien MMIO-Slots |
| B06 | TEILGELÖST: Java-21-Compiler-Modul nutzbar, alle Quellen kompiliert | Maven/JAR und Java-17-Release weiterhin ungetestet |
| B07 | keine physische DE10-Nano-Hardware im Ausführungsrechner | nach Simulation/Synthese bring-up Plan; tatsächliche Validierung durch Sebastian, keine Kauf- oder Flash-Aktion |
| B08 | TEILGELÖST: ROM/CPU-Phasen und Avalon-Loader-Reset simuliert | VGA-Takt/Pixel-Reset logisch geprüft; FPGA-Initialwerte, generierte Clock-Constraint, CDC und Vendor-Wartezyklen verifizieren |

M1f: B02 Stage-A-Keyboard logisch getestet und Top-/Komponentenkontrakt erweitert; generierte Plattform-Bridge muss vor Synthese neu erzeugt werden. B08 VGA-Clockdivider/CDC und Vendor-Code offen. Nächster Schritt Reset-/VGA-Taktgrenzen und Modus.

M1g: B08 logische Startup-/Pixel-Reset-Prüfung bestanden. Vor Hardwareabnahme Quartus-Initialisierung, Clock-Routing, TimeQuest-Zielauflösung (genau ein Teilerregister), gerätebezogene HDMI-Taktpolarität/I/O-Constraints und alle CDC-/Resetpfade prüfen. Der erweiterte VGA-SDRAM-Fetch (unter anderem 4-Bit-Zähler lädt 4'd16=0) ist B09: M3 mit Daten-/Backpressure-Tests beheben; keine 8bpp- oder SDRAM-Abnahme in M1g.

M1h: Mode-Wahl/Isolation logisch bestanden. B10: erweiterter Top hat keine vollständig verifizierte Quartus-Boardintegration; SW[0] und DOWN=0/UP=1 im DE10-Nano-Manual (Kap. 3, S. 22–24, Tab. 3-6 PIN_Y24, 3,3 V) überprüft, keine ausgeführte Pin-/I/O-Zuweisung. Schalter nicht entprellt; stabil vor/während Resetfreigabe halten. Synchronizer-/Power-up-Implementierung, Schalter-Pin, RAM mit zweitem asynchronen Lesepfad, Ressourcen, HDMI-Polarität, Qsys und Timing per Synthese/Boardtest prüfen. Klassischer Video-Pfad ist jetzt integriert, erweiterter Farbpfad bleibt B09. Keine neue Blockade für logische M2-Arbeiten; B04 und B05 zuerst bearbeiten, konkretes SDRAM-Modul für physische Integration erforderlich.

M2a: B04 physischer SDRAM-Aufbau weiterhin offen. B11: einzelne Geräte-Rechte und Resetwerte noch nicht konform (MIDI-RO derzeit schreibbar, UART-RX-Daten Reset undefiniert, BLIT_HEIGHT 8'd256 trunciert, Bank-/CPU-Mailbox nur reserviert); Schema/status dokumentiert. Peripherietests M3/M4; Bank-Vertrag M2b ohne physische Modulannahme.

M2b: B04 bleibt (Modul/Pin/Timing unbekannt); B11 BANK_CTRL im Standalone-Adapter implementiert, im CPU-Top noch ohne Datenpfad. B12: CPU läuft bisher in FETCH/EXECUTE ohne externe Wait-Cycles; externe RMW benötigt zuerst gültige M-Read-Completion und danach Write-Completion vor Retirement. Loader-Reset muss angenommene Backend-Operation drainen oder mit gemeinsamem Reset sauber abbrechen; kein Doppelwrite, keine verspätete Antwort für neue Instruktion. M2c/d separat testen. Ein bereits akzeptierter Backend-Write kann vor Reset bereits erfolgt sein, kein versprochener Rollback. Shared Board-Reset muss Backend/Arbiter mit zurücksetzen. Physischer Speicher bleibt unangetastet.

M2c: B12 Core-Hold/Retirement logisch gelöst. Beide Board-Tops noch ohne Wait-Cycle-Aktivierung. M2d muss bei Hack+ Bankzugriff den Hold aus instr_valid/Read-/Write-Intent und Handshake steuern, Read-Response für ALU/Write stabil halten, keinen Legacy-RAM/MMIO-Doppelwrite erzeugen. CPU-only Reset gegenüber ausstehender Completion drainen; gemeinsame Board-Resetgrenze und Fehlerverhalten vor Top-Aktivierung prüfen. B04/B11 unverändert; Quartus-/Timing-/FPGA-Nachweis offen.

M2d1: B12 teilweise gelöst: CPU–Bank-Bridge mit echter CPU/ROM/Adapter-Fixture und verzögertem Backend getestet, Read/Write/RMW, Reset-Drain, WP und Fail-stop logisch bestanden. B04 bleibt unverändert; physischer Backend fehlt. M2d2 muss Bank-Mux/Legacy-Write-Unterdrückung und kontrollierte Backend-Nichtverfügbarkeit im erweiterten Top prüfen; keine SDRAM-Pins oder Hardware-Abnahme.

M2d2: B12 logische CPU-Bank-Top-Anbindung bestanden, BANK_CTRL/WP und Fail-stop getestet. B04 physische SDRAM-Spezifikation, Controller/Refresh, DMA-Bus und Quartus/FPGA unverändert offen. B13: fehlende Software-/HPS-Diagnose des internen bank_fault (keine neue Adresse ohne bewusste ABI-Festlegung), mit späterem Boot-/Fehlerstatusvertrag lösen. Aktueller Top ohne externen Speicher scheitert kontrolliert bei echten Fensteranforderungen; kein unendlicher Handshake, kein falscher Speicher-PASS.

M2e1: isolierte Arbiter-Fairness/Backpressure/Owner-/Reset-Simulation bestanden. B04 externe SDRAM-Geometrie/-Timing und physische Refresh-Steuerung weiterhin offen. B14: realer DMA-Bedarf, CDC/FIFO-Vertrag und Bandbreiten-/Worst-Case-Latenz nicht geprüft; Round-Robin allein bietet keine VGA-/Audio-Deadline-Garantie. M2e2 mit speicherinhaltlichem Logikmodell und konkurrierenden Mastern fortsetzen.

M2e2: logischer gemeinsamer Speicher mit echter CPU/Bank/Arbiter-Kette und konkurrierendem Fixture-Master bestanden, absichtliches Refresh-artiges Backpressure und Speicherpersistenz geprüft. B04 konkrete SDRAM-Spezifikation/-Controller, Refresh-Deadline, B14 DMA/CDC/FIFOs und reale Bandbreite bleiben offen. B15: bestehende DMA-Geräte verwenden unterschiedliche Req/Ack-Verträge (Blitter/Sprite kurze Pulsanfrage, Audio/Video Level-Anfrage), keine explizite Fehlerantwort; erst Adapter und jeweilige Geräte-/Adressgrenztests, kein stilles Abschneiden von Bit26 oder vorgetäuschter erfolgreicher Ack. Sprite speichert Data nach Ack in Folgezustand; Daten müssen bis dahin stabil bleiben oder im Gerät gelatcht werden. VGA-Pixelclock separat.

M2f1: B15 teilweise gelöst, generischer same-clock DMA-Worttransport inklusive Pulse/Level, Adressgrenzfehler und Reset-Drain simuliert. Geräte noch nicht angeschlossen; Blitter benötigt Fehler-/Ready-Auswertung, BLIT_HEIGHT-Trunkierung (B11), gültige Dimensionen/Adressarithmetik, FILL/COPY und getrennte STAMP-Ziel-Read-before-Write-Prüfung. Sprite benötigt gehaltene Daten oder Latch und Fehlerpfad; Audio muss Kanalzuordnung bis Completion halten; VGA benötigt CDC und Prefetch/FIFO. B04/B14 bleiben offen.

M2f2: B11 BLIT_HEIGHT-Trunkierung gelöst (Reset 256, Test 256 Zeilen). B15 Blitter Ready-/Error-Pfad und FILL/COPY whole-word im Simulationsspeicher, gemeinsamer CPU-/Blitter-Arbiter im Top mit Fehler-Responder geprüft. B16: STAMP/odd-width noch absichtlich abgewiesen; Ziel-RMW, Pixelbyte-Reihenfolge (VGA derzeit low-first, Blitter/Sprite-Doku high-first), nichtatomare Konkurrenz und Bandbreite gesondert. B04/B14 und übrige DMA/CDC/Hardware unverändert.

M2f3/M3a: B16 Blitter-Teil gelöst: STAMP/odd-width mit tatsächlichem Ziel-Read und High-Byte-links-Konvention logisch simuliert. VGA-Byte-Reihenfolge, 1bpp-Shiftcount-Trunkierung und Rasterunterlauf weiterhin B09/B16; M3b soll positionsgetaggte Puffer-/Pixeldekodierung testen statt unkontrolliertem Shift-Fetch. B04/B14, physischer Speicher und Display-Bandbreite bleiben offen.

M3b: B09/B16 logische Pixeldekodierung, 1bpp-Shiftcount-Problem und 8bpp-Byteordnung im neuen Scanout-Renderer gelöst; alter SDRAM-Shiftpfad entfernt. Echte Puffer/DMA/CDC und VBlank-Commit fehlen (B14); Top absichtlich schwarz im erweiterten Modus, nicht als funktionierende SDRAM-Bildausgabe behauptet. Neue Konfiguration/Diagnose sind Pixel-domain-Signale ohne CPU-Status-Register bis M3c. B04 physischer SDRAM unverändert.

M3c: logischer Frame-Commit und Busy/Reject/Invalid-ABI getestet, B14 weiterhin Linebuffer-/Prefetch-CDC, Bandbreite und physische Timing-/Skew-Constraints des Bundles. Renderer-Konfigurationspfad aktiv; Pixeldatenquelle noch absichtlich leer. B04 physischer SDRAM unverändert; keine FPGA-/HDMI-Freigabe. M3d zunächst eigenständiger Slot-Ownership-/Reset-/Tag-Test für Dual-Clock-Linebuffer.

M3d1: B14 logischer einzelner Dual-Clock-Linebuffer-Slot mit Ownership, vollständiger Fill-/Read-/Release-/Reset-Simulation bestanden. Noch keine Slot-Pool-/Pixel-Lookahead-/Prefetch-Integration, kein Frame-Wrap-Drain, keine physische BRAM-Inferenz/CDC-Timing oder Bandbreitenabnahme. B04 SDRAM unverändert. Top weiterhin bewusst ohne Display-Wortquelle.

M3d2: B14 zwei Line-Slots und reale Renderer-Rasterintegration logisch bestanden, inklusive Deadlines verfehlter/verspäteter Zeilen mit positionsgenauem Unterlauf. Weiter offen: Pixel→Sys Frame-Descriptor-CDC, Prefetch-Planung/DRAM-Requests, Abort/Drain für alte Frames und sichere Tag-Wiederverwendung, physische RAM-Inferenz/CDC und Bandbreite. B04 physischer Controller unverändert; Pool noch nicht im produktiven Top.

M3e1: B14 logischer Pixel→Sys Frame-Descriptor-Transport inkl. Backpressure/Latest-Queue und sticky Overrun verifiziert; System-Prefetch-Scheduler und Abort-/Drain-Vertrag, Frame-Tag-Wrap-Sicherheit, Busdurchsatz, physischer Bundle-/CDC-/RAM-Nachweis noch offen. B04 konkreter SDRAM weiterhin offen. Top ohne produktive Bildwortquelle.

M3e2: B14 isolierter System-Prefetch mit echten zwei Dual-Clock-Slots, vollständigen Mono/Color-Flächen, Backpressure/Framewechsel/Error-/Reset-Drain getestet. Weiter offen logische End-to-End-Raster-/Arbiterbindung, Unterlauf-/simulierte Durchsatzmessung, Deadline-/Frame-ID-Wrap-Grenzen mit echter Speichersteuerung, BRAM-/CDC-/Quartus-Abnahme. B04 physischer SDRAM unverändert. Board-Top noch ohne aktive Wortquelle.

M3e3: B14 logischer End-to-End-Video-Pfad mit zwei konkurrierenden Arbiter-Mastern getestet. 1bpp unter schneller sim-only Konkurrenz und 8bpp ohne neue Konkurrenz missfrei; 8bpp bei künstlicher 3-Takt-Zusatzlatenz/periodischem Stau plus Dauerkonkurrenz nur 1.024/131.072 Treffer (130.048 Misses). Keine physische Bandbreitenabnahme; Stale-Line-Skip/Deadline-/Burst-/Serviceplanung konkret erforderlich, nicht lediglich mehr Puffer. B04 tatsächlicher SDRAM-Controller und physische RAM-/CDC-/Quartus-/HDMI-Prüfung unverändert offen. M3e4 Top-Wortpfad als dritter Busmaster mit explizitem Unavailable-Responder (keine physische Speicherbehauptung).

M3e4: B14 Video als dritter Master im erweiterten Top mit explizitem Unavailable-Backend logisch integriert. Gültiger Frame erreicht Fehler-Responder, ungültiger Frame kein Transfer, CPU/Classic unabhängig. B04 physischer SDRAM unverändert offen. Weiter offen Stale-Line-Skip/Rasterfortschritt-CDC und Bus-/Burst-/Deadline-Service für 8bpp unter Last (M3e3 Stress verfehlt), Sprite/Audio-DMA, physische BRAM-/CDC-/Quartus-/HDMI-Prüfung. Kein sinnvoller Farbmodus-Hardwaretest vor Erfüllung dieser Gates.

M3e5: B14 Stale-Line-Skip mit Raster-Watermark und Recovery-Vorlauf logisch getestet. Identische Stress-Fixture 33.280/131.072 Hits statt 1.024, aber 97.792 Misses weiterhin keine 8bpp-Deadline-Abnahme. Nächster Schritt Burst-/Streaming-Read-Servicevertrag und begrenzte Arbitration, nicht Hardwaretest. B04 konkretes SDRAM-Modul/Controller/Physik/Quartus offen; Clock-Domain-Bundle/Placement und unbegrenzte Frame-Wrap/Lebensdauer nicht physisch nachgewiesen.

M3e6: B14 isolierter bounded Burst-Arbiter mit Owner-/Beat-/Backpressure-/Range-/Error-/Protocol-fault-/Fairness-Tests bestanden. Noch kein Burst-Backend oder Video-Burst-Consumer im Top; somit 8bpp-Deadline weiterhin offen. B04 konkrete physische SDRAM-Parameter, Controller/Refresh und Synthese/Timing unverändert. Nächste Schritte Burst-Prefetch inklusive Cancel/Drain und End-to-End mit abstraktem Streaming-Backend, dann reale Hardwareeignung.

M3e7: B14 Burst-Prefetch isoliert mit echten Slots und adaptierbarem Pipeline-Wrapper geprüft. Vollständige Burst-Arbiter-/Renderer-Stressmessung, Legacy-Single-Word-Anbindung über neuen Top-Arbiter, physischer SDRAM-Controller/BRAM/CDC/Timing und tatsächliche 8bpp-Deadline weiterhin offen. B04 unverändert.
M4a: Hack+-Interruptcontroller/CPU-Kontext-ABI neu in Roadmap; MMIO/Return-Codierung, CDC-Ereignisquellen und präzise Retirement-Abnahme erforderlich. Classic bleibt unverändert, Kernel-ABI erst nach IRQ-Gate.

M3e8: B14 repräsentative modellierte 8bpp-Burst-Last bestanden, 0 Misses bei Q16 einschließlich zweier saturierter Single-Word-Master und künstlichen First-Word-/Beat-Stalls. Physischer Dauerlast-/Refresh-/Deadline-Nachweis weiterhin offen, konkret abhängig vom externen 128-MiB-SDRAM und Implementierung. B04 unverändert. Nächster Schritt Q16 Top-Anbindung, dann Board-Grafiktest-Projekt mit transparentem Speicher-Backend (kein falscher kompletter SDRAM-PASS).

M3e9: Produktive Q16 Top-Integration in logischer Simulation bestanden, expliziter fehlender SDRAM-Responder terminaler Error. Reale externe Speicheranbindung (B04), Quartus, BRAM/CDC/HDMI/Timing und tatsächliche Last-Deadline offen. Separates FPGA-internes Grafik-Lasttestprojekt soll Vorabtest ohne unbekannte SDRAM-Pins ermöglichen, kein vollwertiger Atlas-SDRAM-Test.

M3e10: Separates FPGA-Grafikdiagnoseprojekt mit Muster-Backend und zwei konkurrierenden Mastern, vollständiger Farbframe logisch ohne Misses; HDMI-I2C-Logik gegen Slavefixture geprüft. Quartus/TimeQuest, HDMI und echte SDRAM-Last unverändert offen. B04 konkretes Modul XSD v2.5 bestätigt, Quellen und offene Gates in `Doc/SDRAM_XSD_V25_RESEARCH.md`.

M3e11: B04 XSD-v2.5-Signalnetz und alle 36 GPIO0/JP1-FPGA-Pads gegen
Originalzeichnung, Handbuch und MemTest abgeglichen; vor aktivem Pin-Build
tatsächlichen Header am Board bestätigen, Controller-RTL, Command-Modell,
Clock-Phase/Timing und reale RAM-Diagnose bleiben offen.

M3e12: B04 50-MHz-Init-/Refresh-Scheduler isoliert mit begrenzter
Worker-Reservierung logisch bestanden. Datenpfad, Worker-Busy-/Response-
Puffervertrag, integrierter Refresh unter echten Transaktionen,
PHY/Clock-Phase/Quartus/Board offen.

M3e13: isolierter Worker ≤80/96 Busy-Takte, BL8/Write/Response-
Backpressure/Adressgrenzen in logischer Kommandofixture bestanden.
Gemeinsame Maintenance-/Worker-Hoheit, tatsächliche SDRAM-Bandbreite
im Renderer, PHY-Setup/Hold/TimeQuest und reale Hardware offen.

M3e14: integrierte abstrakte SDRAM-Kommandoprüfung inklusive Refresh
bei blockierter Antwort und Dual-Chip-Read/Write bestanden. B04
physischer PHY/Pins/Timing, tatsächliche Bandbreite während Grafik
und Board-SDRAM-Diagnose bleiben offen.

M3e15: B14 Farb-Lastdeadline auf dem konkreten XSD-Kommandobackend
in der Simulation missfrei, einschließlich beider Refresh-Dienste.
Physischer PHY, Clock/IO/CDC-Timing, echte SDRAM- und Bildschirm-
Abnahme und endgültiger Sprite-/Audio-Lasttest offen.

M3e16: PHY-Halbflanken-Vertrag in idealer Clock-/5,4-ns-Device-
Delay-Fixture logisch geprüft, Quartus ALTDDIO-Primitive, reale
GPIO-Ausgabe/OE/Input-Reg-Packung, Setup/Hold inklusive externer
Leitungsskews und Kaltstart bleiben unverifiziert. Vor physischem
Load zwingend Board-Header, Pinliste und Timing prüfen.

M3e17: dediziertes XSD-v2.5 RAM-Diagnoseprojekt als Quellstand
verfügbar. JP1/GPIO0 physisch bestätigen, Quartus Fitter und STA
einschließlich SDRAM-DQ-OE und Board-Laufzeit prüfen, erst danach
RAM-Test durchführen. Kein .sof- oder realer Memory-PASS.
Erweitertes Top enthält bislang GPIO0-Audio-Namen, die NICHT mit
XSD-GPIO0-Pins gleichzeitig belegt werden dürfen; physische
Audio-/GPIO-Zuordnung bei Gesamttop neu und konfliktfrei festlegen.

M3e18: vollständiges Hack+-Top opt-in logisch an XSD gebunden,
CPU-/Bank-/Blitter-/Video-Pfade und Fault-Backpressure simuliert.
Hardware-Gates B04/B14 weiter offen: tatsächlicher RAM-/HDMI-Build,
Fitter/TimeQuest, Audio-Header-Konflikt, produktive HPS-Plattform,
Sprite-/Audio-DMA. IRQ-Controller kann unabhängig beginnen.

M4a3: IRQ CPU-/Controller-MMIO-/Timer-/VBlank-/Blitter-Anbindung
im logischen Top bestanden, Audio-/UART-/Input-Quellen noch
inaktiv. Physisches CDC-Placement, Gesamttop-Timing, IRQ-Boardtest,
PCM-/Sprites und finaler Kernel-ABI bleiben offen.

M4b1: PCM/PSG/MIDI-/Audio-IRQ- und Audio+Video-Kommandolast logisch
bestanden. GPIO0-Kollision: onboard HDMI I2S laut Boardmanual
dedizierte Pins T13/U11/T11/T12; separater PLL/I2C/HDMI-Ausgabe-
Build nach Grafiktest. Keine zusätzliche Hardware notwendig
angenommen, aber tatsächlich audiofähiger Sink und physische
Clock-/Timing-/I/O-Freigabe erforderlich. Sprite-DMA nicht
angeschlossen, vollständige Mehrmaster-Deadline mit Sprites offen.

M3f1: separat geprüfter Sprite-Compositor; Tileframe-Cache,
Descriptor-Snapshot, echter DMA und Besitzübergabe über CDC,
Mehrmasterlast mit 16 aktiven Sprites und physischer Scanout
noch offen.

M3e10-HF2: User-Quartus-Build erfolgreich, Pinout 41/41 korrekt,
Hold -0,079ns und bisherige externe Portpfade offen. Korrigierter
QSF/SDC-Patch zum Rebuild zugestellt. Kein Laden bis neuer
Pin-/Timingbericht geprüft; externe Delaybudgets und I2C-/CDC-
Timing bleiben separat zu prüfen.

M3f3: komplette isolierte Sprite-Pipeline logisch bei 16 Sprites
zwei Frames bestanden; Top/Fünf-Master-Arbiter/XSD+PCM-Stress und
physische 32 Tile-RAMs/CDC-/Pixel-Timing offen.

M3f4: Top-/Fünf-Master-XSD-/Sprite-/PCM-Lasttests logisch PASS.
32 Tile-RAMs und CDC/TimeQuest auf realem FPGA, physischer SDRAM-
/HDMI-Test und HDMI-Audio-PLL/I2C unverändert offen.

M4b2a: Board-facing I2S-Transport mit Lock/Reset/Restart digital PASS;
Quartus PLL-IP, I2S-Pins/SDC, ADV7513 I2C und HDMI-Sink-Test offen.

M3e10-HF3: HF2 Hold-Ursache auf sieben konkrete clk25→clk50-Pfade
isoliert. HF3 diagnostische echte 10ns-Phase, kein Ausmaskieren;
neues TimeQuest-Setup-/Hold-/Pin-Protokoll vor JTAG-Load erforderlich.

M3e10-HF3: tatsächlicher Quartus-Fitter/Setup/Hold/Pincheck PASS;
physisches HDMI-Bild und LED-Belastungstest per flüchtigem JTAG-SOF
stehen aus. Vollständige CDC- und externe Board-Abnahme separat.

M4b2b1: I2C-Stereo-Profil und qualifizierter Audio-Diagnosekern logisch
PASS; tatsächliche PLL/IP-Generierung, Board-Pins, Timing/Sink offen.

M4b2b2: AV-Diagnose-Top/46 Quellpins/Hosttest PASS; echtes Quartus
PLL-IP-File, realer PLL-Takt/SDC und physischer HDMI-Sink unverifiziert.

M4c1: UART 8N1 und IRQ6 logisch PASS; reale GPIO1 UART-Pins und
physische Terminal-Verbindung noch nicht freigegeben/getestet.

M4c2: RTC Kalender und HPS/CPU-MMIO logisch abgenommen; reale
50MHz-RTC-Genauigkeit/PLL- und HPS-Bridge-Integration weiter offen.

M3e10-HF3 physical standalone HDMI/color/contender diagnostics PASS;
actual external SDRAM contention and full Hack+ board build still open.
XSD25 RAM project must pass connector, fit/pin/turnaround/timing review.

M4c3a: isolierter 512-Byte-Sektortransport logisch PASS. CPU/HPS-
MMIO/Host-Dateidienst und physisches Medium noch nicht integriert.

R2 RAM Fitter and all timing summary checks PASS, zero TNS. Await
actual SDRAM diagnostic LEDs; optimized worker/full Hack+ fit separate.
M4c3c1 regular-image API host-tested; real HPS transaction service,
32-bit ARM build, bridge/device mapping and device test still open.
M4c3c2 mock ordered bridge service passes; RTL/host co-simulation and
physical HPS bridge mapping, ARM build and real medium remain open.
R2 physical diagnostic reports address-pattern error after init.
M3e17d full independent HDMI diagnostic generated; exact mismatch
data, actual combined fitting/timing and real memory test still open.
M4c3d1 source-only extended HPS derivative, candidate 0xFF209000.
Real Platform Designer generation, actual port/span verification,
full HPS top, Linux ABI check and ARM/physical tests are open.

M3e17f: repeat archive is the already tested 50 MHz project, not the
controlled 25 MHz derivative. Actual 25 MHz timing/LED/HDMI evidence
still needed. New automated report review rejects stale project.

M3h1 external XSD physical reliability remains unresolved; continue via
independent fitted HPS DDR3 memory profile. HPS physical aperture must
be verified exclusive and initialized before any FPGA memory access.
Real generated Qsys and DDR tests not yet available.

M3h4e: physical diagnostic fit pin and numerical timing gate reviewed;
remaining unconstrained HPS peripheral clocks/ports, JTAG and async
diagnostic I/O not represented as full timing closure. Physical scan
blocked on boot/DDR initialization, exclusive live HPS reservation and
trusted bridge access; do not program/arm based on compile alone.
M3h5a: full-board source elaborated; pin constraints/fit must be verified
separately after diagnostic gate.

M6p1: ATX1 reference contract tested; actual guest validator/interpreter,
verified RUN dispatch, native RTL and runtime acceptance are open.
No physical DDR permission follows from a host program test.

M6p2: ATX1 guest validator/interpreter CPU RTL gate passed. RUN
dispatch through real verified filesystem, full-top and runtime
integration still open. No physical RAM access or timing conclusion.

M6p3: RUN shell and functional offline runtime validated; physical
board, timing, writable media, complete graphics/desktop and larger
program management remain open.

M3h4k: compressed FPP configuration file created, offline image
verification only; actual FPGA manager operating, fresh boot
reservation and closed mailbox state remain prerequisites.

M7a1: reference geometry model passes; actual native bank/BLIT
sequence, busy/error handling, frame ownership and physical
graphics testing remain open.

M3h4l: standalone physical HPS DDR3 scan PASS, zero errors and
successful revoke. Full-board fit/pin/timing still essential.

M3h5e: full boot tool source and unpinned build tested; actual
full configuration digest, physical fit and operating/ATD1
mailbox evidence required before any writable full mailbox.
Interactive HPS input and media service not yet included.

Full fit: actual Quartus syntax errors on four inline genvar modules
and IRQ conditional comb-loop variable patched. Behavioral tests
pass; await actual complete recompile and reports. Do not ignore
unrecognized async_reg warnings without Fitter/CDC review.

M3h5g: Full design fits, but system setup -4.627 ns and pixel
setup -1.752 ns at slow corners; targeted post-fit paths required.
Verify clock routing, remaining sector RAM mapping and real
setup/hold after any changes. Do not mask timing or load this SOF.

M6n1a tested only offline; packet RX/TX and RTL absent,
candidate aperture unallocated, all 8 IRQ sources already used,
HPS frame endpoint and LAN exposure policy not implemented.
No change to current failed full-system timing gate.

M6n1b: packet ring/TX reference passes, but not a wire-level NIC:
synchronous SRAM arbitration, canonical MMIO/interrupt allocation,
native driver, negotiated HPS frame service, and physical timing
and LAN tests remain. No change to full-board negative setup gate.

M6n1c1: standalone probe RTL is verified; physical inference
not tested. Actual RX/TX SRAM arbitration and frame ownership
controller, canonical MMIO/IRQ allocation, HPS frame endpoint,
native network stack and physical timing remain open.

M6n1c2: private frame SRAM lease and RX layout verified; no
assembled frame engine yet. Need shared reset/packet staging,
destination and FCS handling, ring write/atomic publish,
TX snapshots/completion, guest/HPS integration and physical
timing. CPU-priority admission has no latency bound until the
frame scheduler defines explicit fairness; frame owner is trusted
to release after a bounded transaction.

M6n1c3a validated receive staging/filter/FCS in isolation. Integration
must impose bounded input cancellation, synchronize filter/geometry
at commit, acquire SRAM lease, write header/payload/FCS with wrap,
drain response and publish metadata only on success. TX, address/IRQ
assignment and HPS/network transport remain open. No physical change.

M6n1c3b private writer verified with real SRAM and staging. Its
publication consumer and ring/filter inputs are a fixture, not
CPU registers. Need optional probe frame mode that atomically
publishes CURR/RSR/ISR only on commit while lease owned, preserves
register semantics and error/overflow flags, snapshots/rechecks
MAC/RCR against actual staged frame; scheduler fairness, TX,
MMIO/IRQ mapping and host service remain open.

M6n1c3c1: actual atomic RX publication bank verified; production
front end must instantiate the already-tested stage/writer/probe,
bound waits and snapshot filter across admission, explicitly publish
malformed RXE/overflow OVW per reference precedence without exposing
uncommitted data. Then TX snapshot, HPS endpoint, address/IRQ policy.
No change to overall physical full-system timing blocker.

M6n1c3c2a synthesizable RX front end and finite source/claim
admission completed. Rejected/malformed/overflow paths currently
report terminal result to local source without RXE/OVW guest
status; add serialized lease-bound failure publication and
verify actual reference precedence. TX, host transport, global
IRQ/MMIO and physical full-fit timing remain open.

Buchblock 7: nachgewiesene offene Python-VM-Konformität:
M+D wird von strengem Assembler abgelehnt, Unary verwendet
D statt Stackwert, signed gt/lt können bei Überlauf irren,
Return nutzt temporäre R11/R12, Sys.init-Rücksprung kann in
Funktionskörper fallen. Legacy Atlas16-VM-Hilfsbibliothek
ist keine freigegebene MMIO-/OS-API. Das Offline-Jack-Labor
umgeht diese Lücken gezielt und prüft nur den tatsächlich
verwendeten Teilbereich. Keine Änderung der Priorität des
physischen Full-Fit-Timing-Blockers.

M6n1c3c2b1 removes the missing register-bank RXE/OVW capability
but not the receive scheduler integration. Current frontend
still ties fault input inactive; c2b2 must translate actual
accepted malformed/overflow decisions into leased event offers,
no publication on stopped/busy/invalid-ring/filtered/canceled.
TX, external endpoint and physical timing gates unchanged.

M6n1c3c2b2a: integrated writer fixture now verifies actual fault
events, but real frontend still uses default-disabled writer.
Wire scheduler fault suppression before stage result, fault
valid/ready/kind and claim timers for all new claimant results.
Then real ingress rejection/CPU status/IRQ verification;
no external endpoint, address/global IRQ or timing release.

M6n1c3c2b2b closes local RX status/scheduler integration for
supported frame subset. No TX engine yet, no HPS frame
transport, no Atlas MMIO or global IRQ assignment, no real
Ethernet. Full-system physical timing remains separate.

M6n1c4a: actual TX snapshot helper works behind trusted exclusive
SRAM lease; guest CR=0x26 still rejected. Need command acceptance-
time reservation (no CPU/RX race before snapshot), TXP/TSR,
bounded unique tickets and completion/reset behavior. No live
network, Atlas MMIO/global IRQ or physical timing change.

M6n1c4b1 closes actual command acceptance/copy SRAM exclusion
in an opt-in probe fixture, not the production frontend.
TXP remains pending after lease; no real copy scheduler or
ticket/TSR/PTX/TXE completion. Trusted owner must be bounded,
actual immutable snapshot wiring and cancellation required
before enabling TX in production. No new board or network
authorization, address/IRQ allocation or physical timing gate.

M6n1c4b2 actual guest TXP to private immutable copy now
verified; production RX-only frontend still TX-disabled.
Nonrepeating tickets, completion arming/status, guest
STOP/reset cancellation of tickets, combined RX/TX frontend,
HPS transport and Atlas address/global IRQ route remain.
No timing or physical release.

M6n1c4c1 standalone actual register/ticket publication verified.
Actual TX frontend still ties off snapshot report and send
completion, so no complete local NE2000 transmitter yet.
Compose stage/ticket and cancellation, then combined RX/TX,
offline host endpoint, Atlas address/global IRQ; future HPS
session identity across shared reset. No physical timing release.

M6n1c4c2 local standalone TX lifecycle verified; actual RX writer
still in a separate RX-only frontend. Need combined RX/TX
contention and real offline host endpoint, future session
identity, Atlas address/global IRQ route and board timing.

M6n1d actual local TX and RX now share a single NIC and packet SRAM,
with both independent private stages verified offline. No external
endpoint/session proof or canonical MMIO/IRQ allocation yet.
Physical Ethernet/host transport and Quartus timing remain open.

M6n2a offline functional endpoint reference verified. Real
session fence still needs synthesizable accepted-edge logic;
supervisor fresh-ID provisioning across FPGA/host reset, real
RX/TX bridge, wire encoding, HPS transport/CDC, live Ethernet,
canonical guest MMIO/global IRQ and Quartus timing remain open.

M6n2b1 standalone synthesizable session fence tested. It cannot
establish actual frontend drain or peer reset by itself; must bind
the predicates to RX/TX actions and supply trusted coherent evidence
and fresh session provisioning across hardware resets. No actual
physical transport, memory allocation or timing sign-off.

M6n2b2a standalone actual session/RX fence verified against
controlled NIC peer. Bind actual combined NIC, prove real
terminal timing and private stage abort behavior, guest-visible
SRAM/IRQ and all local owner drain evidence. External HPS
transport/session supervisor/CDC and physical release still open.

M6n2b2b1 real RX-only binding proves actual RX source/writer drain
and guest DMA/IRQ outcomes offline. The combined RX/TX session
must additionally account for TX reservation/copy/pending ticket
and held snapshot/terminal; RX start-ready alone does not prove
combined local drain. External peer proof/fresh persistent session
identity, HPS transport/CDC, canonical routing and timing remain.

M6n2c1 TX host guard requires authoritative real NIC pending
ticket and accepted-edge cancellation, plus drain covering
reservation, copy, responses, held snapshot and guest TXP.
Controlled-peer fixture cannot prove these, nor establish a
definitive external sink outcome. After session loss a locally
pending ticket may need explicit cancel/reset; no invented
completion or automatic retransmission. Actual integrated
admission must prevent new guest TX reservations while draining.

M6n2c2a real optional TX lifecycle and exact administrative abort
verified. Session wrapper still needs actual guard binding and
combined drain proof. Local abort waits for exclusive reservation/
copy and RX lease to drain. If a guest TXP response is never
consumed, reservation cannot progress; supervisor cannot force
a false drain and may need a coordinated reset. No actual
external sink outcome or physical timing proven.

M3h5h physical timing: actual critical-path reports identify
system sector SRAM mux and burst selection/range arithmetic,
pixel system-mode through compositor. R3 changes are logically
verified and awaiting new Quartus full-fit setup/hold reports.
No timing-clean release is claimed. No programming before
successful complete audit.

M6n2c2b actual host TX-only binding verified, including real
local drain and terminal effects. Combined host-session gate
must still include both actual paths on one shared NIC/SRAM,
rather than two NIC copies. Trusted persistent external
session provisioning, real HPS transport/CDC, sink outcome,
MMIO/global IRQ and timing release remain open.

M6n2d1 combined real local RX/TX session closes the shared NIC
drain proof. Still no external transport, persistent session
provisioning or proof of peer drain across a reset, HPS/FPGA
CDC/mailbox, guest MMIO/global IRQ or physical Ethernet. HPS
transport must preserve exact keyed acceptance and must not
claim a wire completion on a locally accepted host offer.

M6n2d2a local one-slot word assembly and message verdict
fence verified with controlled peer. Must bind two lanes to
actual shared NIC, include their independent drain with actual
old NIC ownership, and provide coherent readout with exact
result/byte identity through a real HPS transport. Transport
SUBMIT acceptance is not message acceptance or NIC terminal
success. No automatically retried ambiguous terminal after
session loss. Mapping, external peer proof/fresh persistent
session, CDC, HPS/ETH0 and physical timing still open.

M6n2d2b real word-command frontend now executes both directions
through actual NIC. Output signals remain local typed values:
no coherent host word readback or exact keyed byte consume
across a real transport yet. No physical service or MMIO
allocation, no throughput guarantee from simulated local
word operations. Host request latency must ultimately fit NIC
source/claim budgets or be handled by bounded staging/stream
transport. CDC/peer reset proof, persistent session, HPS/ETH0,
canonical routing and physical timing release remain.

M6n2d3a local output snapshot/read mask and exact keyed release
verified against controlled source and actual session guard.
Still must bind real RX result, TX descriptor and held byte
(including accepted-edge guest STOP), AND actual view drains,
and verify that actual byte valid is independent of consume.
Word response may be historical after source withdrawal; only
a successful exact live release authorizes byte consumption.
Coherent HPS transport, CDC, external session/peer evidence,
canonical routing, actual ETH0 and hardware timing open.

M3w1 wide 720×480 RTL proof only. Original Q16 failed under
the stated synthetic five-master load; Q32 miss-free there.
No guarantee for real HPS worst latency or actual SDRAM
timing. Existing 25 MHz board R3 bitstream and SDC cannot be
used as proof of 27 MHz. Need generated qualified PLL,
correct HDMI/AV config and board wrapper, accurate clocks/
CDC, actual full PVT setup/hold and physical stress before
release. Prior R3 result still awaited. Wide surface
allocation and software-mode exposure must remain separate
from legacy to avoid buffer overlap.

M3w2 wide board interface and source/constraints fit-only package
available, no real vendor PLL yet. Generate in Quartus Lite 25.1
and send actual generated PLL plus fit/timing reports. 27 MHz
derived hierarchy, clock phase/uncertainty, lock pulse width,
CDC synchronizer identification/recovery/removal and all 50↔27
MHz data paths need review. Do not replace exceptions with broad
false paths or load bitstreams based on synthetic reports. HDMI
VIC/receiver geometry, 27 MHz audio N/CTS and physical color-bus
stress remain open; legacy timing-R3 result still awaited.

M3w3: periodic service fixture demonstrates finite margin; D11/W2 passes,
D12/W2 video-deadline failure, so no blanket 27-MHz service guarantee.
Physical HPS service latency/distribution and actual display load still
unmeasured. Optional alignment optimization could remove duplicate
native reads; verify exact cost/timing in RTL and Quartus before release.

M5-ROM-FIT1: isolated standalone ROM project actual fit and HDMI cold
boot observed; user confirms HELP and VERSION both work. Keep
separate from HPS DDR full-fit and wide graphics profiles. Do not treat
this isolated fit as release 1.0 or a qualified full HPS bitstream.

M5-EXCHANGE1 logical actual full guest and C HPS read-only media binding
pass through real RTL. Physical full fit/qualified HPS boot and dedicated
mailbox evidence remain prerequisite; current physical launcher must not
be widened on the basis of simulation. Shared FAT32 source/network service
and bidirectional guest writeback are not yet implemented.

M5-API1: first host AtlasPython compiler and native opt-in SYS API
functional. Future on-machine Python compiler/interpreter and expanded
C/BASIC/Jack compiler bindings still outstanding; no full CPython
or host execution capability claimed. Actual full HPS/SD hardware
release remains separately blocked on real fit and boot acceptance.

M5-TEXT1: actual isolated renderer, native text driver and full OS
functional runtime verified. Need integration into optional full Hack+
text MMIO and actual native full HPS/SD path, plus physical 854 logical
→ 720p PLL/CDC/HDMI fit and board test. Current Classic ROM remains the
only accepted isolated physical AtlasOS console; do not program
experimental text raster from simulation proof alone.

M5-TEXT2: logical full native text path passes. Still need physical
74.25 MHz clock generation, qualification, safe reset and HDMI
configuration/mux, actual pin/TimeQuest audit and full-board test.
No expanded physical launcher or HPS raw-memory access authorization.

M5-TEXT720-FIT: no installed Quartus on development host. Real
74.250 MHz PLL IP must be generated and achieved output, phase,
duty and mode reviewed; fitter/TimeQuest, real M10K allocation,
CDC, physical monitor/VIC and board timing still pending.
The isolated 38-pin candidate is not the full HPS system and
its behavioral PLL is excluded from all synthesis sources.
No physical programming or raw HPS access authorization.

M5-EXCHANGE2: offline Linux versioned catalogue producer is separate from
the SD/network source folder and existing media binding. Need real HPS
runtime/dependencies, private native filesystem and approved activation
workflow plus actual full-board fit/boot acceptance. No automatic
synchronization, authenticated network daemon or guest file writeback
yet; do not launch physical services from host regression evidence.

M5-API2: first host Atlas BASIC compiler runs in the functional/runtime
and RTL profiles, no on-machine interpreter/compiler yet. C/Jack
compiler bindings, BASIC general control flow, numeric formatting,
interactive input/editor and further OS API capabilities pending.
Physical 720p/HPS/SD timing and boot acceptance remain independent.

M5-TEXT720-FIT-R2: R1 fit/assembler complete but setup/recovery negative;
patched three targeted project files, logical data unchanged. Need
actual R2 post-fit positive timing, precise CDC exception evidence,
MTBF and I/O packing. No physical programming authorization.

M5-TEXT720-FIT-R2-ACTUAL: actual timing gate for isolated temporary
JTAG test passed, replacing previous R1/R2 pending fit blocker.
Need actual monitor/LED/reset observation; then separate full HPS
text/clock/DDR integration and new physical timing acceptance.
No production MTBF or electrical/measured skew claim.

M5-TEXT720-DISPLAY: prior isolated monitor observation blocker
resolved by actual second native frame. Visual font acceptance
not met; propose native pixel-grid glyphs instead of fractional
854→720 scale. User choice, native renderer/ROM and new timing
test pending. Separate whole HPS profile still unqualified.

M5-TEXT720-NATIVE-FIT1: candidate's full native RGB raster test
positive; actual new Quartus fit/STA/monitor readability necessary.
Do not infer physical release from R2 scaled-profile results.

M5-TEXT720-NATIVE-FIT1-ACTUAL: previous isolated native fit blocker
resolved. 720p native monitor appearance not yet verified (latest
photo from old scaled fallback); no further overnight hardware
test needed. Full HPS native 720p/video/DDR/audio timing remains open.
User reports HDMI audio works; combined four-voice and graphics/bus
load acceptance remains independent.

M5-MODE720-EXPERIMENTAL: local source selector and guest command
implemented; actual HPS DDR-backed 854 graphics master must still
replace the source-only test fixture and be checked with native
text, full HPS guard/revoke, blitter/audio/sprites, pin/STA and
real monitor. No full-board programming.

M3p-BLITTER854: standalone 854×480 blitter geometry verified;
not yet wired to actual common 720p top with 854 DDR raster
and all DMA masters. Do not equate complete local FILL with
measured physical DDR fill latency.

M3p-NATIVE720-SHARED: logical shared 854 DDR graphics and
native mode path now pass multi-frame modeled-load tests.
Actual native source-level core has an alternate qualified
clock, but no physical HPS 720p board configuration yet.
Need real PLL/AV I2C and output register constraints, exact
new Quartus fit/CDC and timing/DDR/sound/monitor evidence.
Yosys structural regression tool unavailable in current
development environment; do not infer synthesis or RAM
packing from logical RTL. No physical programming.

M3p-NATIVE720-AV-BOARD: native full-system FIT-ONLY project prepared
with exact existing protected HPS system and board pin assignments.
Requires actual generated pixel and audio PLL IP, full real Quartus
fit, unique derived clock targets/actual frequency, all setup/hold/
recovery/removal/pulse width corners, IO assignments and DDR reports.
Only after exact fitted CDC endpoints are reviewed can narrow
first-stage constraints be considered; no blind exceptions.
The owner confirmed earlier HDMI sound, but this combined native AV
profile still needs its own physical monitor/audio/DDR load tests.
No programming, boot configuration changes or DDR access granted
by the fit package or behavioral tests.

M7a-NATIVE854-PLAN: geometry/reference only; trusted native FILL
driver, actual byte/word preservation and frame commit/retirement
are still required. Do not assign the proposed SYS IDs or claim
a desktop until guest implementation and independent tests exist.

M7a2a-NATIVE854-CLIP: pure guest helper complete; hardware-backed
RMW/FILL, timeout, bank restore and exact front/retires remain
open; new graphics OS services not yet active.

M7a3/M7b: actual presentation and full staged language execution
core tests are separate from passed FILL and stage CPU RTL.
Boot linkage must establish known front ownership; CPU-only ROM
reload is not a hardware reset. Current CPU bank error is fail-stop
requiring host-controlled recovery. No new graphics services
enabled in current release ROM, no physical fit/monitor claim.

Native FILL/PRESENT and MODE-only co-simulation gates are
resolved. Full graphics language executor RTL, native files-only
regression, safe boot initialization and ROM linkage, board
Quartus fit/HDMI/audio acceptance remain separate open gates.

M7b2: explicit experimental native graphics ROM now assembles and
passes instruction-model tests. No default boot change. Warm reload
actual RTL, actual full language batch and full AtlasFS C/RTL
graphics-only test including precise Timer ISR remain independent
acceptance gates. Do not distribute or program an unfit image.
Actual isolated language-to-native-graphics executor gate is resolved
(exit 0, 12,103,504 checks). Full boot/shell/AtlasFS/IRQ and actual
warm reload result remain independent. Atlas C syntax subset exists
but full ISO C semantics, native execution environment and Jack API
compiler are not implemented.
Warm CPU-only ROM replacement ownership gate resolved (actual
native guarded RTL, 9,702,665 checks). Full graphics shell
AtlasFS/Timer IRQ integration and physical fit remain open.
Normal native OS files-only regression resolved (595,237 checks,
MOUNT/TYPE/RUN42/DIR/native glyphs) in addition to earlier separate
MODE-only run. Candidate graphics ROM's actual AtlasFS/IRQ integration
and physical hardware acceptance remain separate.

Full native graphics shell/AtlasFS/timer integration resolved
(754,613 C checks, 170 IRQs). Transparent glyph/FreeSans RTL
resolved. New isolated desktop full-frame and opt-in shell
keyboard actual RTL tests remain open; host oracle only so far.
No new app graphics text SYS or window manager exists. FreeSans
local source required for preferred font; no new GPL font software
redistributed. Physical native AV timing and board remain open.
Mouse input remains reference-only. Existing legacy raw input
daemon is not native geometry nor a protected full-profile
transport. Need coherent bounded native mouse publication and
actual cursor/app click test, not raw MMIO access.

The native single-word monitor is guest code, not yet a writable
program editor. Need bounded staging before any load or execution;
protected keyboard and console RTL test and physical FPGA fit remain
separate from the host-instruction oracle. No network terminal yet.

A private bounded monitor program buffer now passes the logical and
actual CPU RTL tests. No external program file read/write/execute
contract yet; full keyboard/console co-simulation and physical test
are still separate.

The single-word monitor full guarded keyboard/console co-simulation
is now passed. Bounded staging CPU RTL passed; the separate full
staging keyboard/console fixture and physical acceptance remain.

Full staged monitor keyboard/console co-simulation now passed
(548,391 checks, zero sectors, immutable image and revoke).
Named-label CPU RTL passed; full named-label protected exchange
run pending. Symbol Runtime 0.7 can export resolved words in the
browser only. Native disk import/export and execution remain separate.

Full named-label protected keyboard/console test now passes.
No physical FPGA fit or actual board program-loader proof follows
from this; .hack browser ingress/egress remains offline simulation.

SDK 0.2 now supports structured control flow, word printing and
a restricted Jack ATX2 client. These remain modern-host
crosscompilers rather than on-machine compilers/interpreters.
No full C/Python/Jack/GFA BASIC compatibility; arbitrary program
execution, pointers/objects and native writable filesystem
remain separate. Physically qualified 720p/AV remains open.

Native pointer integrated fit still needs real Quartus 25.1 output.
The new preliminary report parser passed only synthetic fixtures.
Generated Qsys HDL and fitted source/memory packing, constrained and
unconstrained paths, reset/CDC and ignored assignments still need
independent review. No automatic programming/MMIO permission.

NE2000 local view integration no longer blocks on typed output.
The complete host transport, canonical address/IRQ mapping,
clock-domain crossing, actual HPS service and physical ETH0
are not yet implemented/tested. No live network or board claims.

Combined 31,251-word local FreeSans ROM passes the assembled
guest oracle, but full actual compact integrated test is still
running. No claim of full current RTL desktop acceptance or
physical audio, mouse, Ethernet or timing release.

Full compact combined native RTL run is complete; the previous
entry's pending simulation is resolved. Actual real Quartus
full fit, HDMI audio and USB mouse, HPS boot and Ethernet are
still open, not covered by simulation.

M6n2d4a envelope controlled-peer verification does not establish
actual NIC admission, physical throughput or CDC. New envelope
must be included in real session supervision before transport
integration; no address allocation or live ETH0 operation yet.

M6n2d4b resolves actual synchronous NIC admission/binding
verification. External clock crossing, transport latency,
HPS-side register/doorbell map and real Ethernet service still
unverified. No physical network or programming permission.

M6n2d5a proves digital two-clock mailbox behavior against a
controlled peer and generic synchronizer shape only. Cannot
infer MTBF, physical bundled-data delay/skew or actual
Cyclone-V timing. Actual NIC CDC binding and trusted supervisor
drain/loss handoff still block any physical HPS address/service.

M6n2d5b closes actual ordinary NIC-domain CDC RTL binding.
Physical route delays, skew, synchronizer placement,
recovery/removal and MTBF are not yet qualified; separate
HPS administrative transport must demonstrate actual reset
and stopped/drained proof, not merely set a confirmation bit.
Need eventual Quartus/DE10 acceptance for actual link.

M6n2d5c offline inventory and candidate SDC ready for
eventual physical profile, not active in a QSF. Real HPS
clock and register adapter, actual post-map/fit node and
clock ownership, full per-bit timing, reset recovery/removal,
synchronizer placement and MTBF still required. Do not
use candidate for board programming.

M6n2d6a trusted NIC-clock control endpoint is isolated only.
Actual dual-clock binding, true peer-reset source, independent
admin CDC (not reset by ordinary transport loss), HPS adapter
and physical timing/ETH0 acceptance remain open.

M6n2d6b actual optional supervisor/NIC binding tested offline.
Independent privileged admin CDC with complete bundles,
safe epoch discovery, genuine peer-reset source, real HPS
adapter and updated crossing/Quartus timing inventory still
required. Existing ordinary CDC candidate was not for this
composed hierarchy; do not apply it blindly.

M6n2d6c1 admin CDC only accepts coordinated system reset.
Independent admin-service restart/reset reconciliation or
durable command ID provisioning, real trusted peer-loss/reset
source, actual three-clock profile, complete target CDC timing
and physical HPS/ETH0 remain unresolved.

M6n2d6c2 actual three-clock optional NIC is offline only.
Target-specific crossing inventory, full clock/reset timing,
actual trusted peer loss/reset source, admin-only service
restart and durable ID, HPS adapter and physical network
acceptance open. No physical address or board fit claimed.

M6n2d6d generic inventory and review-only candidate complete.
Actual post-fit hierarchy, distinct real clocks, per-bit
setup/uncertainty, skew and delay, six release chains and ten
ordinary reset sink groups require separate physical review.
No reset fanout exception applied. Genuine peer reset/loss
source, durable admin ID and service-restart reconciliation,
actual HPS/ETH0 still open.

M6n2d7a HPS reset candidate is independent of NIC-generated
reset at the Qsys source level; generated reset-controller
ancestry, real assertion width/recovery/removal, ingress
fencing during qualification latency remain open. HPS reset
release cannot establish external peer retirement. Service
loss indication still needs real trusted monitor and a
separate peer-proof provider. Retained admin ID/reconciliation
and physical HPS/ETH0 remain unimplemented.

M6n2d7b retained source-clock owner does not yet provide
actual authenticated ingress, unique boot token generation
or any physical service-loss/peer-proof provider. Lifetime
must be nonzero and unique even across FPGA power loss;
generation tags alone are not authorization. Actual three-clock
NIC composition, coherent physical read-only view and staged
MMIO atomicity, reset ancestry and timing still unresolved.

M6n2d7c actual optional profile has no external proof
provider, authenticated HPS ingress or unique boot-lifetime
provisioning. a_clk ingress fence must be established by trusted
adapter and held over a source edge even if stopped. Raw HPS
reset detector latency must not allow stale ingress writes.
Full new hierarchy clock/reset audit and real post-fit STA
still needed; original three-clock candidate is not a fit
qualification for this profile.

M6n2d7d updated generic structure/candidate complete;
post-fit exact node identities, clock objects, bundled-data
delay/skew, actual reset-source ancestry/pulse/recovery/removal
and sample MTBF, registered reset mask propagation still
require hardware evidence. Candidate adds no reset exceptions.
Source ingress atomicity, authorized HPS mapping, unique
lifetime and independent real service retirement proof open.

ATX3 interactive application contract currently host-reference
only. Native Hack+ interpreter, loader/event scheduler, actual
window/text services, bounded persistent document memory,
AtlasFS write/save and language compiler emission remain open.
Do not present browser reference as a native guest app or
claim combined ROM integration. Existing ATX1/2 and desktop
runtime remain intact. 32K ROM free budget 1,517 words requires
a separate native design/compactness review.

M5-APP2a/b: native loader/event core independently verified;
typed label/text view/button descriptors, copied text, ACTION
authorization and renderer/input remain open. Real AtlasEdit
explicitly faults unsupported SYS36..38 in this subset, not
released native app. No board, timing, filesystem writing or
combined ROM acceptance; high-level source bindings still
design only.

M5-APP2c resolves native typed descriptor/immutable copy and
ACTION dispatch. Actual editor bytecode runs in isolated profile.
Combined ROM requires size and RAM-layout work; native pixel
renderers, window manager, CLI/desktop launcher, AtlasFS save,
and high-level language bindings still open. Existing combined
ROM/board acceptance unchanged. Browser Canvas not FPGA video.

M8-BASIC-APP03 resolves initial high-level ATX3 app compilation and
a reproducible PC authoring pipeline (native editor, source file
export, crosscompile, native guest app runner). Full AtlasOS ROM
integration/renderer, native file saving and syntax/indent services,
On-Target compiler/interpreter remain incomplete; language dialect
0.3 is deliberately bounded. No hardware or physical release proof.

M5-APP2d1 no combined ROM integration yet: compact candidate
30,610 words, isolated ATX3 2,101 leaves 57 before rendering.
Further code density and RAM placement required; actual compact
cursor RTL/physical fit separate.

M5-APP2d2 / M5-APP3a: compact ROM budget and isolated banked
state are now demonstrated; renderer, loader integration and
shell lifecycle remain open. Combined streamlined desktop RTL
run is pending at this checkpoint. No board test authorization.

M5-APP3b native TEXT renderer tested, but combined shell execution,
console shadow ownership, GUI rendering and physical acceptance
remain open. Do not equate isolated renderer with a complete OS.

M5-APP3c linked candidate still requires combined actual RTL
execution through sector transport and physical fit. GUI mode
and app save/IDE still open, no version 1.0 claim.

M5-APP3d combined GUI candidate uses 31,468/32,768 ROM words.
Native GUI full RTL timing/DDR/physical fit, damage redraw,
app file writeback and native IDE/compiler remain open. Full
TEXT RTL actual top run passed MOUNT and five frames so far,
not yet completed; browser is functional not hardware.

M6n update: relative protected admin/ordinary MMIO implemented in
isolated and composed actual RTL; no physical access path yet.
Remaining: trusted boot lifetime/session/lease provisioner, independent
fence and CDC evidence, host bus codec/service, actual Avalon/bridge
address and reset binding, and measured Linux latency/ETH0. The
raw-envelope timeout budget cannot be assumed adequate for multiword
MMIO; 2,048-cycle stress fixture failed last-byte commit, explicit
16,384-cycle budget passed. Do not use board or network until verified.
M5-APP3c full TEXT RTL completed; native GUI full top still pending and
physical native 720p plus complete system timing acceptance remains open.

M8 update: isolated BASIC source interpreter arithmetic/line/program
core tested in actual CPU RTL. No full control flow, strings, editor
or native file/console integration yet. ROM footprint 1175 routine
words plus trampoline; isolated RAM overlaps file staging. Need
ownership/placement and combined ROM fit before release.

Original GUI profile actual full RTL complete. New union with native
BASIC fits logical 32K instruction ROM, 689-word margin; no new
Quartus fit/physical acceptance. Future language growth needs
further compaction or a deliberate architecture extension, not
silent feature removal. Native numeric BASIC lacks strings, long
names, FOR, native app source compilation, native editor language
services and guest file writes. Full new TEXT/GUI top proof pending.

M7-ROM3/M8-RAM: compact 28,282-word full candidate needs new full-top
and physical board acceptance. The model-tested SDK0.5.1 can be
tested locally; browser UI retest in the cloud is blocked by missing
Chromium and unavailable official download. Technical PDF regeneration
likewise needs the browser/Mermaid dependencies; updated Markdown
and SDK technical addendum retain the proven content meanwhile.

M8-BASIC-UNPACK: prior SDK0.7 can corrupt packed source above
approximately 770 bytes because of overlapping scratch. Tested
opt-in fix in native OPEN candidate; next SDK must enable safe
unpack. Do not rely on previous SDK for longer native BASIC source.
M7-EDIT-OPEN1 source bank217 reserved only in experimental map;
physical hardware acceptance and all guest file writes still
unqualified. Seeded EDIT.ATX requires opt-in SYS41; subsequent SDK
must ship matching executable and exact export verifier.

SDK0.8 now contains the tested safe unpack; use it instead of SDK0.7
for long BASIC sources. Native OPEN is read-only and no physical
storage write has been performed. Real browser and board remain
unqualified.

SDK0.10 improves native counted BASIC and literal PRINT without
hardware change; only 196 ROM words remain. Further resident language
growth needs conservative compaction or a deliberate overlay/banked
instruction design. Dynamic strings, INPUT, native APP compilation,
writable guest file API, Writer/printing and complete board
acceptance remain open. No full-top timing claim from isolated CPU RTL
or functional guest tests. Full-top tail-only candidate has reached
13,383,329 checks at native BASIC transcript, not yet final PASS.

SDK0.11 Writer/print preview implemented; full WYSIWYG pages,
rich text, larger documents, UTF-8, direct USB/network printing,
native writable service and full physical acceptance remain open.
Only 40 instruction-ROM words free. Further sizable resident
features require conservative code sharing or reviewed overlays.

M10-ROMBANK1/2 removes the conceptual 32K capacity bottleneck in
an isolated candidate. Common region still only 197 words free;
two active overlays 7661 free words combined. No production
MMIO/host bridge allocation, complete physical top or Quartus
fit/STA yet, and no new released language features. Indirect
cross-page continuations require review; functional gate scratch
guard is not a proof over all program paths. SDK0.11 remains
current safe flat test artifact. Actual Chromium programming and
editable setup acceptance completed for that SDK; physical board
tests still open.

SDK0.12: functional desktop now launchable with three apps, command
history and boot default mount/font. Physical ROM overlay loader,
Quartus fit/timing and actual board acceptance remain blocked on
integration and a separately verified hardware package. Physical
default partition identity and safe writable FS, WRITER.CONF,
rich-text and physical printer remain open.

M10-ROMBANK3 simulated successfully; physical boot integration remains
open. Use Verilator for unmodified CPU enum/struct casts when Icarus
11 cannot elaborate them. No production source workaround required.

SDK0.13 PC-only test package is ready. Hardware ROM overlay binding
and timing, trusted physical partition automount, writable filesystem,
WRITER.CONF, printer, on-target interactive INPUT and complete native
APP compilation remain open. Direct editor test is a browser adapter,
not a new target-native IDE syscall.

M10-ROMBANK4 logical top probe and exact banked SDK0.13 native TEXT
guest pass. Production HPS bridge mapping, host image loader/lease,
full GUI/device regression and Quartus fit/timing still open. No new physical bitstream or board boot update.
Default project source inventory regenerated; actual board remains flat.

M10-ROMBANK5 eliminates the logical pinned-loader ordering gap, not the
physical boot gap. ATO1 has no canonical HPS aperture, no CDC or outer
lease generation/flush upon cold reset, and no Quartus resource/timing
qualification. A digest pin is trusted input (not a signature).
The legacy diagnostic/flat board profile remains the only prior
physical baseline; do not program the new banked logical candidate.
Logical native launcher full frame, mouse close and actual timer PSG
passed; direct HPS/SD, file-backed GUI application/physical HDMI I2S,
four-channel concurrent DMA and Quartus physical acceptance still
require separate qualification. The existing user SDK0.13 ZIP remains
PC-only, no new physical programming file has been produced.

M10-ROMBANK6 ATB1 relative slave removes narrow logical transport
gap, but no real HPS address or Qsys binding exists. Need separate
trusted supervisor/reset and CDC/bus ordering qualification, a
separate opt-in FPGA profile and actual Quartus fit/STA. Do not
substitute relative byte offsets for live physical /dev/mem access.

SDK0.14 native slices and ASC solve decoded character access, not
dynamic concatenation, arbitrary string expression nesting, interactive
INPUT or native APP compilation. Cooperative editor/shell input
requires an explicit state and output semantics; no simulated host
shortcut is claimed as native. Physical M10 board/transport still open.

SDK0.15 string comparisons do not yet implement INPUT, arbitrary
nested string expressions, concatenation or general string-valued
numeric expressions. Native APP compilation still separate. Physical
HPS/CDC and FPGA release not complete; only PC SDK profile.

SDK0.16 closes native single numeric scalar INPUT in the PC candidate;
string INPUT, dynamic concatenation, nested strings and native APP
compilation not implemented. Full physical banked-ROM integration,
HPS/CDC qualification and FPGA fit/board acceptance remain open.

SDK0.17 closes static INPUT prompt labels for numeric scalar input.
String INPUT, dynamic strings/concatenation and native APP compiler
remain separate; no physical FPGA fit claim.

SDK0.18 adds signed numeric remainder. String INPUT, dynamic
string storage/concatenation and native APP compiler not yet
implemented; no physical FPGA fit claim.

SDK0.19 adds bounded text INPUT in PC candidate, no string
concatenation, GC, string arrays or native APP compiler.
Physical ROM/HPS fit remains separate.

VAL is a PC/RTL-qualified candidate only; native dynamic string
concatenation, numeric-to-string conversion, and physical FPGA
qualification remain open.

SDK0.21 STR$ candidate has bounded per-run immutable allocation;
general concatenation, string arrays, native APP compiler and
physical FPGA tests remain open.

SDK0.22 leaves 357 words in BASIC page1. Larger native language
features need safe repartition to other existing ROM space;
native APP compiler, string arrays, GC and physical tests open.

M10-ROMBANK7 logical CDC does not bind actual HPS/Qsys, does not
prove external outstanding traffic flushed, and has no physical
bundled-data max-delay/skew or TimeQuest acceptance. Default profiles
remain excluded; no physical access, no claimed new programming file.

SDK0.23 candidate frees BASIC page room; 1571 words remain in page1,
1461 in common. Native APP compilation, string arrays, GC,
arbitrary control codes and physical qualification remain open.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

M10-ROMBANK8 provides only a separate Qsys source, an exact source
identity and structural generated-output reviewer. Actual Quartus
25.1 Standard generation of this new profile, complete AXI-to-
Avalon response semantics, reset/drain proof, physical supervisor,
top-level integration, fitted CDC constraints/TimeQuest, and
DE10-Nano acceptance remain open. No new SOF/RBF and no live MMIO.

SDK0.25 adds fixed-capacity mutable APP strings, not unbounded
dynamic heaps, string arrays, arbitrary concatenation expressions or
native APP source compilation. PC/browser crosscompilers and the
native APP VM remain separate. Physical M10/Qsys and FPGA
qualification remain open.

SDK0.26 runtime faults identify the VM category, not source-line
breakpoints or a full native debugger. No change to physical
M10/Qsys/board acceptance requirements.

SDK0.27 does not implement a general string-expression parser,
string arrays, automatic field editing service, or native APP
compiler. Physical M10 acceptance remains separate.

SDK0.28 APP integer conversion does not support decimals,
exponents, general string expressions or native source compiler.
Source/VM error distinctions and physical M10 remain explicit.

SDK0.29 string conditions do not include locale-aware sorting,
implicit conversion, general expression comparison or native
APP source compiler. No change to physical release prerequisites.

SDK0.30 general concatenation accepts two string atoms, not
arbitrary nested string expressions or unbounded heap storage.
Native APP source compilation and physical release are separate.

SDK0.31 adds no real-time clock API, native APP compiler or
physical hardware-fit evidence. CYCLE is a manual cyclic counter.

M6n2d10a runner does not issue trusted lease generations, enforce
physical ingress, establish external Ethernet delivery, or recover
LOST. HPS frame backend, authorization and actual ETH0 remain open.

M6n2d10b/c/d frame helpers and M6n2d11a local loopback don't open
sockets, allocate privileges or ensure external ticket liveness.
Real safe HPS ingress/boot-lifetime provider and external wire sink,
physical CDC/STA, actual ETH0 mapping and throughput remain open.
The per-byte protocol is a correctness baseline, not a line-rate
qualification; an optimized block/FIFO path may be required.

M6n2d11b/c independently checked optional tagged gate and C wrapper
are not authentication or actual authority allocation. Real coherent
h_clk authority/lifetime source, per-edge trusted provider, external
wire sink, physical address/CDC/STA and ETH0 remain open.

M10-ROMBANK8-R2 removes the manual evidence-collection friction only.
The optional PC-only generated result ZIP can be reviewed without
connecting DE10-Nano. Real Quartus generation/AXI completion/drain/
reset/board constraints remain unverified, no hardware action allowed.

M6n2d12a implements the retained h_clk lease allocator, not a physical
authority service. Real independent lifetime provisioning, accepted-
session CDC/protection, HPS edge binding/fence, reset/drain, packet
sink/ETH0 and fitted timing remain outstanding.

M6n2d12b closes the coherent observation slot/portable codec gap, not
physical HPS ownership or actual accepted-session CDC. Fully guarded
per-word path times out before a first RX byte under existing 16,384-
clock fixture budget (actual terminal code10, no commit/IRQ). This is
a real logical throughput limitation; reviewed protected block/FIFO
transport rather than relaxed production deadlines is necessary.
Actual physical timing, source privilege and ETH0 remain open.

M6n2d12c retained monitor solves diagnostic budget 16,384 for a 60-byte
RX (max 15,589), but not default 4,096 (separate tight fixture TIMEOUT, no commit/IRQ)
or real wire throughput.
External role binding, source CDC and protected bulk transport remain
necessary; no production timeout/profile change.

M6n2d13a local block snapshot only; no actual NIC handoff yet. Real
retained descriptor ownership and protected CDC/scheduler, physical
HPS/ETH0 map, bulk throughput and FPGA fit remain open.

M6n2d13b resolves local source-idle budget for tested real RX-only
configuration at unchanged 4,096 clocks. Still absent: combined
RX/TX arbiter integration, actual protected cross-clock uploader,
physical bridge/address/role, Quartus fit and ETH0 acceptance.

M6n2d13c combined local RX/TX ownership and exact TX byte path now
verified. Bulk TX export, protected cross-clock uploader/reader,
actual HPS bridge/register map/privilege and Quartus/ETH0 remain open.

M6n2d13d local TX word packing completed with actual guard and RX
contention, no duplicate packet RAM. Protected source/observer
cross-clock integration and production HPS map/role, Quartus fit,
timing and physical Ethernet acceptance remain independently open.

M6n2d14a protected pre-effect stage CDC proven in digital RTL only.
Actual full NIC binding/launch and TX/terminal CDC, trusted local
authority provision, routed bundled-data constraints and physical
HPS register/ETH0 acceptance remain open.

M6n2d14b actual combined NIC staging CDC and local launch stop
proof resolved in digital tests. Protected cross-clock launch/
terminal/TX, production authority provisioning, exact routed
constraints, Quartus fit/time closure and physical HPS/ETH0
remain independent; Tcl candidate is mock-tested only.

M6n2d14c actual protected launch/terminal crossing verified in
test composition. Combined production control stop/drain binding,
protected TX word transport, physical authority/pin/map, routed
constraints/vendor fit and ETH0 qualification remain open.

M6n2d14d optional actual remote RX composition digitally verified,
dual-lane drain/peer proof and mock timing candidate. TX word
CDC, trusted production local authority and physical HPS address,
TimeQuest routing/timing/FPGA fit and real ETH0 remain open.

M6n2d14e standalone TX CDC verified with real local NIC.
Three-lane shared lifecycle, actual peer/authority provisioning
and vendor TimeQuest/Quartus fit together with physical
HPS/ETH0 acceptance remain open. No live network enabled.

M6n2d14f optional actual three-lane remote NIC and full candidate
crossing inventory digitally verified (mock constraints only).
Production authority provisioning and host service integration,
vendor TimeQuest endpoint mapping/timing/FPGA fit, HPS/ETH0
and physical M10 remain outstanding; do not activate live network.

M6n2d15a isolated trusted grant handoff, real source allocator
and mock timing candidate verified. Actual three-lane NIC binding,
trusted physical provisioned lifetime/peer proof and host
service, Quartus endpoint/STA/fit, HPS/ETH0 and M10 physical
acceptance remain open. No live network enabled.

M6n2d15b trusted source allocation and actual local owner drain bound
to single three-lane NIC in RTL; production lifetime/peer proof,
unified physical timing candidate, Quartus endpoint/STA/fit,
HPS/ETH0 and M10 physical acceptance are still open.

M11a console crosscompiler tested; no multiplication/division,
arrays, multi-function ABI, native compiler or C ATX3 dual-mode
app support yet. Physical 1.0 and M10 gates remain unchanged;
C03 kit is emulator-only and contains no programming image.

M6n2d15c preflight is a Tcl mock test and uninstalled candidate;
actual authorized-core/grant post-fit names, clocks, physical
data path and reset recovery/removal/MTBF review, trustworthy
HPS lifetime and peer inputs, typed host service and ETH0 backend,
and combined M10 real-board acceptance remain open.

DOS1b isolated parser/iterator verified; real AtlasOS allocation and
protected metadata cache, immutable-media lease, public typed owner
dispatcher, streamed data-file handles and transactional writes remain
open. Complete revalidation per result is not the final performance
strategy. No physical SD/HPS storage or FPGA acceptance claimed.

M6n2d15d typed portable host service and candidate persistent
lifetime reservation are offline-proven, not actual HPS authority.
Trusted non-rollback board-specific store, verified physical reset/
peer proof sources, protected actual edge-tagged HPS provider,
address/privilege review, routed timing, ARM/HPS and ETH0 tests
remain required; no physical network traffic authorized.

DOS1c snapshot and candidate layout verified, not linked to
existing full OS. Trusted real immutable-media lease supplier,
exclusive RAM/DDR/DMA/HPS ownership, common selector-preserving
call/return gates, dynamic RAM and IRQ proof, ATX3 typed dispatch,
data-file handles and transaction-safe writing remain open.

DOS1d1 staged records are now linked to the actual SDK parser but
not consumed by an app or internal iterator. Need verified page3
read/owner dispatcher, real immutable provider and protected bank
ownership, global dynamic RAM/IRQ/reset proof, data stream checks,
write transactions and real FPGA/HPS acceptance. No physical claims.

DOS1d2 fixture-only reader verified on linked actual CPU/ROM/adapter,
but no trusted application owner/lease provider, production kernel
allocation/privilege proof, real reset lifetime, protected bank
ownership or streamed file-data/transaction write path yet. No
public raw metadata or actual FPGA/HPS acceptance.

Atlas C 0.5 has bounded scalar integer operations, but remains
a PC crosscompiler with ATX2 console API. Arrays, functions,
shared typed application/GUI services and a native editor/toolchain
are not released. Physical acceptance and protected file/GUI
services remain distinct gates.

DOS1d3a verified only an isolated file-data component. The fixture
trusts checked metadata/owner/immutable lease, exclusive HAL and
private bank ownership. Need actual DOS1d2 record-to-file dispatch,
scheduler handoff, real ownership/reset/revocation, globally bounded
allocation and actual FPGA/HPS evidence. No public application
file-data read or native write API yet.

DOS1d3b linked checked fixture gate and complete file reader passed
actual CPU/sector transport and unarmed SDK regressions. Real
owner and immutable-media lifetime provider, reset recovery across
pending HPS/DDR operations, global scheduler/IRQ/RAM/DDR privilege,
and actual board acceptance remain open. No application-visible
FILE SYS or persistent writes. Common ROM only 266 words free:
review page-banked service dispatch before adding more GUI/OS ABI.

M11d fixed arrays do not establish arbitrary pointers, function-call
ABI, on-target compiler, genuine GUI applications in C or physical
FPGA acceptance. Existing shared system services and hardware gates
remain open; array dispatch still consumes finite instruction budget.

GFX1a match is not a valid redraw-skip authority. Provenance of the
last acknowledged visible front, font/profile/Writer/syntax context
and cursor/input, lifecycle and quarantine rules, scratch ownership
and common/page ROM placement, full integrated tests and physical
FPGA acceptance remain open.

GFX1b passed flat unpatched GUI profile only. Current SDK32/0.39
resident Writer/editor render dependencies and setup/font identity,
IRQ and genuine owner authority, DOS scratch overlap, fixed common
and page-bank gate budget and reset/physical proof remain open.

GFX1c resolves candidate scratch overlap and generic overlay return,
including verified timer-only interrupts. Only 21 common ROM words
remain. Renderer-dependent Editor/Writer/TEXTVIEW, genuine DOS
authority and exclusive lifetime, physical arbitration, fit and
timing acceptance are open. No production release authorization.

M11e does not implement separately linkable functions, dynamic
call frames, recursion, early returns, pointer/heap access, native
compiler, C GUI app ABI or physical execution. Inline call sites
consume separate fixed local words and code capacity; bounds remain.

M6n2d15e closes the host library ARM cross-build/QEMU path,
not physical integration. Actual HPS kernel compatibility
(including stat/time64), nonrollback board-bound storage,
protected typed provider, exact actual peer/reset/drain evidence,
reviewed MMIO/privilege mapping and routed timing/ETH0 remain open.

GFX1d frees 475 common words (496 free) without extra hot cursor
cycles. Writer-specific receipt dependencies, partial redraw,
glyph cache and actual general-purpose widget API remain open.
Cycle measurements use actual logical RTL and deterministic
memory response; no physical FPGA fit, end-to-visible latency or
new production ROM/RAM allocation.

GFX1e proves unchanged plain Writer frames only in the source
candidate. Changed frame repaint/copy coherence, clipping,
glyph cache, full window/widget API, trusted writer lease and
physical HPS/FPGA qualification remain open. No full logical
RTL Writer event-to-visible performance claim; measured RTL is
the guard, full event speed measurements are functional runtime.

DOS1e binds actual ATX3 owner lifecycle and private gates but
fixture still supplies immutable media lease and validated
loader postcondition for file read tests. Actual executable
LOOKUP revokes snapshot; require verified lease-preserving
lookup, actual async lifecycle drain, global isolation and
public typed SYS plus transactional writes. Owner local generation
reset is not a physical nonrollback lifetime. Common 134 and
page3 664 words free; no board claim.

M11f enables structured early return without new VM words.
Still no real callable ABI, recursion, dynamic memory, pointers,
on-target C compiler, native C GUI or physical M10/1.0 acceptance.
Measured early-return improvement is a paired source-form comparison
in the asynchronous no-hold CPU RTL fixture only.

DOS1f0 common ROM capacity improved to 340 free; still no actual
immutable media lease, snapshot survival proof across validated
executable LOOKUP, global pending drain/cancel or public SYS/write
authorization. No FPGA fit/board timing release.

HPS-PERF1 reduces CPU-only codec work and creates deterministic
actual ARM/QEMU tests; Cortex-A9 physical cycle/cache/throughput and
FPGA-HPS bus-latency measurement remain open, together with the
protected physical HPS provider and real ETH0 integration.

M10-ROMBANK9a generic synthesis proves a clocked 90,112×16
memory, not a Cyclone V resource allocation. Physical loader
transport still has the old 16-bit contract, IR1 and the linker
still accept at most four pages. Implement explicit versioned
wide host protocol and integration before real Quartus Fitter,
negative boot acceptance and hardware tests. No 8-page SDK yet.

M10-ROMBANK9b offline IR2 images can be constructed and linked,
but existing logical host and register protocol use four-page IR1.
No width-compatible host/bridge, top integration, Quartus fit,
physical device programming or eight-page SDK release yet.

M10-ROMBANK9c typed wide same-clock RTL proven offline, but
current Python host, register bridge and physical top accept
ATO1/IR1 only. Add explicit ATO2 logical host and adapter,
then distinct wide register/CDC/Qsys/top integration and
Quartus fit/real board acceptance. No physical ABI allocation.

M10-ROMBANK9d explicit ATO2 host is verified against isolated CPU RTL.
ATB2 wide register/CDC, actual full top, Qsys, Cyclone V fit/timing,
cold-routine allocation and physical hardware acceptance remain open.

DOS1f1 immutable emulator provider verified. Snapshot RAM/bank
authority, preservation of validated native metadata across
executable LOOKUP and actual supervisor-owned physical media
lease remain open; real asynchronous HPS drain and FAT/SD
writes not qualified. No public SYS file ABI.

GFX2a partial Writer remains disabled in actual ROM: protected
per-surface authority, pre-caret capture, producer invalidation
and physical/system PRESENT/failure integration not yet qualified.
A partial target receipt cannot authorize a live write.

ERR1's native short BASIC diagnostic is scoped to the pinned
DOS1f0 candidate; no OS-wide native diagnostic receipt, verbose
ROM service, native DOS1f1 lease, release SDK or physical timing
qualification yet. Quarantine/fail-stop has no normal shell outcome.

DOS1f2 proof lives only in the trusted functional host. Native
protected records/lease still disarmed: separate staging/publish
protocol, real bank218 readback/CRC, lookup preservation and
physical HPS/SD/FAT write qualification required.

GFX2b needs audited non-overlapping native receipt/puffer ownership and
invalidation, real scanout drain proof, PRESENT integration and full
Writer comparison before it can enter the released ROM. Test scratch
overlaps text memory; no physical FPGA timing measurement yet.

Atlas C 0.9 shared lowering is deliberately slower for measured small
functions, an optional capacity tradeoff rather than speed optimization.
Further dispatch optimization, general callable runtime ABI/stack,
native compiler/GUI bindings and physical board acceptance open.

HDL-NAME1 removes the four known reserved-name syntax errors from the
all-selected-source Verilator invocation. Nonfatal warnings remain
(101 PINMISSING, 139 TIMESCALEMOD, 1 UNOPTFLAT, 33 WIDTHEXPAND,
111 WIDTHTRUNC). Actual Quartus hierarchy selection, fit and timing
remain unverified. No physical exception set has been installed.

ATB2 has only a verified same-clock relative bus fixture and actual
ATO2/store. No trusted external ATB2 client/CDC/Qsys or physical
HPS address/lease-supervisor integration. Eight-page production ROM
and actual Quartus fit/DE10-Nano acceptance remain open.

DOS1f3 verified staging is not a native grant. DOS1f4 checked publication,
actual private read/query and physical HPS/media transport, safe FAT32
exchange and persistent write remain gated independently.

ROMBANK9f validates only the same-clock relative ATB2 client/RTL
and isolated native CPU. The CDC binding and physical HPS arbiter,
trusted owner lifetime, reset/lease supervision, production eight-bank
ROM packaging, Quartus fit/timing and real board acceptance remain open.

ERR2a is an explicitly scoped candidate for the trusted functional
runtime, not a physical or guest-native diagnostic receipt. Private
native ROM/RAM allocation, lifecycle integration with immutable media,
additional producer boundaries, cold detailed help and physical
acceptance remain open. No new SDK release.

DOS1f4a preflight evidence is not a native grant. DOS1f4b needs a new
bounded current-provider/owner publication transition, actual query
and file acceptance/revocation, with 167 spare words on candidate
bank3. Physical provider, HPS/SD/FAT32 and persistent write unavailable
in offline fixtures; no production SDK integration.

ROMBANK9g verifies real isolated ATO2 native execution over the logical
independent-clock relative bus, not production hardware. Still require
explicit eight-bank AtlasOS image/linker/runtime profile; source-only
ATB2 HPS/Qsys binding, trusted upstream drain/reset/lease supervisor,
actual endpoint timing/skew/CDC constraints, Quartus fit/TimeQuest
and board acceptance. No inferred physical clock or address.

ROMBANK9h isolated eight-bank AtlasOS image/storage/CPU proof passes;
this is not a combined SDK or physical FPGA fit. Need DOS1f4b actual
current-provider and live-owner grant/revocation across legacy
LOOKUP, then native QUERY/FILE and public SYS acceptance. Source-only
ATB2 HPS/Qsys binding, constraints, timing/fit, FAT32/persistent write
and physical board acceptance still separate.

DOS1f4b1 native checked state after real successful LOOKUP is still
non-authorizing; the receipt is not retained as authority into app
loading. Need separate immutable pending proof and exact file load plus
actual owner issuance and live-mode checks before distinct publication,
private query/file and public ABI. HPS/FAT32 persistent write, ATB2
physical Qsys/CDC/fit and board release remain separate.

GFX2c found an actual pre-existing DOS1f0 foreground overlap: 251 BASIC
lines indexed at RAM2304..4095 overwrite DOS/gate scratch and the new
phase-local receipt region. Next real RUNGUI look-up enters DOS1D_ENTER
with RAM3277=834 and fail-stops, reproduced in both predecessor/candidate.
RAM3598=185/3614=5 also show overwritten gate state. Release blocked
until explicit BASIC lifetime separation or safe drained revocation and
restoration; all normal short BASIC/Writer paths tested separately.
No physical claim, no production SDK integration. Repair consumer
requires exact static scene comparison and live inactive ownership.

BASIC1PHASE resolves the reproduced collision for isolated DOS1f0 and
combined GFX2c capture profiles: actual next RUNGUI succeeds, terminal
guard faults leave unknown state intact. This does not resolve the
host-derived DOS1f4b1 lifecycle yet. No production integration, new SDK,
physical fit, file publication, or GFX repair; common ROM capacity is
three words free in combined profile.

M11h (C10) compiler, paired CPU-RTL and exact functional runtime core
passed; DOM/focus/rendering test and canonical Chromium PDF rebuild
could not run on the reprovisioned cloud environment because Chromium
cannot create its local IPC socket (including approved unsandboxed
attempt). The documented, inspected offline PDF path preserved the
342 previous system-book pages and built the full C volume. Re-run
canonical Chromium tests/build when a capable environment is available;
no need to pause independent ROM/DOS work. Physical M10 remains open.

DOS1f4b1-PHASE fixes the collision for the explicit host-derived
profile; all previous candidate pins retained. No native reader grant
or safe file writing yet; DOS1f4b2 app-file/owner proof is next, then
private QUERY/FILE and eventual public API. Common capacity 103 words.
Actual DOM and physical DE10-Nano acceptance remain open; the verified
embedded JS core is not a browser UI test.

DOS1f4b2a proves one actual app payload/owner sequence in the trusted
functional host, not a native grant. No marker6/READY2, file write or
public native API. Next independent native cold publish preflight;
103 spare common words. Physical/DOM acceptance still separate.

Wall-clock validity is a separate open RTC/DOS acceptance requirement:
prior board captures show unsuccessful RTC probes, not a confirmed
working backed clock or proof of absent/damaged hardware. A valid-looking
reset calendar date is not a trusted wall time. Do not silently timestamp
persistent files before a verified software validity policy and tests.

DOS1f4b2b verified native owner publication and actual private read
fixture; only 3 common words free. Cold-code relocation required before
further common integration. Actual FILE source has native checksum,
padding/readback plus trusted immutable provider, not exact per-word
host payload proof for future public ABI; bind and test separately.
No public SYS, persistence, full GFX integration or physical/DOM release.

ROMBANK9i common margin now 270 words (previously 3), enough for the
next bounded source/host integration increment but not unlimited.
Private FILE data still lacks independent exact per-word expected
payload binding through actual HAL and protected staging; do not
publish public SYS or persistent write ABI until this is addressed.
Cold scratch is trusted, not authenticated against valid-value
privileged corruption. Physical eight-page fitter/CDC/timing and
canonical browser DOM acceptance remain open.

DOS1f4b2c independently witnesses the exact native private FILE path
in the trusted functional host. Native status 1 alone can still retire
in a deliberately fabricated final-state fault; marker revoked and
no host proof, subsequent private FETCH denied. Do not equate this
with native physical authentication or public SYS readiness. Need
native/HPS trust boundary, persistent write fault/power-loss tests,
bad logical cluster policy and physically qualified storage/desktop.

DOS2a regular Linux filesystem transaction verified with synthetic
faults/process exits, not physical power-cut or SD/FAT32 durability.
Need actual public guest/HPS begin/put/commit/abort authority,
error/status mapping, controlled remount, and physical media test.
Never treat generic in-place writable image API as permission to
modify a mounted immutable AtlasFS generation.

CODE1 experimental CRC and integer datapaths pass logical RTL
and matching Cyclone-V mapped-cell tests only. Need production
decode/permissions/owner protocol, classic isolation, timeout,
fallback, reset/IRQ/CDC and end-to-end paired full-system tests
before integration, then actual Quartus fit/TimeQuest and board
measurements. Resource headroom is a planning target; last
full fit was before new features. Binary32 FPU resource/accuracy
and HPS roundtrip not yet measured for Atlas.

CODE2a actual endpoint and driver qualified only in isolated
test aperture; actual top/classic decode, IRQ/reset, full
protected owner linkage, fit/timing and physical test open.

CODE2b actual flat top CRC, eight-page linked protected-owner
fixture and functional host proof separately pass. Must combine
eight-page physical top/HPS-Qsys and qualify actual Quartus fit,
timing/CDC/board, data safety and complete M10; no production
SDK/ROM release or new official address. Full FPU measurement
and optional integer integration remain.

AES1a modal candidate passed staged-frame, protected bank and functional
renderer/PRESENT/pointer tests. Production ROM scratch allocation and cold
link/gate, actual shell event exclusivity, reliable presentation/restore
receipt, current renderer reuse invalidation and public API/physical fit
remain open. Fail-stop bus error must quarantine; transport fixture is not
physical DDR/CDC acceptance. No filesystem operation occurs in alert test.

AES1b actual PC linked F2 help passes synchronous linked native stage/abort
and functional/DOM presentation/restore. Remaining: 21 common ROM words,
reclaim cold code before full shared library; actual generic app service
call, Editor/Writer and live-authority transitions, overlay/window manager,
physical top/Quartus timing and DE10-Nano acceptance. Test package must
not be used as FPGA programming payload.

ROMBANK9j/AES1c desktop error PC candidate verified. Remaining full actual
ATX3 validation errors after TEXT transition and mode-ACK failure routing,
public shared GUI ABI, retained surfaces/partial redraw, and end-to-end
physical video/IR2 top/Fitter/TimeQuest/DE10-Nano acceptance. New stage gate
and pre-mode read not a new disk write authority or released SDK.

AES1d verified direct graphical launcher, deeper format errors covered when
mode/owner known; unknown state still quarantined. Native ATLAS.CONF boot
configuration, real Files manager, general dropdown menu/widget services,
retained surfaces, physical IR2/Quartus/Fitter/board and M10 remain open.

BOOTMODE1 checked native boot selection is resolved in PC candidate, not on
physical SD. Persistent settings write and GUI still open; 846 common ROM
words free, relocate cold boot routines before adding substantial services.

ROMBANK9k frees 360 common ROM words (1206 available). Shared native Window
property model and visible controls not yet implemented; no physical FPGA
or SD-write qualification. Keep physical and public GUI ABI gates open.

AES2a isolated Window table and native chrome verified. Combined allocation,
real app content translation/clipping, dirty-state close and visibility/
pointer receipt binding pending. 1007+922 candidate ROM words require
banked/link design rather than assuming common ROM space. Safe menu
shutdown awaits persistent DOS/HPS protocol. No real HPS action.

AES2b drag/property semantics and native outline verified isolated. Core
2526 + chrome970 + outline575 words exceed common headroom; banked linkage,
private RAM/data bank, real physical pointer capture and app geometry
integration still open. Preview currently redraws full inactive surface
on changed outline; unchanged preview already suppresses redundant swap.

AES2c isolated protected transport proved actual CPU/bank adapter and
offline rendering, not integrated app. Candidate banks220/221 and staging
RAM148..161 + existing fixture still require ownership/allocation audit.
Core/transport 3052 + chrome970 + outline575 words need banked code;
protected fast-path cache, actual physical pointer and Calc/Editor/Writer
window binding open, no HPS DDR acceptance.

AES2d first real native Calc boundary/close verified. Common ROM headroom
585 words; new dynamic core and chrome cannot fit in common ROM.
Need exclusive linked staging and owner/handle/geometry receipt,
checked banked service and pointer capture; viewport reflow for
Editor/Writer and MenuBar; no live storage writes or hardware release.

DOS2b private host staged-write lifecycle verified. No guest/native
mailbox, protected data transfer, ARM service, durable reset/boot epoch,
explicit qualified remount, directory delete/rename or physical
USB/FAT32 writes. Prioritize these before RC1 rich Writer/Office.

DOS2c/d candidate only: actual ARM/Linux deployable persistent backend
still missing (test IPC callbacks use host POSIX GenerationStore).
Actual native owner/epoch/lease admission, complete durable reset
recovery, MMIO/CDC and real guest SYS/CPU integration, explicit new
mount, directory CRUD and hardware/USB FAT32 tests remain open. Do not
allocate physical addresses or claim board release from one-clock co-sim.

DOS2e–g: actual retired-word CPU diagnostic, exact functional owner
admission and native receipt check proved, but two distinct simulation
cores and test-only trust broker. Need actual production-linked banked
SYS, independently verified physical ingress/lifetime, protected
scratch allocation, durable recovery ledger/epoch and HPS bridge/CDC,
ARM-native persistent service, and explicit fresh mount before actual
storage release. Software CRC currently ~53–54k additional retired
instructions per reply; evaluate existing isolated hardware CRC for
reflected wire format with paired correctness. No physical SD/USB.

DOS2h–j resolves reference durable epoch/recovery and native C persistence
(with actual Cortex-A9 emulation); physical power-loss durability,
production trusted boot/bridge and native public SYS binding remain open.
No direct guest authorization or access to physical media was added.
An OTHER observed generation remains fenced for manual reconciliation.

DOS2k resolves same-core linkage for an explicit alternate cold-owner
private gate; the initial completed app proof and actual call placement
remain trusted fixture inputs. Production SYS, actual app continuation
and foreground staging lifecycle, native transaction receipt binding,
trusted HPS ingress/boot and CDC, physical media and FAT32 remain open.
Software CRC cost is material (full chunk 328,107 retires total);
qualify compatible reflected-word acceleration and preserve fallback.

DOS2l resolves measured CRC cost in alternate linked candidate
(37,470 vs328,107 full-block retired instructions), not production
address/FPGA allocation. CPU polls both versions at the same measured
pace; real Cyclone V ALM/timing and electrical reset remain unqualified.
Public native caller, transaction identity, staging safety, HPS
supervisor and trusted ingress/CDC, actual remount/CRUD and physical
FAT32/USB remain.

DOS2m closes reference-side orchestration, not target authority.
Trusted adapter still supplies independent live mount/boot/lease
proof, accepted-edge status and bridge quiescence. Actual HPS
Avalon/CDC, boot/configuration and ARM service deployment, public
SYS/application data ownership, actual remount/CRUD, physical
FAT32/USB still open. No real media accessed.

DOS2n relative bridge + C adapter passes direct-port RTL/C
tests; production constraints, real MMIO ordering/mapping,
owner recovery source, actual retired MMIO frontend connection,
physical HPS and board tests still open. Slow-HPS model already
uses ≈46,283 of the ≈49,152 CPU-clock wait budget without real
storage latency. Introduce bounded bulk transfer and asynchronous
native wait before real persistent I/O. No automatic replay.

DOS2o closes the modeled bulk register-to-retired-CPU path.
Native 65,000-clock post-COMMIT delay now demonstrably times out,
cancels and independently recovers committed evidence; no
longer infer safety from ideal bridge latency. Bounded async
native continuation and public SYS, deployed HPS mapping/CDC
timing/owner/boot/mount, actual CRUD and FAT32 media remain open.

DOS2p removes the tight polling requirement in an isolated candidate.
The fixture resumes a fixed protected entry, not a fully integrated OS
dispatcher. Actual safe dispatcher, public application syscall/receipt,
owner/buffer lifetime, HPS trusted boot/mount and actual FAT32/USB
read/write/eject remain open. No physical target timing proof.

DOS2q proves native dispatcher entry/return and hardware idle/wake in
the linked simulator. Initial render proof, typed request and trusted
lease are still fixture inputs. Public ATX3 event-producing service,
buffer lifecycle/receipt, production independent scope adapter and
physical HPS/FPGA/USB remain blocked on implementation and tests.

DOS2r relocates the cold loader in the isolated linked candidate.
The prior browser proof observer assumes idle gate fields during loading;
new bounded loader-phase host proof/independent production adapter,
actual application request and receipt, public SYS and HPS/FPGA/
USB remain open; no released SDK changed.

DOS2s explicit opt-in native ATX3 event payload staging (SYS42, private):
logical heap index and 1–512 bytes copied to a bounded private stage
(4992–5247); metadata 3640–3652, speculative marker 1, committed marker
2 only after successful event and owner/mode/work-bank validation.
Duplicate, failure, stale launch, owner teardown and range gates tested.
16 actual CPU/overlay/DDR test groups, 1,573,085 checks, 458,708 retires,
8 IRQs, 7 rejected compiling omissions; 1,690 loader regressions,
six normal dispatcher frames unchanged. Common ROM 24,574/24,576 words.
Next: recover common ROM, bind typed file operation/name/handle/receipt
and trusted HPS service. No public ABI, actual file write, media access,
or physical FPGA acceptance; this candidate is not a production image.
Systembuch 419 Seiten, 213 Diagramme.

DOS2t opt-in: protected immutable desktop scene staging in IR2 bank7
(BUSY8/EVENT15, fixed caller, saved selector/inverse, scope and IRQ guards,
restore readback), RAM4096–5435 overlap excluded before scene writes.
Recover 2,400 common words, 22,174/24,576 used, 2,402 free.
43 actual CPU/overlay runs, 16 valid and 27 fault cases, 1,119,685 checks,
exact ordered 2,483 prior scene stores; nine compiling omissions rejected.
Actual native shell instruction/MMIO model: exact A/B framebuffers/cursor,
+490 retires per complete desktop rebuild (~0.038% first frame).
DOS2s stage, DOS2r loader/start and normal DOS2q dispatcher regressions
exact counters/data, no hot path penalty. Next typed app request/receipt,
trusted HPS adapter and media qualification; public file API and target
acceptance still open. Systembuch 421 Seiten, 214 Diagramme.

DOS2u explicit opt-in typed app BEGIN (experimental SYS43, exclusive
EVENT16), 56 bytes: op/flags/total size/name/digest. Actual VM event
and accepted native text renderer precede bounded descriptor preparation.
Marker4 materializing; recheck owner/mode/bank/IRQ; marker3 prepared
last, ARM and boot/epoch remain zero. Invalid jobs scrub stage; controlled
owner revoke scrubs prepared/partial descriptor. No HPS submission.
24 actual CPU/overlay/DDR rows, 11,641,009 checks, 24 IRQs, 4 prepared,
10 malformed, 7 traps, 1 busy render, 2 failed events; 1,056 independent
name vectors (170/886); nine compiling omissions rejected. 16 generic
stage cases same outcomes (+356 total retires); seven START events
unchanged; one extra SYS43 loader row intentionally accepted; exact
43 scene regression cases and six C-peer frames (+4 retires per call).
Common 23,104/24,576; 1,472 words free. Next trusted boot/lease association,
native transaction/result/receipt and actual HPS submission; public API,
SDK and FPGA/media acceptance open. Systembuch 423 Seiten, 215 Diagramme.

DOS2v isolated CPU-domain grant echo: authenticated host offer boot/
opaque lease/owner/epoch must match current armed live transport.
CPU scoped read-only boot/owner/epoch, no lease exposure or transport
arm; revoke/fence/reset hide and clear, same-boot epoch replay denied.
224 directed tests, 4,096 random CPU edges / 8,192 comparisons,
15 compiling omissions rejected. Generic synthesis 399 LUT6/274 FF,
zero SCCs; not Cyclone V ALM/Fmax. No new address allocation, CDC,
production witness, firmware integration or physical media. Next
actual AFSB/host offer and prepared native BEGIN in a single fixture,
then trusted transaction/receipt. Separate source-only candidate.

Systembuch 424 Seiten, 216 Diagramme.

DOS2w explicit opt-in: actual ATX3 app native BEGIN, prepared marker3,
coherent read-only grant echo twice, descriptor/owner/mode/IRQ checks,
native AFSB and real C durable supervisor in one simulated core.
Retained state/owner/boot/epoch/Tx/name/total/result RAM3659..3681.
No app-supplied authorization or fixture typed descriptor injection.
14 actual end-to-end cases and 7 compiling omissions rejected; exact
wire/receipt, owner/lease rejects, retained uncertain state, blocked
exit/toggle. Synthetic images unchanged (BEGIN does not write).
24,490 common words, 86 free; native normal BEGIN+render 118,200
retirements, not board timing. All 1,690 loader/7 START, 16 generic
stage, 24 local BEGIN, 43 scene and 6 legacy C-peer regression outcomes
retained; cold loader +10, scene/legacy call +6 retires each, START
unchanged. Next recover shared ROM for native CHUNK/COMMIT/ABORT/
RELEASE; independent production CDC/witness, public SDK, FPGA and
USB/FAT32 acceptance still open. Systembuch 426 Seiten, 217 Diagramme.

### DOS2x/y — bounded native application SAVE (opt-in)

DOS2x banks the cold write dispatch/reply on page 7: 23,491 common ROM
words (1,085 free), 999 recovered versus DOS2w. DOS2y extends the protected
application stage with SYS44/EV19/type5, 56-byte header and 0–456 payload
bytes. One native event drives actual BEGIN, optional CHUNK, COMMIT,
RELEASE through the trusted C peer on a synthetic regular image. Native
transaction ID and verified receipt are retained; invalid/uncertain result
is fenced, no automatic retry. Private scratch 3682–3706, 3720–3731;
SYS43 remains BEGIN-only. No default profile change, bulk guest API,
physical ARM/FPGA/SD/USB/FAT32 or power-loss acceptance. See
Spec/atlas_atx3_file_save_v1.md and associated executable test reports.
Systembuch 427 Seiten, 218 Diagramme.

### DOS2z — native multi-event file stream (opt-in)

Native SYS45 continues the existing owner-bound SYS43 BEGIN using
1–510 bytes per CHUNK; COMMIT/ABORT and verified RELEASE, native
32-bit byte position at RAM3707–3710, no guest-supplied offset/ID.
Verified no-request local denials, fail-stop on invalid grant/reply,
receipt and diagnostics with C service, exact synthetic persistent
images including 515 and 1,020 bytes. 16 integration cases with
69 exact wire exchanges, 1,095 assembled arithmetic cases and
two rejected arithmetic mutations; 14 prior BEGIN and six SAVE
regressions plus 12 C-store tests. Blocked read/write and read/write
timeouts retain unchanged image, LBA and diagnostics; timeouts three
attempts. Common ROM 23,889 words (687 free), bank7 6,399. Full
large-file RTL test is separate; 4 MiB is a checked limit, not a
physically proven file transfer. No public SDK, production ARM/HPS,
SD/USB/FAT32 or board acceptance. Systembuch 428 Seiten, 219 Diagramme.
Next: guest-visible owner-bound receipt/status query and public API
integration, actual HPS witness/production end-to-end media path.

### DOS2aa — owner-scoped file status query (opt-in)

Native VM SYS46 pops an index 0–11 and pushes only static status fields:
transaction state, result class, error/outcome, position/total, LBA,
phase/attempt and errno. Valid current KEY/ACTION scope, current grant,
retained owner/mode; invalid index, foreign or unavailable scope denied.
No raw transaction/grant/boot/epoch or arbitrary kernel memory, no
transport operation. Tested 13 VM-model cases, three rejected compiling
mutations, three actual native C-peer cases with 180 app comparisons and
15 wire exchanges, six prior SAVE regression cases and representative
STREAM. Common 24,174 words (402 free); bank7 unchanged. Systembuch
429 Seiten, 220 Diagramme. Public API bindings, production HPS/SD/USB/
FAT32 and FPGA acceptance remain open. Next: native public API and
cycle/ROM optimization, HPS witness/daemon and reliable real-media path.

### DOS2ab/ac — coherent HPS-only file grant bridge and C binding

Relative AFGE HPS-only port transfers an immutable complete offer through
a single asynchronous mailbox to the CPU-domain echo, actual C supervisor
bind/ARM epoch, exact accepted CPU tuple/epoch checked twice. STOP,
reset inhibit, malformed stage/ACK and HPS access loss fail closed,
no offer or file mutation replay. Integrated AFSB+AFGE blocks guest
commands without an active grant and withdraws after grant loss.
7,465 RTL checks across six clock ratios; nine compiling mutations
rejected. Exact unchanged ROM; ten native application scenarios, 44
file exchanges and ten bind/lifecycle cases (nine faults plus fresh
rebind) passed with actual C+RTL and synthetic regular images. No direct
fixture grant offer in this profile. Previous echo/AFSB/native regression
passes; same normal model retirements 1,013,783, slow case +12.
Generic structure 1,332 LUT6/1,602 FF versus prior 399/274, zero SCC.
Not Cyclone V timing/ALMs, physical SD/USB/FAT32 or ARM hardware.
Independent CPU native owner/mount witness and ordered privileged
physical HPS mapping still need production integration. Systembuch
430 Seiten, 221 Diagramme. Next: independently derived native owner
scope and real board HPS storage service.

### DOS2ad — derived native owner/scope witness (opt-in)

Fixed authenticated ROM monitor mirrors actual CPU retired writes to
17 documented kernel words and checks current owner/mode, protected
gate, bank/PC, stage/transaction and IRQ scope. No testbench calling or
guest-supplied scope in this candidate. 32 directed checks, 13 rejected
compiling mutations; eight real CPU/ROM/AFSB/AFGE/C-peer scenarios
(34 exact wire exchanges, 8,219,859 independent observation checks)
retain wire results and model retirements exactly. Same ROM SHA/profile;
generic structural 178 LUT6/272 FF, zero SCC. Independent authenticated
ROM and CPU-local RAM ownership, HPS boot/lease/mount witness and
physical device mapping remain production requirements. No SD/USB/
FAT32 or FPGA/ARM hardware acceptance. Systembuch 431 Seiten,
222 Diagramme. Next: actual top-level board-ready protected profile
and privileged HPS/Linux storage daemon, exchange media.

### DOS2ae: eight-bank logical system top
Actual atlas16_top overlay now parameterizes 4/8 pages with 16/17-bit
physical loader address/count, 3/4-bit page count and 2/3-bit selector;
default unchanged. Full RTL load and verify, corrupt final word denied,
every bank executed, timer IRQ in final bank returned, highest physical
word retired, warm and board reset checked. 721,063 (4-page) and 1,114,355
(8-page) checks; prior top 624,548 and invalid selector 45, isolated
8-page store 1,990,788 and CPU 270,568 checks; CRC collision 12x16.
No native file MMIO physical allocation or board fit. Next protected
fixed-ROM file aperture routing and HPS/Linux integration.

### DOS2af: protected file transport in actual logical top
Explicit eight-bank pinned ROM candidate, CPU AFSB/CRC/AFGE echo
read/write mux, separate relative HPS ports, actual retired native
scope, fresh held post-verification ROM-trust edge and independent
HPS owner inputs. Default off, incompatible selector/config blocked.
Eleven RTL cases, 2,713,161 checks, six rejected compiled mutations,
three clock ratios, 282 request and 62 response words exchanged via
actual CPU/HPS top, CRC32 and grant echo exact, revoke on trust/owner/
HPS loss or CPU reset. Fixture ROM qualification TEST ONLY; prior
pinned native/C-peer verification separate. No real digest admission,
physical Qsys/board/ARM/SD/USB/FAT32 proof. Native polling retained;
actual timer/IRQ qualified wait, trusted HPS service and mount
identity next. System book 433 pages.

### DOS2ag: pinned Linux mount identity and guarded regular-image store
Private root FD, exact dev/inode/mount ID/namespace, no symlink path
components, sticky revoke and exact FD guard. Actual C durable store
with ACCESS/UNKNOWN on mount loss (no unverified UNCHANGED, persistent
pending journal), original/replacement images checked; eight witness
groups, six guarded cases, five rejected compiling mutations, 12 store
and 14 durable regression tests; previous 29 store mutants. Bounded
32-transfer proof + phase/flush/commit checks, 4 MiB host byte oracle;
paired host guarded timing 1.0283 s per-sector versus 0.0871 s batched
(different samples, not HPS cycles). Private regular images only, no
physical media mount/USB/FAT32 or ARM hardware proof. Next: trusted HPS
supervisor/boot/lease/live witness and safe drain/eject.

### DOS2ah: trusted HPS Linux regular-image service lifecycle
Owned guarded journal and volume FDs, separate configured roots, actual
inspected receipt, authenticated external owner ingress, AFSB and AFGE
coherent relative windows, explicit startup/finish/retained recovery.
Before non-SNAPSHOT GO/enable/AFGE ACK and grouped payload, independently
recheck roots and both live callbacks; drain control remains available
after loss. Actual pinned ROM/CPU + C service: 515-byte native save,
five exact wire pairs and 1,013,783 retires identical to prior, 1,029,720
witness checks; corrupt COMMIT recovery identical (1,032,244 retires),
lost AFGE STOP prevents early recovery/close. Synthetic path loss during
response staging: zero post-loss PUBLISH GO, exact proposed image
recovered on explicit fresh service boot, no replay. Six lifecycle
cases, four guarded journal cases, eight configuration checks,
five compiled mutations rejected; prior regressions. Source-only
regular images, board identity fixture, no real ARM daemon/MMIO,
SD/USB/FAT32/eject or FPGA acceptance. Next: trusted physical board
adapter/boot authority and actual FAT32 exchange path.

### DOS2ai: real FAT32-format regular-image PC interchange reference
Strict root 8.3, FAT mirrors/chains and backup/FSInfo validation,
bad/missing/blocked cluster handling, copy-only create/replace,
explicit AtlasFS import/export with exact content, exclusive new
regular-image CLI. Actual mkfs.fat 4.2 64-MiB volume, mtools 4.0.48
independent read/write and six fsck.fat-clean generated images including
4 MiB; 19 negative cases and seven rejected executable mutations.
Verified extracted German PC ZIP test kit with real FAT32/AtlasFS
images and CLI, originals retained. Physical Windows mount, HPS
Linux vfat, native AtlasDOS mount/eject, SD/USB/FPGA remain unqualified.
Source and generator public; actual test archive delivered separately.

### DOS2ao: real privileged exchange broker
Scope and normal syscall adapter are implemented and fixture-tested,
not authorized to operate on actual media. A separately audited
administrator provider must continuously own the isolated namespace,
protected paths, block-device admission and native dual-port drain/
journal state. Actual HPS kernel diskseq support, physical other-
namespace/raw-handle exclusivity, FAT32 mount, unmount and controller
behavior require qualified test equipment. No default provider or
physical removal authorization.

### DOS2ap: physical board/administrator profile
The C source now contains the isolated namespace/provider composition
and actual service release lease. Physical privileged HPS process
deployment, authenticated board-side owner/management and exact vendor
Qsys mapping are still missing. Only synthetic namespace, mount and
unmount evidence has been exercised; do not infer physical media
readiness or release permission.

### DOS2aq: independent physical owner provider
Managed HPS source now derives exact durable boot/lease/owner proposal
and receipt, and refuses arbitrary direct ingress. The separate actual
authenticated board transport is still required: test-only owner
fixture is not a trusted physical provider. No vendor generation,
actual HPS mappings, physical USB or guest public mount path yet.

### DOS2au
Logical streaming digest candidate exists. A digest by itself cannot approve
a guest file write. Need immutable owner-scoped source across both hashing
and chunk transfer plus exact lease/generation/revocation binding. Actual
HPS benchmark, bus/DDR contention, Quartus fit and timing not measured;
no production placement or real media operation accepted.

### DOS2av
Qsys generation and merged reset source review passed. Actual Quartus
map report now required; compile-only kit sent. Full generated AXI
completion/drain, timing/fit, protected HPS authority/durable boot,
physical media and board qualification remain open.

### DOS2aw
First vendor Map failed three syntax errors (10170). Source-level
correction and regression checks pass; awaiting owner R2 Map.
No resource counts or fit timing inferred from the unsuccessful run.

### DOS2ax
Map now passes; actual chip packing, timing and warning-specific CDC
review remain. 34 mixed-clock RAM and 35 unrecognized async_reg
warnings require independent physical verification. Logical ownership
strengthened; no blanket exception or board permission.

### TimingFix R1
Actual R2 negative setup -4.074 ns and -3.187 ns on 50 MHz sys_clk;
3 unconstrained clocks and reported 35 input/39 output ports. The
first R1 RTL correction is simulated only; fresh actual Fitter and
TimeQuest must confirm closure. Unrecognized synchronizer attributes,
mixed-clock RAM ownership, external timing, HPS peripheral and
complete 720p/audio profile still require independent review.
No assembler, programming or physical use authorized.

### DOS2ay
Immutable HPS capture reference not yet integrated with authenticated live
document version and actual protected native source. No raw guest buffer
address or caller-minted authority. Actual HPS/FPGA/mount/USB qualification
and native Writer persistence still outstanding.

### TimingFix R2
Actual R1 setup remains -0.928 ns hot, -0.757 ns cold at 50 MHz.
The complete evidence identified a different critical path through
identity comparison and owner control into CPU/file/sector traffic.
R2 kept group comparison tested in RTL only; actual fresh fit required.
The 3 unconstrained clocks and 35 input/39 output ports and CDC
review remain open. No assembler, programming or media authorization.

- R3 AFSM physical timing: actual R2 worst setup -1.354 ns; R3 structural
  pure-store data fix tested in RTL but actual Map/Fit/STA pending.
  Keep 50 MHz, unchanged SDC, and independent CDC/driver review.

- DOS2az native snapshot packing passes in the isolated synchronous CPU
  fixture. The real scheduler still needs a non-reusable owner-bound
  version, exact committed source-bank identity, exclusive scratch and
  invalidation/consumption before any native document save can be used.

- R4 AFSM: R3 setup still negative by 0.612 ns (hot), 0.579 ns (cold).
  Split the sector stage tracker without changing bus or CPU behavior;
  actual fresh fit, CDC/IO and board access gates outstanding.

- DOS2ba proves real native banked Writer state can be packed immediately
  on successful YIELD. The candidate metadata overlaps AES modal phase,
  output overlaps general LOAD/BASIC staging; a verified exclusive cold
  save lifetime or distinct reservation and actual identity/version
  provider remain mandatory before exposing persistence.

- DOS2bb cold capture from read-only bank208/209 with selector restore
  has no local event-work dependency. Authentication/monotonic version,
  collision-free lifetime of 3732..3755/5500..6011, full transfer and
  fail-stop recovery remain mandatory. No deployed SAVE yet.

- DOS2bc actual RTL words reached real C FWR synthetic SAVE via a
  trusted-provider fixture, not a physical mailbox or production
  authority. Must establish native fixed slot/exclusive phase,
  independently observed executable identity, monotonic version,
  live HPS mapping and authenticated release. R4 fit/CDC outstanding.

- DOS2bd exact actual Writer identity proven in CPU RTL and opt-in
  linked gate; still no real cold save dispatcher/secured snapshot
  lease, version issuer or physical HPS provider. Keep result ephemeral.

- DOS2be native cold slot/version/hold/scrub and live model → C → FWR
  transaction tested in explicit opt-in profile. Current ACK provider
  fixture has no physical transport; actual HPS cannot assume direct
  CPU-local RAM access. Independent witness/mapping and production
  reset/exception/other bus exclusion, public SAVE and FAT32 remain open.

- DOS2bf actual RTL file mailbox + C supervisor routing tested using
  witnessed native model fixture frames. Actual native sender, coherent
  physical role/version witness and HPS authority still not deployed.

- DOS2bg/bh/bi: actual native model emission, independent retired witness
  and source-only coherent CDC are verified. No board address or R4 pin
  changed. Source-only grant/context inputs are still fixture authorities;
  C provider, true CPU RTL/privileged HPS binding and physical CDC timing
  must be separately proven. Coordinated reset and independent transport
  liveness dominate; coherent metadata samples are not persistent grants.

- R4 hot timing remains -0.101 ns despite otherwise successful actual
  Fit; R5 same hardware and constraints, alternate placement seed only.
  No physical gate released; actual R5 and complete independent
  constraint/CDC/IO review needed.
- DOS2bj ADW1 and C provider are logically verified but not physically
  mapped. Actual integrated CPU RTL witness and privileged HPS
  authority are separate go/no-go gates; native SAVE/FAT32 not yet ready.

- R5 reported 50 MHz timing is now nonnegative. Independent CDC found
  raw KEY0 dominated unconstrained paths; R6 reset qualification needs
  a fresh actual fit, then source-bound remaining synchronizer/IO
  review. The board remains blocked pending driver qualification.
- DOS2bm writes only with trusted host selection after actual native
  delivery. No guest SAVE filename/result API or qualified physical
  HPS/FAT32/USB path yet. Synthetic POSIX journal boundaries are not
  independent physical SD/USB power-loss proof.

- R7 retains positive reported 50 MHz timing but actual Quartus rejected
  all fourteen targeted QSF assignments due to literal braces (136021).
  R8 removes braces only; actual new fit/CDC and independent IO/driver
  gate remain necessary. No programming or privileged storage access.

- DOS2bn job API is verified opt-in only: route-local IDs are not a
  durable issuer across HPS process restart. No native SAVE UI,
  privileged board authority, FAT32/USB or physical power-loss acceptance.

- R8 actual fit and targeted FPGA synchronizer verification pass. Two
  vendor HPS auto chains still have no MTBF; three external HPS clock
  inputs and hard peripheral IO/board review remain. Independent
  privileged HPS driver qualification before programming/physical access.

- DOS2bo actual AFSB/AFGE RTL and managed C host service join tested
  with explicit native observation fixture; physical ADW1 provider,
  nonce/reset and executable proof, privileged mapping and FAT32/USB
  remain separate gates. R8 hard peripheral ball/voltage comparison
  passes all 41; vendor handoff, electrical timing and driver review open.

- DOS2bp managed ADW1 lifecycle verified with independent reset/authority
  fixtures. Physical driver still needs independently observed reset epoch,
  both ADW1 drain outputs, exact native code and real mount/owner proof;
  R8 lacks actual ADW1 mapping. No hardware reset, MMIO or storage access
  authorized. Qsys source configuration is not actual boot pinmux evidence.

- DOS2bq WNS1/ADW1 is opt-in and not mapped in R8. Current integrated
  test uses explicit native scope / trusted reset-generation fixtures;
  a single linked CPU/retirement + AFSB/AFGE/ADW1 co-simulation,
  verified physical boot/map/driver and fresh fit/CDC/IO sign-off remain.

- DOS2br actual CPU/retirement + authenticated AFSB/AFGE + ADW1
  co-simulation passes; HPS-side context association in this fixture
  and independent boot/reset/authority remain explicit fixtures.
  Next remove direct fixture sampling with host-clock coherent
  acknowledged SNAP association; actual board map/driver/fit separate.

- DOS2bs removes raw CPU-to-HPS association fixture; actual coherent
  host-clock SNAP/AFGE path tested. Boot/reset-generation authority,
  Writer protection policy, physical driver and new Qsys/TimeQuest/
  CDC qualification are still independent blockers. Proposed relative
  aperture does not exist on R8.

- DOS2bt independent ROM/code/owner inputs are required by the
  actual reusable component; test fixture asserts them only for the
  exact native case, and denies each individually. Distinct Qsys
  source generated by derivation, not vendor tool generation. Actual
  board shell/loader/authority, reset-generation/driver and new
  fit/CDC remain open.

- DOS2bu relative top is source-only; external document ROM trust
  and code-protection are explicitly separate, not minted by route.
  Board authority/loader and physical shell still do not enable it.
  Exact Verilator rerun and new Quartus generation/fit remain open.

- DOS2cb–cc: AFSM v3 reports actual volatile nonce/reset freshness and
  withdrawal, not durable reset generation. No physical platform
  lifecycle witness or protected HPS driver exists yet. The user
  Qsys generation request is separate and original ZIP unchanged;
  actual generated review, full new fit/STA/CDC and board/storage
  acceptance remain mandatory.
- DOS2cd–ce: durable ABR1 sidecar and optional managed service enforce
  exact current event/epoch; protected board reset receipt and exclusive
  transport owner must still originate in real driver, not fixture.
- DOS2cf: typed independent owner lifecycle joined in linked RTL/C;
  serialized protected driver must enforce actual configuration/reset
  identity, lease expiry/revoke, heartbeat and exclusive port mapping.
- DOS2cg1–2: actual Linux character wrapper is buildable for generic
  Linux x86-64 and ARM, but has no automatic device registration or
  physical resource/reset implementation. Actual target 5.15.1-based
  kernel, reviewed generated Qsys/map/fit/CDC, independent provider,
  configured bitstream verification and physical storage tests required.
- DOS2cg3a: kernel registration now checks pinned generated QMR1 and
  all five actual platform resource descriptors. Actual v2 generated
  Qsys evidence can be reused with byte-identical v3 Qsys/IP after full
  review; there is no qualified new bitstream, resource claim, physical
  reset/loaded-image authority, or target driver runtime yet.
- DOS2cg3b: built-in boot anchor and lease sequencing are implemented;
  no platform provider is registered. Production requires the actual
  target kernel integration, exclusive same-thread manager/bridge
  ownership, protected immutable fitted RBF load and verified physical
  reset/continuity/drain/watchdog path, independently pinned client boot
  identity, Qsys/STA/CDC and physical regular-volume/USB qualification.
- DOS2cg3c1: actual manager API source path and exact image certificate
  exist, but no board provider invokes them. Need complete protected
  bridge/reset ownership, independent continuity/drain/fail-safe, actual
  board/kernel integration, generated fitted image and timing reports.
  A manager's operating state is not a physical image digest readback.
- DOS2cg3c2a: previous diagnostic DT explicitly disables the
  FPGA-to-SDRAM bridge. Protected profile must bind the audited target
  drivers, verify actual handoff masks and exact complete isolation
  (not a generic bridge state string), and provide independent sticky
  loss/reset/drain. Do not change the existing diagnostic SD image.
- DOS2cg3c2b–d: target ARM Linux 5.15.1 protected zImage and separate
  source-candidate DTB actually built, but not a bootable or approved
  target release. No qualified board provider is registered; the DT
  DDR owner remains disabled. Need explicit cold-boot/preloader
  isolation/handoff, exact Qsys/fitted RBF and actual reset/continuity/
  drain/watchdog/bounded transport. Target HPS reset status and L3
  shadow are merely register observations. Do not flash this candidate.
- DOS2cg3c2e1: continuity guard standalone RTL passes generic
  synthesis/tests but is not yet connected to the physical reset/
  AFSM board profile; actual preset/clock/reset CDC and minimum pulse
  width require Quartus and board tests. The HPS still needs independent
  external configuration/clock evidence and actual safe reset control.
- DOS2cg3c2e0: actual document v2 Qsys generated successfully. HPS
  handoff files declare a nine-port (0x1FF) FPGA-to-SDRAM reset mask;
  the current target preloader/boot handoff and every live port bit
  still need independent readback for the exact protected image.
  Admin and ADW reset exports are connected to the same reset
  controller. They cannot count as two independent reset witnesses.
- DOS2cg3c2f0: pinned upstream MiSTer U-Boot can load an uncontrolled
  menu image and release bridges; SPL uses 0x3FFF rather than the Atlas
  generated 0x1FF. Need separately controlled SPL/U-Boot and exact
  boot-media/firmware provenance. Upstream source is not proof of the
  currently running bootloader or physical isolation.
- DOS2cg3c2f1: isolation-only SPL/U-Boot actually linked but deliberately
  cannot boot Linux; full generated QTS and pre-SPL cold/warm boot
  provenance, physical drain and register semantics not qualified.
  The combined SFP is not a deliverable or an authorization to flash.
- DOS2cg3c2e2: actual native RTL loader and guard work; previous v3
  protected kernel/client deliberately reject v4. Need explicit
  kernel-only arm handshake and qualified external reset/clock/
  configuration ownership, watchdog, all-master drain and bounded
  physical MMIO. Device-side diagnostic no-wait is not proof of actual
  accessible bus. Quartus fit/STA and real board acceptance remain open.
- DOS2cg3c2e3a: private v4 helper compiles and passes real C/RTL
  interface checks but is not yet attached to the existing protected
  chrdev/core or actual board provider; old v3 link remains intact.
  New explicit client/register path, physical bus/boot/clock/drain
  qualification and durable recovery still required.

- DOS2cg3c2e3b: explicit profile path, compiled and linked kernel are
  complete at source/test level. No target board provider can yet
  establish the physical reset/drain/reachability evidence; the real
  protected device remains unregistered. Receipt fixture evidence,
  generation-only QMR2, Linux build and RTL results do not authorize
  physical MMIO or a boot/flash image. Complete the controlled boot
  and generated SoCFPGA handoff; qualify the exact physical shell.

- DOS2cg3c2f2a builds a reproducible 5 KiB embedded initramfs and
  exact separate ARM kernel; there is still no qualified physical
  boot image. Linux's normal missing-init / exec-failure fallbacks
  are unchanged. Require an explicit fail-closed init path, actual
  qualified DTB and complete generated QTS (not inferred from a
  single F2SDRAM mask) and real reset/drain lifecycle before boot.
- DOS2cg3c2f2b1 removes the Linux selected init/root fallback in a
  separate source profile. The missing QTS/BSP, actual FPGA/config
  isolation and bridge drain/reachability, qualified device tree and
  complete pinned boot image are still blockers. The official
  U-Boot qts-filter requires real generated IOCSR, pinmux, PLL, SDRAM
  and sequencer inputs; do not infer them from the old board headers.

- DOS2cg3c2f2b2a: analysis-only v4 source kit is ready for an actual
  Quartus Map on the owner's installed tool. The current environment
  lacks Quartus; local stub elaboration is not a vendor result.
  Owner's prior Qsys archive is complete for exact Qsys copying,
  not for the full QTS/BSP. Await actual Map/fit and BSP evidence.

- DOS2aj2a: guarded replacement verified on real disposable POSIX
  files only. Read-only recovery observation and actual HPS vfat
  mount/USB/SD/power-loss testing, guest authority and physical
  boot remain open. No automatic backup or stage deletion after
  an uncertain operation.

- DOS2aj2b read-only observation does not authorize or execute recovery.
  Caller must retain complete expected old/new bytes; durable operation
  intent, explicit recover action and physical vfat/USB tests still
  separate. Native guest and board HPS transport acceptance open.

- Actual R1 v4 Map is NOT a valid fit candidate despite exit 0.
  Three Critical Warning 18010 under 18061 indicate ignored
  power-up level, overlay reduced to 32 memory bits, CPU and bridge
  registers removed. R2 async-clear source candidate corrects the
  incompatible init/reset shape; actual new Map must retain CPU/ROM
  before Fitter. Do not waive this as a timing warning.

- Actual R2 Map retention and Fitter now pass. Timing is NOT closed:
  slow sys_clk setup slack −0.692 ns and −0.669 ns. 3 unconstrained
  clocks, 35 input ports, 39 output ports and separate HPS/CDC evidence
  require review. Targeted actual TimeQuest requested; no programming
  or timing waiver. Full generated QTS/BSP still absent.
- Host FAT32 intent and recovery guard now persist independently expected
  identities; same-boot exact kernel/device evidence refuses changed
  inventory or boot. Real mount, ARM runtime, physical power failure,
  guest integration and explicit safe operator recovery remain open.
- Document v4 timing: R2 verified slow setup violations and unconstrained IO/clock paths remain. R3 candidate pending actual Fitter/TimeQuest. Continuity marker pulse width and physical bridge qualification open. Read-only R2 preflight found no generated handoff or BSP tool; a compatible vendor flow must be established.
- R3 HPS preliminary settings are exact and independently inventoried; actual final XML/sequencer/HIOF remains unavailable. Do not equate preliminary inputs, semantic equality or inventory presence with safe boot.
- R3 real setup regression: −3.166 ns / −2.866 ns; old R2 better. R4 exact R2 seed 2 pending. Unconstrained paths still open (3 clocks, 35/39 input/output ports); no board programming.
- Actual R4 improves legacy logic fit: −0.488 ns hot, TNS −1.808 ns, hold +0.051 ns. 3 unconstrained clocks and 35 input/39 output ports remain. Targeted review pending, no programming or boot approval.
- R4 detailed UCP quantified raw KEY0 as 22,232/22,361 (~99.42%). Board-only reset qualification candidate R6 proven only in simulation and structural package; actual fitted fanout, recovery/removal, minimum pulse width and HPS IO/clocks open. R5 seed3 issued to close remaining hot setup paths before R6 selection.
- Actual VFAT kernel mount/receipt, guarded create/replace, unmount and actual read-only/unsafe refusal now verified on isolated virtual block media; independent raw FAT extraction and fsck clean. Physical HPS kernel, persistent journal and crash/power-loss/removable-media tests remain open. No physical I/O release.
- Persistent intent records proven across two clean virtual Linux boots with ext4 journal; old boot identity is intentionally refused, not a recovery authorization. Abrupt virtual/physical power loss and explicit operator recovery remain open.
- Actual R5 improves worst slack but both temperature corners fail and aggregate TNS magnitude increases; R4 seed 2 retained for R6 reset qualification. Actual R6 timing/CDC, HPS handoff and board test still open; no programming.
- DOS2aj2l confirmed dirty FAT volume can still pass current live mount admission after virtual sudden exit. It retains dirty flag after reboot/unmount; fsck -n detects it. Block writable media release until a pre-mount qualified clean-media gate rejects actual dirty images, with no automatic repair and no stale-device attestation reuse.
- DOS2aj2m proves pre-mount dirty refusal in an actual virtual device and a bounded header classifier, not yet integrated with a production exclusive same-device/full fsck/namespace lease or verified mount transition. No physical or writable media release.
- DOS2aj2n exclusive, exact read-only block scope and dirty gate actually proved in isolated VM, no production mount authority. Need full independent filesystem consistency proof while held, controlled release/hand-off to the corresponding live mount and physical target acceptance.
- R6 actual Fitter improves reset fanout 99.41% and worst setup −0.232 ns, but aggregate hot TNS −14.392 ns still fails; targeted timing/CDC and HPS handoff/IO remain open.
- R6 detailed confirms isolated reset fanout, but all 80 sampled slow-hot negatives share file-lease-to-sector path. R7 changes placement seed only; immediate authority and loss handling must not be delayed without cycle-accurate safety proof. Synchronizer MTBF/HPS IO and physical qualification remain open.
- DOS2aj2o proves real virtual exclusive full read-only filesystem check plus strict result and tested syscall restriction, but target 5.15.1 kernel has CONFIG_SECCOMP disabled; fail closed. Need new verified kernel, pinned ARM checker/deps, restricted trusted rootfs and physical target/controlled mount transition. No production writable-media authorization.
- DOS2aj2q removes source/build seccomp dependency and proves actual ARM userspace/filter in separate Cortex-A9 VM. Target SoCFPGA kernel linked, not booted. Exact ARM checker/loader/gconv must be included in protected service rootfs, controlled read-only mount transition and physical acceptance remain open. No writable authority.
- DOS2aj2r proves detached RO transition and second checker on actual Cortex-A9 ARM Linux VM; no RW or attach. Target must qualify sole trusted block ownership (exclusive claim handover is not atomic against another root raw writer), exact dedicated mount attachment and separately verified RW transition. Physical media remain unavailable for safe write release.
- DOS2aj2s–x: ARM read-only package, target ABI, bounded catalog/file snapshot and full FAT32-to-AtlasFS import proven in generic Cortex-A9 VM. Target init remains intentionally inactive, actual SoCFPGA kernel boot, USB transport, entropy source, native UI/owner integration, persistent internal store and writable FAT32 handoff are NOT qualified. Kernel EAGAIN from nonblocking entropy observed in initial VM then blocked before BEGIN; synthetic virtio RNG provided for tests only. Never replace unavailable entropy with predictable bytes. R7 four-core timing remains pending.
- DOS2aj2y synthetic transition proof succeeded. In pinned 5.15.1 target, FAT remount can log dirty-mark write trouble without propagating it as a failure, so an independent actual dirty-state witness is mandatory before final mount write enable; production state machine and post-enable inventory receipt not implemented, physical target remains untouched.
- Document v4 R8 addresses R6 sector-write-data logic cone with isolated local-memory operand and no extra guest cycles. RTL/ROM/SAT PASS; R8 real Quartus fit evidence pending, no FPGA programming or media authorization.
- DOS2aj2z staged candidate is opt-in and detached only; direct read evidence and original RO→RW inventory observation tested, but production target path pin, attachment/enable/revoke lifetime, actual SoCFPGA boot/USB and persistent media are unqualified. O_DIRECT does not prove power-loss durability. Read-only CLI retains no staged entry points.
- DOS2aj3a fixed attached-RO mount and explicit normal rollback pass in disposable ARM VM; no production writer or physical release. The generic initramfs root is 01777 and correctly refused; dedicated target rootfs must deliberately provide a root-controlled canonical path. Sole trusted admin/namespace, RW lifetime, power-cut and actual target kernel/USB qualification remain open.
- DOS2aj3b synthetic active writer verified, but production native writer requires independent durable original receipt/intent ledger, recovery and power-cut proof; target HPS boot and physical USB/SD remain unqualified. Direct active header observation is not full fsck; no physical write release.
- DOS2aj3c three virtual whole-VM power-cut boundaries now pass with separate synthetic ext4 journal, external FAT dirty refused on changed boot, retained original receipt and exact file/artifact evidence. No automatic recovery or replay, no real target kernel/SD/USB/controller durability proof. Native service routing, persistent target boot and board timing/CDC/HPS release still open.
- DOS2aj3d internal journal summary is observation-only, no external volume identity or commit conclusion. Dedicated target journal admission/boot, native error routing and physical qualification remain open.
- Actual Document v4 R8: hot setup −0.391 ns and cold −0.004 ns despite 92.04% hot TNS improvement over R6. Targeted actual path/CDC/HPS review pending; 3 unconstrained clocks and 132/333 input/output paths. No timing closure or board programming.
- ROM720 separate text-only native ROM test must use real 74.242424 MHz vendor PLL and pass actual Quartus timing/CDC/pin/ROM review. No HPS integration, no full OS release. Full board clock is now flexible but cannot be reduced by merely relaxing SDC.
- Isolated R1 native ROM text and VERSION physically visible, but initial no-signal recovery trigger and reproducibility remain unknown. R2 precise hardware status policy RTL passes, actual fit/board unqualified. Full HPS system remains independent.
- Document45 source-only is ready for vendor HDL generation. Actual generated Qsys profiling, actual 50→45 PLL, Fit/STA, full boundary CDC/reset/bridge/driver release and physical USB/HPS boot remain gates; legacy generated Qsys/PLL-free 50 MHz reports do not qualify it.
- AFSM5 typed keyboard/mouse is source-only; actual fresh 45 MHz Qsys and system PLL, fit/TimeQuest, protected kernel image/boot, complete typed host loader and selected-device service, then physical USB acceptance remain open. No legacy raw input shortcut or physical media access.
- Full OS+HID test's original no-DDR stall explained by exact PC 0x0219 bank failure; real guarded synthetic DDR and native frame timing test now running with adequate bounded deadline. No design bypass. Actual HPS DDR handoff, kernel/driver release and physical input remain open.
- Separate exact DDR boot failure after graphics initialization: unknown CPU PC at 995,253 retirements, no bank error. Investigate last retired instructions and unknown data source; do not initialize RAM in the test to hide uninitialized guest state or release hardware.
- Unknown PC root cause confirmed as uninitialized emulator-only marker; corrected physical-only ROM candidate repinned, long integration evidence still running. No physical input release yet; verified native storage configuration remains future work.
- Closed source-only exact ROM/HID cold-boot blocker: new full auth integration and old-pin rejection passed; VERSION guest response verified. Actual 45 MHz vendor generation, fit/TimeQuest/CDC, HPS kernel/USB and physical storage qualification remain open.
- AFSM5 full linked ARM kernel gate closed (exact R7 config and isolated rootfs). Provider remains absent/inert; actual generated QMR3, qualified bitstream, reset/bridge ownership, live permissions/USB and physical target boot still required. Do not deploy the linked image.
- Document45 fit-only evidence review available; awaiting the actual Qsys/PLL generation before producing the fit package, then independent full Fit/STA/CDC and target qualification. Synthetic reviewer results are not vendor results.
- New physical cold-ROM desktop blocker: exact pin reaches VERSION but DESKTOP reads 17 uninitialized internal guard words. Separate cold-clear experiment under test. Do not authorize the old full image; later rebind and verify authority only after actual full RTL desktop and boot checks. Qsys and system PLL generation inputs are unchanged.
- Experimental new cold RAM-clear image passes isolated exact typed authority/boot and matching host regressions; old marker-only image rejects. Still need complete actual native DESKTOP presentation/pixels before production pin change; previous host simulation timeout is not board failure. No physical Fit/STA/provider qualification.
- Protected Document ROM and disjoint PC direct-launch/boot-mode/modal profile cannot simply be combined (intentional mutually exclusive linker phases, live RAM overlap). Current protected-menu opt-in changes only the visible/hit-tested exit action and suppresses two unimplemented Terminal text fallback routes. Terminal is inert in this opt-in only pending native modal; app/file launches still follow legacy paths. No hardware SHA change. Need checked page relocation and bounded independent phase scratch for the remaining integration; common ROM has only 125 words free.
- Full independent randomized two-state RTL raster tests now pass, old marker-only baseline failed as expected, and actual typed-HID menu exit was verified. The strict four-state full-frame exact witness still has not completed; no existing source trust pin promotion. Protected Terminal modal prototype uses shared scene with new phase scratch; functional render/restore and exclusion checks pass, but its own RTL/physical test and direct app integration remain open. Common ROM free 25 words.
- Common ROM space blocker for the protected menu/modal prototype reduced by 1,297 words using checked renderer relocation: common now 23,254 words; page0 7,184. This is a functional linked candidate, not an accepted FPGA ROM. Direct GUI launch/error/return integration, banked GUI and modal RTL, exact trust-pin/physical release still open.

- Superseding the preceding strict baseline full-frame blocker: experimental cold-clear baseline passes complete four-state 720p (921,600 pixels exact, zero misses); source pin review can proceed. Actual 45 MHz generated Qsys and system PLL, then Fit/STA/CDC, QMR3, provider/boot and physical target qualification still open. Previous marker-only pin is not a valid new physical release. The opt-in protected GUI apps and error-dialog tests pass in functional model; Terminal/Editor also pass randomized two-state full RTL; this does not promote them to the production source pin.
- Current protected common ROM 830 words free; Writer dirty capture/repair cannot reuse old scratch RAM3616–3839 (179 addresses directly referenced by current source, 1,930 references). Separate checked bank/receipt design needed; existing filesystem/persistence ownership must not be weakened. Files/Terminal are placeholders until native services are fully qualified.
- Source-level exact cold-clear pin rebind complete: actual new and previous marker-only typed loader tests, host and witness regressions passed. No source-level native baseline cold-start blocker remains. Await actual fresh 45-MHz Qsys/system PLL outputs; then vendor Map/Fit/STA/CDC and protected provider/boot/board acceptance. Separate extended GUI experiment is not an admitted physical pin.
- Actual read-only boot-sector host medium and typed policy simulated on PC/ARM/RTL; remaining real HPS resource and provider lifetime binding of legacy sector subwindow (QMR3 currently excludes this legacy window). Do not use raw legacy write or `/dev/mem` as workaround; source audit of old generated and new 45-MHz source does not constitute current generated target evidence.
- Local one-shot boot-media composition now retires on any stale/uncertain transport state and closes its sealed handle; real kernel/provider lifetime, bounded resource map from current vendor Qsys, hardware drain and actual board qualification remain open. Local stop cannot authorize or prove bridge release.
- Writer proposed bank222 is disjoint from documented candidate allocations and not accessed by sampled functional app lifecycles, but generic RTL can select/write it. Before assigning receipt scratch, establish exclusive native lifetime and invalidate on raw access, preserve exact authority and bound checks; compact packet is not authentication.
- Extended experimental GUI pin now passes shared media Editor/Writer/Calc two-state RTL frames and actual Writer keyboard; four-state end-to-end beyond the prior independently qualified baseline is still pending. Writer's full redraw costs ~267 ms in the modeled 45-MHz test, optimized native partial render is not implemented. Physical pin and Qsys/PLL/boot/provider gates unchanged.

- R8 internal timing scope accepted; remaining 72 vendor HPS I/O aliases, two internal DDR ignored constraints, three HPS clocks, external FPGA/JTAG/HPS I/O and six uncalculated synchronizer chains are distinct review items. No blanket timing waiver.
- Real HPS cold-start with exact generated QTS and isolated pinned Linux remains unobserved. Separate diagnostic image contains no RBF; actual provider must independently establish owner/image/map/clock/continuity/reset/drain/independent fail-safe before bridge control or data access. A built adapter is not permission to act.

- R8 Ressourcen-Lease: ARM-Quellbaustein kompiliert, aber kein physischer Aufrufer. Eine unabhängige qualifizierte Board-Worker-Freigabe/Fence und reale isolierte Boot-Evidenz bleiben zwingend; kein automatischer Zugriff.

- Physical R8 isolated boot: four SPL banners but no main-stage UART; root cause not proven. R2 instrumentation build available; reproduce Kaltstart with safe isolated SD and exact UART capture before authorizing any board provider.

- R8 R2 hardware narrows stall to after board_init_f, before MMC boot announcement. R3 source-trace build prepared; actual handoff markers required.

- R3 actual stall narrowed to between handoff markers 21 and 22, inside SPL initialization; 16-GB media reproduces. R4 FDT/DM trace required.

- R8 first isolated boot blocker fixed in R5; actual return through verified Linux userspace. Remaining: independent kernel-owned isolated state readback, qualified lifecycle and board release, then real FPGA/HDMI/USB/storage acceptance. No automatic bridge release.

- Post-R5 observer compiled as ARM source object only; linked isolated boot image and actual kernel-state readback remain open before any board provider activation.

- 2027-01-01 R6: 128-GB SDXC isolated Linux boot passes; post-probe observer refuses admission (roles 1–3 reset API 0, F2SDRAM ports 0). R5 SPL unchanged, R6 image readback exact; 2 valid/12 rejected UART variants. Investigating reset API polarity vs raw BRGMODRST before any provider admission.

- 2027-01-01 R7 source: exact exclusive Cyclone V BRGMODRST raw witness; general reset API unchanged; 24 raw states, 12 refusals, eight source profile tests and eight raw UART refusals. Actual ARM object checks +12 register load and two API reads, no reset/write/map calls. Physical evidence pending.

- 2027-01-01 R7 hardware: strict actual UART replay PASS, six raw BRGMODRST values 7/raw1/API0, three reset bits asserted, SDRAM ports zero, scope ISOLATED (2), rc=0. R6 status hypothesis confirmed. Isolated cold-boot register-inventory gate closed; no FPGA load or provider admission, next qualified board-lifecycle stage.

- 2027-01-01 passive FPGA-manager observer source: exact R8 RBF 7,007,204 bytes independently reverified; 41 state classification cases, 110 staging/config groups, four pinned-source cases, 10 UART refusals and actual ARM object verified. No provider or programming action; full isolated image compilation in progress.

- 2027-01-01 manager physical readings stable STAT 0x50/CTL 0x200/MON 0xb01, MSEL 0xA, original scope0 refusal. Twelve raw isolation measurements correct. Separate opt-in first configuration candidate (no bridge release/provider), exact cold tuple 194 negative cases, actual compiled pin required; static pin typo corrected before programming.

- 2027-01-01 explicit one-shot isolated FPGA config candidate: exact 7,007,204-byte private RBF embedded/linked and compressed kernel verified; corrected ARM pin and exact manager enum state waits 1/2/4 (24 host checks and real ARM comparisons), 115 config groups, 11 UART refusals. No bridges released and no live provider. Physical trial pending.

- 2027-01-01 R8 first isolated FPGA trial: write-complete failure after transfer, guard0 only, rc=-5/image witness0; no provider or bridge release. Explicit completion polling diagnostic now logs raw CONF_DONE/nSTATUS/error, DCLK and USER modes; separate bounded test candidate, no physical retry yet.

- 2027-01-01 R8 second isolated configuration measured CONF_DONE low in all 100 polls, nSTATUS high and all bridges still reset. Quartus verified original uncompressed RBF vs MSEL 0xA compression-enabled FPP32; exact compressed RBF generated from unchanged SOF, new guarded diagnostic candidate built offline. No physical retest or provider admission yet.

- 2027-01-01 physical R8 isolated configuration PASS with compressed FPP stream: CONF_DONE first poll, DCLK/USER rc0, two guards, image witness1, raw reset 7 and ports zero throughout. Strict UART replay passed with no issues. R8 fitted logic unchanged; HPS/fabric transaction, clock/drain/continuity and RC1 device qualification remain open.

- 2027-01-01 R9 GP diagnostic source and Map PASS: preserves R8 fallback, 304 existing generated Qsys connections byte-identical, 43 RTL and 61 portable C checks, hard-manager ARM objects compiled. Map 0 errors/217 warnings; GP witness entity 9 logic cells/31 registers, both stages retained. Exact 252-source manifest verified after Map. Fit/STA in progress at unchanged 45 MHz and 74.242424 MHz; GP physical timing and board observation not yet qualified.

- 2027-01-01 R9 Seed3 Fit/STA exit 0; 16,886 ALMs, 26,041 registers, 294 RAM blocks, 172 pins. Standard four-corner timing nonnegative (hot slow setup +0.838 ns). Independent 202-report scope rejected hot Sprite Cache max skew −0.005 ns (two violations); all old logical endpoint counts remain 2,648/472. New GP exact hard paths all four models passed: 28 responses each, maximum 7.254 ns vs four 45 MHz cycles; one request path, sync setup ≥21.045 ns, hold ≥0.256 ns, MTBF >1B years. No physical release. Seed4 fit-only in separate directory, identical constraints. R9 kernel profile and exact-pin source derivation validated in offline fixture only.

- 2027-01-01 R9 Seed4 (placement only) Fit/STA exit 0; pin report byte-identical to R8; DDR timing margins all positive (minimum +0.076 ns), hot slow setup +0.690 ns. Independent full check rejected sprite-cache max-skew in slow cold (−0.010 ns) and hot (−0.075 ns), two violations each. Logical CDC/reset endpoints 2648/472 and physical reset pairs 496. GP all-model checks PASS, maximum response 7.932 ns, 28 paths per model, setup >=20.981 ns, hold >=0.293 ns. No assembly or physical operation. Evidence SHA-256 6740cd601e9b1747fca6cc1e746a79ca3e1366c9e88b86f2a87f7fa3df2665bd. Seed5 identical constraints, only placement seed changed; fit/STA/detail checks pending.

- 2027-01-01 R9 Seed5 45 MHz file-only diagnostic: Fit/STA exit 0, standard minimum +0.076 ns, max skew all four models positive (slow cold +0.107 ns, hot +0.094 ns), all 202 detailed reports verified, exact normalized prior CDC and reset endpoint sets (2648/472), 172 identical pins, 16,863 ALMs and 294 RAM blocks. GP exact four-model paths pass, maximum response 7.852 ns, synchronizer setup >=21.059 ns / hold >=0.258 ns. Assembly on verified copy (646 DB files) exit 0; FPP compression exit 0, 3,406,608-byte RBF SHA-256 49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d. All 15 final HPS handoff files byte-identical to R8; prior exact converter inputs and pinned QTS outputs reverified, no claimed rerun. Fit and assembly proof hashes 418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7 and 67e5d4a4a2e445c49a57544d5e77f8c00a86b52b1f7219e63e331dbfc29719d7. ARM kernel linked; exact RBF and protected initramfs independently read back, GP hard-offset instructions verified. Four exact physically proven R5 SPL copies, re-pinned U-Boot, regular 70,254,592-byte FAT/A2 image verified (FAT fsck/readback + six mutations), image SHA-256 7209d1970adab5fb7bf99ffe75aac793fca545b276379a1398f51407280ed237. No physical programming, bridge or provider admission. R9 physical GP result pending separate user approval; UART replay verified only with synthetic GP extension (six mutations refused). R8 fallback remains intact.

- 2027-01-01 DOS2aj3e: read-only host status adapter binds retained FAT32 intent summary to the already admitted internal directory witness (exact matching descriptor; sticky loss), redacted versioned 16-byte C fields, always unknown outcome/do not retry, no names/receipts/digests or replay authority. 12 actual unprivileged Linux observations; 8 mount-witness groups, 9 creation-intent groups, 11 summary descriptions and existing diagnostic groups PASS. Independent internal storage provisioning, ARM/target integration and native presentation still open; no real media touched. See Spec/atlas_vfat_retained_status_v1.md.

- 2027-01-01 media layout proposal (file-only): from exact R9 diagnostic prefix, preserve existing 64 MiB FAT/A2 entries/payload and plan aligned 8 GiB internal ext4 + 108.09 GiB FAT32 for 243,597,312 × 512 sector geometry. 3 planner groups (10 altered boot bytes and 6 invalid geometries rejected), exact FAT32 sparse volume (3,541,052 clusters, 60 sector tail padding) and exact 8 GiB ext4 sparse volume both pass independent 4 MiB readback and read-only fsck. Root-owned 0700 empty internal intent directories, explicit ext4 feature masks 0x2c/0x2c2/0x46b verified with pinned tools. No actual media, partition table, mount, journal admission, target or release changes. See Spec/atlas_sd_data_partition_plan_v1.md.

- 2027-01-01 DOS2aj3f: pure internal ext4 mount scope reuses strict complete-table parser with exact trusted device/id, fixed internal path, root, rw/nosuid/nodev/noexec, no aliases/nested mounts or propagation. 26 cases, 6 compiling mutations rejected; external release/device/admin regressions (31/9/26/185/17 groups; 13+12 mutations), actual native broker enter/native RTL regression using exact pinned FreeSans PASS. Existing retained-status C adapter + internal scope now yields exact x86 / emulated Cortex-A9 results, 12 actual regular-directory observations and 6 synthetic scope cases, SHA-256 4eda4a37a7d2944c6002435a01e23cc83b7f56074525c3d2dafa1414bf7ee1dd. QEMU explicit exact ARM loader and real root directory semantics, no witness bypass. Target provisioning/live journal admission/native status presentation remain open. No physical device or mount acted on. See Spec/atlas_internal_mountinfo_v1.md.

- 2027-01-01 DOS2aj3g: live read-only privileged internal ext4 journal scope binds root inode2, private UID/GID0 0700, exact independently supplied mount/device ID, fixed root/child mount witnesses and complete private proc mount table on every status guard; identity loss sticky. Host real identity pin and ordinary refusal, existing 8 mount and 12 status groups and paired Cortex-A9 userspace replay PASS. Actual QEMU vexpress-a9 Linux 6.12.117 mounted disposable ext4 regular volume: wrong device/owner refused; actual durable retained creation read, real bind alias/nested mount/permission loss/read-only remount fenced; clean unmount/e2fsck and independent 184-byte record SHA-256 8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb. Three compiling mutants refused in actual VM. No host/physical media access, external write authority or target admission. See Spec/atlas_internal_journal_scope_v1.md.

- 2027-01-01 DOS2aj3h: pure C canonical 512-byte MBR/partition evidence check independently matches the Python R9 data layout, all four measured partition start/count and parent/device IDs, sector geometry and disk sequence. x86 and emulated Cortex-A9 outputs identical (512 one-bit mutations, 36 identity/geometry refusals, aligned tail, 5 compiling weakening mutations; SHA-256 3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45). Existing 3 planner groups and live scope host test pass. Synthetic evidence only; actual privileged boot descriptor/sysfs capture and recheck still required; no physical media or mount authority. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-01 DOS2aj3i: actual generic Cortex-A9 Linux 6.12.117 VM with three read-only sparse 128GB-class regular-file layouts, two identical and one altered MBR. Live descriptor check duplicates read-only FD, confirms block device major/minor, diskseq, sector size and capacity, raw MBR + canonical complete kernel inventory twice; actual matching internal/exchange partition IDs pass, wrong identical disk, wrong sequence/device, partition/regular/invalid descriptors and altered MBR refused. All three boot prefixes unchanged; 2 compiling VM mutants rejected. Existing whole-device 26 groups/12 mutations, unmounted 185 and privileged unmount 17 groups pass. Target Linux 5.15.1 source contains diskseq ioctl/sysfs, no target execution claimed. Independent actual boot source binding, provisioning and mount admission remain open; no physical media accessed. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-02 UTC / 2027-01-01 Natal: approved physical R9 Seed5 isolated trial passed. Exact 70,254,592-byte start prefix read back after bounded FAT/A2-only update (MBR and remaining card unchanged); target boot reports 1 GiB DDR3 and SDXC p1/p2. CONF_DONE first poll/DCLK/USER rc0; two config guards, image witness1. GP 3 challenge responses result0 flags 0x0006fb each, 47 safe snapshots / total 165 raw reset rows; independent UART replay 0 issues, no protocol fault, both file domains remain reset and several quiescent flags false, no bridge/provider/DDR access. Raw private log SHA-256 119d7146002ee3939379bf90cc0f6a1d09f63b04d69023b984c361d84a662d18; public redacted observation Spec/atlas_r9_gp_physical_observation_v1.json. Observer-reported power cycle only, parser cold_power_proven false. Next: separately qualified bounded HPS transition; full RC1 still open.

- 2027-01-02 R9 continuity follow-on: experimental GP epoch policy preserves unmodified physically tested fresh observer, accepts exact 0x6fb held profile, verifies prior ack and 3 fresh alternating challenges on each continuation with same callback/context and 47 guarded callbacks. 104 x86/emulated Cortex-A9 groups identical SHA-256 1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857; all 23 status-bit changes per initial/continued profile, six compiling weaknesses, original 61 fresh protocol tests pass. Sticky failure, no automatic retry, no bridge/window/provider authority. Target scope integration and actual full drain remain unqualified. See Spec/atlas_r9_gp_continuity_v1.md.

- 2027-01-02 proposed R10 one-shot LW-only control diagnostic policy (no aperture mappings/read/write, DDR/full H2F/F2H never enabled): independent 8-prerequisite check around 4 fresh held GP epochs and exactly simulated open/close; 795 x86/emulated A9 groups, 195 independent observations, 188 GP callbacks, paired SHA-256 1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4, six compiling weaknesses rejected. Existing full R8 transition policy tests unchanged. Sticky fence, no retry/unsafe forced close; actual boot-source/owner/no-other-master/no-aperture/empty-LW prerequisites remain unqualified. No physical operation or target release. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 source-only candidate DTB derived from exact R9 (15 optional active nodes disabled including AMBA DMA/MMC/USB/Ethernet, original reserve map and disabled providers preserved), SHA-256 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2; exact compiled tree check + 12 mutants pass. Actual ARM kernel adapter/epoch/policy/owner/image objects compile using pinned R9 5.15.1 headers; explicit opt-in object SHA-256 309f12988ba457e5a33851448a4beab9fae4d1538b8f5b70cdce354784fc9aa1, disassembly single bridge[0] enable/disable calls, no aperture/load/provider. Default stub inert. Runtime marker and disabled-node checks, owner/image hold prevents ordinary release or full transition on uncertain diagnostic. Existing 795 groups / 6 mutations pass unchanged. Independent boot qualification issuer, actual alternate-master/empty-LW/no-aperture proof and linked candidate remain open. No physical effect. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 independent source audit: exact U-Boot final SD/MMC read clears historical DMA_EN but may retain IDMAC enable indicators; DTB disable alone not physical master idle. Official Altera RC11 register archive SHA afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805 privately checked for 42 fields and exact PERMODRST mask 0x1040001f. Pure stable MMC idle classifier distinguishes internal DMA enabled vs disabled; separate raw peripheral-reset evidence excludes SDR/UART/watchdog/timer effects, all 8 DMAIF and bridge reset bits and ports zero. 72 native x86/emulated A9 groups identical SHA b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac; six compiling mutations rejected. ETR/DAP/MPU and actual controller idle/reset/alternate-master proof still open; no registers accessed or reset. See Spec/atlas_r10_master_idle_v1.md.

- 2027-01-02 user-requested Hack Classic audit: exact fitted R9 Seed5 GP binding, R8 source kit, post-fit source verification show INSTRUCTION_OVERLAY=1 deliberately gates CPU reset on !hack_plus, disconnects legacy flat ROM writes and resets typed HID in Classic. Classic CPU and 720p scanout source present/unchanged, but integrated R9 Legacy is NOT runnable. Fresh reference 12, CPU 41,155 x2, RAM/Screen/KBD 73,769, sync classic frame 864,581, normal/stallable fetch 677/1,726, 3 generic mode tests 285,718/285,714/285,718, native 720p Classic scanout 3,712,503 checks all passed. Separate required integrated SW0 Classic protected loader/keyboard/flat execution and physical acceptance before full 1.0; R9/R10 diagnostic preserved. See Spec/atlas_classic_mode_rc1_gate_v1.md.

- 2027-01-02 Classic release correction first RTL step: default-off ALLOW_CLASSIC_FLAT opt-in reuses exact 32,768-word physical page0/common overlay, mode-bound verified publication and blocked/revoked mode changes, no duplicate ROM or extension IRQ/bank side effects. Actual original Hack CPU fixture 98,356 checks / 13 retirements including high PC, KBD-to-SCREEN, RAM marker and PC wrap. Six compiling mutants rejected. Opt-in Hack+ eight-page + IRQ actual CPU 270,568 checks/105 retires pass; prior four-bank 762,205 and eight-bank 1,990,788/270,568 checks unchanged. Full preceding generic Hack RTL regression exit 0. Still no fitted board opt-in/protected Classic host loader/typed keyboard or hardware mode qualification. See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic x32K offline artifact validated; its hash is not a grant.
Still need a separate trusted Classic loader session, safe
mode/HID integration, complete Quartus and physical tests.

R10 clears physical isolated boot and peripheral-master reset
preflight. Still no qualified alternate-master proof for
ETR/DAP/MPU, no aperture or cold-empty LW authority, no actual
bridge control test. Do not promote preflight to RC1.

R11 physical CPU1 and ETR observations pass. R12 linked fixture
does not qualify physical DAP disconnect/cold-cycle or same-boot
authority. Fresh candidate and supervised operator receipt
remain mandatory before strictly LW-only open/close; no access
to mapped fabric data, DDR, HID or filesystem under this scope.

Composite SD/internal journal binding is now independently verified
in a generic ARM VM, but trusted target boot-origin evidence and
the actual privileged target provisioning/mount procedure remain
unqualified. R12 physical bridge supervision remains separate;
no storage authority follows from this offline candidate.

OfficeLinkN1 fits the exact protected GUI ROM and runs via a fixture
cold entry, but remains unqualified for real user/host requests: no
physical HPS witness/authority, no UI dispatch, no inverse OPEN data
transport and no new target compilation or board acceptance.

AOW3 removes the offline native OPEN observation blocker. Exact physical
MMIO allocation, protected ROM loading/identity on target, normal file
chooser, user intent/authority, actual board CDC timing and USB/HPS
qualification remain unproven. No physical grant follows from AOW3.

OfficeIntent1 can observe ordinary user keyboard intent in an admitted
application fixture but does not authorize storage. HPS notice transport,
file chooser, trusted selection/admission, combined exact ROM identity,
target fit and physical qualification remain pending.

AOI1 now supplies read-only coherent notice observation on the CPU/HPS
boundary. File selection, independent trusted admission, combined
OPEN/SAVE ROM identity, actual target MMIO binding and CDC/physical
qualification are still gates. No automatic file operation follows.

OfficeSelection1 produces no storage capability: normal native file
dialog interaction, independently bound choice/grant, exact combined
ROM proof and physical HPS/FPGA qualification remain pending.

OfficeDialog1 is visible in the functional ROM model, but page staging
and gate ownership are separate trusted fixtures. Actual protected
native HPS page transfer, independently observed choice, GUI paging/
mouse/new-name/overwrite, grant binding, new ROM requalification and
physical fit/test remain outstanding. Page0 capacity exhausted (1 free).

OfficeDialogChoice1 still requires independently qualified exact page
delivery, presentation and original notice binding on actual HPS/CPU
domains. No mapped result window, no file grant, no native new-name or
overwrite confirmation, and no board test. Exact ROM pin remains
experimental.

ADP1: host page producer and bounded staged RAM proven in RTL/C simulation;
native CPU capture with independently retired writes/readbacks, exact
production context wiring, joint release, Quartus CDC/fit and board test
are still missing. No physical register assignment, no authorization to
dispatch file actions or boot/program.

ADPC1: cold native transfer and independent retired capture proof tested
with actual HPS C/CDC and native parser. Remaining: ordinary F6/F7 trusted
entry, independently delivered expected metadata, post-capture modal proof
lifetime including cleanup and ambiguity recovery, selected row grant and
actual dispatch, production MMIO/Quartus/board evidence.

ADM1: persistent admission source/retired scope tested with previously
verified GUI traces. ADPC1 full functional renderer close/restore
regression fails only pixel equality; 90,077 differing pixels, banks
and known mode/file side effects invariant. Requires root-cause analysis;
no normal UI release or board test. Old GUI profile still passes.

ADPC1 display restoration blocker CLOSED: false regression caused by the
test's overwritten framebuffer snapshot (prior ROM tuple), not firmware.
Unchanged ADPC1 exact ROM passes all eight renderer cases and combined
admission traces. No physical GUI/RC qualification.

ADPH1 source-only ordinary F6/F7 and independently captured expected
metadata verified. Remaining: full production context and canonical
MMIO/TimeQuest, coordinated repeat/rearm without replay, explicit
user-visible timeout/refusal, guarded file dispatch and physical board
tests. Common ROM has zero spare words in this candidate.

ADR1 supervisor exists; actual clean rearm of hot/capture/admission scope
states and test of repeated ordinary dialogs across the full C/RTL chain
remain open. Clean pre-catalog refusal/timeout and fault recovery require
separate coordinated path; no production control or file grant yet.

ADR2 closes clean scope rearm and repeated ordinary key/dialog lifetime
in functional CPU/C/CDC co-simulation. Still open: protected production
scheduler hold and synchronized post-publication confirmation, clean
pre-catalog refusal/timeout and partial-fault recovery, actual guarded
file dispatch, canonical MMIO, Quartus and board tests. Test-only video
MMIO is not physical GPU, DDR or HDMI qualification.

ADR3 closes ordinary native row-to-guarded-proposal integration in
the offline functional fixture. Actual HPS result CDC, joint drains,
trusted job grant, visible refusal/new-name/overwrite, and physical
file/board/production-map integration remain open. No file dispatch
is inferred from an OPEN proposal or SAVE refusal.

AOR1 closes CPU-retired result→HPS C binder and joint result transport
drain in source co-simulation. Post-publication confirmation,
scheduler/host closure controller and input/graphics remain fixtures.
No one-shot proposal-to-real-job binding or production map/physical
timing, no native file dispatch yet. Verify cold receiver on exact
combined image, then separately authorized job.

AOD1 closes source-only exact cold OPEN revalidation and trusted
guarded proposal-to-existing OPEN route. In split co-simulation
the real C route receives a separately modeled cold receiver;
the real exact CPU cold receiver is verified independently.
Continuous CPU handoff and production post-rearm grant/closure
controller, actual SAVE new-name/overwrite and physical I/O remain
open. No actual media, file write or board programming.

AOD2 closes the same-CPU dialog to real native read-only receiver
test, including exact state/frame import and ordinary redraw, under
an explicit synthetic grant and cold PC entry. The production typed
scheduler entry and independent native grant admission/withdrawal
remain required; no board timing, actual storage, live input or SAVE
qualification is inferred.

AOL1 removes the cold-PC fixture in a separate exact CPU branch test,
but the actual AOD2 end-to-end receiver still uses its explicit
synthetic entry/grant fixture. New pin C callbacks, real trusted offer
crossing and dedicated native read authority must be integrated and
tested before any production native access or board use.

AON1 closes the native regular scheduler-to-OPEN co-simulation, not
production ingress. Host selected-job offer still direct trusted
fixture; actual offer CDC, physical grant/receipt integration, real
I/O, native SAVE and board acceptance open. No media changes.

AOF1 closes direct offer clock crossing in source co-simulation,
not the physical HPS map/production grant sources. Need actual HPS
relative staged sender, independently qualified receipt/owner/grant
adapter, repeated jobs, SAVE, real I/O and board timing.
