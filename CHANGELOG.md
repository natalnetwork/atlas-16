# Atlas-16 lokaler Entwicklungsbericht
## 2026-12-25 · M0
- Originalrepository b9b0691 geklont, Branch local/atlas16-mission.
- Mission, Roadmap, Architekturbeobachtung, Memory-Map und Blocker dokumentiert.
- Reproduzierbaren Host-Smoke hinzugefügt; ursprüngliche RTL-/Softwarequellen unverändert.

## 2026-12-25 · M1a
- Instruktionsgenaues klassisches Hack-Hostmodell und deterministische Unit-Tests ergänzt; VM-Smoke auf gemeinsames Modell umgestellt.
- Referenzvertrag für alte A-Adresse, 15-Bit-Adressierung, Speichergrenzen und undefinierte Bereiche dokumentiert. RTL und Assembler unverändert; M1 noch nicht abgeschlossen.

## 2026-12-25 · M1b
- Python und Java Assembler härten A-Operanden einschließlich Symbolen, ROM-/Labelgrenzen und Variablenbereich ab.
- Gemeinsame CLI-Regressionen für beide Implementierungen und beide Dateiformate; Java-Compiler-Modul erfolgreich genutzt. M0-Smoke prüft PAD_CONNECTED jetzt verbindlich.

## 2026-12-25 · M1c
- Icarus-Simulator lokal verfügbar, reproduzierbarer CPU-Differentialtest mit 41.155 Vektoren und fehlschlagendem Exit.
- CPU-Datenadresse auf 15 Bit begrenzt (Port unverändert), Schreibfreigabe bei Reset gesperrt; ursprüngliche Abweichung reproduziert und isoliert behoben.

## 2026-12-25 · M1d
- Vollständige RAM/Screen/KBD-Decoder-Regressionsbench (73.769 Checks) einschließlich echter CPU-Screen-RMW.
- Stage A Screen CPU-Readback über gespiegeltes Array, erweiterter Mono-Screen CPU-read/write; Reset-Write-Sperren. Verhaltensmodell für Simulator, Quartus-Pfad unverändert.

## 2026-12-26 · M1e
- Hostgenerierte ROM-Trace und integrierter synchroner ROM/CPU/Avalon-Loader-Test (541 Checks).
- FETCH/EXECUTE-Phasen, Board-Tops auf synchronen ROM-Modus gestellt; Loader-Write hält/resettiert CPU. Alte ROM-Latenzabweichung nachgewiesen und logisch repariert.

## 2026-12-26 · M1f
- Stage-A-Loader KBD_KEY, Conduit-/Top-Quelle, logische Avalon→CPU-Eingabe getestet.
- Eingabe-Daemon unterscheidet ausdrücklich --stage-a/--extended; Caps-/Shift-/Mehrfachtasten-Korrekturen und Host-Fake-MMIO-Tests ergänzt. Qsys-Regeneration und reale Eingabe offen.

## 2026-12-26 · M1g
- Gemeinsamer deterministischer VGA-Pixeltakt mit separatem reset-synchronisiertem Video-Start; erweiterte Sync/DE/RGB-/Request-Resetwerte definiert.
- Vollrahmen-/Clock-/Reset-Bench mit beiden VGA-Modulen und Stage-A-Screen-Adress-/Pixel-Checks, QSF/SDC-Quellprüfung; SDRAM-Grafikpfad bleibt offen.

## 2026-12-26 · M1h
- Reset-exklusive SW[0]-Mode-Wahl, inertes klassisches MMIO-Fenster und inaktive Erweiterungsgeräte, eigenständige Mono-Video-Ausgabe aus CPU-Screen im erweiterten Top.
- Reproduzierbare Mode-/Top-Fixture inkl. echter CPU-ROM-Instruktionen, 16.404 Checks, vorherige Regressionen bestanden. Logisches M1-Gate; keine Hardwarefreigabe.

## 2026-12-26 · M2a
- Kanonische CPU-Wortkarte v1 mit Reservierungen und Registerrechten/Status, erzeugt Assembler- und Decoder-Bindings; keine Symbolwertänderung.
- Exklusives Bankfenster, logischer 14-Bit-Bankindex für 128 MiB, Volladress-/Kollisions-/Symbolregressionen bestanden. Datenpfad folgt.

## 2026-12-26 · M2b
- Isolierter Bankregister-/Fenster-Adapter mit 26-Bit-Wortadressübersetzung, WP, Classic-Isolation, Fehler- und Request/Response-Handshake.
- 418.000 Prüfungen inkl. aller Banken, Backpressure und gemeinsamem Reset; CPU-Anbindung und physische SDRAM-Datenpfade noch offen.

## 2026-12-26 · M2c
- Optionaler CPU-Hold mit qualifiziertem Instruction-valid, Read-/Write-Intent und Retirement; Legacy-Modus bleibt unverändert.
- Direkt- und synchroner ROM-Core bei Stau gegen Referenz geprüft, keine Zustands-/Store-Änderung während Hold. M2d tatsächliche Bankadapter-Anbindung folgt.

## 2026-12-26 · M2d1
- CPU–Bank-Bridge für qualifizierte Read/Write/RMW-Operationen, Retirement nach Completion, Fail-stop bei Fehlern und Reset-Drain ohne stale Responses.
- Echte CPU/ROM/Adapter-Simulation mit verzögertem Zweiwortfixture, 202 Checks PASS. Board-Top und SDRAM-Hardware bleiben offen.

## 2026-12-26 · M2d2
- Stallbarer CPU-Bankpfad im erweiterten Top, Bankregister lokal, Legacy-RAM/MMIO-Write gesperrt.
- Expliziter Fehler-Responder statt vorgetäuschtem SDRAM; 773 reale Top-/HPS-ROM-Checks in RTL-Simulation, frühere Regressionen bestanden. Physischer Backend und DMA offen.

## 2026-12-26 · M2e1
- Standalone-Mehrmaster-Arbiter (Round-Robin, Single-outstanding, Owner-gebundene Fehler-/Antwortpufferung, gemeinsame Resetgrenze).
- N=1/3/5 mit insgesamt 47.887 Checks und 1.131 abgeschlossenen Transfers logisch geprüft; keine physische SDRAM-/DMA- oder Deadline-Abnahme.

## 2026-12-26 · M2e2
- Simulationsspezifisches Sparse-Wortspeicher-Modell mit voller Adressidentität, Persistenz, begrenzten Tags, künstlicher Latenz/Refresh-artigen Stalls und explizitem Fehler.
- 720 End-to-End-Prüfungen der CPU/ROM/Bank/Arbiter-Kette mit konkurrierendem DMA-Testmaster. Physischer SDRAM und echte DMA-Geräte noch offen.

## 2026-12-26 · M2f1
- Same-clock DMA-Word-Bridge mit Ready/Done/Error, lokaler 27→26-Bit-Adressprüfung sowie Pulse-/Level-Rearm und Reset-Drain.
- Isolierte Pulse-/Level-Fixtures insgesamt 7.853 Checks PASS; tatsächliche DMA-Consumer noch offen.

## 2026-12-26 · M2f2
- Blitter FILL/COPY mit geprüftem Ready/Error, 256-Zeilen-Geometrie, Bereichsvorprüfung und sticky Fehlerstatus. Odd width/STAMP bis echter Ziel-RMW bewusst abgelehnt.
- 6.351 Datenpfad- und 1.327 Top-Simulationschecks bestanden; CPU/Blitter teilen logischen Arbiter mit explizit fehlendem Backend. Physischer SDRAM offen.

## 2026-12-26 · M2f3/M3a
- Blitter STAMP mit echtem Ziel-Read und byteweisem COLORKEY, odd-width FILL/COPY/STAMP mit erhaltenem rechten Nachbarpixel. Kanonisches 8bpp-Wortformat High-Byte-links.
- 13.158 Blitter-Datenpfadprüfungen und frühere Regressionen bestanden. VGA-/Sprite-/Audio-Datenpfad und physisches Speicherinterface noch offen.

## 2026-12-26 · M3b
- Rasterpositionsgenauer 8bpp-/1bpp-Scanout mit getaggtem Pixelwort, Frame-Konfiguration und Unterlaufdiagnose, alter unvalidierter Shift-Fetch entfernt.
- 11.072.147 Frame-/Datenprüfungen bestanden; Top bleibt bis Frame-Commit/Prefetch bewusst ohne erweiterte Bilddatenquelle.

## 2026-12-26 · M3c
- Frame-Commit-Mailbox mit kohärentem Mode/Base/Palette-Snapshot, Frame-Grenzen-Ack, Busy/Reject/Invalid-Status; neue VGA_COMMIT/VGA_STATUS Register und Assembler-Symbole.
- 89 unabhängige Clock-Domain-Logikchecks und 147.484 Top-/Mode-Checks bestanden. Echte Display-Wortquelle und physische Timing-Abnahme weiterhin offen.

## 2026-12-26 · M3d1
- Eigenständiger Dual-Clock-Zeilenpuffer-Slot mit exklusiver Ownership, vollständigem Fill, getaggtem synchronem Read, Release/Abort/Reset.
- 2.764 RTL-Checks bestanden. Pool, Lookahead und echter Speicher-Prefetch folgen; derzeit keine physische Display-Abnahme.

## 2026-12-26 · M3d2
- Zwei-Slot-Pool mit exakter Descriptorprüfung, Zeilen-Source-Lock, Stale-/Duplicate-Release und synchronem Read-Lookahead zum Raster.
- 11.921 Prüfungen / 4.608 Bildpixel mit echtem Renderer bestanden. Prefetch und physischer Displaypfad folgen.

## 2026-12-26 · M3e1
- Kohärente Pixel→Sys Frame-Descriptor-Mailbox mit verzögertem Frame-Snapshot, Valid/Ready, einem wartenden neuesten Frame und explizitem sticky Overrun bei Verlust.
- 2 × 133 Checks und je 22 Descriptoren bei unterschiedlichen Clock-Ratios bestanden. System-Prefetch und physische Hardwareabnahme offen.

## 2026-12-26 · M3e2
- Read-only Prefetch-State-Machine mit vollständigem Line-Fill, Framewechsel-/Error-Abort und korrektem Drain alter Busoperationen.
- 74.670 Prüfungen, vollständige 1bpp-/8bpp-Flächen über zwei echte Slots bestanden. End-to-End-Renderer-/Arbiterintegration und physische Speicherabnahme folgen.

## 2026-12-26 · M3e3
- Video-Pipeline-Wrapper von Frame-Descriptor über Prefetch und zwei Line-Slots zum Renderer; End-to-End-Test am realen logischen Arbiter.
- 6.300.026 Checks / 655.360 Bildpixel über fünf Rasterframes. Mono und schnelle Color-Fixture missfrei; künstliche Color-Konkurrenz offenbart deutliche Deadline-Grenze, Error-Recovery bestanden. Keine physische Bandbreitenfreigabe.

## 2026-12-26 · M3e4
- Video-Pipeline im erweiterten Top als dritter read-only Arbiter-Master angeschlossen; reale Error-Completion bei fehlendem SDRAM, schwarzer Hintergrund ohne Fake-Read.
- 1.450 Top-/HPS-ROM-/CPU-/Video-Checks bestanden. Keine physische Farbausgabe oder Bandbreitenfreigabe.

## 2026-12-26 · M3e5
- Coalescing Pixel→Sys Raster-Watermark und Stale-Line-Skip mit kontrolliertem Abort/Drain und Recovery-Vorlauf.
- Identische modellierte Farblast verbessert sich von 1.024 auf 33.280 korrekte Pixel; 97.792 Unterläufe verbleiben. Mono und schnelle Farbsimulation weiterhin missfrei. Read-Burst-/Serviceplanung folgt.

## 2026-12-26 · R0.1
- Eigenständige Classic-Runtime als offline HTML: Assembler/ROM-Loader, CPU-Register, RAM/ROM, Single-Step/Haltepunkte, virtueller Screen/Tastatur.
- 41.155 Oracle-Vektoren, 1.800 Assembler-Wörter, drei Demoprogramme und DOM-UI-Fixtures PASS. Kein Hack+-/FPGA-Timing-Modell.

## 2026-12-26 · M3e6
- Separater bounded Read-Burst-Arbiter mit Length/Last, Range-Preflight, Round-Robin-Command-Ownership, elastischem Antwortpuffer und Fail-stop bei fehlerhaftem Backend-Framing.
- 11.724 + 17.556 Checks bestanden. Video-Burst-Fetch und gemessene Rasterdeadline folgen; physische Speicherabnahme offen.

## 2026-12-26 · M3e7
- Read-Burst-Prefetch mit echten Slot-Fills, vollständigem Burst-Drain bis Last bei Cancel und präziser Chunk-Grenze; opt-in Burst-Pipeline.
- 278.650 + 304.062 Checks für Quantum32/7 bestanden; End-to-End-Burstraster und Top-Aktivierung folgen.
- M4a Hack+-Interruptarchitektur als verbindliche Roadmap vor Kernel-ABI ergänzt, Classic unverändert.

## 2026-12-26 · M3e8
- Q16 Video-Burst-Pipeline über echten Drei-Master-Arbiter unter repräsentativer abstrakter Buslast missfrei: 131.072/131.072 Color-Pixel, 65.536 Datenbeats und beide Konkurrenten bedient.
- 6.300.030 Checks über fünf Vollraster, Fehlererholung korrekt. Physische SDRAM-/FPGA-Abnahme noch offen.

## 2026-12-26 · M3e9
- Q16 Read-Burst-Pipeline im erweiterten Top aktiviert; kombinierter Burst-Arbiter, Legacy CPU/Blitter len1, fehlendes SDRAM meldet terminalen Error+Last statt Pseudodaten.
- 1.450 Video-, 1.935 Bank-/Blitter- und 147.484 Modechecks bestanden.

## 2026-12-26 — M3e10
Standalone DE10-Nano HDMI-/Farbdiagnose mit Q16-Renderer und künstlicher Buslast, sticky Diagnose-LEDs und I2C-Init mit Timeout/NACK. Reproduzierbarer Hosttest; keine physische Freigabe. XSD v2.5 konkret identifiziert, offene Pins und Speedgrade dokumentiert.

## 2026-12-26 — M3e11
XSD v2.5 GPIO0-Pinmanifest, Handbuch-Abgleich, SDRAM-Datenblatt-
Timing- und Burstvertrag als Ausgangspunkt für eigenen Speichercontroller.

## 2026-12-26 — M3e12
Isolierter XSD Init-/Refresh-Scheduler, Dual-Chip-Kommandotests,
Reservierungs- und Deadline-Fault-Vertrag (noch ohne Datenworker).

## 2026-12-26 — M3e13
Isolierter geschlossener BL8-Leseburst-/Single-Write-Worker mit
Antwortpuffer, exaktem Adresssplit und Command-Level-Testfixture.

## 2026-12-26 — M3e14
Kombiniertes logisches XSD-Backend mit separater Maintenance-/Worker-
Hoheit und wiederverwendbarem SDRAM-Command-Level-Testmodell.

## 2026-12-26 — M3e15
VGA Q16 + Drei-Master-Arbiter mit kombiniertem XSD-Kommandobackend:
vier volle missfreie Frames inklusive Color-Buslast; reproduzierbarer
`--graphics`-Test.

## 2026-12-26 — M3e16
Vorläufiger Halbtakt-PHY mit DDR-Clock-Forwarding, registrierter
DQ-Ausgabe/OE und DQ-Eingangsaufnahme; logisches Tri-State/Delay-Fixture.

## 2026-12-26 — M3e17
Eigenständiges GPIO0/JP1 XSD v2.5 RAM-Diagnoseprojekt mit Scratch-
Adress/Data/Burst-Tests, Status-LEDs, Fehlerlatch und Build-/Timing-
Gates; XSD-QSF-Pinmanifestcheck und kombiniertes Diagnosepaket.

## 2026-12-26 — M3e18
XSD-v2.5-Backend und PHY opt-in am tatsächlichen Hack+-Top, stabiler
terminaler Fault-Responder, Default-unavailable/Classic bewahrt.
HPS-geladener CPU-/Bank-/Blitter-End-to-End-Test mit zwei Chips.

## 2026-12-26 — M4a1
Separater Hack+-IRQ-Controller mit 8 Quellen, Pending/Mask/Vektoren,
Priorität, Set-Wins-W1C und nonnested Entry-/Return-Handshakes.

## 2026-12-26 — M4a2
Optionaler präziser CPU IRQ-Kontext mit Retirement-Gate,
Post-Retirement A/D/PC, nonnested Entry, MMIO-Return-Handshake.

## 2026-12-26 — M4a3
IRQ-Controller/CPU im erweiterten Top mit Timer, VBlank-CDC und
Blitter Done/Error, kanonische IRQ-MMIO-Register und Assembler-
Symbole. Echte HPS-ISR-Programme im Default- und XSD-Top simuliert.

## 2026-12-26 — M4b1
Four buffered PCM voices with signed mixer and PSG volume, owned
DMA and audio interrupts, nominal MIDI RX mailbox, HDMI-I2S logical
transport/CDC, full-model VGA+four-voice PCM stress. Physical audio
via dedicated ADV7513 pins planned, no GPIO0 conflict.

## 2026-12-26 — M3f1
Separater 16-Sprite-Compositor, deterministische Priorität,
Image-relative Clip/Flip/Color-Key und Frame/Rastertag.

## 2026-12-26 — M3f2
Isolierter frame-stabiler 16-Tile-Q16-Loader mit Snapshot/Range-
Prüfung, valid/error mask, cancel/drain und Stage-Publish-Protokoll.

## 2026-12-26 — M3e10-HF2
Realer Video-Fitter-PASS ausgewertet (Timing noch FAIL),
Fitter-Effort/Seed/Unused-Pin-Setting und HDMI-Delayprofil ergänzt.

## 2026-12-26 — M3f3
Dual-bank sprite Tilecache und CDC-Besitz, 1-Pixel Read-Lookahead,
vollständige isolierte Snapshot/Fetcher/Cache/Compositor-Pipeline.

## 2026-12-26 — M3f4
Actual Hack+ top: 16 tagged sprites, fifth shared XSD read master,
background opacity, real CPU-MMIO/HDMI sprite test; four-frame
VGA + 4 PCM + 16 sprite + two saturated contenders logical PASS.

## 2026-12-26 — M4b2a
Qualified external audio PLL/I2S link, two-domain reset, clock loss
fault and tested coherent relock; actual board PLL/I2C work next.

## 2026-12-26 — M3e10-HF3
Actual failing cross-clock paths isolated; diagnostic-only real
falling-reference-edge pixel divider and SDC edge definition.
Actual diagnostic top full-frame simulation and package PASS.

## 2026-12-26 — M3e10-HF3 actual build result
Actual Quartus all reported setup/hold corners and pins PASS;
first temporary board graphics test handoff, no flash.

## 2026-12-26 — M4b2b1
Opt-in ADV7513 stereo I2S profile, existing video profile untouched;
low-level independent electrical tones and fail-muted diagnostic core.

## 2026-12-26 — M4b2b2
Separate AV board wrapper and reviewed pin source, real generated
PLL interface gate; complete logical AV frame and live mute PASS.

## 2026-12-26 — M4c1
UART mailbox retirement semantics, sticky RX/TX errors, source6 IRQ
routing and actual CPU ISR verified. Five additive status masks.

## 2026-12-26 — M4c2
Gregorian RTC binary calendar, atomic HPS date/time staging and
one-shot write, legacy time update preserved; real CPU reads tested.

## 2026-12-26 — M3e10-HF3 first actual board acceptance
Volatile JTAG configuration and user-confirmed HDMI RGB332 matrix /
synthetic bus contention diagnostic on physical DE10-Nano passed.

## 2026-12-26 — M4c3a
Logical single 512-byte sector transport with explicit CPU/HPS ownership,
transaction session and indexed transfer; errors/cancel/rearm verified.

- M4c3c1: added fail-closed 512-byte regular-image host layer with
  deterministic short/error/boundary tests and explicit write opt-in.

## 2026-12-26 · M3e17f
- Automatischer, rein lesender Quartus-Archivcheck für FULL-HF1 und FULL-25: Revision, 74 Pinbindungen, IO-Standard, vier Taktraten, Fitter/Assembler und Timing-Ecken; falsche oder gemischte Projekte werden abgelehnt. Keine Hardwarefreigabe allein durch das Tool.

## 2026-12-26 · M3h1
- Alternativer, noch rein logisch geprüfter HPS-DDR3-Adapter am bestehenden 128-MiB-Speicherbus. 256-Bit-Avalon-Lines, 16-Bit-Byteenable-Schreiben, Burst-Lesen, Grenzprüfung und Backpressure; externer XSD-Pfad unverändert.

## 2026-12-26 · M3h2a
- Rein lesende Prüfung eines exklusiven 128-MiB-Device-Tree-Speicherbereichs, inkl. Bereichsgrenzen, no-map, Überschneidungen und einzigem Owner. Keine physische Freigabe auf Grundlage synthetischer Tests.

## 2026-12-26 · M3h2b
- Hardware-Guard am optionalen DDR3-Adapter hält reservierte Adressen unveränderlich, verweigert ungeprüfte Aktivierung und wartet beim Sperren auf ausstehende Transfers. Kein lokaler Reset in laufenden HPS-Zugriffen zulässig.

## 2026-12-26 · M3h2c
- Eigenständige Platform-Designer-Quellen für den HPS-DDR3-Pfad, unveränderte HPS/DDR-Konfiguration, geschützter Master statt unbeschränkter JTAG-Avalon-Master. Reale Qsys-Generierung noch offen.

## 2026-12-26 · M3h2d
- Prüfwerkzeug für tatsächlich generierte HPS-DDR3-Metadaten und Verilog-Ports ergänzt, inkl. Schutzpfad, Clock/Reset, Byte-/Wortadressierung, Mailbox und Ausschluss direkter DDR-Exports. Synthetische Testfälle bestanden.

## 2026-12-26 · M3h3a
- HPS-DDR3 als optionale Variante im echten Atlas-Top eingebunden. Lokaler FPGA-Reset verwirft ausschließlich alte Client-Antworten, während der HPS-Guard akzeptierte Zugriffe ausführt. CPU-Bänke, Blitter, Video und Reset-Isolation im unabhängigen nativen Speichermodell geprüft.

## 2026-12-26 · M3h3b
- Vollständige DDR3-Simulation mit VGA, 16 Sprites, vier PCM-Kanälen und zwei konkurrierenden Busmastern (524.288 geprüfte Bildpixel, null Aussetzer bei definiertem Latenzmodell). Qsys-Lite-Kompatibilität aus realem Generatorprotokoll nachgebessert.

## 2026-12-26 · M3h3c
- Reales Platform-Designer-System auf Quartus Lite generiert und geschützt verdrahtete DDR3-Schnittstelle aus generierten Metadaten/Verilog bestätigt; eigener RTL identisch. Lastsimulation auch mit erhöhtem künstlichem DDR-Latenzprofil aussetzerfrei.

## 2026-12-26 · M3h4a
- Eigenständige HPS-DDR3-Volldiagnose mit geprüftem Qsys-Wrapper, vertraulicher Host-Freigabe in zwei Schritten, Reset-/Drain-Schutz und unabhängigem HDMI-Bild. 99 Ports und 38 FPGA-Pins geprüft; Quartus-Fit noch offen.

## 2026-12-26 · M3h4b
- Geprüfte Host-Bibliothek für sichere DDR-Diagnosefreigabe, vollständige Zählerprüfung und Quiesce; tatsächlicher C/Avalon/RTL-Co-Sim-Test mit gesperrtem Start und verweigerter fälschlicher Vollabnahme.

- M6p1: add ATX1 versioned fixed instruction format and reference model
  with strict parser, bounded private execution and buffered output.

- M6p2: native optional ATX1 guest interpreter, independent CPU
  oracle and actual CPU RTL fixture; shell RUN pending.

- M6p3: native RUN NAME, verified-file ATX execution, atomic output,
  native result/fault messages, offline Runtime 0.3 with two demo
  executables.

- M3h4k: documented compressed SoC RBF conversion, configurable
  diagnostic CLI label and tightened kernel/digest revalidation.

- HPS image branding: Atlas16 login/hostname alias and OS display
  metadata, retaining base OS/kernel provenance.

- M7a1: Atlas Graphics Library bounded RGB332 rectangle fill planner,
  clip/packing oracle and proposed double-buffer ranges.

- M3h4l: real dedicated HPS DDR3 full scan passed all four patterns.
- M3h5e: distinct full-profile read-only probe and guarded fixed
  native ROM runner; separate sound genvar declarations.

- Full-fit Quartus compatibility: separate sprite genvars, explicit
  combinational IRQ priority encoder with unchanged priority.

## M3h5g
- Recorded successful physical-device Fitter placement and failed
  setup sign-off. Shared single-address synchronous sector memory
  replaces duplicated indexed access, with original ownership latency.

## M6n1a
- Prioritize NE2000/DP8390 compatible FPGA NIC; existing HPS
  Ethernet is the future frame backend, separate modern SSH/TLS.
- First strict offline probe, PROM, DMA/IRQ reference and tests.

- M6n1b: add deterministic NE2000 RX ring and TX ownership reference
  with FCS, wrapped page layout, atomic overflow and completion tests.

- Lehrbuch: vertiefte NAND-/CPU-Herleitung, HDL-Vergleich,
  historische Quellen, korrigierte ALU-Steuercodes, konkreter
  Instruktionstrace und eigenständiges geprüftes Gatterlabor.

- M6n1c1: standalone synchronous NE2000 probe and remote-DMA RTL;
  75,832 transactions / 268,969 comparisons passed.

- M6n1c2: optional byte-granular frame ownership of existing
  packet SRAM, exclusive CPU/remote-DMA arbitration; independent
  RX ring admission and wrap layout helper (172,145 + 129,944
  checks/vectors). No NIC mapping, frame engine or live network.

- M6n1c3a: bounded private RX staging, exact destination filter,
  length/LAST/abort validation, reflected CRC32, synchronous
  accepted-payload read; 432 frames / 521,385 checks.

- M6n1c3b: staged RX ring byte writer with leased geometry,
  ordered header/payload/FCS, response drain and internal commit
  boundary. 37 frames / 1,054,463 checks; CPU-visible publication
  remains unintegrated.

- Systembuch Block 5: Peripherie- und IRQ-Monographien, Primärquellen,
  vollständige Registerfelder, ASM-/Jack-Labore; Gast- und HPS-UART
  klar getrennt, RTC-Kalender und PAD_TRG korrigiert.
- Jack host compiler: preserve subroutine identifier across lookahead;
  exact regression for function, nested, object and implicit method
  calls. No guest runtime claim.

- M6n1c3c1: optional real CURR/RSR/ISR.PRX publication over private
  NIC SRAM lease, actual ring/filter register outputs and guarded
  writes. Verified CPU-visible masked IRQ and W1C, 37 frames and
  commit guard. Production RX scheduler and RXE/OVW not yet wired.

- Systembuch Block 6: aktuelle HPS-/Boot-/Storage-Register,
  DOS-/UNIX-/CP/M-/FDC-/Ethernet-Historie, AtlasFS v1/ATX1
  wire formats, vollständiger NE2000-Portunterumfang und
  verifizierte Sektor-HAL-/Jack-/ATX1-Labore.

- M6n1c3c2a: synthesizable composed receive front end with actual
  register filter snapshot, initial admission and finite source/
  claim waits; 49 offline frames plus mutation and memory-shape
  gates. Error flag publication and TX remain pending.

### 2026-12-27 — Systembuch Block 7
- Assembler, VM, Jack: alte fehlerhafte Voll-Listings ersetzt durch
  Quellverweise, vollständiges Maschinenwort-/Stackbeispiel,
  durchgehendes überprüfbares Offline-Jack-Labor und klar
  ausgewiesene aktuelle Toolchain-Lücken.
- Arduino-Ausblick und Installations-/Diagnoseabschnitte
  korrigiert, chronologische Evidenz-/Handbuch-Roadmap ergänzt.
- Alle 20 Kapitel und lokale Links/Tabellen/Fences strukturell
  geprüft. Kein produktiver RTL- oder Boardprofilwechsel.

### M6n1c3c2b1 — leased receive error/overflow register publication
- Add separate optional private kind-1 RXE / kind-2 OVW handshake
  sharing successful-publication latch.
- Preserve CURR/SRAM, preserve unrelated ISR, clear RSR on RXE
  and preserve on OVW; enforce geometry/monitor and drain.
- Guard-level integration test and mutations; previously verified
  frontend behavior unchanged until next integration step.

### M6n1c3c2b2a — optional RX writer fault events
- Recheck ring for all non-suppressed stage results; separate
  deliberate source abort from malformed, retain snapshot
  filter policy and reject stale drops.
- Hold leased RXE/OVW through actual register-bank handshake.
  Fault-enabled writer fixture tests exact status and SRAM;
  existing production frontend remains disabled until next step.

### M6n1c3c2b2b — composed receive path with actual fault publication
- Enable and wire optional fault writer in production local frontend.
- Distinguish intentional abort/timeout from malformed wire input,
  bound claim wait for every nonsuppressed stage outcome.
- Verify cumulative actual CURR/RSR/ISR/IRQ/W1C and full SRAM
  across receive success, overflow, malformed, filter and cancellation.

### M6n1c4a — TX descriptor plan and private snapshot
- Pure widened TX range check against current ring/partition.
- Read-only exclusive NIC SRAM copy to private synchronous
  1514-byte stage, bounded by trusted peers, independent
  consumer backpressure after lease release.
- Differential geometry/length vectors and real CPU-port
  immutable snapshot/readback fixture. Guest TX command not wired.

### M6n1c4b1 — optional actual TX reservation
- Validate guest TXP using actual register bank and pure TX planner.
- Freeze TPSR/TBCR and reserve SRAM at command accept, separately
  drain CPU response before TX claim.
- Distinct read-only TX lease with exact half-open bound, stable
  response, drain-before-release and no false RX/TX completion.
- Preserve default-disabled probe and actual RX-only frontend.

### M6n1c4b2 — compose actual guest TX snapshot
- New local frontend wires immutable stage to dedicated TX
  lease and real guest command, with admission on stage idle.
- Exclude packet SRAM only until copy/reply drain; expose
  stable result during guest overwrite or RX activity.
- Actual accepted STOP/reset-port cancels held result and
  indexed reads atomically. No send completion yet.

### M6n1c4c1 — ticketed guest send status
- Actual TXP allocation, nonzero 64-bit monotonic saturation;
  STOP/reset invalidates ticket without guest-reset reuse.
- Trusted copy report and matching later completion; status,
  independent ISR/IRQ mask/W1C, canceled/stale rejection.
- Status can proceed alongside a frozen guest response;
  accepted guest command and SRAM owners take priority.

### M6n1c4c2 — close local TX lifecycle
- Actual immutable copy reports matching ticket to probe before
  consumer exposure. Eager ready cannot drop unreported copy.
- Successful matched completion, local-copy failure and legal
  cancellation publish actual guest state or discard snapshot.
- Verify standalone TX guest status, byte error and full SRAM
  independently of host/network hardware.

### M6n1d — combine local RX/TX
- Opt-in TX wrapper in actual RX scheduler, default RX-only intact.
- Shared packet SRAM, private direction-specific stages; bounded
  claim wait covers max-length TX copy, CPU and lease priority.
- Verify concurrent RX admission/staging and TX copy, held snapshot,
  matching completion, timeout, reset and full SRAM contents.

### M6n2a — offline host-link functional contract
- Strict session/transaction keys, bounded source and consumer,
  exact framing, source/claim timeout and retained acknowledgement.
- Fake transport to independent NIC model tests immutable TX,
  reset/session replay, delayed completion, link loss, sink fault
  quarantine and true guest register/SRAM outcomes without networking.

### M6n2b1 — standalone synthesizable session fence
- Strict full-width fresh session check, re-arm after low valid,
  activation proofs, same-edge quiesce/reset match inhibition.
- Directed/random cycle oracle and fourteen deliberate mutations,
  generic synchronous 64+2 bit storage verified; no NIC binding.

### M6n2b2a — synthesizable local RX transport fence
- Strict session/sequence and byte framing, final-byte register
  withheld until explicit commit; no duplicate private frame RAM.
- Preserve actual NIC terminal/transport cause, exact result ACK,
  revoke abort/drain semantics. Verified actual guards with
  controlled peer; real NIC producer/writer composition next.

### M6n2b2b1 — actual RX session/frontend composition
- Bind real session and transport fences to RX-only NIC.
- Real guest DMA and IRQ/status checked; seven full SRAM scans,
  199,604 conditions and six failed wiring mutations.
- Maximum-length broadcast wrap, real abort/timeout and
  revoke/drain evidence. Combined TX ownership still open.

### M6n2c1 — local TX host fence
- Exact session/ticket, ordered indexed reads and held byte.
- Require complete capture before release, release before true
  matched terminal acceptance. Revoke/error masks data and
  completion while retaining actual drain requirement.
- 17,135 controlled-peer checks, 14 rejected mutations, generic
  171 synchronous bits. Real TX lifecycle binding pending.

### M6n2c2a — optional real TX lifecycle
- Actual pending/ticket/cancel/drained from existing TX owners.
- Opt-in session admission and exact local abort separate from
  normal completion; preserves guest response and packet SRAM.
- 50,485 real port/RTL checks, nine mutation rejections.

### M3h5h — Timing-R3 targeted refit patch
- Verified actual critical-path report summaries; selected three
  RTL corrections, preserving clocks and constraints.
- Static circular grant and registered burst preflight; pixel
  mode synchronization with reset guard; sector SRAM patch.
- Full RTL, both mode phases and protected DDR top, stress
  graphics and sector co-sim pass; fresh Quartus fit pending.

### M6n2c2b — actual TX-only host session
- Bind session and ordered capture to real opt-in NIC.
- Independent read/release/terminal offer equations remove
  structural feedback with actual terminal masking.
- 227,565 actual guest/RTL checks; seven full SRAM scans,
  nine wiring mutants and one feedback mutant rejected.

### M3w2 — separate wide full-board fit-only project
- Opt-in 27 MHz PLL binding, synchronized qualification and
  guarded DDR revoke/drain without automatic restart.
- 34-transfer wide video-only ADV7513 configuration, 4:3
  auto-VIC with HDMI audio disabled.
- Separate QPF/QSF/SDC, exact original pin assignments,
  fail-closed derived-PLL/forward-clock Tcl and actual-report
  audit profile; no Quartus IP or programming file distributed publicly.
- Portable private fit-only package; actual PLL generation and
  full physical timing/HDMI acceptance pending.

### M3w3 — DDR service margin
- Test-only configurable acceptance wait and native response delay
  counters plus strict evidence parser, 13 simulated profiles.
- Nine four-frame passes; four measured color deadline failures,
  first sampled failure W2/D12. No new hardware or MMIO.
- Document possible Q32 native-line alignment optimization.

### M3w4 — optional native DDR-line-aligned video bursts
- Opt-in Q32 first burst ends at a 16-word native boundary; preserve exact logical row data, held requests and cancellation/drain.
- True native read counts 13,680 → 11,040 per complete aligned-base color frame (19.3% reduction).
- Same W2 D12 test previously lost 77,868 pixels; aligned D12–14 pass. D15–16 remain deadline failures. Default board profile unchanged.

### M3p1 — native 1280×720 desktop target, line-budget experiment
- 720p60 is the preferred AtlasOS RGB332 mode; existing profiles remain fallback.
- Actual DDR guard/arbiter, PCM and existing blitter under synthetic line deadlines: 480p controls pass, 720p60 D4 fails even without other masters; 720p30 D4/D8/D10/D11 full-load passes.
- Test-only, no 720p renderer or physical programming. Next: overlap native reads and word delivery before geometry and clock changes.

### M3p2 — overlapped native read FIFO and 854×480 V1.0 fallback
- Isolated two-native-line read FIFO overlaps native fetch and word delivery, exact guard semantics; 122,858 checks, 46 guard checks, six rejected mutations.
- Native 720p60 D4 idle and three-row blitter+PCM load pass; full CPU/sprite/blit/audio contention still misses.
- 854×480 logical / standard 720p60 output candidate with three logical source rows: D14 full load passes using old serial backend, 1,191 clocks minimum slack; overlapped FIFO 1,554. No production RTL or physical fit changes.

### M3p3 — actual experimental 854×480 mapper and logical row pool
- Standard 720p60 1650×750 pixel raster, exact rational nearest-neighbor mapping, 427-word stride, synchronous lookahead and epoch/address tags.
- Independent three-frame pixel oracle, all 409,920 source pixels represented; three actual dual-clock 427×16 source rows, lock through repeated-line blanking, only final repetition releases.
- No physical 74.25 MHz PLL, new HPS prefetch integration, blitter/sprite/OS geometry or FPGA release yet; existing profiles unchanged.

### M3p4 — actual 854 DDR-fed raster under full shared load
- Fixed 427-word aligned Q32 prefetch, coherent frame/progress CDC, three actual row slots and experimental 854 scaler connected.
- Three complete 720p60 pixel simulations under blitter, PCM, CPU-style and sprite-tile load: each 4,634,104 assertions, 921,600 correct pixels/0 misses, exactly 6,720 commands/204,960 words/13,260 native reads.
- No physical fit or programming; current physical projects remain unchanged.

### M5-ROM1 — native Classic cold-ROM board test and exchange requirement
- Separate standalone BRAM-initialized 6,960-word native AtlasOS shell image, actual CPU/RAM/HDMI and front-panel HELP/VERSION demo. No HPS/external DDR/SD pins.
- Native cold boot 3,154,798 checks, full board wrapper 2,134,103 checks, 31 I2C writes, two real debounced demo commands. Separate fit-only package; real report audit pending.
- V1.0 standard FAT32/Windows/Linux exchange folder and same-folder network access added to requirements; guest filesystem stays AtlasFS until native file-write bridge.

### M5-ROM-FIT1 — actual isolated ROM report review and cold boot
- Real standalone ROM fit: 40/40 pins, 40 positive timing checks, initialized ROM in M10K, <1% ALMs.
- Correct topology-specific TimeQuest gate; no clock or HDMI-path exception added. Verify explicit unconstrained external ports and initialized ROM report.
- Actual DE10-Nano HDMI monitor displays ATLAS16 and ATLAS> from standalone native ROM; user confirms physical HELP and VERSION; full platform remains separate.

### M5-EXCHANGE1 — native full-guest read-only file bridge
- Bind HPS sector service to verified RUN and a single ROM epoch; check ordered access and input readback, no stale replay. Physical MMIO whitelist unchanged.
- Real native full AtlasOS MOUNT, TYPE a PC text file, RUN imported ATX result 42 via actual C↔RTL ordered transport; framebuffer glyphs checked, image unchanged.

### M5-API1 — shared AtlasOS API and AtlasPython 0.1
- Explicit opt-in ATX2 SYS API 1.0; ATX1 and all old ROMs unchanged. Four native services (ABI/OS version, capabilities, buffered console).
- Bounded host AtlasPython crosscompiler, editable HELLO.py (34 bytecode instructions), C API header and BASIC/Jack target mappings; C/BASIC/Jack compiler support not yet implemented.
- Browser runtime 0.4 includes compiled AtlasPython API.ATX and older compatible ATX1 examples; output and return 42 verified.

### M5-TEXT1 — fixed text mode with CPC-inspired colors
- Import exact open Terminus 8×14 bitmap font and OFL, strict fixed-cell Latin-1 subset. Proportional fonts only restricted in the text mode; FreeSans Regular preferred for graphical UI.
- Experimental 106×34 dual-clock double-buffered text plane, no DDR scanout, accurate text palette, rational 854→720p raster verified over two published frames.
- Native Hack terminal assembly, experimental bounded text aperture, cursor and scroll, full opt-in AtlasOS Runtime 0.5 with four-column DIR, 112 names per page and API RUN compatibility. Prior ROMs unchanged; physical new profile not approved.

### Text Runtime 0.5.1
- Browser fullscreen, integer physical pixel scaling and scrollable fallback for embedded previews. Same native guest ROM, actual Chromium fullscreen 2× verified.

### M5-TEXT2 — native text aperture in full logic top
- Default-off experimental four-word port, exact address/mode/reset isolation; exhaustive full decoder regression.
- Actual guarded full C HPS service, native 9,101-word ROM, CPU, sector MMIO and real dual-clock text RAM co-simulation: MOUNT, TYPE, RUN compiled AtlasPython=42, DIR two entries in separate columns, safe revoke and unchanged read-only media.
- System book adds precise register table and explains reset/read/write qualification; physical HDMI/PLL remains separate.

### M5-TEXT720-FIT — separate native 720p fit candidate and book
- 50-MHz reference / requested real 74.25-MHz PLL, lock-qualified reset, inverted forwarded clock, explicit black RGB until transmitter configured.
- Standalone 8076-word native diagnostic, synchronous CPU/ROM/RAM, two full text banks and exact 720p RGB/sync output in RTL. New 37-write ADV7513 video profile; legacy/480p/audio sequences unchanged.
- Deterministic 23-entry fit-only source package, 38 known board pin mappings, conservative derived-clock timing checks; 18 synthetic fit-report cases. Vendor PLL and hardware timing/display acceptance pending.
- Lehrbuch §7.5.10: raster arithmetic, PLL feedback and lock, HDMI parallel/serial path, timing diagram, I²C/AVI registers, native RTL screenshot and optional discrete teaching-machine concept. Explicit PDF scaling prevents accidental whole-book shrink from large raster images.

### M5-EXCHANGE2 — explicit, versioned PC-file snapshots
- Linux `atlas_exchange.py publish`: pinned regular source inventory, private native catalogue, deterministic SHA256 names, exclusive staging and atomic no-replacement publication; no active image pointer.
- Existing portable snapshot/export commands and guarded C RUN-epoch binding unchanged. New catalogue tests and native host/RTL fixture exercising a second publication while the original medium remains active.
- Book §17.7.2 explains why separate source and media versions matter, publication sequence, limitations, and a small reproducible experiment.

### M5-API2 — first working Atlas BASIC 0.1 host compiler
- Bounded case-insensitive ASCII lexer and recursive-descent grammar: assignment, word expressions, literal PRINT, EXIT, three native API queries.
- Actual ATX2 compiler via shared SDK, identical HELLO bytes to AtlasPython, new CLI tests and CPU/RTL cases. Updated native C/RTL and offline browser acceptance fixtures.
- Portable BASIC preview with source, compiler, existing Runtime 0.5.1, AtlasFS tools and demo image. Full BASIC/GFA compatibility, on-machine compiler and board deployment not claimed.
- System book §17.8.2: token/grammar diagram, stack and word-level bytecode example, runnable workflow.

### M5-TEXT720-FIT-R2 — physical-report-driven clock/CDC/HDMI patch
- Actual R1 Fitter successful; all four timing corners still negative.
- Select actual generated pixel divider (exclude VCO); exact six first-stage/reset path exceptions proven by real path reports, Quartus synchronizer assignments.
- Shared registered RGB/HS/VS/DE, immediate blanking on lock loss, request fast output registers. Same 6,375,338 logical tests and exact output image.
- Fit-audit fixture handles real VCO/divider/master/phase and forwarded inverted clock; no physical permission.

### M5-TEXT720-FIT-R2-ACTUAL — actual timing gate passed
- Real Quartus 25.1 map, fit, assembler, STA successful; 44/44 nonnegative timing checks across four PVT corners; 27/27 HDMI signal output FFs packed.
- 395 ALMs, 371 registers, 132 M10K, 38 pins, real 74.242424 MHz PLL.
- Isolated temporary JTAG experiment authorized after report review; observed monitor result remains a separate gate.

### M5-TEXT720-DISPLAY — real JTAG monitor milestone
- Actual native second text frame displayed on a physical monitor; no SD/flash or full HPS test.
- Typography not accepted on monitor. Next experiment: 106×34 cells directly in native 720p, no fractional font resampling.

### M5-TEXT720-NATIVE-GRID1 — native cell coordinate generator
- Isolated native 12×21 cell grid; 106×34, margins 4/3 per edge, increment-only arithmetic.
- Full 720p raster test: 7,095,711 checks, 908,208 grid pixels, 34 rows, reset and sync; existing accepted R2 unchanged.

### M5-TEXT720-NATIVE-FIT1 — user-selected Atlas Native Bold
- Actual 2.1.5 Liberation Mono Bold original under OFL, 98,304 exact font-bit regression; distinct derived ROM name.
- Direct 12×21 text cells, two-bank/MMIO/protocol intact; native 720p full CPU/board RTL test, 6,375,338 checks and native image.
- Separate 24-entry fit-only project reuses previously generated PLL; accepted scaled R2 untouched, new physical test pending.

### M5-TEXT720-NATIVE-FIT1-ACTUAL — isolated native timing
- Actual 44/44 positive Quartus timing checks; native font ROM and
  output packing verified; native monitor acceptance pending.
- Preserve physically visible scaled fallback.

### M5-MODE720-EXPERIMENTAL
- Add frame-safe 720p source selector and optional mode command/status
  aperture, with synchronous native text/graphics alignment.
- Add native AtlasOS MODE commands and independent bounded/error oracle.
- Keep existing ROM builds bit-identical; add native full-top test
  path, and system-book diagram for the mode register handshake.

### M3p-BLITTER854
- Add opt-in 854×480 blitter bounds and 427-word pitch.
- Full-frame upper-address FILL, odd-tail preservation, COPY
  and transparent STAMP pass for both 720 and 854 geometries;
  original DMA regression passes.

### M3p-NATIVE720-SHARED
- Bind real 854 graphics prefetch and native text/mode on
  one fixed 720p raster; simulated D4/D14 shared loads and
  CPU hold recovery pass without missed pixels.
- Add fixed-720p centered Classic scanout and exact 854
  configuration range; actual opt-in Atlas core and real
  DDR video master, 854 blitter and native VBlank.
- Adapt sprite loader/cache/compositor to actual scaled
  next logical coordinates and frame tags; legacy profiles
  remain unchanged.

### M3p-NATIVE720-AV-BOARD
- Native combined AV board wrapper with independent pixel/audio
  PLLs, qualified lock and coherent 27-signal launch bank.
- ADV7513 HD+audio 50-write sequence, shared packet enabling only
  at final write and pixel-loss mute/reconfigure; old profiles intact.
- Standalone native fit QSF/SDC and private package generator,
  exact board and generated-interface checks, modeled full board
  with actual guest ROM and digital I2S/HDMI pin observations.
- System book chapter 9.4.1 and new AV timing diagram.

### M7a-NATIVE854-PLAN
- Add native logical 854×480/427-word planner profile and exact
  bank-crossing/edge/random differential tests.
- Draft native kernel graphics driver and common language API,
  with explicit back-surface ownership and deferred publication.

### M7a2a-NATIVE854-CLIP
- Implement pure trusted Hack native clip/relative bank helper,
  safely handles extremes and carries. Optimize bounded binary
  shift-add, actual CPU RTL differential checks pass.

### M7a2b/M7a3/M7b native graphics candidates
- Actual trusted FILL with CPU odd-edge RMW, bank restore,
  real native full-frame/edge/Classic differential checks.
- Bounded PRESENT with VBlank retirement and quarantine,
  instruction-level oracle verified.
- Reference-only common SYS5..9 staged graphics ABI, matching
  Python/BASIC SDK output, actual guest queue stage CPU tests
  and candidate trusted executor; production boot linkage pending.

- Native real-guest FILL/PRESENT full-RTL simulation completed;
  guarded frame retirement and ordered native MODE regression
  passed. Graphics queue execution harness supplied for the
  still-pending complete native language API verification.
- Illustrated PDF refreshed to 220 pages, 79 rendered diagrams.

- Added quarantined native ownership initialization and opt-in graphics
  shell ROM candidate, including runtime capability and explicit ATX GFX
  error, trusted timer-only interrupt admission. Verified four baseline
  ROM hashes unchanged, 17 init instruction cases and new ROM oracle.
- Actual native SDK batch execution passed full RTL/guard/video
  oracle; added working Atlas C 0.1 bounded crosscompiler and
  C sample programs, byte-identical graphics executable.
- Normal native file co-simulation and actual warm ownership reload
  passed. Illustrated PDF extended to 222 pages with C frontend,
  ownership recovery and native graphics verification.

- Complete native graphics shell and precise Timer IRQ co-sim passed.
- Actual variable-width transparent glyph renderer passed native RTL,
  including externally generated real FreeSans masks; local font
  importer and standalone/opt-in desktop GUI drawing candidate added.
- Opt-in DESKTOP and Esc guard logically tested; normal 11,881-word
  graphics ROM byte-identical. Desktop raster and keyboard actual
  acceptance separate, no physical release.
- Explicit protected Escape input verified in actual C/RTL guest;
  desktop hit-test/pointer reference with shared geometry added.

- Add optional native ASM/DISASM/MONITOR commands, canonical Hack
  single-word translation and rejection of undefined encodings.
  Preserve default ROM; check compact desktop/cursor/sound/monitor
  combination below 32K instruction words.

- Add optional 128-word monitor program staging (PUT/LIST/LEN/CLR).
  Verify full and corrupt bounds in actual synchronous-fetch CPU RTL
  using the linked shell and a guarded RAM fixture.

- Verify the actual full ROM header CLI (default and --monitor),
  protected single-word keyboard/console exchange and local
  FreeSans combined ROM size; add full staging exchange fixture.

- Release offline Monitor Runtime 0.6 with actual guest monitor ROM,
  integer fullscreen text pixels and program count; browser tested.

- Full guarded native program staging keyboard/console regression
  passes; optional named labels and forward fixups verified in
  actual CPU RTL, offline Symbol Runtime 0.7 with explicit .hack export.

- Optional native PUTHEX and offline Exchange Runtime 0.8, guarded
  complete-file validation, guest-command import, no silent clear,
  explicit download and improved normal-size integer pixel display.

- SDK 0.2: bounded IF/ELSE/WHILE, signed/unsigned comparison,
  shared decimal formatting and first restricted Jack ATX2 front end.
  Existing guest API/ROM unchanged; actual CPU and graphics RTL,
  portable deterministic ZIP and native browser RUN tested.

- Add preliminary read-only native-pointer 720p/48kHz AV fit archive
  audit and German review checklist; preserve existing profiles and
  distinguish synthetic tests from real Quartus and board acceptance.

- Bind three optional coherent NE2000 output views to shared actual
  NIC word-command frontend; separate passive/consuming release,
  all five transport drains and actual guest STOP/reset/revoke.

- Add exact combined compact desktop/monitor/BEEP ROM oracle and
  actual combined native desktop/PUTHEX fixture; integrated long
  RTL test pending. Extend textbook with ROM capacity and actual
  NE2000 view binding evidence and diagram, preserve personal
  foreword and unrelated chapters.

- Record exact compact combined ROM full native RTL acceptance,
  monitor command verification after closing desktop, and
  update corresponding technical textbook evidence.

- Add NE2000 local five-lane envelope and controlled-peer fixture
  with full-width identity/mutation and generic synthesis checks.
  No production NIC, board wiring or guest memory-map change.

- Connect the validated local five-lane envelope to actual NE2000
  packet SRAM and session guard; test full TX/RX, FCS, STOP,
  retained ticket, exact abort, revoke and reset. Document the
  eighth transport owner in the technical textbook.

- Add isolated coherent two-clock mailbox with full envelope
  widths, reset-release proof, controlled-peer tests and
  structural chain/fanout audits. No actual NIC CDC or physical
  mapping change.

- Bind actual NE2000 envelope across two clocks; enforce
  four-phase host stop and response drain, loss revokes NIC
  but preserves pending ticket; fresh peer confirmation and
  actual new epoch required. Verify full TX/RX and SRAM;
  no physical mapping or board network enablement.

- Register NIC run control; audit exact 375 cross-clock
  dependencies and five structural mutations. Add opt-in
  TimeQuest constraint procedure with exact register/clock
  preflight, six scoped control exceptions and two complete
  bounded data bundles, synthetic Tcl test and acceptance spec.

- Extend German technical textbook with mailbox bit map,
  sample RTL/clock-edge table, four-phase run/ACK sequence,
  loss/restart ownership and 375-path timing calculation.
  Re-render PDF with two additional figures; preserve
  original front matter and all existing manuscript text.

- M6n2d6a: isolated trusted NE2000 admin endpoint, contract,
  controlled-endpoint fixture, 14 fault mutations and generic
  synthesis check. Separate from actual NIC/data plane for now.

- M6n2d6b: actual supervised NE2000 dual-clock composition
  and packet/recovery fixture, privileged wire binding checks.
  No physical HPS interface or guest map change.

- M6n2d6c1: independent 195/397-bit admin CDC and actual
  supervisor fixture, ordinary loss/rearm/response retention;
  no physical adapter or admin-only reset.

- M6n2d6c2: actual three-clock supervised NIC, full packet
  fixture with independent administrative response, queued
  stale command and real retained-ticket recovery.

- M6n2d6d: exact generic three-clock CDC and reset audit,
  optional per-path JSON export, review-only timing candidate
  and synthetic command/collection fixture.

- M5-APP2a/b: actual Hack assembly ATX3 format loader and
  isolated event core with double-banked private state and
  bounded empty-frame transaction, model and CPU RTL tests.

- M5-APP2c: native copied typed UI and real AtlasEdit TEXT/GUI/BOTH
  running on actual CPU RTL; standalone Hack-instruction emulator
  browser preview, opt-in and separate from shipped combined ROM.

- M8-BASIC-APP03: actual interactive BASIC compiler, tested native
  CPU execution, offline app runtime and programming editor
  preview with editable language setup, SDK 0.3 and book chapter.

- M5-APP2d1: optional RLE cursor upload, 641 words saved,
  exhaustive actual assembled readback equivalence tested.

- M5-APP2d2: optional generated desktop scene and static shell
  compression; total combined 6,501 words recovered.
- M5-APP3a: isolated banked ATX3 implementation with protected
  committed snapshots, transactional publication and real CPU RTL.

- M5-APP3b: native banked TEXT renderer with viewport, wrap,
  caret scrolling and verified whole-frame publication.

- M5-APP3c: opt-in native TEXT RUN, translated keyboard events,
  protected shell shadow backup and ESC restoration.

- M5-APP3d: shared native GUI backframe renderer, validated
  protected AFN1 resource, FONT/RUNGUI, pointer ACTION, F1 and
  ESC. Exact real-ROM Runtime 0.10 / native app SDK 0.4.
- System book 17.11 explains bank ownership, widgets, font masks
  and actual BASIC/editor workflow; new 259-page PDF.

- M5-APP3c actual combined TEXT lifecycle RTL 44,743,691 checks
  completed; extended actual full-top native GUI fixture.
- M6n protected relative admin and packet MMIO adapters plus real
  three-clock NIC binding; coherent view, exact ACK/retirement,
  independent fences and fail-closed loss/recovery, functional tests
  and register specifications. Physical binding still open.

- M8-BASIC-NATIVE1: isolated actual Hack numeric source interpreter
  expression, line and program runner; tests and precise language
  contract. First on-target execution of source without PC compile,
  not yet integrated into AtlasOS. Expanded teaching section 17.12.

- M5-APP3d actual full GUI app/OS RTL PASS 55,680,602 checks.
- M8-BASIC-NATIVE2 native structured numeric source, verified BASIC
  filename shell command, signed decimal and strict errors.
- ROM-owned compact banner/desktop scene/folded command matchers
  fit unified GUI + BASIC profile (32,079 words); offline browser
  source and GUI application tests, full new system RTL/FPGA pending.

- M7-EDIT-LEX1: data-only native identifier classifier and theme
  validator, actual CPU RTL; editable JSON conversion for five
  profiles and fixed TEXT/RGB332 palette. Native renderer/editor
  syntax and indentation integration remains open.

- M7-EDIT-LEX2/INDENT1: full isolated native lexical and indentation
  pipeline for configured five families, data-only extension selector,
  actual CPU RTL and independent JS oracle. No guest UI binding yet.

- M7-EDIT-SETUP1: compile one editable JSON to ASE1 + six ASP1
  data profiles; native protected load, inactive-bank readback,
  atomic publication and active snapshot chain tested in isolation.

- M7-ROM2: clear exact used static scene table once and emit only
  nonzero fields; share seven cursor pixel-pair constant stubs.
  Preserve graphics and cursor behavior, recover 653 ROM words.

- M7-ROM3: injective 5-bit monitor mnemonic codec, triple-packed
  static response words, shared desktop text-run glyph metrics and
  shared hexadecimal formatter. Exact instruction/queue/raster tests.
- M8-RAM: structured BASIC no longer aliases mounted directory
  names; preserves committed font identity/metrics. SDK0.5.1.
- M7-EDIT-SETUP2: common exact header/section validation and compact
  ASCII operator ranges; isolated 3,888-word service.

- M7-EDIT-RESIDENT1: explicit opt-in resident editor service map,
  verified AtlasFS SETUP resource loading, exact native CPU RTL
  service chain and functional shell validation. UI binding pending.
- Earlier complete native BASIC/GUI full-top RTL PASS recorded;
  newer SDK0.5.1 full-top regression started with cache checks.

- M7-EDIT-COLOR1: conservative Hack assembly compaction and real
  native syntax rendering in TEXT/GUI, exact application identity,
  verified profile, guarded editor payload and plain fallback.
- M7-EDIT-ENTER1: opt-in SYS40 read-only plan fields; trusted Enter
  event computes native lexical prefix, editor applies indentation
  and newline as one capacity-checked document mutation.

- M7-ROM4: compare-chain delta updates only for exclusively owned
  ordinary RAM, and unaliased common ATX3 push continuation; verified
  resident test retained, 308 words recovered.
- M7-EDIT-NEW1: NEW NAME auto-selects validated ASE1 extension and
  matching ASP1 bundle via the existing verified file read path.
  Creates unsaved blank document only. SDK0.6 candidate builds
  native resources from editable JSON; packaged functional core
  passes both editor and existing SDK regression.

- M8-BASIC-DIV1: opt-in restoring 16-round signed integer division
  in native BASIC, with truncation toward zero, exact precedence
  and status 8 zero-divisor error. Existing SDK builds unchanged.

- M7-EDIT-EXPORT1: host download of the actual committed native
  AtlasEdit payload on explicit click, exact executable check,
  paired frame/state validation, no guest data writes.
- M8-BASIC-APP4: signed truncating shared ATX3 divider and frozen
  explicit positive/negative STEP; invalid zero operands fault
  events, overflow/overshoot guarded, existing source unchanged.
- SDK0.7: native numeric /, CALC sample, exact source export to
  own compiled app/native BASIC workflow, German PDF manual.

- M7-ROM5: injective 15-bit prefix dispatch preserves exact command
  and monitor precedence; bounded two-part BASIC token packing.
  475 words recovered; old default build unchanged.
- M8-BASIC-UNPACK: verified packed source bytes no longer overwritten
  by length/scratch, opt-in safe unpack outside staging.
- M7-EDIT-OPEN1: verified readonly OPEN with CRLF normalization,
  protected private seed bank, single-use START seed syscall,
  fault gates, and no disk writes. Experimental candidate only.

- SDK0.8: exact native seeded OPEN/editor export and corrected
  long BASIC unpack; sample source files and revised BASIC PDF.
  Previous 0.7 remains historical, use 0.8 for long BASIC input.

- M9-COPY1: independently validated host AtlasFS copy/download for
  actual native editor document; explicit replacement of text entry
  in fresh image only. CLI copy of regular source files, atomic
  exclusive publication and uncertain durability reporting.

- M6n2d9a: add portable NE2000 C11 protected-relative host driver,
  golden vectors and actual adapter/retained-owner co-simulation;
  distinct refusal/uncertain result, no implicit retry, fresh exact
  reply verification before ACK/retire, no physical backend.

- M6n2d9b: integrate portable C host driver with complete dual-port
  three-clock NIC RTL in offline co-simulation, real RX/FCS,
  TX snapshot, STOP/drain, reset/loss and greater-session recovery.

- SDK0.9 / Runtime 0.15: editor exports full new AtlasFS image with
  source text, explicit replacement only, verifies actual guest
  remount, updated German ten-page BASIC manual and checklist.

- SDK0.10 / Runtime 0.16: exact foreground-tail merge; signed
  native counted FOR/NEXT/STEP and PRINT literals with atomic
  output, source examples, updated editor copy/remount workflow
  and German 11-page manual. No new hardware or writable guest disk.

- M10-PAYLOAD1: extract deterministic exact SDK0.10 ROM16LE, loader
  header and matching AtlasFS image from integrity-checked ZIP.
  Offline guard loader tests, no board programming.

- SDK0.11 / Runtime 0.17: native AtlasWriter 0.1, WOPEN,
  plain document viewport in TEXT/GUI, exact-identity explicit
  text and AtlasFS copy exports plus deterministic offline A4 PDF
  using active native AFN1 glyphs. German manuals/checklist.

- M10-PAYLOAD2: exact SDK0.11 offline payload with pinned ROM and
  matching 92-sector image, maintain SDK0.10 support; reject
  mixed/unrecognized profiles and retain production loader guard.

- SDK0.11: real Chromium typed BASIC / copy / remount and C,
  Python, Jack compiler/guest runs plus all five native editor
  profiles and customized JSON setup roundtrip.
- M10-ROMBANK1/2: isolated multi-page Harvard instruction store,
  exact held loader/readback, precise common IRQ semantics,
  offline image packer and checked segment linker; exact SDK0.11
  partition with editor/BASIC overlays, actual RTL and functional
  guest regression. Legacy flat SDK and physical board unchanged.

### SDK 0.12 (banked PC preview)
Native desktop launch and return, 8-entry command recall, ATLAS.CONF
default read-only image, standard font on boot, Writer font selection,
coalesced glyph blits and exact fast functional raster. PC-only preview;
no new physical bitstream or SD-write capability.

### M10-ROMBANK3 experimental
Third instruction overlay for monitor, 2821 free common words.
Full native monitor and BASIC verified on synchronous CPU+overlay RTL.

### SDK 0.13 (three-bank emulator preview)
Added native bounded zero-based arrays, immutable A$ string variables
and LEN, editable native LEN syntax highlighting, direct BASIC test
from the actual editor in a second isolated guest, no export/remount
needed. 15-page programming manual and updated 280-page systembook.

### M10-ROMBANK4 experimental
Opt-in instruction overlay wired to logical full top, held loader,
retirement selector, common IRQ and trusted recovery trap. Legacy
flat default and physical pins unchanged.

M10-ROMBANK5: added logical typed ATO1 held instruction overlay loader,
actual store readback and iterative SHA-256 device-side pinned digest,
immutable host-side client and real full-top co-simulation. Native
SDK0.13 exact text/BASIC/monitor boot exercised via the typed loader;
default physical project unchanged and no MMIO or physical run.
Exact SDK0.13 native graphical launcher now independently compared on
the typed logical full top including all 921600 scaled 720p pixels,
cursor close and 200 ms true-timer PSG output; physical HDMI/audio
serializer and board verification remain separate.

M10-ROMBANK6: relative ATB1 register staging, atomic submit, explicit
identity-matched response ACK, and real Python client through native
logical RTL. No absolute HPS addresses, physical access or default
board profile change.

SDK0.14 PC-only: native LEFT$/RIGHT$/MID$ bounded decoded-character
slices, numeric ASC; ordinary numeric arguments, quote-safe immutable
descriptors, explicit range/empty errors, examples SLICE.BAS/SLERR.BAS;
native syntax profile updates and direct BASIC tests. Exact SDK13
previous image/disk unchanged, no physical board programming.

SDK0.15 PC-only: native string IF/WHILE relations = <> < <= > >=
for literal/variable, case-sensitive decoded ASCII order, prefix/empty
semantics, quote-aware scanner, mixed type atomic error. Examples
CMP.BAS and CMPERR.BAS; prior SDK14 exact reproduction retained.

SDK0.16: native numeric INPUT, strict retry/overflow and backspace,
native cancellation; cooperative shell and text publication, editor
second-guest prompt in TEXT/GUI. INPUT keyword in editable setup,
INPUT.BAS and INERR.BAS examples, current PC manual/checklist.

SDK0.17 opt-in literal labels on numeric INPUT, quote decoding, 64
displayed-character bound, same native retry and cancellation.
PROMPT.BAS and PRMERR.BAS; prior SDK16 profile byte-identical.

SDK0.18 opt-in signed MOD, contextual word parser, native remainder
using existing division, syntax highlighting, MOD.BAS/MODERR.BAS.

SDK0.19 opt-in INPUT A$ and labelled text input, 32-character
buffer and 212-word immutable arena, quote encoding and alias/
PRINT snapshots, text and numeric direct editor input.
STRIN.BAS, SIEMPTY.BAS, SICAP.BAS.

SDK0.20 candidate: native VAL(A$), strict 16-bit signed decimal,
error2 invalid/error3 overflow/error4 undefined, highlight profile
and test fixtures VAL.BAS, VALERR.BAS.

SDK0.21 candidate native signed STR$ in assignment/PRINT,
immutable arena allocation, exact capacity and syntax tests.

SDK0.22 candidate native string concatenation for typed
assignment and PRINT, combined INPUT/STR example, capacity and
snapshot protection. Supports up to16 operands and raw quote pairs.

M10-ROMBANK7 logical ATB1 independent-clock transport, host-held
waitrequest, coordinated reset/fresh idle, trusted lease regrant fence.
Default physical project explicitly excludes candidate.

SDK0.23 candidate: common ROM numeric expression relocation plus
native printable CHR$ in typed assignment/PRINT.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

### M10-ROMBANK8 — opt-in ATB1 Platform Designer source
- Separate source-only native-pointer/DDR derivative with a direct LW
  endpoint, external device clock and independent trusted lease input.
- Fail-closed generated metadata, HDL named wiring, reset controller,
  custom file and QIP review; portable source-only ZIP.
- Exact earlier actual R2 Standard HDL naming validated against the
  prior generated evidence; no new generation or physical programming.

### SDK 0.25 — actual APP text fields
- Both PC crosscompilers support bounded string declarations, copies,
  self-append, CHR$, LEFT$, LEN and ASC, and native widget arguments.
- TEXTIN.BAS / TEXTIN.ATX demonstrates key/Backspace, cursor at end,
  GUI Clear and F1 switching with common persistent state.
- Prior 148 SDK24 APP bytecodes frozen unchanged; native ROM and
  batch interpreter unchanged. Browser runtime 0.31, APPS25.IMG.

### SDK 0.26 — APP runtime feedback
- Runtime 0.32 distinguishes native APP ERROR from APP CLOSED.
- VM codes 3–9 shown with symbolic status and short explanation;
  source compile diagnostics remain separate.
- Actual start/event faults and clean closure browser-verified,
  original editor/disk preserved; same APPS25.IMG and guest ROM.

### SDK 0.27 — APP substrings and editable text field
- RIGHT$ and MID$ strict slices, nonnegative count, one-based MID,
  self-slice and capacity rollback; previous LEFT$ behavior retained.
- LINEEDIT.BAS / LINEEDIT.ATX: arrows, middle insertion, Backspace,
  shared caret and native TEXT/GUI TEXTVIEW with F1.
- Runtime 0.33, APPS27.IMG; guest ROM unchanged.

### SDK0.28 — native APP decimal conversions
- STR$ signed canonical text assignment/append, strict VAL of
  declared string, capacity and conversion failures rollback.
- NUMFIELD.BAS/ATX example with Enter and GUI Double button.
- Runtime 0.34 and APPS28.IMG; ROM unchanged.

### SDK0.29 — APP string conditions
- IF/WHILE with two lexical string operands and six relations.
- MATCH.BAS/ATX actual TEXT/GUI case-sensitive input example.
- Runtime 0.35, APPS29.IMG; guest ROM unchanged.

### SDK0.30 — APP string composition
- General two-span concatenation with destination alias safety.
- GREET.BAS/ATX native dual-mode greeting.
- Runtime 0.36, APPS30.IMG; guest ROM unchanged.

### SDK0.31 — APP signed remainder
- MOD infix at multiplicative precedence, signed remainder.
- CYCLE.BAS/ATX native dual-mode manual counter with wrap.
- Runtime 0.37, APPS31.IMG, ROM unchanged.
- Concise consolidated emulator check list; previous detailed tests retained.

### M6n2d10a — bounded portable host packet runner
- Single submit, exact reply, single ACK with conditional exact
  retired-history reconciliation; finite budget and sticky fault.
- Actual three-clock NIC/production C co-simulation passed.

### M6n2d10b/c/d + M6n2d11a — bounded C frame service
- Five-lane command/view sequencing, exact validated view release.
- FCS-free ordered RX with true result ACK; TX immutable snapshot,
  explicit recorded definitive outcome and sticky uncertainty fault.
- Single-slot offline TX-to-RX loopback; no physical access.

### M6n2d11b/c — optional tagged packet ingress and C lease guard
- Exact source request and separate response-reader tags; no same-
  identity reactivation after observed revoke, no stale data leakage.
- Per-word authority observation and explicit expected-tag provider;
  pre-refusal vs post-uncertainty; actual retained replacement proof.
- Default hardware profile unchanged; no physical address or access.

### SDK0.32 — ASCII case conversion in APP assignments
- Case conversion of full strings or literals, alias and capacity safe.
- Native CASECHK example with one input state and two ROM presentations.
- Browser/PC compiler parity and actual native event regression.

### M10-ROMBANK8-R2 — one-command source generation review kit
- Explicit PC-only Qsys runner and hashed, bounded evidence ZIP.
- Review exact private artifact snapshot, preserve existing outputs.
- Preflight/collect-only and explicit error evidence; no FPGA access.

### M6n2d12a — retained ordinary service authority
- Exact grant, monotonic lease, low-valid rearm and settling fence.
- Privileged session change/withdrawal immediately closes ordinary
  ingress with boot/session fault lockout.
- Optional managed frontend; existing untagged and tagged defaults
  unchanged. No physical addresses or Ethernet access.

### M6n2d12b — protected coherent authority observer
- Separate snapshot capture/invalidated view/final release status.
- Bounded portable C observer; no partial or stale identity publication.
- Actual observed NIC lease replacement, exact retained ACK, torn
  snapshot rejection. Measured real guarded per-word RX timeout; default
  timing remains unchanged, no physical access.

### M6n2d12c — retained lease status monitor
- Coherent identity read once, actual status before/after each word.
- No cached authorization without status, no implicit release/rebind.
- Actual guarded RX passes original fixture deadline without changing
  any production watchdog. Bulk throughput remains pending.

### M6n2d13a — optional local RX block snapshot
- Bounded contiguous 32-bit upload and immutable complete seal.
- Exact tagged request/reader, stale/partial/early-seal rejection.
- 379x32 single synchronous read/write memory; no NIC effect.

### M6n2d13b — actual local RX bulk handoff
- Optional synchronous exclusive stage-to-guard scheduler, exact
  60/61/63/1514-byte frames and real terminal handling.
- Source/reader identity and pre-/postcommit revocation verified.
- No default HPS or physical network route enabled.

### M6n2d13c — combined local guarded bulk RX and ordinary TX
- Shared immutable RX stage scheduler with optional full-duplex NIC.
- Real contention, exact TX snapshot, simultaneous terminals,
  separate drain and exact-tag readers verified.
- No physical HPS, CDC or network route enabled.

### M6n2d13d — actual local TX word extraction
- Optional combined bulk RX and 32-bit TX output; no added RAM.
- Exact contiguous words and final mask, real TX/RX completion
  contention, stale/partial/fault/STOP/revoke safeguards.
- Synthesis-only offer feedback fixed and mutation-checked.

### M6n2d14a — protected local pre-effect RX stage CDC
- Exact complete tagged envelopes with existing mailbox.
- Sticky source loss, destination before/after acceptance distinction,
  mismatched echo fault; generic raw-crossing check and six ratios.

### M6n2d14b — actual NIC behind protected stage CDC
- Host run/stop and exact grant capture before local actual launch.
- Six ratios, max packet/FCS and actual retained owners under loss.
- Review-only exact endpoint timing candidate, mock tested.

### M6n2d14c — actual launch/terminal protected CDC
- Separate exact mailbox with actual stop-gated launch/terminal.
- Distinct local error, genuine result and accepted-but-lost outcome,
  sticky mismatch faults and owner retention under revoke/reset.

### M6n2d14d — actual remote RX dual-lane lifecycle
- Independent protected staging and launch/terminal CDC, true
  stop and fresh-peer evidence plus actual-owner drain.
- Mock exact timing candidate for both lanes; no physical enable.

### M6n2d14e — actual TX word/descriptor CDC
- Optional protected exact query/read/release/complete mailbox.
- Actual payload, simultaneous RX/TX, guest PTX/TXE, old
  ownership, held reply and loss semantics verified.
- Six ratios, 21 functional and three structural defects rejected.

### M6n2d14f — one actual NIC, three independently drained CDC lanes
- Independent TX run/ack/idle proof integrated with actual dual RX.
- Real concurrent RX/TX and held historic completion prevent
  synthetic session open; common transport reset preserves owners.
- Complete mock endpoint candidate; no physical enable.

### M6n2d15a — protected trusted grant transfer
- Exact prepared tuple echoed before commit, independent local
  quiescence and actual fresh peer confirmation.
- Distinct source request/historical-reader gates, retained
  monotonic floors, sticky provisioning fault, no replay.
- Verified with real retained source allocator; not physical NIC binding.

### Separate Atlas BASIC textbook (SDK 0.32)
- Created independent illustrated entry-level volume with 16 tested
  lessons, solutions, reference/index and historic implementation.
- Moved language-specific chapters out of system handbook; retained
  shared operating system and hardware architecture and links.
- Correct SDK32 runtime and disk labels; explicit native vs APP vs ATX2.
- Verified the actual native lesson programs and browser screenshots;
  existing SDK32 archive unchanged.

### M6n2d15b — actual NIC authority integration
- Added optional atlas_ne2000_authorized_remote_frontend: real retained
  source allocator, coherent grant handoff, and existing actual NIC.
- Gated all three ordinary requests independently of historical readers;
  actual full owner/transport drain and separate genuine local peer
  proofs, persistent floors and owner retention across transport reset.
- Added six-ratio RTL and flattened CDC audit with mutation fixtures.

### M11a — Atlas C 0.3
- Extended the existing C console crosscompiler with C89-style
  for, break/continue, scalar updates/bitwise operators, 0/1
  comparison values and short-circuit logic, literal text output.
- Exact SDK32 offline runtime tested with three new C examples
  and a custom program built with the extracted CLI kit.
- Separate Atlas C beginner textbook (six lessons) and technical
  language reference; no change to ROM, SDK32 itself or hardware.

### M6n2d15c — combined authorized NIC candidate timing
- Refactored two timing candidates into non-emitting endpoint plans
  plus compatible standalone entry points. Full combined preflight and
  role audit before all 55 exception calls.
- Positive 28 scalar/9 bank/20 reset inventory and 19 negative
  combined fixture cases; all predecessor mock and actual RTL
  regressions pass, no QSF/SDC physical inclusion.
- Clarified public README quickstart for SDK32 Runtime 0.38,
  C03 preview and separate M10 source/board path. Old runtime historical.

### Runtime 0.39 — native directory masks
- Added DOS-inspired native DIR filtering with * and ?, case-insensitive,
  MORE retaining the original match set, invalid/no-match feedback.
- Immutable cache and original SDK32 disk; exact base ROM reproduction,
  bounded scan one entry per cooperative iteration, no host filter.

### M11b — Atlas C 0.4
- Added modular 16-bit multiplication, left and signed/unsigned right shifts and compound assignments with explicitly defined large counts.
- No new native opcode, ROM change or OS ABI; 4 private scratch words, exact previous 80 programs byte-identical.
- C04 offline kit: four examples, original SDK32 runtime and 84 disk entries unchanged. Tested CMATH and fresh compiler output; 87 real CPU RTL cases, 3,240,781 retired instructions. C book 12 pages and 4 diagrams.

### DOS1a — isolated native AtlasDOS directory iterator
- Four independently owned handles, monotonic no-wrap tokens, mount/owner revocation, one cached entry per cooperative step, exact existing DIR mask semantics.
- Optimized packed-name decoder reduces identical 1,845-call workload from 6,529,286 to 1,752,222 actual CPU RTL instructions (73.16% reduction); 731 ROM words, isolated placement only.
- NVDI historical sources and own performance goals recorded; no new public SYS numbers or physical/SDK release.

### M7r1 — PC resource designer preview
- Standalone offline visual designer, versioned .ARS project tree and stable object identifiers, drag/drop, properties, undo, save/reopen, language detection, BASIC APP source and compiled ATX3 export.
- Widget audit against Interface 2 manual (1994); planned controls clearly gated. Optional AtlasEdit SDK32 host companion creates new validated source/ATX image copy; exact mounted disk and native guest remain unchanged. Actual browser and native START/ACTION/GUI preview verified.

### M7r1b — Resource Designer 0.2
- Eight drag-resize handles on selected widgets, opposite anchored edge, live logical geometry and bounded parent/child geometry, atomic undo.
- Browser tests resize in both standalone and embedded AtlasEdit PC preview; generated BASIC/ATX3 uses exact updated geometry. Current native ROM unchanged.

### DOS1b — isolated validated metadata path
- Actual native directory revalidation ties an owner-bound iterator
  match to its ordered cached name and checked extent/32-bit size.
- Metadata fingerprint, status-last publication, mount/handle revocation
  and read-only bounded sector traversal; no released application ABI.
- Actual CPU RTL 364 calls, 10,050,970 retires; no new ROM or bitstream.

### M6n2d15d — typed host service and lifetime reservation
- Separate stage/control/TX C host service with checked actual
  acceptance, nonconsuming peek, exact consuming edge and one
  external handoff. No automatic retry or physical link.
- Linux durable private lifetime ledger, fail closed on uncertainty
  or corrupt/missing state, explicit fresh provisioning only.
- Actual C/RTL co-simulation receives distinct reserved cold
  lifetimes over six clock ratios; physical proof remains open.

### DOS1c — protected directory metadata snapshot
- Native validated parser publishes mount-private fixed 16-word
  records, guarded bank writes/readback, lease/index CRC and exact
  name/extent. Matching STEP reads one record instead of all sectors.
- Both test layouts and actual relocated CPU/bank RTL verified;
  identical 24-entry listing 89.76% fewer lookup instructions.
- Source-only fourth-page and RAM layout review, no new SDK or
  physical bank allocation, public SYS or writable filesystem.

- DOS1d1: source-only four-page parser staging; fixed selector-
  preserving common D/return gate, exact DOS1c records and protected
  readback in actual SDK parser, invalidation on header/lookup/failure,
  cold boot disarmed. Native, synchronous RTL and isolated functional
  SDK regressions; no new user SDK or physical test.

- DOS1d2: linked private owner-bound QUERY read path; four independent
  search slots, checked cursor and saved mask, exact metadata/CRC/
  lease/extent, status-last output and fail-stop; no public SYS or
  physical artifact. Actual CPU/overlay/adapter and unarmed SDK pass.

### M11c — Atlas C 0.5

- Added bounded signed/unsigned division, remainder and compound
  forms with explicit mixed signedness and modular overflow.
- Zero divisor uses existing bounded transactional VM stack fault.
- New CDIV sample, C05 kit with identical SDK32 runtime, expanded
  C beginner volume and system-book algorithm explanation.
- Actual guest, CPU RTL, browser checks; no changes to hardware/ROM.

### DOS1d3a — checked native file data

- Added isolated owner-bound complete-file staging and bounded word
  fetch using the existing file-parser checks and native storage HAL.
- Bank219 staged readback with write-protect, exact size/extent,
  sum16, odd/whole padding, no result until fully checked.
- Actual CPU/bank and sector transport RTL test, native oracle and
  targeted mutations. Source-only, no public ABI or new SDK ROM.

### C05 R2 — automatic C05 image

- Default embedded image and startup partition now C05.IMG.
- Open START-ATLAS-C.html and press Start; no manual disk selection.
- Alternate image selection and return to embedded demo verified.
- No changes to guest ROM, compiler, example binaries or original SDK.

### DOS1d3b — verified record-to-file handoff

- One-use private match ticket and fixed checked FILE common/page3
  call/return; re-read actual protected metadata, never app extent.
- Existing native sector HAL, legacy FS_STEP deferred during file
  scan; pending command retained, owner teardown revokes matching file.
- Real CPU/overlay/bank plus indexed sector transport tests,
  unarmed SDK32 offline emulator regression, no new release image.

### M11d — Atlas C 0.6
- Local 1..16-word initialized arrays; bounds-checked reads and writes,
  compound assignment and standalone increment/decrement.
- Unchanged ATX2/ROM; 386 prior programs byte-identical.
- CARRAY.C / CARRAY.ATX, embedded C06.IMG, separate C handbook lesson.

### GFX1a — exact frame predicate candidate
- Bounded read-only compare with exact selectors/restore.
- Actual no-op event raster proof and isolated instruction benchmark.
- Actual CPU/bank RTL with delayed backend and injected faults.
- Not linked into production ROM; no new SDK.

### GFX1b — one-shot acknowledged-front candidate
- Actual unpatched native shell/event/renderer integration; no-op keep,
  same-context checks before and after exact compare, error quarantine.
- Independent actual CPU/bank guard transition matrix; no new SDK/ROM.

### GFX1c — current four-page GUI candidate
- Exact linked SDK32/0.39 and DOS1d3b; relocate fixture scratch.
- Checked overlay restore, common timer ISR, generic no-op only.
- Native, real synchronous CPU/overlay/bank and offline browser tests.
- No change to release ROM or SDK.

### M11e — Atlas C 0.7
- Bounded typed nonrecursive helper definitions; nested calls,
  local scope, final return, existing loops/arrays and OS calls.
- 460 prior programs byte-identical; unchanged ATX2/ROM.
- CFUNC.C/ATX, C07.IMG default, new separate C textbook lesson.

### M6n2d15e — Cortex-A9 source-only NE2000 host archive

- Added deterministic native/ARM archive build with ten explicit
  production C translation units, verified ELF and exact inventory.
- Added explicit ARM/QEMU mode and whole-archive actual NIC RTL
  co-sim with ARM ledger, verified static binary, no native fallback.
- Native and ARM direct/whole-archive regressions passed; physical
  provider and actual HPS/ETH0 still unqualified.

### GFX1d — cold cursor overlay and ROM cycle contract

- Move only cold sprite initialization to page2; checked common
  return and D/selector preservation, hot paths unchanged.
- Common 24,555 -> 24,080 words; actual paired RTL cold/hot
  measured cycle ledger, functional browser regressions.
- Introduce general measurement/acceptance rules for native
  ROM service performance.

### GFX1e — plain Writer reuse under exact render dependencies

- Bind acknowledged frame to actual renderer identity and page0,
  explicitly exclude Editor/generic TEXTVIEW/unsafe font context.
- Ten dependency source pins, seven native context mutants,
  paired real Writer visible/concrete state and font comparisons.
- Functional unchanged-event cycles −83.36% in measured trace;
  changed frames redraw, actual RTL guard counters separately logged.

### DOS1e — native ATX3 owner generation and stamped file gate

- Real scheduler lifecycle issuance, one-use validated-loader
  receipt, generation exhaustion, fixed checked revocation.
- Private query/file owner arguments ignored and stamped, owner
  revalidated, lifecycle pending stage fail-stops without dropping HAL.
- Actual native/RTL and offline browser lifecycle tests;
  176 logical cycle profiles, no public SYS or physical lease.

- M11f Atlas C 0.8: structured early value returns in main and inline
  helpers, explicit branch joins and conservative exit validation.
  CRETURN.C/ATX and C08 embedded kit, paired RTL clock ledger,
  ninth C lesson and matching system-book addition.

- DOS1f0: shared common owner/fatal cleanup, remove duplicate FAIL
  zero stores; 206 common ROM words reclaimed. Actual 320 paired
  synchronous CPU/overlay/IRQ cycle profiles, native and real
  browser/file/Writer regressions, system book update.

- HPS-PERF1: optimize NE2000 pure RAM field packing/extraction;
  exact independent oracle, ARM disassembly/paired trace profiles,
  pinned regression budget, offline real-HPS benchmark source,
  actual ARM driver/RTL integration. No physical or ABI change.

M10-ROMBANK9a: source-only 8-page instruction overlay profile,
full-width transactional address/count path, all eight pages
executed by actual Hack CPU, negative controls and legacy
compatibility; no changes to deployed images or hardware top.

M10-ROMBANK9b: offline eight-page ATLAS-IR2 packer, strict profile
validation and checked far linker; exact legacy regression pins,
actual CPU high-page failure and success, six negative controls.

M10-ROMBANK9c: logical ATO2 transport, exact wide readback
SHA and fail-closed publication, ATO1 legacy host/ATB1
regressions and machine-readable deterministic clock budget.

- M10-ROMBANK9d: explicit ATO2 pinned host and isolated native eight-bank
  execution; retained ATO1 default. Technical book page 325.

- DOS1f1: immutable emulator media owner integrated in exact
  source-only runtime; stale receipts and late selections refused.
  Paired functional instruction budgets unchanged. Book page 326.

- GFX2a: capture actual Writer caret and both surfaces; exact
  static-scene/target receipt planner, masked underlay replay,
  isolated native masked-word helper and fixed RTL/functional
  ledgers. Existing SDK and linked ROM unchanged.

- ERR1: central typed diagnostic reference, exact linked shell
  source inventory, opt-in native BASIC readable error messages,
  strict unknown/stale handling and fixed functional/RTL ledgers.

- DOS1f2: independent AtlasFS metadata verifier and explicit
  one-use host mount evidence, exact native record/response and
  lookup revalidation; existing ROM, native lease and SDK untouched.

- GFX2b: native bounded caret strip in isolated synchronous test; exact
  saved underlay and pixel values, 68 read/write pairs with just eight
  selector writes, fixed cycle ledger, error injection and mutants.

- M11g: Atlas C 0.9 optional static shared nonrecursive helper bodies;
  fixed return-site dispatch, checked local frames and CSHARE example,
  separate C09 PC package and documented same-source cycle comparison.

- HDL-NAME1: portable instance identifiers for audio and three NIC
  CDC mailboxes, matching exact Tcl/structural paths, all-source syntax
  gate and fixed paired functional/structural/finish-time ledger.

- ROMBANK9e: separate ATB2 wide register bridge, 13-field staging,
  exact full 90,112-word image write/readback and independent SHA,
  checked eight-page selectors, atomic ACK and profile/lease guards.

- DOS1f3: separate native stage-only metadata capture and independent
  protected-bank verification, fixed guest budgets and synchronous CPU
  fixture, without native publication or SDK change.

- ROMBANK9f: explicit ATB2 Python host adapter, coherent wide status
  and exact staged reply/ACK checks, true eight-bank CPU simulation
  and fault-injection/budget tests; no physical or SDK change.

- ERR2a: fresh host diagnostic receipts from exact native completion,
  separate actual fail-stop/quarantine, no stale BASIC detail or
  lifecycle identity; paired guest cycle and browser regression.

- DOS1f4a: separate one-use native publication preflight with true
  shell completion, protected per-record CRC read, status-last
  consumed marker, exact effective-read/store evidence and immutable
  proof. Checked state never enables the native reader; separate
  measured cycle/ROM budgets, RTL and functional fault tests.

- ROMBANK9g: actual eight-bank native CPU over explicit ATB2/ATO2 CDC,
  complete image/typed reply and exact crossed-payload audits, native
  signatures and destination RUN-ACK lease revoke. Account abandoned
  original staging write; preserve default ATB1 and board QSFs by
  excluding logical-only ATB2 bridge from default source enumeration.

- ROMBANK9h: explicit IR2 AtlasOS cold preflight in bank4, private
  local CRC and checked gates back to bank3; free 495 bank3 words,
  34 extra cold guest retires, exact ordinary functional budgets.
  Native eight-page RTL, page4 IRQ, missing-bank fail-stop, old
  four-bank image and candidate unchanged. No native data grant.

### DOS1f4b1 (isolated candidate)

- Explicit IR2 native successful lookup recheck, marker5/event10;
  original IR1/IR2 images unchanged.
- Real observed legacy TYPE and RUNGUI paths, no new file authority.
- Actual synchronous CPU/store/bank tests, offline browser, fault
  mutants and paired guest-cycle ledger; German system book update.

### GFX2c (isolated capture-only candidate)

- Native protected inactive Writer underlay, actual ACK/drain and
  status-last after both selector restorations; no dirty repair.
- Real 14 paired frames, 14 RTL cases, browser and fault regressions;
  measured overhead and a reproducible pre-existing long BASIC/DOS
  scratch collision. System book update; prior candidate pins preserved.

- BASIC1PHASE: isolated DOS1f0 and combined GFX2c native workspace
  exclusivity, terminal 640-word sweep, counter integrity, long BASIC/
  INPUT/next real GUI regression; exact previous profiles unchanged.
  System textbook 342 pages, 168 diagrams.

- M11h: Atlas C 0.10 optional `--fast-shared-calls`, CFAST.C and C10
  isolated compiler kit; fixed native return-cycle budget, invalid ID
  regression and previous byte identity. System textbook 343 pages,
  C volume 24 pages/11 lessons; offline fallback renderer while
  Chromium IPC unavailable.

### DOS1f4b1-PHASE (2026-12-30)
- Combine native BASIC lifetime separation with explicit checked
  post-LOOKUP host candidate. Deny unknown lease, state, count or event;
  revoke host generation without modifying BASIC's reused index.
- Add actual host lifecycle, native synchronous RTL and exact paired
  regressions; no SDK, native file authority or physical release.

### DOS1f4b2a (2026-12-30)
- Add separate one-use host app-payload receipt tied to exact native
  READ, validation, copy, owner and presentation sequence. No ROM,
  native permission or production SDK change.
- Verify exact paired cycles, maximum wrap-copy, actual IRQ, owner
  lifecycle and semantic fault/mutant denials; update system book.

### DOS1f4b2b (2026-12-30)
- Add isolated explicit owner-bound native grant after verified app
  payload. Marker6 → native event11 protected reread → marker1/READY2
  status-last; private iterator/file operations owner- and mode-bound.
- Deny stale/forged grant, preserve pending HAL fail-stop, revoke on
  mode change/owner exit. Verify actual functional/RTL and mutant
  paths. No public ABI, persistence or physical release.

- ROMBANK9i: opt-in bank4 static cold message preparation, bounds and
  checked return; reclaim 267 common words. Paired RTL/functional
  performance ledger and prior owner/BASIC regressions, technical
  system-book addendum.

- DOS1f4b2c: exact trusted host witness for actual private native
  FILE and FETCH, no guest ROM change; same-sum counterexample,
  bounded fixtures and fault/lifecycle regression ledger.

- DOS2a: checked persistent host generation store/CLI, immutable
  prior images, retry/readback/blocked-sector/uncertain commit
  policy, actual restart and C media continuity fixtures.

- CODE1: exact native owner CRC attribution, isolated actual CPU
  CRC and integer hardware comparisons, Icarus and Cyclone-V
  mapped-cell regressions, explicit hardware/SW/HPS resource and
  FPU feasibility review; technical system-book addendum. No
  production ABI, ROM, SDK or bitstream change.

- CODE2a: isolated serial CRC endpoint with bounded optional
  native driver and exact software fallback/fault tests.

- CODE2b: optional CRC top decode and classic/IRQ/reset/RMW isolation,
  actual linked owner fixture and functional private host witness;
  exact paired timing and fault denial. Technical book addendum.

- AES1a: source-only native AtlasOS modal message lifecycle, generation-bound
  inactive frame installer and optional panel chrome. Shared native renderer,
  pointer and PRESENT exercised on OK/Cancel and returning to original app;
  exact tests, screenshot and textbook explanation. Default ABI unchanged.

- AES1b: native opt-in F2 help in linked shell, page5 and guarded local
  relocation, real renderer/ACK/pointer/key restore, private owner denial,
  logical RTL stage/abort and offline browser acceptance. Explicit PC test
  ZIP with exact hashes; no production SDK or FPGA release.

- ROMBANK9j: fixed desktop scene staging moved to checked instruction page6;
  common size reduced 24555 to 21960 words.
- AES1c: native desktop placeholder/missing/read error alert, verified app
  read before mode transition, native modal keyboard/pointer and pixel-exact
  restoration; common 22736 words, 1840 free. PC-only test package.
- Systembook: 364 pages /184 diagrams, actual native desktop screenshot.

- AES1d: direct native Editor/Writer/Calc launch and return in graphics,
  explicit Text mode menu only returns CLI; no Desktop Escape/X shortcut.
  Files/Terminal placeholder alerts and deeper malformed app failure modal.
- 24 native UI cases, actual Chromium, 5 runnable mutations and synchronous
  stage/F2 regressions. Systembook 367 pages /185 diagrams.

- BOOTMODE1 native ATLAS.CONF boot TEXT/DESKTOP, verified fallback and
  preference precedence; 22 native boots, 58 parser RTL cases, Chromium
  extracted ZIP, 3 mutations rejected; 369-page systembook/186 diagrams.

- ROMBANK9k: cold native boot setup/parser/notice moved to page6; 360 common
  words reclaimed, equivalent 22 boots, 105 synchronous RTL rows, actual
  offline Chromium and four mutations rejected; 371-page Systembuch.

- AES2a: native Window table, close/max/restore properties and titlebar
  icons in an isolated real native browser test. 1122 calls, 7 mutants,
  direct/extracted browser pixel checks, standalone preview. MenuBar
  and controlled shutdown design, 374-page Systembuch.

- AES2b: movable/resizable Window properties, programmable minima, native
  eight-direction drag, exact commit and cancel, 3296 native cases,
  12 runnable mutations, 52 browser states, standalone test ZIP including
  exact assembled guest listing; 376-page Systembuch.

- AES2c: protected dual-bank native Window snapshots and exact verified
  publication; 3296 actual calls, 699 commits, 3 mutations rejected,
  actual CPU/bank RTL and same 52 native browser states; 378-page book.

- AES2d: existing native Calc first fixed window and X, same checked
  client mapping for renderer and hit-test, F2/F1 restore. 4923
  synchronous CPU/IR2 record+hit cases; 5 executable mutants rejected,
  12 exact offline browser states direct/extracted, 380-page Systembuch.

- DOS2b trusted host staged AtlasFS file write reference, 4 MiB/8192
  chunks maximum actual transaction, duplicate concurrent COMMIT only
  once, readable failures and UNCERTAIN fence, old read owner pinned.
  16 groups,10 mutations rejected; prior generation and codec regression.

- DOS2c C11 host file RPC, verified exact admission/completion receipts,
  canonical frames, actual ARMv7 Cortex-A9 QEMU + real POSIX callback
  match, 15 groups and 15 compiling mutants.
- DOS2d distinct one-clock captured file-word transport, actual C/RTL
  and ARM C/RTL exchange into an immutable-generation store, 13,451
  strobes each and exact response/image hash, 14 RTL mutants, ID
  exhaustion, generic synchronous RAM proof. Physical mapping deferred.

### DOS2e–g (development candidate)
- Pure retired Hack CPU file-word MMIO wrapper and isolated native
  diagnostic, explicit FETCH/read latch and fenced uncertain outcomes.
- Trusted functional reference consuming exact DOS1f4b2c native grant
  and independent durable receipt, actual C/RTL bridge with runtime
  media retirement and old generation preservation.
- Native pre-ACK CRC32/echo validation, matched paired guest costs,
  corrupt actual committed reply denied without save replay.
- Add source spec, deterministic test ledger, Systembuch 389 pages.
- Production ABI, ARM daemon, physical MMIO/CDC and FAT32 remain open.

### DOS2h–j
- Add native AEJ1 durable epoch/intent/receipt journal and durable RPC adapter.
- Add native canonical AtlasFS POSIX generation provider, bounded fault policy,
  old-generation retention and actual process-crash recovery.
- Compare complete x86/ARMv7 C service and real RTL diagnostic transfers;
  reject 29 compiling fault mutations.
- Add source spec, exact test ledger and 393-page Systembuch.

### DOS2k
- Link alternate cold owner-publication profile to private bank5 native
  typed AFW1 serializer and AFR1 exact/semantic verifier.
- Actual single CPU/8-bank instruction-store + protected records +
  retired endpoint + native C store fixture; timer IRQ, wrong epoch,
  bounded local denials, corrupt real committed reply, exact recovery.
- Preserve existing linked instructions except far target relocation;
  reject seven compiling mutants. Add test ledger/cycle review and
  upgrade Systembuch to 396 pages.

### DOS2l
- Add isolated two-mode reflected CRC serial/parallel datapath and
  retired interface; link optional fixed native ROM driver and bounded
  safe fallback to exact DOS2k source-only bank5 profile.
- Compare seven real CPU/C-service profiles, identical 84 frames and
  final image; full-block retires -88.58%, serial/parallel same native time.
- Verify six targeted linked faults, 13 new compiling mutations and
  generic binary mapping/reset proofs. Record logic proxy and
  conditional time model; Systembuch399 pages/200 diagrams.

### DOS2m
- Add reusable host-only C file-service supervisor with independently
  bound durable ingress, coherent full capture/publication, status
  checks, out-of-band revoke, independent drain/read-only recovery.
- Verify direct real RTL/C and six byte-exact linked native CPU
  transactions; normal full-block CPU cost unchanged. Exercise actual
  pointer faults and owner/ACK loss; reject 11 compiling mutants.

- Extend Systembuch to 402 pages/202 diagrams.

### DOS2n
- Add relative AFSM HPS register and bundled dual-clock bridge
  with immutable accepted-edge snapshots and independent STOP.
- Add native C register adapter connected through real RTL to
  previous C supervisor and store; exact earlier file frames/images.
- Test three independent clock ratios and real persistence faults;
  reject nine compiling mutants, record generic area and modeled
  bridge time; prioritize full-frame bulk and asynchronous wait.

- Extend Systembuch to 405 pages/204 diagrams.

### DOS2o
- Add AFSB autonomous complete-frame bridge and phase-exclusive
  dual-clock packed RAM; preserve AFSM correctness reference.
- Extend C supervisor through explicit bulk adapter, link actual
  retired native frontend/unchanged CRC ROM to new CDC path.
- Measure 6.45..20.70× modeled bridge improvement; native
  delay and CRC faults retain independent durable recovery.

- Extend Systembuch to 408 pages/206 diagrams.

- DOS2p: opt-in banked native asynchronous wait experiment with protected
  pending/resume, real timer ISR and bounded modulo deadline; 11 linked
  CPU cases, 7 rejected compiling omissions and 2 baseline regressions.
  No public service or physical target qualification.

- DOS2q: opt-in real render-boundary dispatch, timer/IRQ-driven precise
  hold and wake, actual return without injected PC, bounded lost-timer
  recovery. New generic gate and 14 native CPU/AFSB/C case groups,
  unchanged prior normal wire/image. Experimental only.

- DOS2r: opt-in bank6 cold ATX3 loader with checked fixed shell return,
  85 common ROM words recovered; 1690 paired actual CPU loads, seven
  actual START events exact, 14 fault injections and 9 mutations.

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

- DOS2ao: Add same-admission whole-disk scope, repeated read-only
  sysfs/procfs checks and separate administrator-only one-shot normal
  unmount candidate. 43 fixture groups, 22 compiling mutants and seven
  exact cross-ISA results; no actual mount/unmount or physical USB.

- DOS2ap: Integrate isolated one-way administrator mount namespace
  with native exclusive release lease and one normal scoped unmount
  candidate. Actual C/native RTL tests include loss before syscall;
  physical HPS controller and board provider remain unqualified.

- DOS2aq: managed durable owner proposals and actual independent
  board-live validation before one-shot activation, with real native
  guest stream and corrupt-commit recovery tested. No ROM additions;
  physical board supervisor transport remains open.

- DOS2au: independent bounded 16-bit SHA-256 message stream candidate;
  fixed-slot buffer, exact-length and fail-closed protocol, measured
  cycles/primitive tradeoff, nonprivileged CPU-side benchmark. Production
  file, CPU and overlay transport unmodified.

- DOS2av: inspect actual Quartus 25.1 Qsys source, support verified shared
  reset topology and narrow vendor QIP inventory, private source-only
  Analysis & Synthesis kit. No physical or bitstream release.

- DOS2aw: Quartus SV2005-compatible localparam placement while retaining
  non-overridable derived widths. Reissued analysis-only R2 kit.

- DOS2ax: successful actual Quartus R2 Map, evidence gate and Fitter/
  TimeQuest-only kit, dual-clock RAM ownership stress.

### TimingFix R1
- First actual Quartus fitter successful; physical 50 MHz setup still failed.
- Removed RTC general division and registered exact ROM identity witness.
- Preserved ATO1/ATO2 protocol timing and verified wrong ROM cannot run.
- Added read-only targeted TimeQuest and refit evidence tools.
- System book 455 pages, 246 diagrams; verified old pages retained.

### DOS2ay
Isolated private HPS immutable capture and independent digest/readback
verification; existing FWR save, commit/recovery and guest ABI unchanged.

### TimingFix R2
R1 actual setup violation reduced by 3.146 ns, with 214 fewer ALMs.
R2 retains parallel identity equality groups with exact immediate
revocation, tested every owner bit. Fresh actual STA still required.

- AFSM TimingFix R3: isolate pure file write data from the memory-read
  ALU cone; preserve original CPU and timing/security contract.

- DOS2az: isolated native canonical text snapshot packer with scope,
  version and owner checks, bounded writes and atomic publication marker.

- TimingFix R4: split sector stage bitmap path from fetch/command decode
  after R3 actual timing report; retain generic transport semantics.

- DOS2ba: isolated linked native Writer-event snapshot proof; no active
  ROM or FPGA changes. Documented actual modal/staging lifetime conflict.

- DOS2bb: test-only cold read of committed native state bank, verified
  selector restoration and delayed read fault fail-stop. No event hook.

- DOS2bc: fixed native snapshot ingestion, SHA seal with checked source
  scrub/release and real C FWR synthetic-image roundtrip from actual
  native RTL words. No new production memory/API or FPGA changes.

- DOS2bd: compact exact identity check of actual copied SDK Writer
  image with cold native owner/phase/bank gate, no normal event changes.

- DOS2be: actual linked cold snapshot lifetime, native owner/version,
  bounded hold and verified scrub/release; live native model to C FWR
  synthetic-volume flow plus real synchronous CPU/bank RTL lease tests.

- DOS2bf: private ADC1/ADR1 fixed mailbox capture protocol, strict
  delivered-release gating, optional C supervisor routing isolated from
  durable FWR, actual RTL mailbox and synthetic volume regression.

- DOS2bg/bh: actual native private capture frames, exact independent
  retired-PC witness, verified scrub and drain-before-delivery.
- DOS2bi: coherent source-only witness CDC with independently checked
  host/CPU association, nonce, role and withdrawal/reset tests.

- R4 reviewed actual Fit, near 50 MHz; R5 placement-only Seed 2.
- DOS2bj: private relative HPS witness window, strict C provider and
  actual linked model/real RTL/ADW1/CDC/C durable synthetic write proof.

- DOS2bk/bl: actual CPU/retirement/guest frontend plus live ADW1/C
  witness composition, CRC and withdrawn-witness fail-stop regression.
- Actual R5 nonnegative reported timing; CDC raw reset fanout finding;
  R6 board-only reset qualification candidate.
- DOS2bm: one-shot trusted destination save, journal-bound durable C
  receipt and explicit uncertain outcome; real native CPU RTL source
  to synthetic durable regular-image readback.

- R7 actual 50 MHz fit and CDC evidence verified; diagnosed ignored
  synchronizer targets. R8 corrects literal QSF syntax only, preserves
  all RTL/SDC/pins/clocks/seed, and includes integrated fresh fit/CDC.

- DOS2bn: trusted preselected destination, exact version/grant/prior,
  monotonic request ID, read-only terminal result and drained ack;
  legacy route unchanged unless opt-in, no guest AFW bypass.

- Actual R8: all seven intended synchronizers explicitly recognized;
  50 MHz timing improves to +0.585 ns setup, hold +0.076 ns. Physical
  HPS peripheral and driver acceptance remains separate.

- DOS2bo: managed document jobs use actual separate AFGE grant and
  AFSB transport; retain durable journal on ambiguous grant STOP,
  preserve original outcome through read-only recovery and joint drain.
- R8 hard peripheral pin inventory: 41 independent exact manual matches.
- Plan explicit version-pinned web/offline teaching simulator release.

- DOS2bp: source-only managed ADW1 lifetime and nonce preservation;
  actual relative RTL/CDC across three leases without hardware reset.
- R8 actual Qsys 133-file manifest and vendor HPS pinmux/clock/reset
  configuration review, no new constraints or physical permission.

- DOS2bq: opt-in WNS1 AFSB metadata SNAP, managed ADW1 witness
  ownership across grants, pinned joint-drain guard before journal
  release/reconciliation. Source-only, not R8-qualified.

- DOS2br: actual linked CPU/retired document scope and authenticated
  three-window managed save test; pre-withdrawal exact idle gate
  avoids false normal recovery while maintaining joint final drain.

- DOS2bs: acknowledged coherent HPS-local context and synchronized
  AFGE liveness replace CPU-domain fixture sampling. Proposed ADW1
  relative aperture read-only audited; not mapped.

- DOS2bt: reusable document-only source component and synchronized
  ADW1 CPU drain, real native test integration and separate proposed
  ADW1 Qsys source derivation. No actual board map or generated fit.

- DOS2bu: source-only document route of actual system top,
  mutually exclusive with default legacy profile; route/denial
  tests and full legacy regression passed.

- DOS2bv: hardware Writer-code lock and local RAM filter, sticky
  authority revocation on attempted write; actual top and native
  regression.

## 2026-12-31 · DOS2cg3b
- Kernel-eigener Boot-Anker, nicht wiederverwendbare Reset-Ereignisse,
  einmalige exklusive Bindung und dauerhafte Sperre bei Zeugnisverlust.
- Separate Abnahme der alten Transaktion vor Freigabe des Providers;
  Kernel-Modulbau absichtlich ohne aktivierbaren Claim.
- 743 C-Prüfungen, 26 kompilierte Fehler erkannt; geschützter C-Pfad,
  echter simulierter CPU/ATB2/AFSM und Dateiservice ohne Gast-Zyklus-
  Regression. Generische ARM-/x86-Objekt-/Modul-Builds; keine Hardware.

## 2026-12-31 · DOS2cg3c1
- Exklusiver Cyclone-V-FPGA-Manager im selben Kernel-Worker; genau ein
  vollständiger, privat gepufferter SHA-256-geprüfter RBF-Datenstrom.
- Reset/Isolation/Drain unmittelbar vor und nach Ladeeffekt geprüft;
  keine IMAGE-Attestierung aus dem rohen Board-Zeugnis.
- 253 Image-Prüfungen/20 Mutanten, 780 Lifecycle-Prüfungen/28 Mutanten.
  ARM-/x86-API-Objekte und inaktive Modul-Builds; keine Board-Zugriffe.

## 2026-12-31 · DOS2cg3c2a
- Read-only Bridge-Topologie-Review auf vorhandenen Bootdaten:
  FPGA→SDRAM im bisherigen Diagnoseprofil deaktiviert. Exakte
  DT-Rollen, Status, Elternstatus und Mehrdeutigkeit geprüft.
- 17 Topologie- und 9 Archiv-Fixtures; Upstream-Reset- und
  Teilmasken-Semantik dokumentiert, keine Board-Operation.

## 2026-12-31 · DOS2cg3c2b–d
- Offizielle 5.15.1-Kernelquelle gepinnt; separater geschützter
  ARM-Zielkernel mit echtem FPGA-Manager und präzisen Bridge-Abfragen
  als vollständiges vmlinux/zImage gelinkt, 7.118.072 Bytes.
- 49.175 Registerbeobachtungsprüfungen, 19 ausgeführte Mutanten;
  104 Konfigurations-/Staging- und 8 Zielpatch-Prüfgruppen.
- Tatsächlich kompilierter Device Tree: vier Bridge-Treiber, keine
  automatische Traffic-Aktion, 128 MiB no-map, DDR-Owner deaktiviert;
  vollständiger Vergleich und 14 fehlerhafte DTBs abgewiesen.
- Kein Bootimage/Flash, keine vorgetäuschte Hardware- oder Zugriffsgenehmigung.

## 2026-12-31 · DOS2cg3c2e1
- Separater FPGA-Lebenszeitwächter mit asynchronem, klebendem
  Reset-/Verluststatus nach gemeinsam beobachtetem Reset und Release.
- 30 RTL-Prüfungen/10 ausführbare Mutationen; initiale generische
  Latch-Inferenz behoben, 3 asynchrone Preset-FFs, 53 Zellen,
  keine Latches/Comb-SCCs. Noch keine Board-Anbindung/Fit.

- DOS2cg3c2e0: strict actual generated document Qsys reset and F2SDRAM
  handoff review; 26 manipulated inputs rejected; no hardware approval.

- DOS2cg3c2f0: official pinned U-Boot SPL source audit verifies the
  default early bridge/SDRAM release and mutable FPGA-load blockers.

- DOS2cg3c2f1: separate ARM SPL/U-Boot isolation-only source and actual
  linked build evidence; no OS boot, program operation or media changes.

- DOS2cg3c2e2: AFSM v4 opt-in actual reset/ROM continuity integration;
  pinned and intentionally wrong full native ROM RTL checks pass.

- DOS2cg3c2e3a: checked private v4 arm policy, C/RTL handshake and
  actual ARM target object; no new user register or provider.

- Actual Document v4 R2 vendor Map retention/Fitter pass, all pins match;
  −0.692 ns worst sys_clk setup remains open. Record exact reviewed
  evidence and prepare targeted paths rather than changing constraints.

## 2027-01-01 · Document v4 R3
- Independently verify R2 targeted timing evidence with exact metadata-only QSF allowance; identify critical live-read paths and record absent HPS BSP/handoff.
- Opt-in native protected-file read stability register boundary with live retirement comparison; package R3 combined vendor compilation without modifying pins/Qsys/SDC. Native RTL and Writer workload pass; physical timing pending.
- Pin exact R3 preliminary HPS/EMIF source and four sequencer hashes; compare final XML and sequencer evidence without executing vendor data. Actual final handoff remains unverified.
- Record actual R3 timing regression and issue exact R2 placement-only seed-2 R4 experiment. Extend actual evidence review and targeted timing collection to R3/R4; strict known QSF metadata variant without arbitrary source changes.
- Cross-ISA verified actual durable external-file create/replace APIs with QEMU Cortex-A9 and x86 exact record/content comparison and syscall fault injection.
- Record actual R4 seed-2 fit improvement and sole remaining hot setup violation; targeted timing collection prepared, not hardware acceptance.
- Record R4 actual targeted critical-path and UCP inventory. Issue R5 placement-only experiment; prepare R6 exact board-only raw KEY0 qualification with sticky continuity composition tests.
- Verify exact official CV25 converter source and private Python 2 interpreter package pins; help/version smoke only, no vendor source redistribution or boot construction.

### 2027-01-01 — DOS2aj2s–x
- Pinned read-only ARM FAT32 checker package, target ABI audit, bounded detached root reads/catalog and full snapshot.
- Native durable AtlasFS snapshot import from actual synthetic FAT32 (4 MiB, 8,194 frames, independent SHA/image oracle); entropy-before-BEGIN and no commit replay.
- Explicit read-only ARM CLI list and capture digest, 5,114 DIR mask comparisons and five system CLI cases. No new firmware programming file or physical release.

### 2027-01-01 — AFSM5 linked kernel
- Verify full separate ARM Kbuild, exact source/config/rootfs delta and link symbols.
- Extend continuity oracle to AFSM5 and reject cross-profile/unsupported profile defects; no operational kernel or target release.
- Add independent exact-45-MHz AFSM5 fit-only evidence review and synthetic regression, preserve legacy 50 MHz review.
- Extend direct RTL ROM test to type DESKTOP after VERSION, identify uninitialized guard state and evaluate independently pinned cold-clear experiment, no release-pinned change.
- Add actual 45-MHz blitter/shared guarded DDR full-fill clock budget with four independent synthetic read-load cases and exact ordered write oracle.
- Test isolated experimental cold-clear pin with full actual typed loader/boot and host PC/ARM CLI/witness rejection; preserve all production profile pins. Extend real desktop test wall-time/diagnostics.
- Add exact cold-clear experimental evidence gate, fixed historical base pin and actual partial source-only snapshot.
- Optimize only sparse synthetic DDR fixture metadata with cycle-identical differential and full-fill regression; add complete native raster capture and strict file-backed full-frame evidence gate.
- Add exact old/new native functional scene reference, compact RGB332 vector and independent 720p raster oracle; require actual full-frame pixel equality in cold-clear evidence gate.
- Source-only protected Document desktop menu prototype: actual native pointer/keyboard exit action and exact new scene, protected staging/Writer regression. Default physical ROM unchanged.
- Verified two independent randomized RTL seeds per exact 720p candidate, native typed mouse/keyboard menu dismissal and explicit TEXT write. Added reproducible Verilator two-state fixture separate from four-state pin review; isolated protected Terminal messagebox/restore experiment with native functional pixel and ownership regression.
- Recovered 1,297 protected common ROM words by checked GUI renderer relocation; all selector/pixel and modal/Writer functional regressions pass. Explicit experimental source-only profile.

### 2027-01-01 — native GUI and full four-state baseline
- Verified actual 720p Terminal open/close and true native cold-mounted Editor over real HPS sector RTL; preserve graphics mode, exact frame restoration, native owner revoke. Protected direct launch and per-app error modal source-only, F1 shared document.
- Measure actual native Writer full render and independent bounded append/backspace damage, then 593 isolated RTL masked-word operations. Document ROM and RAM allocation constraints rather than reusing live protected file scratch.
- Completed strict four-state exact baseline raster/typed loader evidence review for cold RAM-clear source pin rebind. Still no physical vendor/board release.
- Rebind exact corrected native 45-MHz cold-clear source pin only after strict four-state gate. Actual typed loader new accepted/old rejected independently, PC/ARM host/witness and source-kit regressions pass. Qsys/PLL inputs unchanged, no physical release.
- Sealed exact boot image and independent sealed readback, strict read-only sector policy, sticky typed guard with independent provider fence and PC/ARM actual RTL regression. Audit existing legacy sector subwindow proposal without changing current QMR or allowing raw physical mapping.
- 2027-01-01: compose immutable read-only boot media into a single local lifetime; sticky fault/stop, no rearm/retry, exact ARM/RTL 27-sector test and four negative variants. No hardware source or pin change.
- 2027-01-01: Writer receipt-bank non-overlap/trace audit and ordinary bank access proof; compact canonical three-word candidate operation encoding, no assigned bank or production ROM change.
- 2027-01-01: shared native GUI read-only disk RTL tests for all three apps and actual Writer key/full raster baseline; generalized experimental four-state test entry, no production changes.
- 2027-01-01: capture-only Writer receipt lifecycle source reference and fault tests; no production native capture or repair authorization.
- 2027-01-01: isolated native three-word damage decoder, actual RTL decoder and composition with existing masked-word helper; exact ledger, no production ROM changes.
- 2027-01-01: isolated native capture-only receipt store and actual synchronous RTL delayed-bank/fault tests; no physical allocation or production pin change.
- 2027-01-01: isolated native font capture and compare-only with exact source/target data and actual RTL failure tests. No production pin or allocation.

## 2027-01-01 · Isolated native Writer glyph and row planning
- Validate and normalize actual AFN1 glyph-row input, derive one-to-three-cell changed RGB332 word masks; 3982 independent four-state CPU cases, eight defect mutations rejected; functional handoff generates all 593 previously verified operations. Test-only helpers, no production ROM or board changes.

## 2027-01-01 · Native Writer row geometry
- Bound exact 854×480 logical pixel positions into 18-bit packed-word addresses, verify 9898 functional and actual four-state CPU cases; all 593 reference operations still exact with native geometry. No production ROM or board change.

## 2027-01-01 · Native Writer row packet composition
- Actual Hack calls compose validated logical row address and normalized pixel masks into canonical packed operation records. 285 four-state RTL cases, all 593 reference operations exact, fail-closed late invalid-mask test. No production ROM or board change.

## 2027-01-01 · Writer candidate temporary scratch audit
- Exact native GUI functional trace demonstrates 512 staging words unused during four successful draw scopes; simulated poison/scrub preserves all reference frames. Other phases use range, so no permanent allocation or native integration.

## 2027-01-01 · Writer opt-in linked helper overlay
- Exact GUI candidate appends the nine relocated helpers to page4 with original code and gates unchanged. 285 actual linked four-state pack cases and 3193 functional glyph cases; ordinary original GUI lifecycle and frames unchanged. No active entry or release pin.

## 2027-01-01 · Read-only exact Writer render identity candidate
- Genuine GUI_OK launches distinct read-only proof of all 1480 Writer codeword positions, no document-save operation, transient state cleared. Four actual reference GUI frames verified; wrong image/pending doc denied and other apps bypass. Previous source-only helper profile unchanged. No physical release or persistent identity grant.

## 2027-01-01 · Native Writer frame extractor and real timer IRQ test
- Exact observed Writer shape, read-only protected active frame bank, 301 functional/300 synchronous RTL cases and four native defect mutations; actual early/late bank faults fail-stop. Two real timer interrupts during protected reads preserve precise text/carry/selector. No active production call or board change.

## 2027-01-01 · Live read-only narrow Writer view capture candidate
- Actual GUI_OK protected proof now reads and validates real Writer frame, securely scrubs temporary result and restores both selectors, with exact full-frame rendering and malformed/multiline fallback. No receipt storage, acceleration, new release pin or physical changes.

## 2027-01-01 · Integrated actual Writer read-only frame gate RTL
- Full exact eight-page instruction image readback, seven linked real CPU/overlay/IRQ/bank cases (409947 checks), genuine timer interrupts and both early/late response failstops. No persistent receipt or board release.

## 2027-01-01 · Writer font switching and candidate transient ownership evidence
- Native functional font changes for all three pinned resources, exact protected bank and raster. Candidate inactive queue marker untouched across bounded Writer flow, fixture poison/restore and pre-revoke invalidation observed. Separate optional all-font AtlasFS reference disk; no global allocation. Actual four-state experimental Writer opening and full 720p frame independently pixel-exact; closing path still under test.

## 2027-01-01 · Proposed 16-word receipt lifecycle reference
- Canonical owner/epoch/generation/valid/pending/font marker model with pre-write invalidation, verified commit and abort, 1437 checks. Source-only design, no native allocation or surface grant.

## 2027-01-01 · Native receipt marker validator and transitions
- 1393 actual validator cases and 1169 actual transition cases; eight injected native defects rejected. Canonical and fail-closed output with unmodified input, no real allocation or external storage grant.

## 2027-01-01 · Native marker Drop/Rebind and opt-in overlay
- Distinguish uncaptured confirmed Present/font transition from failed draw; retain generation, invalidate both receipts. 1797 verified native transitions and genuine linked page2 RTL, unchanged prior GUI source semantics. No active entry, storage allocation or board release.

## 2027-01-01 · Live native Writer marker lifecycle (no receipt validity)
- Actual pre-draw prepare and post-read-only proof Begin/Rebind, three font switches/F1/close, pre-launch stale marker discarded. Local phase state only, all validity bits zero, no Bank222 write or released image.

- Writer: vollständiger 720p-Vierzustands-Lifecycle mit drei pixelidentischen Frames, 18 read-only Sektoren; 15 isolierte native Speichertests unter Timer-IRQ (593.777 Prüfungen), opt-in synthetisches Capture mit explizitem Fixture, ohne Gültigkeitsfreigabe und ohne geänderte Produktions-Pins.

- Writer: explizite synthetische Generationen-Commit-/Font-Compare-Kette im tatsächlichen gelinkten ROM; 6 Vierzustands-Gate-Fälle mit vollständigem ROM-Readback und 1.305.475 Prüfungen, ohne produktive Speicherfreigabe. Alter Renderer bleibt unverändert.

- Writer: isolierter nativer read-only Receipt-Paarprüfer mit exaktem Owner/Epoch/Generation/Text und realer Vierzustands-IRQ/Bankfenster-Prüfung; 50 RTL-Fälle, 123.320 Assertions.

- Writer: expliziter synthetischer PRE-Paarleser mit kanonischer Markerprüfung, konservativer Invalidierung und vollständiger Scratch-Reinigung; fünf gelinkte Vierzustands-Gate-Fälle mit 348.756 Checks. Normaler Vollbildrenderer unverändert.

- Writer: aktueller vollständiger Code-/Font-/Receipt-Beweis vor Draw, fünf gelinkte Vierzustands-Gate-Fälle und 901.132 Checks; kein echter schneller Draw oder physischer Speicherzugriff.

- Writer: tatsächlich beschleunigter nativer Append-Tail über vorhandenen Blitter (synthetisches opt-in), 2,75× weniger Retirements beim qualifizierten dritten Tastendruck, 26 native Tasten über drei Fonts, 1.648.141 echte Vierzustands-Blitter-Gatechecks. Generationen-/Fehler-Fallback, keine physische Speicherfreigabe.

- Experimenteller hardwareseitiger DDR-Schutzbereich für Writer (keine Produktionsverdrahtung): überprüfte registrierte Arbiter-CHECK-Regel mit fünf Mastern, 42.994 Vierzustandschecks, keine zusätzliche CHECK-Stufe.

- Writer: vollständiger 720p/HID/HPS-DDR-RTL-A/B-Vergleich identisches ROM und Disk, 12 exakte Frames. Dritter Key 272,575 → 55,909 ms modelliert (4,875×); echte Boardfreigabe weiterhin offen.

- 2027-01-01: Document45 R8 internal timing baseline frozen; exact HPS handoff and QTS, isolated HPS boot diagnostic, strict descriptor and ordered bridge source gate. Physical deployment distinct and still open.

- R8: geordnete, rückrollbare Registerfenster-Lease mit genau fünf QMR3-Aperturen; ARM-Kernelobjekt kompiliert, kein physischer Aufrufer.

- R8 physical SPL reaches UART; add R2 marker-only preloader diagnosis, preserve all other image bytes.

- R8 R2 physical DDR-init return observed; R3 adds bounded UART-only handoff instrumentation and exact SRAM-to-DDR transition markers.

- R8 R3 physical result: exact 1 GiB DDR, stack relocation and board_init_r reach, stall in `spl_init`; R4 adds raw FDT/DM trace and return values.

- R8 R5 corrects GCC14 empty linker-generated driver-info list in SPL and main U-Boot; first successful real isolated pinned Linux boot observed.

- Add explicitly opt-in post-boot read-only kernel bridge observer; default builds remain inert.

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

- Classic offline original .hack package builder and exhaustive
  encoding validation; use its payload in the real CPU RTL test.

- Linked and physically verified isolated R10 reset preflight
  with final SDMMC shutdown, kernel read-only reset witness
  and existing R9 GP probe. No LW effect caller.

- OfficeLinkRTL/AOW2: exact full protected ROM overlay load/readback,
  native cold SAVE and precise timer IRQ, typed C coherent witness,
  relative dual-clock window and managed nonce lifetime tests.

2027-01-02 ADPH1 (source-only): normal GUI F6/F7 → guarded catalog HPS →
native CPU capture/GUI parser and functional selection/restore; verified
real C/RTL and QEMU paths. No physical bitstream or file grant.

2027-01-02 ADR2 (source-only): actual CPU/C/CDC dialog lifetime repeats
without global reset or nonce recycling. Exact close-context read
exception at two protected-ROM retirements, followed by ordered scrub.
Unchanged ADPH1 image; no new physical map, grant or programming.

2027-01-02 AOR1: exact independent native result CDC and relative C
query, closed/drained then trusted ACK; three profiles and continuous
nonces without reset verified. No new ROM words or file/board effect.

2027-01-02 AOD1 source-only: exact combined-ROM cold OPEN receiver
revalidated, separately pinned AOW3 C witness, guarded proposal to
existing OPEN job; negative/replay/uncertainty checks. No physical
access or file writes.

2027-01-02 AOD2 source-only: native Office selection through real
guarded OPEN to same CPU, exact state/frame and redraw, under explicit
cold-entry/grant test fixture. Production handoff and SAVE remain open.

2027-01-02 AOL1 source-only: protected one-shot ordinary scheduler
entry, tested real exact ROM branch from KEY_POLL. Separate production
offer crossing and native grant integration pending.

2027-01-02 AON1 source-only: exact native scheduler OPEN, dedicated
typed actor proof and fixed C pin, same CPU actual C/AFSB/AOW3 import
with pixel-exact output. No legacy grant RAM or cold PC fixture.
Trusted host offer transport and production board binding pending.

2027-01-02 AOF1 source-only: exact atomic C-selected job offer over
real CDC to scheduler, three complete actual native reads plus
wrong-owner denial without AFSB. Production HPS map pending.
