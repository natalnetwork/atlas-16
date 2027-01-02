# Atlas-16 — Entwicklungsroadmap
Stand 2026-12-25. Autorisierter Auftrag: Doc/ATLAS_MISSION.md.
Abnahme pro Meilenstein: Spezifikation, Implementierung, reproduzierbare Tests,
lokaler Commit; Simulation, Synthese und Hardware-Abnahme getrennt ausweisen.

| Meilenstein | Abnahme | Stand |
|---|---|---|
| M0 | Geprüfter Ausgangscommit, Werkzeugliste, Host-Smoke, Blocker und lokale Roadmap | Ausgangsstand erfasst; vollständige FPGA-Toolchain offen |
| M1 | Original-Hack CPU/ROM/RAM/Screen/KBD, Instruktions- und Referenzvergleich, Moduswahl nur beim Reset | M1a–h logisches M1-Gate PASS (Host und RTL); Qsys-/CDC-/Vendor-/Synthese-/Board-/Originalprogramm-Abnahme offen |
| M2 | verifizierter externer SDRAM-Modulaufbau, Controller, Bankfenster, Arbiter, DMA; Speicher-/Refresh-/Backpressure-Tests | M2a Map, M2b Bankadapter, M2c CPU-Hold/Retirement, M2d1 CPU–Bank-Bridge, M2d2 Topintegration mit Fehler-Responder logisch PASS; M2e1 Mehrmaster-Arbiter isoliert logisch PASS; M2e2 logisches Speichermodell mit konkurrierendem Master PASS; M2f1 DMA-Wortbridge isoliert PASS; M2f2 gemeinsamer Top-Bus und M2f3/M3a Blitter FILL/COPY/STAMP mit odd pixel logisch PASS; weitere Geräte/physisches Modul offen |
| M3 | kompatibles 512×256-Video, 256 Farben, Sprites, Blitter, Double Buffering; 640×480 nur nach Bandbreite/Timing | M3a Blitter-Pixel-RMW, M3b getaggter Scanout, M3c Frame-Commit und M3d2 Line-Pool/Renderer, M3e1/M3e2 Prefetch, M3e3 Video-End-to-End, M3e4 Top-Master, M3e5 Stale-Skip und M3e6 Burst-Arbiter und M3e7 Burst-Prefetch und M3e8 8bpp-Burst-Lastmodell missfrei, M3e9 Top Q16 logisch PASS, M3e10 separates Board-Diagnoseprojekt RTL PASS; physische Last-Deadline offen; Sprites/physische CDC offen |
| M4 | PSG/PCM, Peripherie (Timer, RTC, UART, SPI, SD, HPS-Eingabe); optional OPL3/MIDI nach Machbarkeit und Lizenz | M4b1 PSG/4 PCM/MIDI RX/Audio-IRQ/DMA logisch PASS, HDMI-I2S-Transport simuliert; physische PLL/I2C, restliche Peripherie offen |
| M4a | Hack+ maskierbarer Interrupt-Controller, präziser CPU-Kontext Entry/Return, VBlank/Blitter, Timer, Sound/I/O nach Geräteabnahme; Classic unverändert | M4a1–3 Controller/CPU/MMIO/Timer/VBlank/Blitter logisch PASS; Audio/I/O und physische Abnahme offen; siehe Doc/HACK_PLUS_IRQ_PLAN.md |
| M5 | Boot, ABI, HAL, Kernel auf Hack+; HPS nur Helfer; IRQ-ABI Voraussetzung | M5a Kaltstart, M5b Tastatur-/Timer-HAL, M5c sektorweises Lesen simulativ PASS; Dateisystem/Kernel offen (Software/os/README.md) |
| M6 | CLI, Dateisystem, Programme, Ereignisse | M6a–M6c3b lesende native CLI logisch PASS; funktionaler OS-Runtime 0.2 mit echter Gast-ROM PASS; M6p1/M6p2 ATX1-Interpreter CPU-RTL PASS; M6p3 RUN-Shell und Runtime 0.3 funktional PASS, Schreiben offen (Doc/ATLAS_CLI_PLAN.md) |
| M6n | Priorität: NE2000-kompatibles FPGA-Ethernet und native AtlasOS-Entwicklerkonsole; Assembler/Disassembler, native Netzwerkprotokolle, HPS-SSH/TLS; Classic unverändert | M6n1a Probe-/Remote-DMA-Referenz PASS; RX/TX, RTL und HPS-Frame-Backend offen; vor GUI/BASIC/Writer |
| M7 | Graphics Library, Window Manager, Window Toolkit, Desktop | M7a1 RGB332/Clipping-Referenzmodell PASS; native Grafikprimitiven, Present und GUI offen |
| M8 | eigener Atlas BASIC Interpreter/VM, IDE; dokumentierter GFA-kompatibler Teilumfang | offen |
| M9 | Systemprogramme, Diagnose, Beispielsoftware | offen |
| M9a | Atlas Writer gemeinsame Textengine und Codeeditor | offen |
| M9b | Writer WYSIWYG, Seitenlayout, native Dokumente, PDF | offen |
| M9c | Drucksystem HPS/CUPS, USB und IPP; HPS/FPGA ABI | offen |
| M9d | Font-API, freie Fonts/Lizenzen, Bitmapkonvertierung, UTF-8, Font Manager, Writer-/Desktop-Integration, konsistente Metriken | offen |
| M10 | reproduzierbare Gesamtsynthese, reale DE10-Nano Hardware-Abnahme inklusive Druck und Release 1.0 | offen |
| M11 | optional Atlas C89/C90 nach Kernrelease | offen |

Nächste kleine Aufgabe: M3f Sprite-Framecache/DMA und Compositing, danach endgültige Mehrmaster-Lastdiagnose. M4b1 PCM/Audio-DMA/IRQ und VGA+PCM-Kommandolast logisch PASS; physische HDMI-Audio-Transport-Gates offen. M4a1–3 Controller/CPU/MMIO/Timer/VBlank/Blitter logisch PASS. M3e18 XSD-Backend optional im echten Hack+-Top logisch PASS, Default-unavailable und Classic isoliert; M3e17 RAM-Diagnose verfügbar, physische JP1-, Fitter-/Timing- und Farb-Last-Abnahme offen. GPIO0-Audio darf nicht mit SDRAM-Pins kollidieren; parallel ist der eigenständige M3e10-Quellstand für einen Quartus-Build verfügbar. Danach Sprites und M4/M4a; M3b Scanout und M3c Frame-Commit logisch verifiziert. M1-Hardwarefreigabe bleibt gesondertes Gate; Stage-A-KBD-Conduit benötigt neue Qsys-Generierung, MLAB-Ressourcen/Timing und Gesamtsynthese separat.

Release 1.0 friert die vollständige vorgesehene Hack+-Hardware ein (CPU/Classic-Kompatibilität, 128 MiB SDRAM, Grafik einschließlich Blitter/Sprites/Double Buffering, Sound, Interrupts, I/O). Alle physischen Hardware-Gates müssen bestanden sein; M11 C89/C90 folgt optional nach 1.0 und ist kein Hardware-Gate.

M4a1 isolierter IRQ-Controller logisch PASS. Vorgeschlagene MMIO-
Adresse 0x6470–647F ist reserviert; M4a2 CPU-Kontext und canonical
MMIO-Integration folgen vor Kernel-ABI.

M4a2 präziser CPU-IRQ-Kontext isoliert logisch PASS. M4a3
kanonische IRQ-MMIO-Allokation, controller/CPU und Timer-/VBlank-/
Blitter-Ereignisse in Hack+-Top verbinden, echtes ISR-Programm.

M3f1 Sprite-Compositor isoliert PASS. M3f2 Snapshot und
Q16-Tileburst-Loader für Frame-stabilen Cache, danach Bank-
CDC, Scanout und 5-Master-Lasttest.

M3f2 system-domain Frame-Snapshot/Tiles Loader logisch PASS.
M3f3 zwei Bank-FIFOs für Cache-Besitz/CDC und synchroner
Lookahead-Pixelread, danach vollständiger Sprite-Pipeline-Top.

M3f3 Sprite-Cache + Frame-Pipeline logisch PASS. M3f4 Integration
in echten Top und VGA+PCM+Sprite shared-XSD-command load.

M3f4 actual Top + 256-Farben/16-Sprite/4-PCM/2-Contender-XSD-Test
logisch PASS. Nächstes: physische Video-/XSD-Diagnose und M4b2
HDMI-Audio-Clock/Boardtransport, danach restliche Peripherie.

M4b2a qualified digital HDMI audio link PASS; M4b2b actual PLL
IP and audio-enabled transmitter diagnostic separate from HF2.

M3e10-HF3 real related-clock hold analysis complete; optical
board test awaits physical HF3 TimeQuest/Pin review, not merely RTL pass.

HF3 real Quartus timing and pin PASS. First temporary diagnostic
SOF JTAG test pending actual monitor/LED observation, then XSD RAM.

M4b2b1 audio profile/core PASS; next isolated full AV board wrapper
with generated PLL interface and actual hardware build gate.

M4b2b2 separate AV board wrapper / logical AV output PASS; actual
PLL generation, audio SCLK timing and sink test require Quartus.

M4c1 UART TX/RX and IRQ6 actual Hack+ top logical PASS; physical
UART/GPIO validation open. Next RTC/time contract and storage transport.

M4c2 RTC Gregorian calendar/HPS date-time atomic update logically PASS;
next storage transport/SD approach; real HPS bridge and board pending.

M3e10-HF3 actual video diagnostic on DE10-Nano PASS (user monitor/LED
confirmation including synthetic contention). Physical XSD25 RAM test
is next; full Hack+ FPGA integration remains separately gated.

M4c3a isolated HPS sector ownership transport PASS; M4c3b CPU/HPS
MMIO integration, M4c3c regular-image host service; no physical SD yet.

M4c3b HPS/CPU MMIO indexed transport logically integrated. M4c3c1
regular-image media API passes host tests, M4c3c2 host transaction
state machine and MMIO integration next. Physical HPS bridge remains
a separate test gate. R2 standalone RAM fit/timing PASS; physical LED
diagnostic is pending.
M4c3c2 ordered host-service core with media backend passes mock-bus
fixtures. Next M4c3c3 end-to-end RTL/host co-simulation, real bridge
mapping, explicit launch and target ARM build.
M3e17d full target 128-MiB scan and independent HDMI result
diagnostic available; actual Quartus fit/HDMI/SDRAM mismatch report
required before a controller correction or full-top hardware release.
M4c3d1 extended HPS Avalon agent and proposed checked source map
complete logically; next generated-system metadata validation and
full top wrapper after available Quartus/HPS prerequisites.

M3e17f repeat report audit available; require exact 25 MHz project
and positive full fit/timing before loading, then actual RAM scan.

M3h1 add optional HPS DDR3 profile without changing Atlas memory map
or deleting XSD. Next: reserved-window provisioning/reset/quiesce
contract, source-only extended HPS Qsys derivative, actual generated
metadata review and full bus/load simulation prior to board test.

M3h2a candidate reserved-memory DT metadata review PASS; next actual
boot ownership/provisioning and hardware quiesce/reset gate, new Qsys.

M3h2b protected capability and quiescence primitive passes actual
backend simulation; next generated-system source derivation and full
client reset sequencer, followed by physical ready/reservation checks.

M3h2c separate Qsys source, protected F2SDRAM route only. Require
actual generation and output validation; full system reset coordinator
and DDR request path integration can proceed in simulation.

M3h2d generated metadata review gate tested synthetically; actual
Qsys generator output must pass before any board wrapper is signed off.

M3h3a actual Atlas top opt-in guarded DDR path simulated. Next full
frame/audio/sprite loaded throughput simulation; generated board wrapper,
boot reservation, physical DDR test and HPS bridge readiness still open.

M3h3b full simulated mixed-master frame/PCM/sprite load miss-free at
synthetic DDR profile 4+jitter. Actual generated system and physical
DDR Linux-load measurements remain gating steps.

M3h3c real Qsys generation and protected metadata PASS; actual board
wrapper/pin timing, HPS boot and reserved physical window next.

M3h4a independent DDR diagnostic fit-only package prepared from actual
Qsys. Next actual Quartus fit/bank/timing audit; safe HPS boot and
reservation evidence and explicit ARM/readback/START required before
physical destructive scan. No external XSD needed.

M3h4b ordered host API logically proven. Actual HPS boot evidence,
reserved DT region and privileged verified bus binding still required.

M3h4e: diagnostic fit and numeric PVT timing review complete; next
HPS boot/ownership evidence, then guarded physical DDR scan.
M3h5a: protected full-board source/boot hold elaborated; full board QSF,
peripheral pin constraints, independent full fit and physical testing
only after diagnostic gate.

M3h4k: RBF compression conversion and image-specific runner hardened;
new cold boot evidence, read-only identity and physical scan pending.
M3h4l: physical dedicated HPS DDR scan PASS (four patterns, 0 errors).
M3h5e: full native ROM boot tool source and logical tests PASS; actual full fit pending.


## M6n — vorgezogene Netzwerkfunktionen
Netzwerkzugang ist ein Kernziel vor der weiteren Desktopentwicklung.
Der zeitgerechte NE2000/DP8390 wird als FPGA-NIC mit 16 KiB
Paket-SRAM, Register-/Remote-DMA-Schnittstelle und IRQ nachgebildet.
Der vorhandene HPS-Ethernet-Controller überträgt die Frames;
keine zusätzliche PHY-/ISA-/Token-Ring-Hardware. AtlasOS, Treiber,
Netzwerkprotokolle, Terminal und Anwendungen bleiben native
Hack+-Programme. HPS-Socket/TLS/SSH-Helfer sind ergänzend möglich.

- M6n1a: NE2000-Probe, PROM, Register und Remote-DMA-Referenz PASS
  (Spec/atlas_ne2000_v1.md). M6n1b RX-/TX-Ringmodell PASS (offline), M6n1c1
  synchrones Probe-/Remote-DMA-RTL PASS; M6n1c2 Frame-SRAM-Arbitrierung und RX-Layout PASS;
  M6n1c3a RX-Paketpuffer/Filter/FCS PASS; M6n1c3b Ring-Writer/Commit-Grenze PASS; M6n1c3c atomare Veröffentlichung in CPU-Register/ISR, anschließend TX-Snapshot; M6n1d separate
  Host/Guest-Frame-ABI und CPU-Map/IRQ, Classic-Isolation.
- M6n2: native AtlasOS-Treiber und ARP/IPv4/ICMP/UDP, später
  TCP/DHCP/DNS; HPS-L2-Frame-Service mit Eigentum, Limits,
  Backpressure und Fehlern. Offline-/Loopback-Fixture, echte
  CPU-/RTL-Co-Simulation, dann geprüfter LAN-Test.
- M6n3: native AtlasOS-Entwicklerkonsole, keine separate Hardware.
  Native Kommandos ASSEMBLE und DISASSEMBLE (Hack/Hack+, exakte
  Syntax/Adressgrenzen, Ausgabe als Dateien), Dateiverwaltung
  und RUN; Test mit bekannten und ungültigen Quell-/Maschinenwörtern
  sowie Roundtrip. Frühzeitig EDIT als schlichter Texteditor.
  Natives Terminal mit UART und VT100/ANSI-Teilumfang, gepufferter
  Tastatur/Display-Ausgabe, ausgehenden TCP-/SSH-Verbindungen.
  SSH über gepflegten HPS-Client mit Host-Key-Prüfung, keine
  Klartext-Credentials im ROM; Terminal und Kommandos laufen
  auf AtlasOS, HPS liefert Netzwerk-/Kryptotransport. Telnet
  nur explizit für nicht sensible Testverbindungen.
- M6n4: native Netzwerk-Diagnose und Text-Internetclient,
  DNS-Fehler, HTTPS über HPS mit Zertifikatsprüfung, keine
  beliebigen Host-Shell-Kommandos. Keine externen Zugriffe oder
  Portfreigaben als Default. Netzwerktests mit lokaler Gegenstelle
  vor einem ausdrücklich gewählten öffentlichen Ziel.

Abnahme: reproduzierbare Host-/RTL-Tests, keine unkontrollierten
RAM-/MMIO-Zugriffe, kein Netzwerkservice im Classic-Modus,
physischer Fit/Timing/CDC plus realer LAN-Test. M6n vor M7–M9
priorisieren, sobald das gebootete Grundsystem stabil ist. Reine
Projektplanung; keine Netzwerkfähigkeit oder Hardwareabnahme
vorwegnehmen.

## Buch und Jack-Toolchain — Block 5

UART, RTC, Timer, Input und IRQ als detaillierte Lehrreferenz
mit Registern, Signalpfaden und überprüfbaren ASM-/Jack-Beispielen.
Der beim Beispiel gefundene Host-Jack-Aufruf-Parserfehler ist
gezielt behoben; eine vollständige Jack-Sprachkonformität,
VM-Übersetzung/OS-Laufzeit und physische Abnahme sind separate
Meilensteine, nicht durch das Kompilieren bewiesen.

M6n1c3c1 atomic successful receive publication is available in
the optional standalone RTL register bank. M6n1c3c2 integrates
the synthesizable scheduler and error/status policy before TX.
No host or guest external allocation changes yet.

Buchblock 6: HPS- und Speichertransport, Gastkernel, AtlasFS,
ATX und NE2000 als detaillierte Referenz mit ASM-/Jack-Lab und
ausgerechnetem Paket-/Datenträgerformat. Noch offene native
Treiber-/Compiler-/Runtime-ABI und physische Abnahme separat
ausgewiesen. Abschließender Buchabgleich folgt.

M6n1c3c2a RX composition/scheduler verified offline; next
M6n1c3c2b serialize RXE/OVW publication and admission/error
precedence, then TX snapshot. Global IRQ/MMIO and host endpoint
are still separate gates.

Buchblock 7: Assembler-/VM-/Jack-Kapitel mit nachvollziehbarer
tatsächlicher Toolchain-Ausgabe und Online-Primärlinks, allgemeine
Buchstrukturprüfung, realer Abnahmestand und Ausbaulücken.
Spätere Toolchain-Etappe: VM-Konformität (indirekte Segmente,
Unary, signed Vergleiche, Temp-Scratch, Bootstrap-Rücksprung,
Bibliotheken und Link-/Ladevertrag), anschließende native Jack-,
Atlas BASIC- und C-Programmierhandbücher. Buch mit jedem
relevanten Meilenstein fortführen; die physische Vollsystem-
Platinenabnahme bleibt vorrangig.

M6n1c3c2b1 complete: verified dedicated private leased RX fault
register publication. M6n1c3c2b2: integrate with writer/front-end,
including malformed/filtered admission and bounded waits for
all results, recheck actual geometry/filter and suppress flags
for intentional cancellation/source timeout. Then TX.

M6n1c3c2b2a writer opt-in verified with actual guard and stage.
M6n1c3c2b2b wire all fault signals/enable, stable explicit source
abort/timeout discrimination, bounded claim counter for every
non-suppressed staged outcome, actual frontend differential
and CPU-visible status tests. Then TX.

M6n1c3c2b2b: production composed local RX ingress with fault
policy verified. Next M6n1c4 TX snapshot: validate configured
TPSR/TBCR range below PSTART and 60..1514-byte FCS-free frame;
exclusive packet SRAM ownership, immutable staged bytes,
token/cancellation and real PTX/TXE/TSR publication. Keep
external endpoint and Atlas IRQ/MMIO mapping separate.

M6n1c4a pure planner and isolated leased immutable TX snapshot
complete. M6n1c4b next actual optional probe TXP command
reservation/descriptor and ticket/TSR/ISR.PTX/TXE completion
consumer (split into bounded substeps). Must reserve packet
SRAM on accepted CPU command without blocking that response,
exclude RX/CPU pending copy, then release after snapshot.
Subsequent combined RX/TX frontend and offline host endpoint.

M6n1c4b1 optional actual command reservation and separate TX
byte lease verified. M6n1c4b2: connect actual snapshot helper
to frozen tx_reserved/TPSR/TBCR and dedicated lease; launch once
per reservation, shared reset coordinated, block CPU only through
copy drain (not consumer wait). Add bounded monotonic token and
cancel/ticket/status completion before production TX enable.

M6n1c4b2 actual guest TX snapshot composition verified.
Next M6n1c4c: bounded monotonic nonzero ticket allocated on
accepted TXP; actual completion armed only after successful
snapshot exposure and matched token, cancel on legal STOP/reset
with priority, distinguish internal copy failure from host TXE,
TSR/ISR.PTX/TXE/IRQ/W1C semantics independently verified. Keep
guest reset from recycling tickets, shared reset coordinated.

M6n1c4c1 standalone actual ticket/status publication verified.
M6n1c4c2 connect actual snapshot stage report to matching
ticket, success result exposure only once armed, failure local
TXE, completion channel accepts stale/early offers without
mutation, cancel exposed data on actual STOP/reset/accepted
completion. Then combine RX writer with TX frontend and offline
endpoint. Preserve 64-bit token and separate future session ID.

M6n1c4c2 local standalone TX lifecycle verified.
Next M6n1d: combine real RX stage/writer with TX frontend
under same actual NIC SRAM/registers, retain default RX-only
configuration, verify concurrent staging/claims, CPU polling,
TX snapshot exposure/consumer wait vs RX writer, shared
reset/STOP and bounded arbitration. Then offline host endpoint,
MMIO/IRQ mapping and physical fit/timing.

M6n1d combined actual local RX/TX frontend verified. Next M6n2a:
define offline host endpoint contract with distinct session identity
across coordinated reset, FCS-free frame length 60..1514, one bounded
RX producer and immutable TX consumer. Start with a deterministic
host-side model and fake transport; prove stale or malformed
session/ticket messages cannot mutate NIC state. No live ETH0,
TAP, sockets, global Atlas MMIO or IRQ until the corresponding
validated transport and integration gates.

M6n2a typed host-link functional reference and contract verified.
Next M6n2b1: synthesizable local session fence for independent
trusted activation/quiesce versus shared reset; reject zero, reused
or stale session while hardware lifetime persists. A trusted
supervisor still must issue fresh IDs across hardware restarts;
not authorization to activate on a real board. Then M6n2b2 RX
descriptor/byte bridge into actual combined NIC, preserve actual
result/abort/claim behavior and check replay against SRAM and
guest status. M6n2c ordered TX and exact matched completion
integration; later real HPS transport/CDC, address/IRQ, board timing.

M6n2b1 standalone session fence verified. Next M6n2b2a:
implement a standalone RX typed descriptor/sequence/byte fence
connected to the session guard; one bounded slot and ordered
bytes, strict LAST, matching abort/commit, no duplicate, terminal
hold until exact ack. Prefer withholding final byte/LAST until
explicit commit; permit actual NIC source timeout or rejection
to terminate the pending transport, do not manufacture PRX.
Then M6n2b2b connect actual RX scheduler/writer and verify guest
SRAM/IRQ; M6n2c TX capture/release/complete; actual HPS supervisor,
CDC and physical integration later.

M6n2b2a local host RX guard and actual session guard verified
against controlled NIC peer. Next M6n2b2b: compose real combined
NIC frontend with this guard, leave TX controlled locally (not
live host yet), prove complete SRAM and FCS/RSR/CURR/IRQ
independently with guest DMA. Exercise actual admission busy/
stopped, host malformed/abort before final, held final timeout,
stale/overflow/receive events, quiesce at final/after writer
ownership/results and shared reset; opening only when real
owners drained. Then M6n2c trusted TX ordered capture/completion.

M6n2b2b1 binds actual RX-only frontend to the session and host
RX guards, tests real packet SRAM/status/IRQ and simultaneous
terminal/revoke/open evidence. Next M6n2c1: define and verify a
local trusted TX ordered host capture/release/completion guard,
including cancellation before/after result release, exact session
and ticket, no stale completion, and finite actual TX drain even
with held guest response. Then compose both guards into combined
NIC; prove session revoke blocks external traffic while all
actual TX/RX ownership drains, no retroactive guest mutation.
Still no real HPS/ETH0 transport, physical timing, or MMIO/IRQ
assignment. Prior definitive hardware timing gate remains open.

M6n2c1 standalone TX guard verified with controlled synchronous
peer. Next M6n2c2a: expose real optional TX lifecycle signals and
prove independent actual admission, cancellation/quiet drain
conditions in local TX frontend/probe. In particular do not infer
drain from snapshot release or result_valid, and do not accept new
TXP while the host session is closed or old TX is draining in the
future integrated profile. Preserve existing default standalone
behavior. Explicit local recovery policy must not claim external
send success after lost/ambiguous communication. M6n2c2b bind
actual peer and test guest status/SRAM; then combined host session,
HPS/CDC and physical integration. Timing still open.

M6n2c2a verified opt-in real local TX lifecycle. Next M6n2c2b:
compose actual session guard + host TX guard + real TX frontend
ENABLE_HOST_CONTROL=1. Use real host_pending/ticket/cancel/drained
ports, session active drives host_admit, explicit trusted matching
administrative abort after session closed. Verify true guest TXP,
complete indexed capture and release, PTX/TXE/IRQ, stale tickets,
actual pre-copy/copy/held-result/after-release revoke and drain,
shared reset, and full guest SRAM. No automatic external retry
or unbounded claim of drain with a held guest TXP response;
a coordinated reset is a separate recovery option. Then combine
RX and TX on one NIC, actual HPS transport and timing.

M3h5h: actual critical path evidence received, R3 source patch
delivered for fresh full Quartus fit. Audit report setup/hold
across all PVT models, pins and clocks; if still negative inspect
new worst paths and repeat targeted correction. Only after full
audit passes generate compressed full RBF and pinned R3 boot
image/host probe. Networking remains independent offline work.

M6n2c2b verified actual TX-only host composition; next M6n2d1:
extend combined RX/TX frontend opt-in host lifecycle ports
without changing legacy default. Compose one shared actual NIC
with RX and TX guards and one session guard requiring both
drains. Prove real owner contention, concurrent PRX/PTX/TXE,
guest priority, exact replay, revoke after RX commit and during
TX reservation/copy/released pending, and independent abort
policy; flatten and check actual combinational loops. Then
physical host transport/CDC and canonical address/IRQ routing.

M6n2d1 real combined session verified. Next M6n2d2:
define a transport-neutral bounded host register/stream adapter
contract for the two local message channels (not yet a
canonical guest address). Capture coherent complete envelopes
across arbitrarily delayed host transactions, preserve both
64-bit identities, exact byte indexes, actual acceptance and
rejected verdict, and independent RX result/TX descriptor/byte
ownership. Explicit privileged session open/quiesce and abort,
no retry after ambiguous terminal. Define reset/drain and CDC
boundary before using HPS; prove offline request/response and
replay handling before a physical network service.
Physical R3 timing audit still takes priority when received.

M6n2d2a bounded word lane with real session guard and controlled
message peer verified. Next M6n2d2b: bind two instances (RX 108,
TX 83 payload bits) to real shared NIC's respective guards,
with each lane's actual drain included in session opening
alongside RX/TX NIC drain. Keep existing direct host envelope
interface as default legacy test profile. Typed unpacking,
full session/ticket/sequence/index and true verdict, independent
per-direction token/word response/command result; verify actual
guest DMA, packet FCS/immutable TX, local message ACK versus
RX terminal ACK/TX release/complete and revoke during staged,
offered, actual accepted and held-response phases. Output
descriptors/results/bytes remain local exact typed interfaces
until separate coherent HPS readout. No actual bus address,
physical link, or CDC yet; actual Timing-R3 report remains
priority when available.

M6n2d2b actual word-command NIC integration verified. Next
M6n2d3a design/test coherent host-facing output snapshot lane
for typed local NIC RX result, TX descriptor and TX byte.
Freeze a complete key/payload at snapshot acquisition, read
indexed words in any order without tearing, track read mask,
exact release with matching session and view token. RX result
and TX descriptor readout release is not NIC packet ACK or
TX snapshot release. TX byte consumes only after full read
and exact current identity; cancellation/revoke must hide old
data and never acknowledge a new byte. Invalidation from
actual source may happen asynchronously in logical time
(e.g. guest STOP) and must be checked before release.
Separate bounded single-clock proof then real shared NIC
composition; still no canonical address, actual CDC/ETH0.
R3 timing report and verified boot remain first priority.

M6n2d3a bounded coherent output view verified. Next M6n2d3b
bind three actual lanes (RX result 70 passive, TX descriptor
80 passive, TX byte 88 consuming) to real word-command NIC.
Add opt-in extra view drain to actual combined opening
alongside both word lanes and actual RX/TX ownership; legacy
direct/word-only profiles remain unchanged. Actual byte_ready
only exact consuming view RELEASE; passive releases never
RX ACK or TX release/complete. Verify real guest SRAM and
IRQ; full descriptor/ticket/sequence/byte readback, changing
source (guest STOP or packet ACK), accepted read response held
while source disappears, no stale byte consumption, exact
current packet/index and revoke/reset with concurrent lanes.
Flatten structural loops and unchanged packet memory.
Then coherent host register adapter, CDC and timing, not
physical network yet. Actual Timing-R3 report remains priority.

M3w1 user priority: wide color 720×480 logical RTL tested.
Q32 necessary under the stated synthetic shared load; preserve
default R3 legacy configuration until actual physical reports.
Next M3w2: verify/prepare 27 MHz PLL and board profile from
known official Quartus/Cyclone V generation workflow, parameter
propagation and HDMI ADV7513/VIC/audio clock setup, new explicit
SDC matching actual generated PLL and forwarded inverted clock,
bundled CDC timing, no blanket false paths. Actual fit/report
audit before programming. Need separate physical board tests
for existing Timing-R3 and proposed wide profile, no false
claims. Then wide graphics/OS runtime surface ownership and
blitter/real physical memory benchmark. Independent NE2000
M6n2d3b remains queued as documented.

M3w2 720×480 separate video-only board profile, actual generated
PLL port binding, qualification/revoke and HDMI I2C sequence RTL
PASS. Private fit-only package can be compiled once its required
real PLL is generated in Quartus Lite (50→27 MHz). Original R3
results pending; no wide physical fit yet. Next: actual wide
TimeQuest reports and CDC path review; if awaiting board data,
sweep HPS synthetic service latency and resume NE2000 and OS
steps. Never load any candidate image without positive PVT and
hardware-gate review.

M3w3 strict Q32 13-profile service margin measured, nine pass and four
deliberate observed deadline failures. W2 D11 passes, D12 misses 77,868
stress pixels even though all words returned. M3w4 optional native-line
alignment candidate, exact command/cancel/row-tail test before comparing
service matrix; no production board change or R3 replacement unless
verified separately. Physical PLL/fit/CDC reports and real bus load
remain the release gate. Continue NE2000 view binding in independent
subsequent cycles while awaiting hardware.

M3w4 optional aligned Q32 experiment verified: D14/W2 pass vs
D11/W2 highest tested baseline pass; 19.3% fewer native video reads.
Keep issued M3w2 fit package unchanged pending real 27 MHz PLL/STA
and board evidence. Alignment remains off in core; separate fit
candidate only after current hardware review. Next resume
M6n2d3b actual NE2000 view-lane binding while waiting for reports.

M3p1 native 1280×720 RGB332 16:9 is the chosen AtlasOS display
target; 720p60 line admission fails with serialized backend at
D4 even idle. 720p30 D11/W2 passes synthetic full load. Implement
test-first bounded coalesced/pipelined native reads (M3p2),
verify capability/ownership/backpressure/revocation/drain and
measure identical profiles, then true geometry, raster and PLL.
Keep R3 and M3w2 board candidates and Classic unchanged.

M3p2 user-selected fallback 854×480/60 Hz validated as a
line-scheduler experiment with three logical source rows.
Native 1280×720/60 remains later target, 854 preferred V1.0
profile; output a standard 720p60 raster with nearest-neighbor
mapping. Next M3p3 implement and verify independent raster/
854 mapper; then three tagged row slots, actual combined pixel
and DMA tests, geometry/blitter/OS, new physical PLL and fit.
No change to the already delivered Quartus candidates.

M3p3 isolated 854 source scanout/rational mapping and real
three-slot tagged dual-clock source row pool pass independent
complete-raster tests. Next M3p4 bind frame mailbox (constant
color mode), source-floor progress CDC and fixed 427-word Q32
aligned burst prefetch to the 3-slot pool; test cancel/drain,
frame rollover and real shared DDR line-load + pixel scoreboards.
Extend blitter/sprite geometry and Classic compatibility thereafter.
No physical new profile without full Quartus/HDMI/DDR review.

M3p4 actual isolated 854 DDR-fed raster passes full shared load
with serial and prefetch backend at D14/W2. Next fixed 427-word
pitch blitter, actual 854 logical sprite geometry/IRQ and Classic/
OS selection, then a complete top-level + separate physical
74.25-MHz timing/HDMI profile. Keep issued legacy/480p projects.

M5-ROM1 standalone cold-ROM Classic fit-only test package delivered;
audit actual report before any board programming. Maintain the
854×480 Hack+ candidate as separate next graphics profile.
V1.0 cross-platform exchange: regular SD FAT32 folder accessible
from Linux/Windows and via authenticated local network, HPS owns
filesystem, map snapshot through verified sector service first.
Native bidirectional file bridge/write semantics remain to build.

M5-ROM-FIT1 actual isolated ROM fit positive, temporary JTAG cold boot
and HDMI prompt observed. Both HELP and VERSION confirmed. LED state still
not reported; isolated milestone passed.
M5-EXCHANGE1 guarded read-only HPS service: only verified running guest,
one binding per ROM epoch, exact sector aperture and bounded key input.
Physical CLI unchanged; integrate only after actual full-board proof.
Next M5-EXCHANGE2: make the ordinary SD/network source folder produce a
protected immutable snapshot in a private HPS store, separate from the
shared directory, with explicit version/activation and no replacement of
a running guest image. Then qualify the actual full-board boot profile
and authenticated file exchange. Native bidirectional writeback separate.

M5-API1: language-neutral AtlasOS API requested for Atlas C, Atlas
BASIC, AtlasPython and Jack. API 1.0 opt-in ATX2 SYS, four services,
actual native interpreter and AtlasPython 0.1 host compiler tested.
Next API capability groups: console/input, safe file handles and
read-only file operations, clocks, graphics/sound and constrained
network services. Extend AtlasPython grammar and implement C/BASIC/
Jack compiler intrinsics. No unimplemented service IDs advertised.
Native on-machine compiler and full physical ROM acceptance later.

M5-TEXT1 isolated 854 text RTL, actual native Hack driver and opt-in
full functional OS text Runtime 0.5 pass. Fixed system font applies
only to text; proportional graphics fonts later. Next integrate the
experimental text MMIO into explicitly optional Hack+ top, qualify
full actual C-HPS/CPU/sector/text RTL and frame display. Extend actual
854 blitter/sprite/GUI geometry separately; physical 74.25MHz PLL,
HDMI and full-board pin/timing acceptance still required.

M5-TEXT2 optional full logic CPU text aperture and complete
native C-HPS exchange / CPU / text-plane co-simulation pass.
Next: separate fit-only 854-source/720p HDMI text profile with
real 74.25 MHz vendor PLL and explicit lock/revocation, verified
AVI infoframe/HDMI timing, complete pins and TimeQuest audit.
If necessary keep the test profile explicitly Hack+ text-only,
rather than pretending that existing Classic physical raster
has the new clock. No change to already-issued fit packages.
Then actual board and same-folder exchange acceptance.

M5-TEXT720-FIT isolated native ROM text/HDMI profile passed all
6.375.338 logical board-wrapper checks; fit-only package prepared
using the known pin subset and requested real vendor PLL.
Next review real Quartus PLL/IP, 38 pins, memory initialization,
all setup/hold/recovery/removal/pulse-width/corner reports and
unconstrained/ignored assignments. If fit passes and separately
approved, next temporary JTAG board display test. Only after
actual 720p display acceptance integrate the same clock, reset,
video mux and full Hack+ HPS DDR lifecycle. Keep prior physical
profiles unchanged. While waiting, continue M5-EXCHANGE2 or
independent API/graphics work.

M5-EXCHANGE2: content-addressed private native Linux image catalogue,
separate from ordinary FAT32 source; explicit new-run-only activation.
Next: qualify HPS filesystem/runtime and the real physical full-board
profile, then implement explicit version selection in the authorized
launcher with validated boot evidence. Network transfer authentication
and guest-writeback remain independent steps. While waiting on physical
fit, continue API/language or graphics work.

M5-API2: first Atlas BASIC 0.1 host grammar/lexer/parser and three
query intrinsics plus literal PRINT, shared ATX2 target. Next independent
OS API work: bounded keyboard/console operations or safe file handles
with explicit capabilities, then language control flow and numeric
formatting. Atlas C and Jack intrinsic bindings still outstanding;
native editor/compiler later. Continue real TEXT720/HPS physical
qualification separately.

M5-TEXT720-FIT-R2: actual R1 fit succeeded, negative STA identified,
R2 RTL/constraint patch tested. Next: re-fit R2 using existing real
vendor PLL, review all corners, actual precise exceptions, recognized
synchronizer chains and fast output packing; only then isolated
temporary JTAG/monitor qualification. No physical programming yet.

M5-TEXT720-FIT-R2-ACTUAL: real fit timing gate passed (44/44,
all TNS zero); temporary isolated 720p JTAG monitor test next.
Once observed, adapt the qualified clock/output-register/CDC
approach to the full HPS Hack+ profile; test logic first,
separate physical fit/clock/reset/pins/DDR/ROM/mailbox release.
No programming into configuration flash or SD changes.

M5-TEXT720-DISPLAY: real second native text frame observed;
isolated 720p display path milestone passes, typography rejected.
Next: native 720p fixed-cell renderer (candidate 12×21 / 106×34),
compare fonts and preserve exact cell protocol. Verify new native
raster and physical fit separately; full HPS integration follows.

M5-TEXT720-NATIVE-GRID1: standalone native coordinate generator
passed whole-raster checks. Next integrate chosen bitmap glyph
format with text bank/ownership/renderer, preserve old default
and same MMIO, verify complete native RGB frame; then separate
candidate physical fit and display test. Full HPS after that.

M5-TEXT720-NATIVE-FIT1: exact C font, complete native renderer
and full physical-profile RTL test PASS. Separate fit package
delivered; next actual new TimeQuest and physical monitor font
acceptance, then full HPS profile using chosen native text mode.

M5-TEXT720-NATIVE-FIT1-ACTUAL: isolated fit passed. User accepted
scaled 854×480/Terminus fallback; native physical readability not
yet observed. Next: native full logical integration, MODE command
and shared 720p raster with 854×480 graphics, then GUI and shared API.
Sound and blitter remain required for V1.0; repeat simultaneous
graphics/audio/blitter/DDR stress and separate physical gates.

M5-MODE720-EXPERIMENTAL: hardware source selection, experimental
CPU register decode and native ROM command implemented/tested in
isolated and instruction-level cases. Bind to the actual 854×480
DDR video master and native 720p text on the common pixel raster,
then desktop drawing/window service and one common language API.
Keep legacy profile/Classic unchanged; verify sprite, PCM, IRQ,
blitter and storage bus activity together in full RTL.

M3p-BLITTER854: opt-in 427-word pitch and 854×480 bounds
verified for FILL/COPY/STAMP. Use this exact pitch when
binding the real 854 scanout/bus, not the 360-word older
720×480 geometry. Physical load and new top integration pending.

M3p-NATIVE720-SHARED: common native text/actual DDR graphics
raster and real five-master stress passed in logical model;
four-frame CPU hold recovery, native Classic, exact VGA bounds,
854 blitter and sprite adaptation. Actual core opt-in source
and new qualified pixel clock bound. Complete final sprite
full-top/stress and regressions, then a separate HPS board
native 720p PLL/HDMI AV and output-register/CDC fit package;
actual physical Quartus and monitor/audio approval later.
Desktop/OS shared drawing API can build against verified
854 pitch, MODE and existing IRQ/Blitter, without claiming
physical timing.

M3p-NATIVE720-AV-BOARD: separate native combined AV board source,
exact HPS interface/pins, dual real vendor PLL requirements, external
27-signal launch bank and 50-write HDMI register profile verified
through behavioral board fixture. Portable private FIT-ONLY ZIP
prepared. Actual Quartus fit, all corners/CDC/DDR, monitor and sound
remain user-side gates. Next software step: full native AtlasOS ROM
through actual shared DDR raster and ordered host storage service,
then hardware-backed GUI drawing and one language API.

M7a-NATIVE854-PLAN: native 854 planner and candidate disjoint
surface allocation tested. Implement native trusted kernel FILL
driver first, then frame commit/retirement and exact guest
differential test through actual MMIO/DDR, then staged graphics
API/SDK and desktop. See Spec/atlas_os_graphics_api_draft.md.

M7a2a-NATIVE854-CLIP: pure guest clip/bank address routine tested
on actual CPU (279 cases, max 333 instructions). Next trusted
driver uses outputs for serialized odd-left CPU RMW + FILL with
bank restore, bounded completion/errors and actual DDR oracle.
Do not expose new application SYS until driver and framing proven.

M7a2b-NATIVE854-FILL: actual driver and native core word oracle
PASS for edge/Classic/full-frame cases. M7a3 PRESENT candidate
and M7b staged graphics API reference/SDK/CPU stage implemented
with tested instruction model. Complete actual integrated present
retirement and trusted executor core tests; then implement
safe cold/reload front initialization and explicitly opt-in
native AtlasOS ROM, wire only successful executor publication,
desktop demo and further window/compositor API. C/Jack target
bindings remain planned; do not report them as compilers.

M7b2-NATIVE-GFX-BOOT-CANDIDATE: isolated ownership init, warm reload
fixture and explicit --graphics-api shell linker added. Assembled
instruction-model acceptance and old ROM byte compatibility PASS.
Complete warm reload RTL, actual language executor and full
AtlasFS/IRQ/graphics co-simulation, then compact desktop demo and
text drawing primitives before board fit and C/Jack binding claims.

M5-ATLAS-C-0.1: PC C subset parser and shared ATX2 codegen/console/
graphics-reference intrinsic binding implemented; byte parity
with BASIC/Python. Next after actual kernel graphics acceptance:
desktop demo and text drawing, expand grammar/Jack binding as
independent software milestones. Full C89 compiler, pointers,
arrays, functions, loops and on-machine tooling remain open.
Native ownership reload and staged-language actual RTL gates
passed. The remaining independent shell/AtlasFS/timer IRQ
co-simulation is the next release gate; then desktop text/UI.

M7b2 full native graphics shell/AtlasFS/timer RTL gate PASS.
M7c transparent native glyph incl. real local proportional FreeSans
RTL checked; next optimize only if performance measured.
M7d first desktop display and optional DESKTOP/Esc shell entry
host-oracle verified, actual native complete raster and integrated
keyboard/IRQ tests running. Then real interactive focus, mouse
cursor/hit-testing, file browser and applications; no false
clickable demo. Physical 720p timing/AV test stays separate.
M7d input reference: Esc140 protected exchange actual C/RTL PASS.
Pure pointer geometry and click lifecycle PASS; design native
coherent HPS sample publication, cursor sprite, and first real
menu/terminal click actions after desktop shell test.

M6 monitor: native single-word ASM/DISASM host-oracle and linked shell
PASS. Next protected keyboard/console RTL acceptance, then bounded
program buffer with append/list/clear, labels and symbol relocation;
verified file export/import and execution contracts remain separate.

M6 monitor stage buffer: append, indexed canonical disassembly,
logical clear and bounded count PASS guest/RTL CPU test.
Next symbols/relocation and a validated exchange file format;
do not expose direct execution or filesystem writes prematurely.

M6 named labels/fixups: 16 slots, classic predefined names,
deferred forward references with exact bounded patching pass guest
and actual CPU RTL. Browser .hack export of fully resolved words
passes actual download. Next native read-only program import followed
by a reviewed file/export and execution ABI; avoid unverified writes.

M6 optional PUTHEX ingress: canonical machine word validation in
native guest and actual synchronous-fetch CPU RTL. Browser import
requires empty staging and uses verified guest keyboard commands.
Next physical PC exchange test after board fit; native disk writer
and verified execution policy remain separate.

M8/M9 language SDK 0.2: structured loops/branches, numeric output
and restricted Jack ATX2 client verified with unchanged guest
interpreter; 4-rectangle loop actual native RTL passed. Next
extend language subset carefully (FOR, arrays, callable routines
or compiler overlay) without consuming base OS ROM. Physical
fit remains the primary hardware gate.

Next physical gate: return native-pointer source-only Quartus fit
evidence, then preliminary read-only `--native-pointer` audit and
independent fitted Qsys/SDC/CDC/PLL/memory review. Do not load SOF
until specifically reviewed. No new hardware features required for
this gate.

M6n2d3b actual three output views now verified against the shared
word-command NIC. Next M6n2d4: bounded local transport envelope for
five lanes with stable full-session/token request and response,
explicit drain and loss semantics, verified synthetic service
before CDC or bus address allocation. Physical native AV fit
and boot evidence remain the primary board gate.

Combined compact desktop, BEEP and monitor ROM oracle verified;
full guarded CPU/DDR/720p integrated simulation pending. Finish
this acceptance separately and review the actual native AV fit
before board programming. Future expansion must respect 1,517
remaining words in the local FreeSans build.

Combined compact 31,251-word native desktop/monitor full RTL run
is now complete. Next board gate remains source-only native AV
fit report and independent review. Avoid adding base-ROM features
until fitting/physical acceptance, use overlays for applications.

M6n2d4a local single-slot envelope synthetic peer verification
complete. M6n2d4b: bind to actual five-lane NIC, include envelope
drain in accepted fresh session admission, test full command/view
flows, guest STOP and ambiguous revoke with actual sources.
Only then choose physical HPS bus map and coherent CDC.

M6n2d4b actual five-lane local envelope binding verified. Next
M6n2d5: coherent bounded external handoff, separate trusted
supervisor and transport request/response ownership. Specify
explicit full identity and loss/drain/reset handshake, test
independent clock rates before choosing HPS address mapping.
Actual native AV fit evidence remains the primary hardware gate.

M6n2d5a two-clock mailbox isolated verification complete.
M6n2d5b: bind complete packed request/reply to actual envelope
NIC under different clocks. Normal transport stop and observed
both-domain drain must precede fresh session admission; devise
separate trusted quiesce/reset/loss handshake, no implicit
replay and no premature session reopening. Only after actual
binding plan physical bundled-data timing constraints.

M6n2d5b actual two-clock binding and NIC-domain stop/loss
supervisor interface complete in offline RTL. M6n2d5c:
derive physical constraint inventory for stable request/reply
bundles and marked control/reset synchronizers; validate exact
launch/capture paths and tool constraints without claiming
Quartus fit. Then define trusted HPS administration transport
and software reset/drain/fresh session protocol separately
from ordinary register/doorbell adapter. No physical MMIO,
networking or board reconfiguration approved by this step.
Update educational book with the actual four-phase handshake
and explicit timing/ownership limits.

M6n2d5c exact digital CDC inventory/constraint candidate done.
Actual TimeQuest node coverage, delay/skew, reset and MTBF
are physical acceptance tasks, not simulated results. Next
technical book block: actual two-clock stop/drain/epoch
handoff, registered run, full 375 paths and timing budget;
preserve personal foreword pending author approval. Then
M6n2d6 trusted HPS supervisory transport and actual peer
reset/freshness protocol, split from ordinary register adapter.

Technical book block M6n2d5a-c reflected in PDF sections
18.3.14c-e. Next M6n2d6: trusted HPS supervisory transport
separate from ordinary request adapter, exact stop/drain/
peer-reset/revoke/fresh-session protocol, no live HPS access
until offline tests and real physical acceptance.

M6n2d6a isolated administrative command contract implemented
and tested. Next M6n2d6b bind supervisor to actual dual-clock
NE2000 frontend, test normal stop/resume and loss with actual
retained ticket, then independent admin CDC and external
peer-reset proof/physical adapter. No physical operations.

M6n2d6b bound and exercised actual supervisor + ordinary NIC
CDC. Next M6n2d6c: independently clocked administrative command
and reply transport, surviving ordinary loss, with explicit
fresh epoch discovery/response semantics. Trusted peer-loss and
reset evidence source, target-specific timing and actual adapter
remain separate prerequisites; no live board/network action.

M6n2d6c1 isolated administrator CDC with actual supervisor
passed. Next M6n2d6c2 bind to actual supervised NIC, independent
admin/ordinary/NIC clocks, real packet ownership and both held
response paths under loss. Then combined CDC inventory and
trusted peer-reset/physical HPS service design. No live network.

M6n2d6c2 actual three-clock profile verified offline. Next
inventory all crossings and resets in the flattened composed
profile (expected 961 data + ten control paths), establish
review-only timing candidate for actual three-clock hierarchy;
then trusted peer-loss/reset and service lifetime design,
actual HPS register adapter and physical acceptance.

M6n2d6d complete generic three-clock crossing and reset
inventory, review-only timing candidate. Next update technical
book block for supervisor/admin CDC and three-clock evidence;
then trusted physical peer loss/reset and admin service
monotonic-ID/restart reconciliation contract, HPS adapter,
post-fit timing/ETH0 acceptance.

M6n2d7a candidate independent hardware loss monitor and source
reset ancestry check passed offline. Next M6n2d7b: FPGA-resident
trusted administration owner retaining monotonic IDs and one
immutable pending command/result across HPS-only loss; formalize
read-only restart reconciliation and acknowledge only a matching
key. Keep proof input separate from loss and ordinary mailbox.
Physical protected register ingress, real external service
isolation/retirement evidence, target CDC/STA still open.

M6n2d7b isolated admin owner passes. Next M6n2d7c: connect
retained owner to actual three-clock NIC admin CDC, using
loss monitor for independent reset indication and separately
trusted a_clk ingress fence. Reconcile real pending packet
ticket/accepted admin reply across HPS-only loss and stale
service replacement; exact retire and actual STATUS discovery.
No direct live MMIO/board/network action. Then inventory new
reset/CDC paths and design coherent protected register ingress,
boot lifetime provisioning and external isolation proof.

M6n2d7c actual retained owner/monitor/NIC RTL integrated and
tested. Next M6n2d7d: exact updated clock/reset/port inventory
for this hierarchy, registered loss additional reset fanout,
asynchronous capture and resynchronizer constraints, source
owner port domain and no HPS-only reset path into retained
state. Then coherent protected register staging and read-only
snapshot/retire ingress, actual external service proof and
boot-lifetime provisioning. No physical MMIO/network use.

M6n2d7d retained-profile generic CDC/reset audit and candidate
complete. Next M6n2d8a: protected source-clock word adapter
for coherent admin offer/retire staging and immutable read-only
reconciliation snapshot; explicit lifetime/generation and
stage transaction identity, full-word writes, no partial
commit, old staging invalidated on ingress fence, no guessed
retries, real owner handshake. No physical address/MMIO until
trusted protected HPS bridge and unique boot token/independent
peer proof are specified and verified.

User-directed app/Editor priority: ATX3 executable reference and
AtlasEdit dual-mode prototype verified. Next implement separate
native Hack+ ATX3 event interpreter profile, maintaining original
ATX1/2 byte-exact and strictly bounded app-private memory/event
workspace, validated code before execution, state rollback on
fault. Then genuine native TEXT/UI rendering and GUI window/
widget services, integrate app launcher and compiler bindings.
Existing combined ROM has only 1,517 free words; assess compact
matcher/ROM layout or separate opt-in kernel before integration,
do not silently change the existing physical profile. NE2000
protected staging adapter remains separate pending work.

M5-APP2c next: transactional typed UI frame banks/copies and
full event/action checks; demonstrate actual unmodified AtlasEdit
ATX3 program in native Hack CPU RTL across TEXT/GUI switch,
arrows/edits/widgets, then real renderers/input/filesystem and
high-level compiler bindings with separate text/graphics entry
functions. Isolated 1,367-word loader/event baseline exists.
The shipped combined ROM still has only 1,517 words left;
avoid silently replacing its existing functions. Assess memory
layout and code overlay/compactness before integration.

ROM requirement: common desktop controls and event dispatch
remain resident in the OS ROM, independent of application
files. Measure ROM allocation and compact/merge shared
routines, investigate separate resident read-only data
placement, then establish a supported ROM plan. Do not solve
the budget by making applications carry their own widgets.

M5-APP2c native isolated typed UI/actual editor passed. Next
M5-APP2d/M7: rework ROM size and actual RAM ownership for coexistence
with shell/filesystem/graphics. Measure compact desktop scene
(9,325 words), repeated shell responses (2,889), cursor
literal upload (1,412), test unchanged features/pixels.
Native text/graphics pixel rendering from typed RAM frame,
input event routing/launcher and real file save follow. Keep
both modes on one app state, shared resident widgets and
compiler bindings. No default combined ROM change yet.

M8-BASIC-APP03: first usable interactive BASIC crosscompiler/SDK
and documented explicit dialect available in isolated native
guest, plus configuration-based programming editor preview.
Continue M5-APP2d/M7 ROM compactness and RAM placement, native
renderer/launcher and integrated editor file/lexer/IDE. Extend
BASIC toward defined 1.0, native compiler/interpreter and
language services; migrate host syntax/indent assist to ROM/OS
services where practical. Do not equate browser Canvas with FPGA.

M5-APP2d1 recovered 641 ROM words in optional cursor profile.
Naive ATX3 merge leaves only 57 words; compact generated desktop
scene and duplicated shell responses further before native UI
renderer/launcher and reconcile banked app state.

M5-APP2d2 / M5-APP3a recovered 6,501 combined ROM words with
three independent opt-in compact profiles; banked app state
and copied frames have a tested isolated profile. Next implement
native TEXT renderer, then GUI and shell launch/exit ownership,
and validate combined ROM on actual RTL before a new fit.

M5-APP3b isolated native TEXT renderer completed. Next integrate
TEXT-only RUN lifecycle (verified file, save console shadow, native
START/KEY events, retry busy and ESC restores shell), then GUI
renderer using shared ROM controls and coordinate-to-action mapping.

M5-APP3c opt-in TEXT RUN linked and software-oracle tested.
Next full RTL shell/AtlasFS/keyboard/text plane integration,
then native GUI widgets and event routing, and full fit.

M5-APP3d native TEXT/GUI/BOTH lifecycle and shared widgets tested
in full linked functional ROM. Next complete full-top TEXT RTL
run, then actual GUI font/renderer/pointer RTL acceptance, optimize
repaint bandwidth and unified full fit; implement app writeback,
native editor language service and on-target BASIC. Keep V1.0
board acceptance separate; no claim that M10 is completed.

M5-APP3c full compact native TEXT application/AtlasFS/keyboard
RTL gate passed (44,743,691 checks). GUI actual font/pointer/frame
RTL fixture in progress, not yet accepted. Next M7 native writeback
and language-service hooks; extend documented BASIC 1.0 and move
interpreter/compiler onto guest. Maintain a separate physical V1.0
acceptance matrix and existing SDK 0.4 package.

M6n protected relative MMIO: isolated admin and ordinary adapters
and dual composed actual NIC pass. Next host service codec and
mock driver, then trusted lease/session provisioner and physical
Avalon binding; explicit Linux latency/watchdog budget, guest network
stack and ETH0 qualification still required. No absolute address
allocation or live board operations at this stage.

M8-BASIC-NATIVE1 isolated directly executing BASIC numeric source
interpreter foundation passed actual CPU RTL: expressions, assignments,
PRINT, EXIT, comments and bounded multiline runner. Next implement
comparisons/structured control flow with a source-line index and
strict execution budget, then strings/identifiers and native console
and file load. Plan isolated editor/native BASIC profile before
combined ROM, because existing file-staging RAM overlaps. No claim
that first full native interactive interpreter or M10 is complete.

M5-APP3d original linked full GUI RTL passed 55,680,602 checks,
two complete guest frames, real button/ESC and console restore.
M8-BASIC-NATIVE2 structured source interpreter with verified file
command linked into TEXT profile and same union with GUI widgets,
32,079 ROM words in reference font configuration. Offline browser
functional proof; full top RTL/both-mode fit for new union remains
to qualify. Next native source string/variable extension, improved
ROM budget, actual editor file-service integration and syntax/indent
language service; continue hardware and network steps independently.

M7-EDIT-LEX1 isolated data-only ASW1 word classifier and ASC1 theme
validator tested through actual CPU RTL. Next full native line lexer
with comment/string/number and multiline state, trusted immutable
setup load and fixed-palette foreground color/indent UI integration.
No native syntax highlighting claimed yet; preserve existing
host-configurable programming preview while migrating.

M7-EDIT-LEX2/INDENT1 full configured native lexical/indent pipeline
and extension selection pass isolated real CPU RTL. Next protected
data profile bundle/load and verified immutable publication; native
editor source identity/save, actual class span color and indent event
integration, ROM compaction and real top fixture. No new user tests
required until integration.

M7-EDIT-SETUP1 isolated protected native configuration publication
and active snapshot chain implemented; five languages plus plain
are validated through actual CPU RTL. Next solve resident ROM and
RAM ownership (retain BASIC and GUI), connect real AtlasFS file
identity and verified setup loading, then native color rendering and
indent mutation events; no native editor integration claimed yet.

M7-ROM2: combined resident margin increases from 689 to 1,342
words while retaining BASIC/GUI/cursor/monitor. More compaction
required for the 4,271-word native editor setup/lex/indent service
and UI glue; next candidate: shared compact monitor mnemonic
encoding/decode without changing its complete assembly dialect.

M7-ROM3: complete native BASIC+GUI candidate 28,282 ROM words,
4,486 margin. Shared native setup/lex/indent service 3,888 isolated
words. Next explicit resident ownership mapping (no directory or
console overlap) and exact setup/profile file binding, native
renderer colors and indent mutation; not yet integrated. M8
directory cache ownership bug fixed, SDK0.5.1 functional test.

M7-EDIT-RESIDENT1 all six native editor language services now link
in experimental 32,657-word BASIC/GUI ROM with verified SETUP
resource load and guarded RAM ownership. Only 111 words free.
Next reclaim further ROM (verified peephole compaction or more
shared routines), integrate real document identity/ASE1 selection,
native color rendering and indentation mutation, then checked
file save. Standard SDK0.5.1 remains separate until tested.

M7-EDIT-COLOR1/ENTER1: actual native TEXT and GUI syntax and atomic
smart Enter integrated in opt-in 32,676-word ROM. Manual verified
SETUP currently selects the profile. Next reclaim resident words
and implement verified filename extension selection, then native
open/save and user test package. The new editor bytecode service
is experimental and does not change standard SDK0.5.1.

M7-EDIT-NEW1: verified automatic extension detection in actual
NEW command, six profiles, 32,626-word experimental ROM. SDK0.6
candidate includes native setup resource compiler, manual/automatic
selection and updated cumulative checklist. Next implement native
open/save with checked immutable snapshot and explicit writable
backend (no write permission inferred), or a safe PC export bridge;
reclaim additional ROM and advance BASIC source features and common
widget API. M10 remains incomplete; physical integration and network
remain separate.

M8-BASIC-DIV1: signed /, exact precedence and divide-by-zero atomic
error pass native CPU RTL and real functional shell, 32,723 words
in the editor union. Next recover ROM or move scalable interpreter
features behind the existing native OS API; add counted loops and
strings with explicit resource bounds. No new SDK or physical
acceptance from this opt-in candidate.

M7-EDIT-EXPORT1 / M8-BASIC-APP4 complete in SDK0.7 candidate:
PC export from exact actual committed editor state and frame;
signed / and explicit frozen STEP in the App crosscompiler;
native numeric / now enabled. End-to-end source export/compile/
read-only pack/native execution validated, nine-page BASIC PDF
companion. Next reclaim resident ROM for native source features
and real document open, preserve all included GUI services; full
runtime browser/FPGA and writable storage still open.

M7-ROM5 / OPEN1: packed native shell and BASIC structural prepass
restore ROM capacity; verified native OPEN source, one-shot
seed bank and long BASIC unpack fix pass CPU RTL/functional guest.
32,623-word opt-in union (145 free). Next integrate newly seeded
editor/export and safe unpack into SDK0.8, include maximum-length
tests and updated manual, then native write-safe file service or
more BASIC features. Current SDK0.7 remains previous candidate
with long packed source defect beyond ~770 bytes; use new candidate
before relying on long BASIC source. Prior SDK0.5.1 full-top PASS.

SDK0.8: OPEN1 and safe native unpack now integrated, tested exact
archive, verified PC export of read-only loaded document and long
BASIC. Prior SDK0.7 replaced. Next prepare safe write-service
architecture or add BASIC rich language behavior; no unapproved
physical write operations. Full FPGA acceptance remains open.

M9-COPY1: offline immutable image-copy constructor and PC explicit
editor copy download; regular-file CLI copy+atomic new publication.
Keep v1 immutable; a true guest SAVE or v2 write protocol requires
separate protected host authorization, staging/commit/recovery and
physical test. Next alternate independent M6n protected host driver
codec and further software work; do not mutate a mounted raw image.

M6n2d9a: portable host codec, relative transaction driver and actual
isolated adapter co-sim complete. Next wire production C to the
complete three-clock NIC frontend with controlled offline peers;
then design trusted HPS authorization/fencing/timeout provider and
offline frame backend before physical ETH0 acceptance. No live
network or raw HPS access from this driver.

M6n2d9b: C-driver/complete actual three-clock NIC RTL co-simulation
passed, including real guest DMA RX/FCS, IRQ, TX snapshot, STOP,
loss, retained reconciliation and greater session recovery.
Next validate safe frame endpoint binding and design explicit
trusted HPS ingress/boot-lifetime management before physical
ETH0 authorization, clock/timing acceptance. No raw live I/O.

SDK0.9 / M9-COPY2: integrate immutable copy into working editor SDK,
verify actual new mount and execution, update complete checklist and
BASIC manual. Next expand BASIC programming/ROM services (interpreter
capacity or overlays) and safe native writable filesystem architecture;
M10 requires physical acceptance. This copy flow requires no compiler
for native BASIC, but APP syntax still requires the PC crosscompiler.

SDK0.10 / M8-BASIC-FOR1/PRINT1: resident native BASIC now
supports IF/WHILE/FOR/NEXT/STEP, signed integer arithmetic
and PRINT literals/values, actual editor/immutable save/run
workflow; complete distinct PC APP crosscompiler stays intact.
Next use remaining 196 ROM words carefully; design scalable
code/overlay and common file/interactive input services before
dynamic strings and native APP compiler. Continue M9 Writer,
protected storage/print and Ethernet work, physical M10 open.

M10-PAYLOAD1: exact SDK0.10 ROM/header and immutable AtlasFS disk
offline payload validated, production protected loader compiled
and mock-transferred all words with late-corruption fail-closed.
For physical qualification bind separately reviewed bitstream,
Qsys/PLL build and measured timing, trusted boot profile/window,
read-only image and actual loader authorization; no live I/O
from offline payload. Full-top FOR candidate initial actual
native transcript PASS at 13,374,775 checks, final pending.

SDK0.11 / M9-WRITER1/PRINT1: native shared Writer document core,
plain TEXT/GUI and explicit PC A4 PDF via exact source+font+frame
validation. Full on-screen page layout, native writable file API,
rich text, USB/network spool and real printer remain open. ROM
32728/32768: prioritize a reviewed instruction-overlay architecture
rather than remove delivered features. Refresh M10 offline payload
to exact SDK0.11 and continue protected service work. M10 physical
test acceptance remains open.

M10-PAYLOAD2 refreshes exact SDK0.11 offline payload and repeats
guarded loader transfer in mock. Next physical fit and separately
authorized boot test remain; no live writes.

M10-ROMBANK1/2: investigated scalable instruction storage without
changing Hack ISA. Isolated 24K common + four 8K pages with exact
held write/readback and publication passed actual CPU/IRQ tests.
Exact SDK0.11 partition proof maps editor to page0, native BASIC to
page1; 7661 free in current pages, 197 common words, two unused
pages. Next review optional logical top binding and protected
loader ABI (no physical address until verified), add actual
banked guest functions and retain the flat legacy SDK. User can
continue SDK0.11; M10 physical acceptance remains open.

SDK0.12: emulator-only native desktop launch, history, automount,
font choice and faster glyph raster done. Next: reduce common-ROM
pressure by compiling more services into overlays; extend protected
physical ROM loader/top and fit; validated partition identity before
physical automount; persistent WRITER.CONF and writable filesystem.
Do not conflate desktop functional acceptance with M10 physical
qualification; keep proven flat ROM baseline available.

M10-ROMBANK3 recovered 2740 common words using third instruction page.
Use that capacity for shared BASIC/OS services and protected hardware
loader work, keeping the three-page monitor callback boundary intact.

SDK0.13: native numeric arrays, immutable string assignment and LEN,
direct test from native editor ready for PC-only acceptance. Next:
complete additional language primitives within documented limits
(INPUT workflow, string comparison and character operations as
appropriate), converge native/API and App BASIC capabilities; protect
and integrate banked ROM loader in logical full top, retain flat
hardware path and perform separate physical timing qualification.

M10-ROMBANK4 logical full top verified with linked 3-page probe and
real timer IRQ, legacy paths unchanged. Next independent milestones:
extend exact banked guest regression beyond TEXT, host loader typed transport
and authenticated image/epoch, separately reviewed physical HPS
bridge and fit/timing. No actual board automatic load permitted yet.

M10-ROMBANK5 logical ATO1: typed epoch/sequence, actual readback SHA
and host pin/acknowledged RUN verified. Next: relative 32-bit bus
staging/capability discovery with a trusted outer lease and reset/CDC
review; only after this, review Qsys bridge address plan and separate
Quartus candidate and native GUI/audio/physical acceptance. No automatic
board programming or boot update.
Exact logical GUI/PSG launcher acceptance is now present: full
854x480 RGB332 frame scaled to 720p and actual mouse close plus
normal-timer digital PCM tone. Next logical graphics tests should
extend to file-backed Editor/Writer/Calc launches through real
sector mailbox, shared GUI API and concurrent graphics/PCM DMA,
not conflate standalone tone with four-channel physical playback.

M10-ROMBANK6: relative ATB1 narrow bridge and pinned host client
verified. Next review the actual generated Qsys/LW map and define a
separate opt-in board profile, hardware lease/reset and CDC/ordering
contract, then synthesize/fit/STA and request physical testing only
after safe independent evidence. Continue native BASIC/OS software
independent of the physical blocker.

SDK0.14 native character functions and slices implemented. Continue
cooperative native INPUT design and/or typed string comparisons while
keeping atomic output and immutable source semantics. Next hardware
step independent: reviewed HPS/Qsys mapping, outer lease/reset/CDC
qualification, opt-in Quartus candidate. Physical acceptance still
open; PC SDK14 is not a programming bitstream.

SDK0.15 native IF/WHILE string comparisons implemented with all six
relations, quote-safe and strict type checking. Next program language
priority is cooperative INPUT (explicit visible prompt, cancellation,
resume and transactional output semantics), or documented bounded
conversion/search while preserving the original native/app distinction.
Physical HPS/Qsys mapping and Quartus remain independent.

SDK0.16 cooperative numeric INPUT integrated in the PC candidate,
including strict signed decimal, native shell, and direct TEXT/GUI
editor. Continue bounded numeric/string functions or explicit
language/app unification. Dynamic string heap, string INPUT and
native APP compiler remain separate milestones. Physical hardware
acceptance remains independently open.

Native INPUT literal labels integrated, preserving SDK16 behavior;
continue bounded string/numeric functions or shared native app API.
Full physical banked ROM / HPS / board qualification still independent.

Native BASIC MOD integrated; continue bounded string storage and
text input or shared language/APP API. Physical HPS/CDC and board
acceptance remain separate.

Native BASIC string INPUT candidate integrated with bounded
immutable arena. Continue typed VAL/CHR$ or explicit string
operations and APP language integration. Dynamic concatenation,
garbage collection and physical acceptance remain separate.

SDK0.20 candidate: VAL(A$) native signed decimal parsing verified
in isolated and synchronous linked RTL and browser; follow with
bounded string concatenation / STR$, then native app/UI integration.

SDK0.21 candidate: native STR$(numeric expression) signed decimal
formatting and immutable allocation. Continue native string
composition / app workflow and integrated hardware qualification.

SDK0.22 candidate: native string literal/scalar concatenation
and long slice/compare. BASIC page1 7835/8192; next prioritize
bank repartition/shared APP API instead of ad hoc language growth.

M10-ROMBANK7 logical asynchronous relative ATB1 ingress and fresh
trusted lease. Next physical step reviewed generated Qsys LW
address/clock/reset ancestry and separate opt-in fit/STA; upstream
reset/drain proof and board validation remain required.

SDK0.23 candidate reclaims 1322 words of BASIC page1 by moving
expression code to common, adds native printable CHR$. Next use
remaining room for language/API integration and hardware profile.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

M10-ROMBANK8: direct relative LW source profile and portable
generated-output review/test fixture complete. Next: review the
actual new Platform Designer output and prove transfer/reset
lifetime; implement separate guarded board binding and exact fitted
bundle timing constraints only after that evidence. Continue
independent OS/language/graphics work while physical evidence waits.

SDK0.25: use existing APP bytecode to support practical editable
bounded strings through both host compilers. Next extend explicit
APP string expressions/standard widgets or other shared language
front ends without changing the existing behavior; maintain exact
native ROM/SDK regression and independent physical profile.

SDK0.26 adds native APP preview diagnostics without ROM
changes; next prioritize shared APP input/data handling and
language front ends with regression-preserving bytecode.

SDK0.27 adds native dual-presentation line-edit example with
checked substring helpers. Next: practical string comparison /
numeric conversion or other independent language/OS improvements.

SDK0.28 adds app numeric-text conversion; next higher-level
control/data handling or string comparisons to make BASIC apps
more expressive. Physical M10 acceptance remains separate.

SDK0.29 adds string conditions for input-driven applications.
Next: general bounded string concatenation / conversion or
independent OS/network integration steps; board validation separate.

SDK0.30 completes bounded two-operand string composition.
Next: improve application data handling and native OS integration;
physical combined FPGA/DDR/HDMI acceptance remains open.

SDK0.31: APP MOD parity with native batch BASIC, a cyclic counter
example and consolidated user test list. Next: larger practical
OS/application capabilities or M10 integration, no physical access.

M6n2d10a bounded portable C packet runner passes exact fixture
and actual three-clock NIC co-simulation. Next: composable bounded
RX/TX frame service over this runner and offline backend, then
independently proven trusted HPS provider and physical ETH0 gate.

M6n2d10b/c/d and M6n2d11a logical C lane/frame and offline one-slot
loopback pass exact unit and actual three-clock NIC integration. Next
independently verified trusted HPS owner/lifetime provider, physical
address/clock/CDC/STA and optimized bulk transport before actual ETH0.
Do not confuse local PTX or loopback with physical wire delivery.

M6n2d11b/c logical tagged ordinary bus and portable per-word provider
contract pass actual adapter/NIC tests. Next trusted real HPS identity
provisioning with per-edge fence and reviewed platform binding;
physical CDC/STA, optimized frame transport and ETH0 remain open.

SDK0.32: case-normalized APP input with ASCII UCASE$/LCASE$; previous
APP/ROM/batch compiler and native widget paths remain intact. Next:
broader practical application/API support and M10 integration, with
separate physical qualification.

M10-ROMBANK8-R2: simplified source-generation evidence workflow.
Next real Standard 25.1 Qsys output with exact log/metadata/HDL
review; only then platform integration and physical qualification.

M6n2d12a managed source authority allocates leases locally in retained
logic. Next actual coherent session publication and protected observation/
per-edge identity plumbing, then independently qualified external
fence and real ETH0 transport. Default board integrations unchanged.

M6n2d12b coherent privileged authority observation and portable C
snapshot client verified. Next efficient exact-tagged packet bulk
transport with bounded local ownership and reviewed fencing; actual
accepted-session publication, external HPS per-edge guarantee,
physical CDC and ETH0 remain independent.

M6n2d12c improves per-word authority check cost without changing
ownership rules. Use the measured remaining deadline gap to guide
actual burst/FIFO transport; 4,096-clock default and physical
throughput unqualified.

M6n2d13a pre-effect 32-bit block RX staging solved logically. Next
explicit leased handoff from immutable full snapshot into actual NIC
guard, retain accepted ownership and no replay across fence. Do not
claim a wire throughput result from standalone staging.

M6n2d13b local bulk-to-NIC RX handoff verified. Next factor/reuse
the exclusive scheduler under the combined managed NIC owner and
add a similarly bounded TX snapshot transfer; ensure source/reader
identity and accepted write ownership survive all clock/lease fences.
Do not enable default hardware profile or conflate local clocks with
physical wire performance.

M6n2d13c combined optional local guard integration verified. Next
provide a bounded TX word/block snapshot extraction path that uses
the actual guard's immutable captured bytes, exact ticket/lease,
explicit completion and retained drain. Then bind protected bulk
transport across independent HPS and NIC clocks without changing
production watchdogs or existing physical profiles.

M6n2d13d optional actual combined RX upload and TX word extraction
verified locally. Next bind protected bulk request/response transport
across independently clocked domains with exact per-edge identity
and explicit bounded mailbox ownership/drain; reuse existing
supervisor/authority. No physical register apertures or hardware
profile changes before verified vendor and role acceptance.

M6n2d14a actual pre-effect stage crossing verified independently of
NIC. Bind same exclusive destination stage port to actual combined
frontend, requiring round-trip stage transport stop/drain before
local launch; preserve actual NIC on transport revoke/reset.
Then address protected terminal and TX word path and coordinated
management, physical constraints/privilege separately.

M6n2d14b optional actual NIC behind protected stage CDC verified;
launch/terminal and TX word path still local. Next protect actual
launch/terminal transaction and TX word envelope across clocks,
without treating transport reset as permission to repeat an
accepted NIC operation. Preserve exact ticket/authority/drain
and independent management channel; perform vendor timing review.

M6n2d14c actual protected launch/terminal mailbox verified under
real NIC; next bind as independent control run/stop lifecycle
under the staged frontend, require both raw reply drains and actual
NIC/peer proof before fresh open. TX word transport and physical
role/constraint acceptance remain subsequent.

M6n2d14d actual remote RX start, staging and terminal protected
transport/lifecycle verified. Next protect TX word request,
descriptor/held word and terminal operations across clocks while
retaining actual ticket and explicit completion. Integrate with
same real session and independently proved TX transport drain,
then trusted authority provisioning/vendor/physical acceptance.

M6n2d14e isolated actual TX word CDC verified. Next M6n2d14f:
bind it as a third independent lane to actual dual RX remote
frontend and prove all three transport stops/drains plus actual
owners and genuinely fresh peer evidence before new session.
Extend candidate endpoint inventory; production local authority,
physical HPS MMIO/ETH0 and vendor fit still separate.

M6n2d14f three-lane actual NIC digitally verified including
candidate endpoint inventory. Next M6n2d15: construct trusted
production local authority and typed host service adapter for the
three lanes, separately verify coherent session/proof grants,
reconciliation of actual accepted operations and bounded drain.
No physical HPS MMIO/ETH0 enable without separate qualification.

M6n2d15a protected grant handoff with actual lease allocator
complete as isolated optional block. Next M6n2d15b: bind trusted
allocator/handshake to one actual remote NIC; separately mask
ordinary source requests with request-authorized gate while
historical reader remains intact. Derive local destination
quiescence from actual NIC plus three transport stop proofs.
Independent genuine local peer confirmation for grant and
NIC session opening; never synthesize peer proof from drain.
Typed host service and physical HPS/ETH0 integration follow.

Documentation decision 29 Dec: maintain an independent Atlas BASIC
beginner textbook, teaching system services explicitly (native
console, APP profiles, ROM widgets, event queries, ATX2 OS calls,
storage and memory limits). Keep design history and language
reference there; system handbook retains shared OS/ABI architecture.
Future SDK editions should link the separate current volume.
M6n2d15b actual NIC authority binding remains next technical step.

M6n2d15b actual optional authority/three-lane NIC binding complete.
Next d15c: combined post-fit constraint preflight for grant + all
three lanes as one transaction, 28 scalars and nine data bundles;
independent exact endpoints, clock role and reset recovery review.
Then trustworthy physical provisioned lifetime/peer and typed host
service exercise. No HPS/ETH0 live access or physical M10 signoff.

M11 now started before physical M10 acceptance per the revised
1.0 plus M11 objective. M11a Atlas C 0.3 console subset tested,
independent beginner textbook and C kit provided. Next M11b:
implement bounded integer multiplication/division/modulus and
shifts with precise 16-bit semantics, actual guest tests; then
arrays, functions and explicit ABI, followed by the shared
ATX3 TEXT/GUI application profile. Begin with existing compiled
bytecode/ROM rather than new hardware, and keep native compiler
distinct from the PC crosscompiler. Continue 1.0 physical
integration/acceptance preparation in alternating cycles.
Next hardware step still M6n2d15c combined timing preflight.

M6n2d15c combined timing preflight complete as mock-verified
candidate. Next hardware M6n2d15d: bind trusted local lifetime/
peer provisioning and typed host service into actual authorized
three-lane NIC path with offline end-to-end validation; work toward
the source-only Platform Designer integration and physically verified
clock endpoints. No board QSF inclusion until reviewed; no invented
MMIO addresses or physical signoff. Next independent language cycle:
M11b integer arithmetic in the existing bounded C compiler.

Runtime 0.39 native DIR wildcard request completed in the
current opt-in banked emulator profile; legacy profile unchanged.
Preserve this when advancing M10/1.0; physical timing and board
acceptance still open. Include practical mask examples in next
independent BASIC textbook revision.

M11b complete: multiplication and shifts (Atlas C 0.4).
Next C increment: bounded signed/unsigned division and remainder;
specify divide-by-zero behavior before assigning any new ABI or
run-time fault. Then arrays/functions and AtlasGEM/AtlasDOS API.
Current AtlasGEM/AtlasDOS architecture is planned, not a released ABI.

29 Dec priority agreed: AtlasDOS and shared ROM-resident graphics/
application services first. DOS1a isolated iterator native CPU RTL
passed; next actual mount/metadata and trusted app dispatcher binding,
then read-only file handles, persistent transaction-safe write format.
Use GEM/GFA BASIC as historical functional references and NVDI as
performance inspiration, with own ABI and measured visual workloads.
Continue hardware integration and M11 in independent cycles.

New user requirement: M7r Resource Designer integrated with AtlasEdit.
M7r1 offline PC prototype and actual AtlasEdit copy/preview adapter
complete, independent canonical .ARS resource model, actual BASIC
APP export. See Spec/atlas_resource_designer_v1.md for audit. Before
final OS ABI release: AtlasDOS persistent resources, typed ROM
window/menu/dialog/alert, focus, editable fields, checkbox/radio,
list/dropdown/scrollbar/sliders, icons/resources; NVDI-inspired
rendering. Later native Designer and language-specific code generators
after the corresponding ATX3 compiler profiles. Generated and
handwritten content kept separate. Existing C/Hardware track intact.

M7r1b: eight mouse-resize handles verified in PC Resource Designer.
Sebastian reconfirmed the final designer is a visual assistant within
the native AtlasEdit application (source/design view, auto language
selection, separate editable resource and generated source).

DOS1b isolated actual directory-parser metadata/iterator binding verified.
Next AtlasDOS step: protect a bounded metadata snapshot (256 × 5 words)
in an explicitly reviewed data-bank window, avoid repeated full scans for
interactive listings, bind trusted mount/owner lifecycle and disjoint ROM
overlay/RAM, then typed app read-only handles and bounded data reads.
Retain existing filename-cache stride, no public SYS before full tests.

M6n2d15d typed bulk C and Linux lifetime candidate verified with
the actual authorized RTL offline. Next Ethernet gate: review and
bind actual trusted board-specific non-rollback lifetime source,
separate grant and NIC reset/peer proofs, protected bounded typed
HPS provider and physical constraints; no ordinary grant controls.
No live networking until actual hardware acceptance.

DOS1c actual synchronous CPU/bank-window snapshot candidate complete.
Reviewed candidate RAM3200..3517, data bank218, fourth instruction
page capacity (3,171 words; 955 current common words free).
Next bind actual common parser and typed dispatcher via checked
selector-preserving call/return gate, trusted immutable-media lease
and exclusive bank ownership; verify dynamic RAM/IRQ bounds and
full SDK. Then read-only data handles and transaction-safe writes,
shared ROM widget APIs and C compiler remain parallel priorities.

DOS1d1 parser staging linked in source-only full SDK candidate: 23,908
common and 549 fourth-page words. Next bind DOS1a owner iterator and
DOS1c checked snapshot read to the same guarded call/return mechanism;
actual internal dispatcher enforces private stage/current lease,
teardown and handle generations. Then trusted provider/global indirect
bounds, streaming file reads and transactional writes. Physical
acceptance, shared ROM widgets and C compiler remain open.

DOS1d2 completes the source-only linked directory metadata iterator
consumer and internal owner dispatch; common 24,151/24,576, page3
2,800/8,192 words. Next real trusted owner/lifetime boundary and
bounded file-data reader, streaming byte lengths/CRC and isolation
from legacy sector ownership. No public API until authority and
buffer bounds proven. Transaction-safe writes, shared ROM widgets,
M11 compiler and physical hardware integration remain open.

M11c complete: Atlas C 0.5 signed/unsigned division and remainder
on unchanged ATX2, verified C05 offline kit and separate textbook.
Next C increment: small bounded scalar arrays with precise indexing
and failure semantics, then function calls/frame layout and shared
AtlasDOS/graphics service bindings as their contracts mature. Return
to AtlasDOS file-data handle and shared system libraries next cycle.

DOS1d3a native bounded file staging with actual sector HAL/transport
verified (isolated candidate). Next DOS1d3b bind checked DOS1d2
metadata and owner to fixed common/page3 file-service gate without
app-supplied raw extent. Serialize legacy HAL ownership and revoke
the file slot on header/lookup/owner teardown/reset. Recheck bound
RAM and protected data bank candidate globally; keep actual SDK and
M10 physical provisioning separate. Larger files and persistent writes
need separately validated streaming/transaction protocols.

DOS1d3b checked match-ticket and file stage linked on private
SDK32/0.39 candidate; actual CPU/sector transport tests and
unarmed SDK regression pass. Before public file ABI, prove real
owner/immutable-media authority, deferred legacy/IRQ/global
scheduler ownership and reset/DDR boundaries. Need candidate ROM
budget review (266 common words free) and persistent transaction
format. Continue shared graphics/application widgets and M11
bounded arrays/functions independently while physical acceptance
remains open.

M11d: bounded one-dimensional Atlas C local arrays complete.
Next C steps: bounded functions and explicit ABI before pointer
semantics or real shared application API. Continue shared AtlasDOS,
ROM graphical services and physical M10 qualification independently.

GFX1a verified: exact descriptor comparison candidate. Next GFX1b
single-use visible-front provenance guard and full invalidation
rules. Do not publish the stale inactive pixel surface after a
no-op. Then banked ROM link and full native render regressions.

GFX1b one-shot receipt and actual linked flat-profile reuse pass.
Next GFX1c page-banked candidate for current SDK32 generic apps:
separate scratch allocation and fixed overlay gates, context changes
and IRQ control, explicit fallback for Editor/Writer until dependency
proof, actual extracted desktop tests. Physical acceptance separate.

GFX1c current-profile generic banked receipt verified. Common only
21 words free; next GFX1d reclaim common ROM with verified placement
before additional resident GUI dependencies, then prove Editor/Writer
rendering identity and bounded dirty-region/bitmap cache services.
Continue AtlasDOS owner/write transport and M6n2d15d/M11 in turn.

M11e: bounded nonrecursive functions and documented inline convention
complete. Next compiler scope: explicit callable ABI or another
bounded useful feature (early return control-flow proof, richer
data structures), before pointers and native C GUI integration.
Next independent hardware M6n2d15e (d15d already verified), then
shared ROM budget and rendering/AtlasDOS authority.

M6n2d15e reproducible ARMv7 host archive and real RTL co-sim complete.
Next hardware: protected bounded typed HPS provider with real
board-specific monotonic lifetime, independent actual grant/NIC
peer evidence, aggregate drain and verified address/privilege
mapping; no guessed physical mapping. Proceed independently with
GFX1d common ROM reclaim and AtlasDOS trusted owner/write path,
then M11 C callable ABI/early returns.

GFX1d common space reclaimed: 496 words free; cold cursor init
now page2, hot paths unchanged in RTL cycle ledger. Adopt paired
system-clock performance contract for shared ROM routines. Next
prove Writer-specific renderer identity and then dirty-region
and glyph-cache service; continue AtlasDOS real trusted owner/
lease and transactional write, M11 and protected HPS path.

GFX1e verified narrow plain Writer no-effect reuse with exact
renderer dependency pins, source guard, actual paired functional
and logical RTL gate ledgers. Next GFX2 dirty-region design:
prove exact front/back copy/coherence then changed-frame partial
repaint/glyph caching and measure typing/scroll at identical
fonts/content. Continue independent AtlasDOS real trusted owner/
lease and write path, M11 and physical HPS provider.

DOS1e real native ATX3 owner issuance and bound private gate
complete, source-only. Next AtlasDOS: trusted immutable media
lease and verified metadata snapshot preservation across actual
read-only executable lookup; then explicit scheduler-safe
pending drain/cancel and typed public read API, transactional
writes. Common only 134 free/page3 664 free; reclaim further ROM.
Continue changed-frame graphics, Atlas C and physical HPS work.

M11f: early structured value-return control flow complete,
including an explicit per-inline-expansion join, native regression
and paired source-form cycles. Next M11: reusable nonrecursive
callable ABI with bounded frames/return discipline and measured
code-size/cycle tradeoffs, or other bounded data support on current
ROM. No pointers/GUI/native compiler yet. Continue DOS1f trusted
immutable lease and GFX2 changed-frame coherence; physical acceptance
remains independent.

DOS1f0 reclaimed 206 common ROM words by exact shared cleanup, not
bank relocation. Next DOS1f actual immutable media provider and
snapshot-preserving verified executable lookup, then safe pending
drain and typed public operations. Continue GFX2 changed-frame
coherence and existing M11. Next independent ARM HPS performance
baseline/profile (C/ARM ABI, real board cycle measurement separate);
actual HPS protection and physical M10 remain open.

HPS-PERF1 CPU-only codec profiling and portable C optimization
complete, pinned trace-unit regression budget. Later profile actual
board-side CPU cycles and bus latency with protected provider;
do not infer physical performance from QEMU. Next independent
ROM capacity: user-approved eight 8K-page isolated candidate,
keeping four-page profile and common 24K/CPU 32K-word layout,
including expanded selector/page-count/address/loader proof.
Then DOS1f trusted immutable lease, changed-frame GFX2 and
centralized descriptive error diagnostics with measured costs.

Approved ROM capacity direction: eight 8K-word instruction pages
(176 KiB total physical store; CPU-visible 64 KiB unchanged).
Preserve legacy four-page behavior, expand physical word addresses
and loader counters to at least 17 bits and page count to 4 bits.
Use cold diagnostic/help/library overlays first. Later, rarely
needed modules may load from SD after validated files/loader and
execution-ownership checks; no arbitrary raw code loading.
Suggested SD interoperability architecture: HPS-managed FAT32
exchange partition with an AtlasFS/AtlasDOS abstraction, not a
native FAT implementation yet. Durable and validated file exchange,
power-failure handling and physical SD/boot tests remain open.

M10-ROMBANK9a isolated eight-page core passes; next ROM capacity
step: versioned offline 8-page manifest and linker (4-page IR1
unchanged), then fail-closed wide logical loader/host protocol,
whole-system integration and actual Quartus resource/timing fit.
Only validated cold routines move to additional pages; preserve
cycle budgets and Common RAM/ROM ABI. No physical deployment yet.

M10-ROMBANK9b versioned offline format/linker verified. Next
distinct wide typed loader capability and transport contract:
17-bit request address, write/readback counts and 4-bit page
count throughout RTL/client/status; full SHA-256 integrity and
lease failure/revocation. Preserve ATO1/ATB1 and default IR1.

M10-ROMBANK9c wide logical RTL transport and independent SHA
verified. Next explicit ATO2 host/client with typed bounds
and compatible logical adapter, pinned IR2 verification before
any access; no fallback to ATO1. Then distinct wide register
and CDC/top physical integration.

M10-ROMBANK9d explicit ATO2 host and isolated actual CPU verified.
Next ROM expansion step: distinct ATO2 wide register envelope and
CDC with explicit profile gating; preserve ATB1. Interleave AtlasDOS
immutable snapshot ownership, graphics dirty regions, error catalogue
and M11. No physical programming or eight-page SDK yet.

DOS1f1 emulator media provider owns a real private copy, proves
read-source identity, preserves identity over ordinary executable
lookup, revokes on actual mount/reset/media replacement. Next
guarded provider-backed native snapshot lifetime and metadata
preservation through executable LOOKUP, before public DOS SYS.
Physical HPS lease/drain/write acceptance still separate. Interleave
dirty-region graphics and diagnostic status contract with M11.

GFX2a exact native dirty-caret capture and isolated masked-word
primitive verified. Next GFX2b: protected per-surface receipts,
bounded saved underlay capture and repair on actual inactive bank
path, invalidation of all alternate producers, safe PRESENT token
and whole event-to-present paired regression. No front transfer
or raw guest service; preserve fixed cycle budgets and ROM layout.

ERR1 diagnostic source and opt-in native BASIC message path verified.
ERR2: verified fresh native terminal diagnostic record, explicit
unknown/quarantine/fail-stop path, then shell/FS/GUI and OS service
routing; optional detailed reason/recovery/data contract in checked
cold ROM banks. Preserve hot paths, never trust bare status number
or stale RAM. Reconcile immutable-media owner before next SDK.

DOS1f2 host receipt verified on exact native mount and ordinary
executable LOOKUP. Next DOS1f3: distinct staging-only native marker
and fixed provider-backed lease, actual independent protected
record readback before publishing native metadata authority; no
guest-generated grant, no public SYS or physical media. Preserve
previous proof on only verified LOOKUP, revoke on any mismatch.

GFX2b bounded native strip capture/restore/paint verified. Next GFX2c:
audit phase-local scratch and persistent two-surface underlay allocations,
typed ownership/generation lifecycle, invalidation on all alternate
renderers, font/geometry/app/mode/reset changes. Integrate with exact
native dependency checks and coherent PRESENT, pixel-for-pixel and
paired full-event budgets. Never link the isolated test ABI unchanged.

M11g bounded statically shared call bodies complete (optional size-saving
lowering; inline remains default for lower cycles). Next M11h: measure
and reduce shared return dispatch overhead, keep invalid IDs fail-closed
and exact legacy binaries; or extend bounded data types with user-visible
examples, native guest and actual RTL. Hardware/native C compiler and
shared GUI API remain independent release gates.

HDL-NAME1 portability correction verified against exact paired regressions;
next M10-ROMBANK9e distinct eight-page ATB2 relative 32-bit register bridge
and protected CDC integration, preserve ATB1; actual Quartus hierarchy,
fit and timing remain an independent release gate.

M10-ROMBANK9e ATB2 separate same-clock wide register bridge verified.
Next ROMBANK9f typed ATB2 host-client (explicit profile, coherent split
counts, complete 13-field staging, pinned image/hash and ACK binding),
actual protected register CDC and reset/lease loss, no fallback to ATB1.
Actual physical HPS/Qsys, fit/timing and integrated eight-bank release
remain separate acceptance gates. Continue AtlasDOS/GFX/ERR priorities.

DOS1f3 stage-only native capture verified. Next DOS1f4 distinct
publication handshake checked against current provider/epoch and actual
protected readback; test denied and authorized private queries, stage
revocation across mount/lookup/reset and independently budget cycles.

M10-ROMBANK9f explicit same-clock ATB2 host client verified.
Next ROMBANK9g: bind the distinct ATB2 to the protected asynchronous
relative 44-bit CDC bridge, test two independent clock ratios,
stale strobe, stopped-host reset, backpressure and exact lease-loss
against a matching RUN ACK; eight-page real store and wide counters.
No physical HPS/Qsys binding until independent fit/timing acceptance.
Rotate with DOS1f4, ERR2 and shared ROM graphics/GUI work.

ERR2a separate trusted functional-host evidence verified. Next ERR2b:
use the actual lifecycle reference to define an independently allocated
native compact diagnostic record, status-last/freshness checks across
app, reset and media lifecycle; measure normal and error native CPU/RTL
paths before linking into a combined ROM. Route device/GUI/AtlasDOS
error producers independently. Continue DOS1f4, ROMBANK9g, GFX and M11.

DOS1f4a one-use publication preflight verified at actual shell response
and native bank gate; both marker4/state4 are deliberately nonauthorizing.
DOS1f4b: separate native publication transition to a reserved ready
state, bind live trusted provider and owner stamp, test actual native
QUERY/FILE under grant/revocation, never infer authority from a stage or
check receipt. Bank3 is now 8,025/8,192 words in the isolated candidate;
consider cold relocation to eight-bank ROM and preserve hot path budget.
Continue ROMBANK9g / shared graphics / ERR2b / M11.

M10-ROMBANK9g actual ATB2 crossed relative register path and isolated
native eight-bank CPU verified; prior ATB1 and default project files
unchanged. Next ROMBANK9h: explicitly select IR2/eight-bank for the
actual AtlasOS-derived functional/RTL candidate, preserve exact prior
IR1 common and banks by default, add checked reserved/cold pages
instead of silent profile upgrading; document and exercise real cold
cross-bank services. This enables DOS1f4b growth while page3 is tight.
Separate source-only ATB2 Qsys binding, reviewed 44-bit endpoint/reset
constraints and trusted HPS supervisor/host access reconciliation still
required before a real hardware test. Rotate with DOS1f4b, graphics,
ERR2b and M11 per priorities.

ROMBANK9h explicit eight-bank AtlasOS-derived cold relocation verified:
native preflight is now in bank4 (7,595 spare words), bank3 has 662
spare, ordinary budgets exact, two checked far transfers cost 34
cold retirements. Next DOS1f4b: use this isolated IR2 capacity to
re-establish trusted current directory proof across legacy loader
LOOKUP and actual app-owner issuance, then implement distinct checked
publication and exercise actual owner-stamped native QUERY/FILE.
Do not treat checked4/marker4 as permission; retain revocation and
independent readback. Later explicit ATB2 HPS/Qsys source/constraints
and board fit/test. Rotate with graphics, ERR2b and M11.

DOS1f4b1 explicit eight-page legacy LOOKUP recheck verified. Old MOUNT
check revoked before lookup; distinct native marker5 → checked4 only
on actual verified successful lookup. Next DOS1f4b2: bounded suspended
proof across verified app load (including actual file result/checksum,
no arbitrary raw payload), actual `SHELL_APP_START_MODE` owner and
state14. Add separate marker6 publication after exact proof and live
owner revalidation; demonstrate private owner-stamped QUERY/FILE,
revocations and budget before public SDK SYS. Rotate graphics, ERR2b
and M11 next per priorities; physical ATB2/HPS/Qsys and FPGA fit open.

GFX2c capture-only native receipt candidate verified, not a dirty-render
release. Priority next: actual 251-line BASIC index overwrites older DOS
scratch 3200..3615 and phase-local 3616..3839. Both current DOS1f0 and
GFX2c trap when next LOOKUP enters RAM3277 guard (834). Audit actual
index and live service/owner/epoch lifetimes; relocate or preserve
protected state across the exclusive BASIC phase, safely revoke all
read/GUI authority, maintain high-water protection and actual HAL drain.
Do not blindly reset a busy flag. Prove long BASIC → actual RUNGUI,
MOUNT, lookup and reset in real functional/RTL regressions before
combining GFX2c with DOS1f4b1 or granting repair. Then exact static
scene/font comparisons, protected inactive strip restoration/capture,
full paired Writer/PRESENT clock budget. M11h/ERR2b remain next in rotation.

BASIC1PHASE: isolated baseline and combined GFX2c actual long BASIC,
INPUT/error/normal termination and next real lookup/app regression passed.
Next integrate the distinct exclusive phase with DOS1f4b1's checked4,
revoked host lifecycle before DOS1f4b2; regenerate exact observation PCs
and prove no stale authority. M11h/ERR2b continue independently. GFX2c
repair remains blocked by exact immutable scene and inactive ownership
proof, plus common ROM capacity (3 words free in combined profile).

M11h complete for independent C10 fast shared return lowering; compiler
default and C09 bytes preserved. Next focus returns to DOS1f4b1 native
BASIC phase propagation and the common service API; C remains a
bounded PC crosscompiler with no complete GUI/file ABI. Repeat C10
actual DOM test and canonical book build when Chromium IPC is available.

DOS1f4b1-PHASE verified independently. Proceed with DOS1f4b2: bounded
suspended metadata proof carried through the actual verified app-file
load (record-specific content/size/checksum and exact decoded store
trace), actual owner issue and state14; separately publish owner-bound
private proof only after no stale/partial/failed payload. Distinguish
legacy metadata recheck and BASIC phase from future reader authority.
103 spare common words: place cold validation in free ROM pages if
necessary. Next independent graphics/cycle/error/M11 steps continue;
combined GFX2c capture remains separate, no hardware release.

DOS1f4b2a host application payload proof verified; no native authority
and exact instruction store retained. Next DOS1f4b2b: controlled distinct
marker6 request, cold native gate verifies live owner, exact independent
metadata generation/lease/records and actual loader proof before
READY2/owner-bound private QUERY/FILE. Avoid overclaiming host identity
as physical protection; retain conservative BASIC and owner revocation.
Common ROM only 103 words free, plan cold page dispatch or move cold
routines; actual synchronous native tests and detailed cycle budget.
Rotate GFX repair, ERR2b and M11 as agreed; physical M10/Qsys open.

RTC/AtlasDOS timestamp acceptance: distinguish elapsed timer/calendar
from accepted wall time. Physical backed time source remains unverified;
require explicit software clock-validity (accepted RTC/manual offline
setting/optional network sync) before durable timestamps. Never use a
real-looking reset date as evidence of set time. Preserve existing
atomic date+time commit and timers; define unknown-timestamp policy and
clear setup message. Test absent/invalid source and valid offline manual
source independently; cold power-off retention only in later physical
acceptance, no assumption or new MMIO allocation here.

DOS1f4b2b isolated native owner-bound publication and private QUERY/FILE
fixture verified. Before adding public API, reclaim common ROM space
(3 words free): identify cold routines, move with checked bank return,
verify explicit profile and hot cycle ledgers. Next exact private file
payload binding: actual immutable expected selected record/extent,
HAL line and decoded read/write checks, not only sum16/padding and
protected bank219 readback; test stale/changed same-checksum data and
status-last revocation independently. Then public OS ABI and language
bindings, readable errors/timestamps, GFX repair and M11 in agreed
rotation. No physical or production claim.

ROMBANK9i reclaimed 267 common words with checked cold diagnostics
and unchanged hot command/Writer/BASIC paths; 270 words now free.
Next: DOS1f4b2c exact private-file-payload binding (selected immutable
record/extent, every actual HAL word, staging and protected bank219
readback; stale/changed same-checksum data, padding, status-last
publication and revoke). Prefer remaining page4 space and host-only
proof where appropriate; do not expand hot common paths silently.
Public SYS/read-write API and FAT32/SD interoperability remain
separate. Continue shared graphics/widgets/ERR2 and M11 rotation;
do not infer physical/DOM release from offline candidate tests.

DOS1f4b2c exact host-side private file witness verified. Next qualify
native/HPS independent file-data trust and public read handles; implement
transactional persistent write/directory services with bounded retry,
timeouts, write-protect/blocked-range failures, verified readback,
flush/reopen, power loss/restart, explicit error outcomes. Separate
confirmed unusable logical clusters from temporary failures and internal
SD-controller defect management; FAT32 exchange and allocation avoidance
are separate, no premature permanent bad-cluster marking.

Further software scope: LAN-only authenticated FTP transfer restricted
to an explicit exchange area, only after reliable writes and networking;
later SFTP. Native lightweight graphical HTML/image/link browser is a
possible follow-on, not full modern web or streaming compatibility.
AtlasEdit Markdown source and formatted preview using a defined
implemented subset (headings/emphasis/list/quote/code/link). Original
humorous retro graphical adventure (own assets, characters, puzzles)
and block-breaking game as an integrated native graphics/input/sound
test after core API/desktop. Desktop integration and physical M10/Quartus
candidate qualification remain priorities, not yet a release.

DOS2a host generation transaction verified. Next connect an explicitly
qualified HPS/native interface and authority to the regular hosted
generation store, keeping pinned read-only mounts consistent and
separate physical SD/FAT32 exchange; implement native public operations
and failure/timeout/status semantics rather than expose generic raw
WRITE. Controlled remount and physical acceptance remain separate.

Before freezing Hack+ 1.0, add recurring HW/SW/HPS codesign reviews:
same operation across FPGA custom logic, fixed HPS hardware controllers,
Hack+ assembler and ARM software. Compare total end-to-end logical
clocks/retirements, setup/MMIO, memory/bus stalls, transfer, concurrency,
FPGA fit/resources and actual deadlines. Prioritize multiplication,
division/MOD, metadata CRC and directory scan, block/glyph drawing
and real-time I/O. The once-per-owner 1.146M additional functional
guest retirements are a workload to decompose, not a measured CRC-only
cost. Preserve compatibility and hot-path budgets; only move functions
when paired evidence justifies the tradeoff.

CODE1 evidence: prefer serial CRC local acceleration, then
integer math, retaining software fallback and existing security
and classic-mode gates. Separate optional binary32 FPU feasibility:
measure actual Cortex-A9 hard-FP/libm (scalar and batches), bridge
roundtrip, exact rounding/domain/accuracy, FPGA fit and time;
compare native alternative. Vendor reference only, no decision to
change language numeric types or add an FPU to 1.0 until evidence.
Keep storage/network policy in software, use existing DDR/SD/MAC,
keep real-time video/audio/IRQ/timer in FPGA. Repeat review at
integration gates. Resume DOS/public file API, physical M10/desktop
and M11 independent priority, with serial CRC integration candidate
scheduled before hardware freeze, then optional integer test.

CODE2a isolated CRC command/driver candidate verified, next
actual opt-in top decode and classic isolation, real private
linked owner profile and exact end-to-end fault regression;
no production address allocation/ISA changes until reviewed.

CODE2b default-inert top CRC and independent eight-page owner/
functional host proof qualified. Next combine real top with the
eight-page profile, board/Qsys/physical acceptance and then optional
integer accelerator with unchanged ISA. FPU baseline comparison
separate. No production map or default SDK change. Continue native
file writes, desktop and M11 in parallel milestone order.
Explore ZIP support later: HPS-side bounded software baseline,
profile actual archive workload (container validation, DEFLATE
LZ77/Huffman, memory and SD/bridge time); FPGA only if justified.
ZIP reflected CRC with final XOR is a different variant of CRC32
from Atlas metadata. [DEFLATE specification](https://www.rfc-editor.org/rfc/rfc1951.html).

AES1a resumes desktop integration: reusable native modal message service
and shared frame renderer verified in isolated and combined functional
fixtures; next reserve scratch and cold ROM page/gates, connect actual
shell/owner lifecycle, PRESENT receipt and pointer rearm, then expose a
versioned bounded app-level alert service. The real application remains
paused until old scene and ownership are restored. Follow with menu/window
and file chooser, common BASIC/C/Python bindings and practical file manager.
Continue DOS2a/native safe writes, hardware M10 and M11 as agreed. Repeat
codesign audit using existing HPS hard DMA/SD/MAC, cache/DDR path and ARM
VFP/NEON before deciding new FPGA engines. Simple memory protection is a
separate feasibility study; HPS JPEG/MJPEG before FPGA video decode; no 3D,
NPU or standalone audio DSP in current 1.0 gate. No unapproved ISA changes.

AES1b actual linked F2 help from generic GUI app verified, private
PC-only test package available. Next reclaim common ROM (21 words free),
then generalize protected modal lifecycle and public app API with explicit
owner/receipt and Editor/Writer support; modal paint should eventually
use damaged rectangles where pixel-equivalence/authority can be proven.
Menu/window/file chooser and language bindings remain. No production
ABI or physical release inferred. Continue DOS2a/native write, hardware
M10/IR2 and M11 as previously prioritized, with measured codesign reviews.

ROMBANK9j/AES1c: 2,595 cold common words reclaimed, native desktop missing-app
alerts and pre-mode verified file read tested; 1,840 common words free after
feature. Terminal remains placeholder; Files retains explicit TEXT DIR. Full
immutable retained-surface/dirty rectangle path, deeper ATX3 errors, unified
widget API and qualified physical M10 remain outstanding. Prioritize user
reported desktop errors, then native window/menu/dialog control library and
DOS persistence. See Spec/atlas_desktop_missing_app_candidate_v1.md.

AES1d verified PC-only native direct app start/return and visible Text mode
menu (sole desktop exit to CLI); Desktop Escape no longer means TEXT and
old X removed. Terminal and Files graphical placeholders, native file manager
and full dropdown controls remain. User wants boot modality configured
through ATLAS.CONF and graphical settings dialog near project end. Native
boot config is next, then DOS write/GUI services/retained display and M10/M11.

BOOTMODE1 PC candidate verified: native checked ATLAS.CONF boot TEXT/DESKTOP;
settings GUI intentionally later. Recover cold common ROM space before
expanding native Files, DOS persistence and shared widgets; physical M10/IR2
and M11 remain independent acceptance tracks.

ROMBANK9k restores 360 words of common ROM headroom in verified PC candidate.
Next priority: shared AtlasAES Window object table, close and maximize/restore
native controls, exact original geometry, no minimize until multitasking.
Then native Files, DOS persistence and shared widget bindings.

AES2a verified isolated native Window object/table and chrome; next allocate
protected linked RAM/ROM (cold bank functions, hot event paths), integrate
native app titlebar and clipping/translation with existing dual frontends,
actual menu tree, native file manager. MenuBar typed groups, entries,
object references, separators, system shutdown with confirmed safe
persistence and HPS termination; disabled until qualified.

AES2b isolated Window programmable flags/minima, drag capture and actual
native outline verified. Allocate protected table/capture and checked bank
link next, then first real Calc app-window integration with private content
translation and hit tests, Editor/Writer reflow and actual MenuBar. No
public ABI or physical qualification yet.

AES2c isolated protected dual-bank Window transport verified, all AES2b
native browser semantics unchanged. Next audit combined scratch/ownership,
link banked service and native Calc content translation/hit/present
without transient text; later reduce full table reload via a qualified
capture cache. MenuBar and graceful shutdown remain required.

AES2d native Calc client and close integrated with actual desktop launch.
Next connect protected AES2c table to this validated client path via
audited phase-owned RAM and banked service; then actual move/resize/max
plus Editor/Writer reflow and MenuBar. Fixed geometry only in AES2d.
Complete persistent AtlasDOS media-write proof and combined M10 physical
fit/acceptance before 1.0 release; maintain independent M11.

Filesystem first (30 Dec). DOS2b bounded host write lifecycle verified;
next wire trusted native owner/epoch and bounded transfer receipts into
the HPS service, one-shot COMMIT/UNKNOWN reconciliation, atomic explicit
remount and safe revocation. Test create/replace and directory CRUD,
then separate synthetic FAT32 USB path + physical qualification. Never
reuse DOS2a POSIX semantics for FAT32. Dynamic Window, real Writer ODT
(early WYSIWYG) and further Office/ODS/relational DB follow the safe
filesystem; original Breakout-style game and graphical adventure remain.
See Spec/atlas_rc1_writer_office_exchange_v1.md.

DOS2c/d compiled native file RPC and distinct RTL transfer candidate
verified (actual Cortex-A9 QEMU and C/RTL-to-POSIX callback). Next
integrate authentic DOS owner/lease and fresh boot gate, qualified
MMIO/guest SYS assembly and real native CPU traces; qualify deployable
ARM persistent backend with exact DOS2a behavior and explicit remount.
Never use old raw sector writes on a pinned generation. Directory
CRUD and FAT32 USB exchange separate, then dynamic windows and Writer
ODT/Office. No RC1 claim yet.

DOS2e–g qualify retired Hack CPU file-word transport and independent
exact owner admission in two separate simulations, plus software CRC/
echo before ACK. Next: actual single banked AtlasOS ROM linkage with
checked private request construction and receipt semantics, no raw
guest pointers, phase ownership, true independently trusted owner/
boot/recovery and bounded native/HPS transport. The paired CRC cost
(~53–54k extra retires per 120-byte receipt) justifies evaluating the
existing CRC accelerator's reflected-byte mode with a portable
fallback, without silently changing production addresses. Deployable
ARM persistent backend, explicit verified remount, directory CRUD,
FAT32 USB read/write/eject remain filesystem-first. Then native
dynamic windows, Writer ODT, Office and games. No RC1 release claim.

DOS2h–j completes reference journal and native ARMv7-compatible POSIX
generation service, including tested cuts on both sides of CURRENT.
Next: production-linked protected private AtlasOS banked SYS request
construction and receipt verification, phase-owned scratch, real trusted
ingress and HPS supervisor/CDC, explicit fresh remount/owner; directory
CRUD then actual FAT32 USB exchange/eject. Verify costs and fit separately.

DOS2k completes first same-core linked private typed frame and checked
result candidate. Time review: full 512-byte chunk requires 328,107
retired instructions, including bounded software CRC; prioritize
reflected CRC word-mode prototype with exact native paired test and
software fallback. Then actual native caller transaction/name/receipt
binding and foreground buffer lifetime, deployable HPS trusted
boot/lease supervisor and bridge/CDC, explicit real remount and
directory CRUD, then FAT32 USB exchange/eject. No RC1 release claim.

DOS2l verifies measured reflected CRC acceleration with software fallback;
serial provisionally preferred for current polled native transport.
Return focus to file-system delivery: real protected public caller path,
transaction/name/receipt identity and app staging lifetime; independent
durable HPS supervisor/bridge/CDC, actual explicit remount and CRUD,
FAT32/USB safe exchange. No further isolated optimization before this
path unless evidence justifies a new bottleneck. Physical fit and RC1
remain separate.

DOS2m adds a reusable trusted host supervisor around the real
native durable backend and one-clock file transport. Next:
concrete bounded HPS register-command adapter and CDC with coherent
accepted-edge replies and full independent revoke/drain evidence,
production boot/owner witness, native caller transaction/name/receipt
and foreground staging, fresh remount/CRUD, then FAT32/USB.
No physical address allocation or RC1 release claim.

DOS2n concrete relative AFSM C/RTL bridge verified under three
independent clock ratios. Per-word protocol is correctness
baseline. Next bounded full-frame bulk/CDC to cut 344 command
round trips and a native asynchronous wait/continuation instead
of tight CPU polling (slow modeled ratio ≈94.2% of existing wait
budget before actual I/O). Then actual retired guest frontend,
trusted HPS boot/owner/mount, public SYS/app buffer/receipt,
fresh remount/CRUD and USB/FAT32. No physical allocation yet.

DOS2o full-frame AFSB + C adapter + real retired native CPU verified.
Exact wire, 85–96% lower host accesses, 6.45–20.70× modeled
bridge time improvement. Actual delayed-commit test proves old
native polling budget unsafe for persistent I/O. Next implement
bounded async timer/pending/resume with fixed protected selector/
owner/descriptor lifetime; actual public syscall integration,
trusted target boot/mount/remount/CRUD, then USB/FAT32.

DOS2p private opt-in pending state/continuation verified; actual timer
ticks, wrap/expiry, recovery, bounded resumes and ownership checks.
Next: protected actual OS dispatcher integration and application buffer
lifetime/owner binding, then public syscall/receipt and trusted target
boot/mount/remount/CRUD. Physical FAT32 USB/eject remains a separate gate.

DOS2q fixed autonomous AtlasOS render-boundary/private dispatch and
precise hold/wake candidate verified, actual timer/IRQ and return.
Next: explicit candidate ATX3 event-bound typed file request, committed
buffer copy/lifetime/owner/receipt, no public SYS before safety tests.
Production hold/trust adapter, trusted target boot/mount/remount/CRUD,
USB/FAT32 physical read/write/eject remain separate gates.

DOS2r protected cold ATX3 loader bank6 frees 85 common words, actual
shell/START pair checked with hot-event retirements unchanged. Explicit
candidate next app-generated typed event request with private immutable
copy, commit/failure lifetime, then native dispatch/receipt/public ABI.
No SDK or physical target qualification implied.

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

### DOS2aj: guarded Linux vfat exchange candidate
Typed mount witness and create-only exchange tested on synthetic Linux
directory fixtures with actual regular-file I/O and syscall failures.
Next: independent ARM build/real vfat acceptance with designated test
media, native AtlasFS exchange bridge, physical HPS authority/transport
and controlled unmount/eject. Do not equate POSIX fixture tests with
physical FAT32 or claim overwrite support.

### DOS2ak: exact AtlasFS/external file handoff
Guarded immutable generation export and import staging tested on x86 and
ARM Cortex-A9 QEMU; actual existing durable C FWR commits staged bytes in
fixtures. Native guest authority, physical register mapping, independent
actual FAT32/vfat admission and controlled unmount remain priorities. Do
not permit direct host backing-save bypass or treat QEMU as board test.

### DOS2al: source-only HPS file aperture candidate
Separate word-addressed AFSB/AFGE LW conduit source and independent
narrow generated metadata/top-HDL reviewer. Next real generated evidence,
full QIP/fabric review and board wrapper with independent ROM trust and
owner/lease authority; no physical access on source/fixture evidence.

### DOS2am: independent held ROM proof and source-only board shell
Complete narrow generated inventory reviewer and actual ATB2/ATO2 + native
top pin/authority composition; exact two images, only pinned image runs.
Separate shell preserves old hard I/O, missing trusted provider blocks
elaboration without fixture. Next independent durable board/HPS authority
provider, actual vendor generation/full fit and controlled USB unmount;
no arbitrary writable supervisor flag or physical authority on fixtures.

### DOS2an: controlled release preparation and namespace evidence
Actual native C service gate plus separate vfat session release ticket;
no implicit authority, forced/lazy unmount or physical remove claim.
Next real administrator-owned namespace and explicit graceful unmount
adapter with whole-device checks; independent real board provider,
vendor generation and guest integration still required.

### DOS2ao: whole disk and ordinary unmount candidate
Read-only same-admission parent/partition diskseq, geometry, holders,
slaves and mount/swap scope checks with strict private propagation
profile. Root-only adapter uses one normal nofollow syscall and verified
scope absence, never power-off. Independent administrator guard provider
deliberately unresolved. Next: implement independently trusted real
board/HPS management and exclusive mount namespace admission; actual
kernel/USB compatibility and qualified hardware acceptance remain
open. No physical removal assurance from these fixtures.

### DOS2ap: actual release lease and isolated admin composition
Root-only one-way mount namespace and actual native service release
lease; guarded unmount now links to internal admin provider rather than
test callback. Real privileged process/board integration, independently
authenticated durable boot/owner at physical HPS/FPGA boundary and vendor
generated IP still outstanding. Next: software-issued durable owner
identity and independent board transport, then native guest route.

### DOS2aq: actual durable boot/owner proposal in managed HPS service
Managed native owner issuance/consumption from durable boot and monotonic
lease, exact receipt and actual independent board-live readbacks, tested
real native file stream. Physical trusted provider transport must consume
this proposal rather than caller/guest flags; actual vendor Qsys, HPS
register mapping, physical FAT32/USB and guest public API remain open.

### DOS2au: how live documents obtain an expected digest
Logical candidate verified, not a production hardware allocation. Next
establish immutable owner/lease-bound bytes and file-save descriptor
issuance; compare native/HPS/FPGA path cost including source transfer.
Existing secure load/commit paths must remain unchanged; physical Qsys
and HPS/USB acceptance open.

### DOS2av
Actual Qsys generation and structural inventory reviewed. Owner is
running separate Quartus Analysis & Synthesis profile (no fitter/PLL/
programming); next review actual map resource and errors. Continue to
fit/STA and trusted HPS/board acceptance only after independent gates.

### DOS2ax
Real Quartus Analysis & Synthesis successful. Next actual Fitter/
TimeQuest report and CDC/warning review; no physical programming.
Optional native 720p/audio PLL, HPS trusted authority and storage
release later.

### TimingFix R1
Actual R2 Fitter passed; 50 MHz timing not closed. Fresh R1 Map/Fitter/
TimeQuest with identical clock, SDC, pins, Qsys requested. Review setup,
hold, recovery/removal, pulse width at every corner, actual critical
paths, remaining external HPS/FPGA I/O constraints and CDC warnings
before claiming timing closure. Then independent physical HPS authority,
safe media acceptance and full video/audio profile. Continue bounded
logical DOS/GUI work independently of the hardware test.

### DOS2ay
Live-document private capture reference complete. Next bind actual protected
document version, owner, receipt and source pages before capture, then
integrate executable native SAVE path; retain original uncertain-result
and independent FWR rehash checks. Compare real transfer/performance and
memory costs before FPGA SHA allocation. Physical R1 STA/CDC outstanding.

### TimingFix R2
Verify actual R2 50-MHz setup/hold and targeted paths at all operating
corners. R1 improved setup by 3.146 ns, but has negative slack and
cannot be physically admitted. Retain the independent CDC/MTBF,
external I/O, HPS authority, 720p/audio and native-media gates. Books
remain technical reference only until the system project is complete.

- [ ] R3 AFSM: actual 50-MHz Map/Fit/STA with independent file pure-store
  data; review fitted CDC/IO and board access gates before hardware test.

- [ ] DOS2az: integrate the tested native document serializer with actual
  serialized committed app-state version admission, immutable snapshot
  consumption and release. Source-only fixture passes; no new public API
  or actual media acceptance. Do not repin the ongoing R3 Quartus kit.

- [ ] R4 actual 50-MHz Fit/STA for the isolated sector write-index
  marker. If constrained timing closes, collect exact read-only CDC,
  register, unconstrained I/O and clock transfer evidence.

- [ ] DOS2ba: after test-only native YIELD capture, bind a cold explicit
  save request to actual verified Writer identity and nonreusable version;
  prove exclusive lifetime/reservation against modal and staging overlap
  before routing immutable bytes to authenticated HPS/FWR. No routine
  keystroke overhead or new active ROM in the test-only slice.

- [ ] DOS2bb: use the cold protected-bank capture (rather than a per-event
  hook) once actual identity/owner/version and exclusive snapshot lease
  can be proved. Ensure normal and fault cleanup, HPS capture/FWR receipt,
  native SAVE and FAT32 media gates. Keep actual R4 kit pinned.

- [ ] DOS2bc: connect private fixed-slot ingest provider to actual
  authenticated native cold save admission and owner/version lease;
  prove real source scrub/release and failure recovery, actual HPS
  service/USB/FAT32. C adapter and RTL-word-to-synthetic-FWR path checked.

- [ ] DOS2bd: use exact native Writer identity cold gate as one fixed
  step of the actual save lifetime, not a persistent grant. Add
  nonwrapping owner-bound version, immutable source capture/hold and
  verified release with actual HPS witness; remaining page6 803 words,
  common 262. Avoid any normal event cycle regression.

- [ ] DOS2be: replace model/fixture native snapshot provider with actual
  authenticated typed HPS capture route (reuse existing AFSB if feasible,
  no raw CPU RAM access), owner/version/PC witness, verified release,
  native SAVE filename/status/receipt. Qualify USB/FAT32 and fault
  recovery physically; preserve R4 pinned and normal key cycle budget.

- [ ] DOS2bf: implement native ADC1 sender/ADR1 exact validation under
  existing cold lease, then actual independent PC/role/version HPS
  witness and AFSB whole-frame path. No new public file op or raw RAM
  pointer; existing durable FWR remains isolated. Physical gate separate.

- [ ] DOS2bi: source-only coherent HPS witness query verified in logical
  RTL; next qualify trusted C host provider against independent actual
  AFSB snapshot/tag, exact ROM/writer proof and live mount receipt.
  Integrate true CPU/guest frontend RTL and HPS bridge in a separately
  pinned candidate, then actual durable native SAVE. R4 timing report,
  physical CDC/IO, physical USB/FAT32 and power-loss tests remain gates.

- [ ] DOS2bj: ADW1 relative HPS witness window, exact C provider and
  linked native instruction-model-to-real RTL/C FWR composition verified.
  Next integrate actual retired CPU witness and authenticated guest
  frontend together in a separately pinned full CPU RTL profile, and
  bind ADW1 independent ROM/owner/receipt proof to privileged HPS service.
  Native SAVE filename/status/receipt, real FAT32/USB and physical
  timing/CDC remain explicit acceptance gates.

- [x] DOS2bm: trusted host-selected save coordinator, exact native
  delivered capture through existing C durable regular-image store.
- [ ] Native SAVE filename/result channel with independent trusted
  destination and user intent binding; qualified HPS daemon;
  FAT32/USB read/write/eject and physical power-loss acceptance.
- [ ] R6 actual Quartus timing and independent CDC/IO qualification
  after board reset isolation; privileged driver gate before programming.

- [x] R7 actual Map/Fit/STA/CDCs verified: timing still nonnegative;
  all 14 synchronizer assignments ignored due to literal braces.
- [ ] R8 literal QSF syntax correction; actual Map/Fit/STA and four
  corner CDC recheck, review explicit synchronizers and HPS IO;
  independent physical driver gate still required.

- [x] DOS2bn: explicit trusted destination/result job, exact grant/prior,
  native version and one-shot request lifetime; actual CPU/C synthetic
  durable example and failure/recovery tests.
- [ ] Bind real trusted identity/control issuer and persistent request
  lifetime; qualify privileged HPS provider; expose safe native SAVE
  result/filename selection, then FAT32/USB with actual-media test gate.

- [x] Actual R8 50 MHz fit/STA and targeted FPGA synchronizers: all
  seven explicit, exact chains at four corners, no negative timing.
- [ ] Independent HPS peripheral IO/generated reset/clock and privileged
  driver qualification before physical diagnostic access.

- [x] DOS2bo: opt-in managed Linux host document route with actual
  AFSB/AFGE independent joint drain, terminal result custody and no
  journal release on failed AFGE STOP. Physical HPS provider separate.
- [x] R8 hard HPS open-path ports: all 41 actual fitted ball/3.3V
  matches against Terasic board manual, all hard-interface groups checked.
- [ ] HPS generated handoff/boot pinmux and qualified protected driver/
  actual ADW1 nonce/reset/executable witness; no real media access yet.
- [ ] Deliver 1.0 teaching simulator with version-pinned public web link
  in system and language books, downloadable offline package, exact ROM
  and exercise images/sources, and reproducible test checklist. Preserve
  a complete simulator learning route for readers without FPGA; keep
  physical lab exercises distinctly optional. Verify actual published URL
  against the final edition before printing. No new editorial expansion
  until technical completion.

### Final educational publication structure
After technical completion, refactor the existing manuscripts into the
following six-volume Atlas16 series, preserving autobiographical preface
and historical sources as agreed:
1. Hardware Design: how Atlas16 works, NAND-level through Hack+ and board.
2. Systemhandbuch: text commands, Desktop, settings, interfaces,
   AtlasWriter, AtlasCalc, AtlasDB and system services.
3. Eigene Programme mit Atlas BASIC: beginner-to-application course.
4. Atlas C: development and compiler, ABI and reproducible language tools.
5. Atlas Python: language development and implementation.
6. Hack, Hack+ and assembler: architecture, assembly, machine-level
   programs and native API examples.
Separate instructor companion, shared simulator/ROM version and exercises,
common reference identifiers and cross-links. Do not duplicate long
reference chapters unnecessarily; no final publication claims until
software and teaching examples have been independently verified.

- [x] DOS2bp managed ADW1 witness lifecycle: real HDL/CDC nonce preserved
  across leases in one coordinated reset generation; reset/drain proof
  contract, poison on ambiguous observation, six compiled mutants.
- [x] R8 generated HPS Qsys handoff audit: exact 133 source hashes,
  seven hard interface pinmux groups, three generated reset controllers
  and vendor constraints reviewed; no changes or timing waivers.
- [ ] Connect managed ADW1 provider to owned HPS service with separately
  proven ADW1, AFGE and AFSB joint drain; safe ordered driver mapping and
  actual boot identity. R8 has no ADW1 map, so requires separate
  integration profile and fit/CDC review before physical use.
- Final publication model: free Dozentenband PDF, free simulator and
  qualified FPGA software; six paid print-on-demand books. Component
  provenance and license/third-party permission required before commerce;
  refer to official Nand2Tetris license; no assumption of endorsement.

## Lehrwerkzeug VID / Atlas BASIC Compiler
Siehe [VID1](Spec/atlas_visual_debugger_v1.md). Separater Baustein-Simulator
mit gekapselten Chips, visuellen Datenflüssen echter Programmausführung,
Quellcode-Triggern und gemeinsamen Debug-Maps. Vollständigen Atlas BASIC
Compiler neben dem Interpreter entwickeln (existierende Teilcompiler
ATX2/ATX3 erweitern); Produktionscode ohne Debug-Overhead. Offline-/Web-
Simulator als kostenloser Begleiter der Bücher; FPGA-/Timing-Abnahme bleibt separat.

## AtlasFS-Softwareaustausch und AtlasMail
- AtlasFS-v1-IMG als schreibgeschütztes, mountbares Softwarepaket
  (512-byte-Sektoren, bis 32767 Sektoren, 256 Dateien). Eigenes
  optionales, versionsgebundenes Manifest für Autor, Version,
  ABI/Systemanforderungen, Startdatei und Hashes. Kein Autostart fremder
  Images; keine Signatur/Authentizität aus sum16 ableiten. FAT32 später
  für größere Datenlaufwerke und USB-Austausch getrennt qualifizieren.
- AtlasMail: native AtlasOS-Desktop-Anwendung mit Ordnern, Posteingang,
  Textansicht, Verfassen und Anhängen; HPS-Dienst für IMAP/SMTP über
  überprüftes TLS, bei unterstützten Anbietern OAuth. Keine
  Zugangsdaten in Gastdateien/Logs, keine automatische externe
  Kommunikation oder HTML/Anhang-Ausführung. Sichere explizite
  Absendefunktion, lokale Test-Mailserver und Fehlerfälle; keine
  Verbindung zu echten Postfächern ohne separate autorisierte Einrichtung.
  Nach sicherem Dateisystem und Netzwerk-Basis.
  Geplanter AtlasMail-1.0-Rahmen: max. 4 MiB dekodiert pro Anhang,
  8 MiB gesamt und acht Anhänge pro Nachricht (Vorschlag), kein
  automatischer Download; übergroße nur anzeigen. Auch Nachrichten-
  text/Header und MIME-Struktur begrenzen; Größen vor und während
  Base64-/MIME-Dekodierung durchsetzen. Feste kleine Blockpuffer im
  Gast, HPS-Streaming nur in explizit freigegebenes Dateisystem mit
  Quota, Abbruch, Typ/Dateiname validieren, keine Ausführung.

- [x] DOS2bq source-only managed ADW1 service, opt-in WNS1 coherent
  post-capture snapshot, joint AFSB/AFGE/ADW1 proof before journal
  release or recovery, 21 RTL / 18 managed service cases, 11 mutants.
- [ ] DOS2br actual linked native CPU + retired witness + three real
  relative HPS ports + managed C service, then source-only mapping
  and physically qualified privileged driver integration.

- [x] DOS2br linked native CPU + retired witness + actual authenticated
  AFSB/AFGE and ADW1 + managed C/regular-image store; four real RTL cases,
  exact pre-withdrawal IDLE and independent joint final drain.
- [ ] DOS2bs HPS-local ADW1 association sourced from acknowledged
  coherent WNS1 snapshots, not direct CPU-domain wires; then integrated
  source-only board profile and new physical qualification.

- [x] DOS2bs actual HPS-local ADW1 association, exact coherent
  ACKed SNAP + synchronized AFGE gate, complete native regression;
  proposed relative ADW1 aperture 0x40900 independently audited.
- [ ] DOS2bt encapsulate actual document-only scope + three ports
  into source-only reusable component, then integrate exact ROM
  identity and protected independent authority into distinct board
  profile. R8 unchanged; fresh Qsys/map/fit/CDC and driver approval.

- [x] DOS2bt reusable actual document-only three-port source component,
  synchronized CPU drain, exact linked native tests and three trust
  denials; source-only separate ADW1 Qsys derivation (5 mutations).
- [ ] DOS2bu actual atlas16_top mutually exclusive document opt-in
  preserving R8 default hierarchy, exact ROM loader identity, protected
  owner and CPU-only native code authority; independently extend
  board supervisor/admin drain/reset identity and qualify generated
  Qsys + Map/Fit/STA/CDC and privileged HPS driver.

- [x] DOS2bu actual document-only atlas16_top relative-route
  integration with old hierarchy/default preserved; seven cases,
  four compiling mutants, legacy full-top regression.
- [ ] DOS2bv hardware Writer code guard and exact loader ROM identity
  for document profile, extend independent board supervisor/drain,
  coordinate reset/driver, and derive fresh separate board shell.

- [x] DOS2bv actual document code guard on sole CPU local RAM write
  port, admitted retired gate lock, blocked write and sticky revoke,
  full top synthetic write attempt and exact native regression.
- [ ] DOS2bw remaining independent physical reset/driver proof; third-port
  status/admission and source shell tracked below.

- [x] DOS2bw document AFSM v2 independent three-port drain/code fault
  barriers; exact new ROM held, read back and booted in actual top RTL.
- [x] DOS2bx distinct source-only board shell, exact prior pins and
  opt-in parameters; actual RTL elaboration against synthetic Qsys.
- [x] DOS2by explicit versioned managed C AFSM client, independent
  third-port drain/readback and safe stop, actual C owner plan test.
- [x] DOS2bz generated evidence review for document profile, dedicated
  and merged-reset synthetic fixtures, deterministic Qsys-only kit.
- [x] DOS2ca actual ADW1 nonce/reset freshness from independent RTL
  domains and one-time owner latch; no durable physical reset claim.
- [ ] DOS2cb new actual Quartus 25.1 generated Qsys evidence, map and
  fresh timing/CDC budgets. Protected physical driver and durable reset
  identity, then physical regular-volume test; FAT32/USB remains open.

- [x] DOS2cb opt-in AFSM v3 actual top lifetime observation, independent
  source-only shell preserving prior Qsys and pins.
- [x] DOS2cc explicit v3 C observation and managed owner preflight/stop
  regression. Durable reset generation remains independent.
- [ ] DOS2cd bind a proven platform reset lifecycle and exact configured
  identity to durable journal boot; reject stale/reused/reset-lost
  epochs. Protected physical provider/actual generated Qsys still open.
- [x] DOS2cd canonical durable reset/event/bitstream/map/session ledger.
- [x] DOS2ce opt-in actual journal generation enforced at managed service
  boundary; changed protected receipt blocks native save without replay.
- [x] DOS2cf typed independent external owner admission/withdrawal and native
  document service integration, with lost STOP reply retaining intent.
- [ ] DOS2cg protected platform driver/lifecycle, exact generated map and
  coordinated reset provenance; no raw writable device mappings.
- [x] DOS2cg1 fixed-width protected kernel policy, exclusive file token,
  register direction allowlist, immutable reset/configuration receipt,
  no replay, copy/credential/removal fault fence; host-tested.
- [x] DOS2cg2 Linux misc-device wrapper with no auto-registration, generic
  x86-64 and ARM cross-build, C/ATB2 clients and actual RTL composition.
- [ ] DOS2cg3 actual privileged configuration owner, independent coordinated
  physical reset provenance, exact generated resources and target kernel.
- [x] DOS2cg3a explicit lifetime profile Qsys review, safe verified prior
  generation reuse, canonical QMR1 pin and exact kernel resource gate.
- [ ] DOS2cg3 end-to-end boot/reset-event provider, coordinated
  FPGA manager/bridges/configured-image provenance, actual map evidence,
  bounded independent revoke and target DE10-Nano runtime acceptance.
- [x] DOS2cg3b kernel-lived nonwrapping boot/event/session anchor, exact
  ordered provider observations, one-time char-device binding, sticky
  loss and drain-gated retirement. Generic build and synthetic-provider
  actual RTL integration complete; no physical authority minted.
- [ ] DOS2cg3c actual protected Cyclone V manager/bridge acquisition
  in one owner kernel worker, immutable SHA-256-pinned raw full RBF
  load and real hardware-state witness tied to the reset ticket;
  independent unobserved-reset/configuration loss latch, reset/drain,
  secure client boot-identity publication and board acceptance.
- [x] DOS2cg3c1 actual protected same-worker Cyclone V manager core,
  exact bounded private full RBF hash/load/hash and independent live
  manager state; actual IMAGE evidence can no longer be supplied by
  raw provider. Compile-only target API path + host policy tests.
- [ ] DOS2cg3c2 actual dedicated board worker acquiring/releasing all
  qualified HPS↔FPGA/FPGA→SDRAM bridge/reset/resources and protected
  reset/drain/continuity/watchdog proof, with fail-closed readback;
  exact fitted RBF, generated Qsys and protected actual kernel needed.
- [x] DOS2cg3c2a review previous real boot DT and all unique bridge
  declarations; audit upstream bridge callback polarity/partial mask
  semantics. Detect missing FPGA-to-SDRAM binding in diagnostic profile.
  No physical permission; 17+9 read-only reviewer fixtures pass.
- [x] DOS2cg3c2b pinned official Linux 5.15.1 target source and actual
  separate wired Ethernet/USB/storage protected kernel compilation.
  Full ARM vmlinux and zImage linked; config/ABI/source review.
- [x] DOS2cg3c2c exact target bridge driver patch, checked raw HPS reset/
  advisory remap shadow and F2SDRAM full handoff/port-bit readback,
  same-worker read-only bridge references. 49,175 checks/19 mutants;
  target linked symbols. No actual bridge effect.
- [x] DOS2cg3c2d separate compiled DTB candidate with all four bridge
  declarations, no automatic bridge effect, preserved 128 MiB reserved
  no-map, disabled prospective DDR owner/alternate paths; exact tree
  diff and 14 mutated DTBs rejected.
- [ ] DOS2cg3c2e independently verified cold-boot/preloader port isolation
  and exact generated F2SDRAM handoff mask, actual dedicated board
  worker + controlled reset, sticky unexpected-reset/configuration
  loss monitor independent of service reset, drain/watchdog and bounded
  register I/O. Only then link real provider and qualify board.
- [x] DOS2cg3c2e1 standalone one-shot configuration-lived reset/loss
  monitor with actual dual reset overlap, qualified release, explicit
  fresh arm and sticky short/asynchronous loss; RTL/mutation/generic
  synthesis checked. No board wiring or physical timing evidence.
- [ ] DOS2cg3c2e2 integrate distinct opt-in lifetime profile: actual
  host/CPU reset inputs and one-shot trusted arm, immediate hardware
  inhibit, safe privileged readback independent of AFSM service reset,
  reviewed Qsys and no stale reset bypass. Independent HPS external
  clock/configuration, early boot/drain/watchdog still required.
- [x] DOS2cg3c2e0 actual generated document v2 source reset/handoff
  inspection; 119 file refs and 26 invalid variants. Combined admin/ADW
  reset is not an independent pair. Generated nine-port mask 0x1FF is
  candidate evidence only; protected image and cold-boot readback open.
- [x] DOS2cg3c2f0 pinned upstream SPL/U-Boot source audit: actual
  early release, old handoff 0x3FFF and mutable FPGA-load path identified.
- [ ] DOS2cg3c2f1 dedicated protected boot source/build path with
  fail-closed early isolation, explicit generated handoff, disabled
  automatic FPGA loading/alternate commands; no physical boot until
  exact image, complete QTS, source/compiled/board admission reviewed.
- [x] DOS2cg3c2f1 separate nonbootable ARM isolation-only preloader
  and U-Boot candidate; 11 source mutations, full linked ARM rebuild
  and disassembly. No physical access or boot authorization.
- [ ] DOS2cg3c2f2 dedicated protected OS boot path: exact generated QTS,
  pinned kernel/DTB/rootfs/boot image, no mutable preboot environment;
  physical all-master/reset/readback and cold-boot evidence outstanding.
- [x] DOS2cg3c2e2 distinct AFSM v4 source/actual reset and loader
  integration, source-shell review, 10.64M full native RTL checks;
  legacy profiles retain logical behaviour. Qsys byte-identical.
- [ ] DOS2cg3c2e3 integrate protected kernel-private v4 identity/status
  arm handshake with exact pinned profile and bounded actual access;
  do not allow generic userspace raw arm, stale command or false loss
  recovery; actual board provider and external continuity still open.
- [x] DOS2cg3c2e3a private kernel v4 exact status/receipt/one-shot
  handshake; 6,243 C checks, 9 defects, 3 actual C/RTL flows, target
  ARM object compiled. No physical caller.
- [x] DOS2cg3c2e3b connect explicit v4 private policy to actual core/
  registration and client, preserve v3 and user allowlist; require
  independent actual protected board provider before any access.

- [ ] DOS2cg3c2e3c qualify independent physical continuity provider:
  exact board handoff, bounded access and all-master reset/drain,
  pinned firmware/kernel/DTB/rootfs, no default device admission.
  Verify actual Quartus fit/STA and cold boot before hardware access.
- [ ] Benchmark protected v4 host-side observation latency and bus
  reads vs v3 on a qualified board. Guest cycles unchanged in the
  paired SAVE test; preserve exact loss semantics when optimizing.

- [x] DOS2cg3c2f2a deterministic embedded diagnostic initramfs plus
  exact ARM kernel build; forced arguments, hostname Atlas16,
  external initrd ignored, linked/compressed payload verification.
- [ ] DOS2cg3c2f2b remove alternate Linux root/init fallback in an
  isolated source candidate, pin final kernel/DTB/boot image and
  complete generated QTS; no actual boot, media or FPGA access yet.
- [x] DOS2cg3c2f2b1 exact isolated no-fallback Linux init source
  transformation, distinct source profile, ARM init object reviewed:
  one guarded /init access check and execution; no alternate root
  mount or init retry in this startup path.
- [ ] DOS2cg3c2f2b2 acquire full real generated QTS/BSP inventory and
  qualify exact DTB and firmware boot path using the separate kernel.
  Qsys generation evidence alone lacks the required BSP headers.

- [x] DOS2cg3c2f2b2a: exact v4 source-only Map kit and bounded private
  BSP evidence collector. Earlier Qsys generation pins rechecked;
  actual vendor Map/Fit and BSP still need owner-generated evidence.
- [ ] DOS2cg3c2f2b2b: review actual Map result, then distinct exact
  Fit/STA/CDC and generated QTS/BSP; no programming/physical action.

- [x] DOS2aj2a explicit guarded vfat replacement of selected existing
  file, exact expected old bytes, preserved original backup,
  typed uncertain failure and no replay, POSIX fixture tests.
- [ ] DOS2aj2b read-only inspection of interrupted replacement with
  exact independent old/new byte expectations; do not auto-recover.

- [x] DOS2aj2b exact read-only interrupted replacement observation
  and immutable AtlasFS export-replace; no auto repair or writable
  guest admission; actual-media verification and durable intent open.

- [x] Actual v4 R1 Map evidence reviewed: vendor exit 0 but CPU/ROM
  retention fails due to three power-up mapping conflicts.
- [x] DOS2cg3c2f2b2b1 R2 source correction with single matching
  async-clear power-up, new independent structural retention gate.
  Targeted RTL/synthesis/typed C checks pass.
- [ ] Actual R2 Map retention: 90,112-word overlay, retained CPU
  and bridge, no critical ignored power-up. Fit/STA/CDC and QTS/BSP
  are separate; full native ROM regression pending.

- [x] Actual R2 Map retained complete instruction overlay, CPU, bridge;
  repeat native regression completed; combined actual Fitter successful,
  all 172 pin assignments independently match.
- [ ] Close 50 MHz sys_clk setup: actual R2 slow corners −0.692 ns and
  −0.669 ns, worst hold +0.076 ns; targeted reports requested. Review
  actual unconstrained paths, CDC, async loss width and HPS margins;
  separate full QTS/BSP and qualified boot remain mandatory.
- [x] DOS2aj2c–g host durable intent, exact digest observation, immutable
  AtlasFS export replacement guard, independently observed same-boot
  Linux volume receipt and typed diagnostics; physical FAT32 and
  guest/driver admission remain open.
- [x] DOS2aj2h distinct durable creation profile plus exact AtlasFS
  export to a new file, guarded NOREPLACE publication, independently
  observed recovery states and no replay after uncertain syscall.
- [x] Document v4 R2 complete targeted timing report integrity and path localization.
- [x] R3 protected file MMIO read boundary: isolated and native RTL validation.
- [ ] R3 exact combined Quartus Map/Fit/STA, constraints and physical HPS handoff/BSP; then separate board admission.
- [x] Exact R3 preliminary HPS/EMIF XML and sequencer provenance and comparison tool (real Qsys; synthetic final tests).
- [ ] Actual final HPS HIOF/structured handoff and generated QTS review; separately qualify complete fitted design and boot.
- [x] Actual R3 Map/Fitter/STA: functional retention yes, timing regression; do not adopt R3 pipeline as board baseline.
- [ ] R4 placement-only R2 seed 2 actual Fit/STA; targeted paths and remaining CDC/HPS qualification as appropriate.
- [x] DOS2aj2i native x86 and QEMU Cortex-A9 cross-ISA canonical durable create/replace plus syscall faults (20 pairs); host emulation only.
- [x] Actual R4 seed 2 fit: worst setup −0.488 ns, sole slow-hot violation; cold sys_clk passes 50 MHz. Retain R4 as best fit; no programming.
- [ ] R4 targeted path detail and subsequent placement/timing closure; remaining independent CDC/HPS constraints and acceptance.
- [x] Actual R4 detailed timing and unconstrained path inventory; two critical path families; 22,232 raw KEY0 paths independently counted.
- [ ] R5 seed 3 actual Map/Fit/STA, then R6 qualified board reset using best actual legacy-logic seed. Physical timing/CDC/HPS still separate.
- [x] DOS2aj2j actual real Linux VFAT mounted on disposable virtual block device: native guard/receipt/intent create/replace/eject, actual unsafe and read-only rejection, independent three-file readback and read-only fsck.
- [ ] Physical HPS Linux/FAT32 acceptance on a specifically designated disposable USB/SD medium; persistent journal lifecycle, crash/unplug and failure-recovery tests; no host or production disk writes.
- [x] DOS2aj2k real virtual ext4 persistent journal across two clean Linux boots; old boot receipts fail closed, unchanged records and FAT files verified independently.
- [x] Actual Document v4 R5 seed 3: improved worst setup but two failing corners, aggregate TNS worsened; choose R4 for R6.
- [ ] R6 actual Quartus fit/STA (R4 seed 2 with single qualified board reset); targeted fanout, recovery/removal, pulse width, HPS IO and clocks after fit.
- [x] DOS2aj2l virtual abrupt stop after durable writes: data/records retained, stale identities rejected.
- [ ] Dirty-media admission protection: separate read-only pre-mount qualification, exact device binding, no automatic repair or stale certificate; prove actual dirty image refusal before write mount.
- [x] DOS2aj2m bounded FAT32 primary/backup and reserved FAT status header classifier; actual virtual abrupt-stop dirty volume refused before mount.
- [ ] Bind off-line full read-only filesystem check and header classifier to the exact exclusive device, whole-disk inventory and private namespace; qualify mount handoff before any write.
- [x] DOS2aj2n actual exclusive read-only unmounted block scope, dirty and competing/replaced node refusal; scope-only.
- [ ] Independent full offline FS checker bound to held descriptor and qualified transition to writable mount.
- [x] Actual Document v4 R6 fit: reset input-path fanout reduction 99.41%; one hot setup corner still negative.
- [ ] R6 targeted paths, reset fanout, recovery/removal, pulse and synchronizer evidence; then next seed/structural experiment (four cores unchanged).
- [x] Actual R6 targeted review: 3 raw KEY0 paths; 80 reported hot negatives in one file-to-sector path family.
- [ ] R7 exact R6 RTL/seed3/four cores actual fit; if fail, cycle-accurate path split without weakening immediate loss denial.
- [x] DOS2aj2o bound full offline checker with actual clean/corrupt synthetic volume and syscall denial tests; no mount or write authority.
- [ ] Protected ARM kernel SECCOMP/FILTER config, checker executable/dependencies and restricted target filesystem/scheduler qualification; exact mount transition, then removable-media acceptance.
- [x] DOS2aj2p exact no-fallback HPS kernel config SECCOMP/FILTER delta, actual ARM seccomp object compiled.
- [ ] Full protected kernel link, boot and pinned ARM checker profile validation; no physical operation.
- [x] DOS2aj2q actual ARM checker six x86/ARM user-mode pairs and three Cortex-A9 ARM system-emulation cases; actual ARM filter enforcement proved.
- [x] Protected SoCFPGA 5.15.1 kernel seccomp minimal config fully linked; no-fallback initramfs and protected bridge symbols verified.
- [ ] Integrate pinned checker/runtime into separately qualified isolated target rootfs and implement/check read-only provisional mount handoff prior to any RW release.
- [x] DOS2aj2r actual Cortex-A9 detached read-only provisional mount with fresh checks both sides; no pathname attachment, fault cleanup and unchanged media.
- [ ] Bind verified detached read-only witness to dedicated administrator target mount and explicit controlled RW transition, prove exact mount identity, no competing external users; no physical write yet.
- [x] DOS2aj2s–u pinned ARM preflight diagnostic, verified detached 512-byte reads, exact linked target ABI audit (not boot).
- [x] DOS2aj2v–w complete bounded FAT32 snapshot and durable AtlasFS import through 8,194 existing AFW1 requests in ARM VM; immutable external medium, independent internal image oracle.
- [x] DOS2aj2x verified bounded RO root catalog and DOS wildcard filtering; explicit diagnostic CLI list/capture digest.
- [ ] Dedicated trusted target userspace/entropy readiness and actual protected HPS boot; native UI/guest import routing, physical exchange and persistence remain separate.
- [ ] Same-device controlled RW transition, independently verified dirty state and safe flush/eject, explicit physical disposable-media acceptance; no blanket FAT32 write permission.
- [x] DOS2aj2y synthetic ARM same-mount two-stage transition and guarded write experiments; original inventory across RO attachment verified; 68 scope cases.
- [ ] Production opaque transition ownership; post-enable original scope/receipt binding, independent dirty witness, partial failure and power cut, target boot and physical disposable-media acceptance.

**2027-01-01 Document v4 R8:** Sektor-Schreibdatenpfad aus globalem Mux entkoppelt und logisch verifiziert. Nächster Gate: R8 echter 50-MHz-Fit; dann CDC, HPS-/I/O- und Board-Abnahme. R6/R7 sind nicht freigegeben.
- [x] DOS2aj2z exact direct four-sector transition witness, opt-in detached opaque stage rollback/uncertainty on synthetic ARM; original attached RW whole-disk witness tested; read-only CLI excludes candidate.
- [ ] Next: independently pinned empty target directory, opaque attached RO transition and controlled rollback/revoke; then bounded RW admission with original scope/receipt through lifetime and physical acceptance.
- [x] DOS2aj3a fixed independently pinned empty directory, opaque attached RO same-mount candidate and explicit ordinary rollback; busy/path/scope loss sticky in synthetic ARM.
- [ ] E: enable per-mount RW only after original scope/target/dirty evidence, bind original witness through bounded exchange/intents/recovery, controlled drain/eject and offline verification; protect actual target boot/physical acceptance separately.
- [x] DOS2aj3b opt-in opaque active writer, original scope bound through existing mount guard, exact pre-enable and active/closed header evidence, 4 MiB write/readback and controlled drain in synthetic ARM.
- [ ] Bind durable same-boot receipt to original pre-mount inventory (not a newly minted mount identity), durable create/replace intent and root witness into opt-in writer, then recovery/power-cut and actual target qualification.
- [x] DOS2aj3c original pre-mount canonical receipt, owned scope bound durable creation/replacement and 3 synthetic ARM abrupt-cut cases with separate persistent ext4 intent journal; dirty FAT refused on new boot, exact independent file data and retained evidence.
- [ ] Dedicated target HPS boot/entropy/internal persistent store; native bounded file service and explicit recovery diagnostics; physical disposable-media qualification after Quartus timing/CDC/HPS release gates.
- [x] DOS2aj3d read-only internal retained intent summary and no-retry status diagnostics, three virtual interrupted-write reboots with unchanged external medium.
- [ ] Bind internal diagnostic to independently trusted target journal admission and native error presentation; no receipt or authority inferred.
- [x] Actual Document v4 R8 Map/Fit/STA collected; 92.04% hot TNS improvement versus R6, but −0.391 ns worst hot and −0.004 ns cold remain.
- [ ] R8 targeted timing/CDC evidence on unchanged fit, compare critical path families to R6; only then select next structural candidate or properly requalify fallback clock.
- [x] Isolated ROM720 real native AtlasOS text cold-start RTL and board-logic tests, source-only kit delivered; no HPS or physical approval.
- [ ] Actual ROM720 Map/Fit/STA, PLL/CDC/pin/ROM review before separate temporary visual test.
- [ ] Full system 50 MHz is a preference, not absolute requirement: choose a real clock with timing reserve; preserve pixel timing, Qsys, cycle-dependent peripherals and actual protected HPS boot.
- [x] Actual isolated ROM720 R1 Map/Fit/STA/Assembler, correct ROM bytes and native FPGA VERSION visible after recovery.
- [x] Source-only cold-qualified ROM720 R2 register status / recovery policy and integrated RTL tests.
- [ ] R2 real Quartus/board cold-start and hotplug confirmation; next prioritize full HPS/ROM/USB/desktop timing integration.
- [x] Source-only true 45 MHz profile: clock-dependent RTL/ROM and exclusive clock-specific digest, actual native top dual-ratio simulation, typed readback; protected physical access still closed.
- [ ] Generate fresh 45 MHz Qsys and real system PLL; independently review actual generated clocks, HPS handoff and source-bound checks; new fit-only package before any programming.
- [x] Typed keyboard input projection, explicitly selected evdev adapter, protected HID gate (independent logical tests only).
- [ ] Versioned protected AFSM HID path/driver/core wiring and actual native keyboard/mouse boot integration; no raw mailbox shortcut.
- [x] AFSM5 independent MMIO and gate, exact profile map, kernel dispatch and typed guest input paths, actual C/RTL client and 45 source-only fit integration.
- [ ] Full native pinned ROM keyboard and pointer functional proof, typed host loader and selected evdev service, actual 45 MHz vendor fit with HID5 and target driver/kernel release; physical keyboard/mouse test.
- [x] C typed ATB2 full eight-page load/readback with cryptographic pin, explicit RUN and AFSM5 admin heartbeat; host and Cortex-A9 synthetic fixture including terminal faults.
- [x] Actual native core typed HID keyboard/pointer readback with one-page source-only fixture; legacy raw writes ignored, neutral on withdrawal.
- [ ] Combine complete exact pinned ROM with native HID; C-to-real-RTL loop, target HPS integration and physical keyboard/USB acceptance.
- [x] Diagnose exact full-ROM pre-keyboard failure as missing boot DDR fixture (reproduced same PC and retirement count); actual guard/backend synthetic peer and bounded real-frame diagnostic.
- [x] Source-only serialized KIO/ATB2/AFSM5/HID selected-input session: 10 lifecycle and 10 node-selection cases PC/ARM; real target setup and hardware release remain separate.
- [ ] Final long exact authenticated boot/key readback with synthetic DDR; verify native shell input/graphics behavior and actual target after 45 MHz fit.
- [x] Localize native boot X to emulator-only RAM14463 marker; physical AFSM5 one-word safe TEXT default and separate SHA authority/witness (independent instruction/host tests).
- [ ] Corrected exact native full RTL key test and rejection of preceding same-clock image at real transport; trusted native ATLAS.CONF and physical acceptance remain separate.
- [x] Corrected full 90,112-word direct-overlay boot reaches actual typed keyboard read in the native 45/720p RTL with modeled DDR; separate full typed authority and command response tests still open.
- [x] Corrected authenticated full-ROM source-only RTL native key input, typed pointer sample/terminal revoke, predecessor same-clock image rejected with zero retirements; actual VERSION command and text shadow verified separately.
- [ ] Physical system PLL/Qsys/Fit/STA and protected target HPS kernel, actual USB HID and storage tests; no physical access until all qualification gates.
- RC1 / protected AFSM5: linked-only ARM kernel gate passed; next gates are qualified actual Qsys/PLL/Fit/STA/CDC and target ownership/boot integration. Runtime keyboard/mouse and physical media remain open.
- [x] Reproduce the protected-vs-PC desktop mismatch; isolated explicit Text mode menu, Escape and old window X suppressed, Terminal text fallback suppressed; functional exact-pixel and guard/Writer regressions.
- [ ] Integrate actual missing-app/unsupported-action graphical messages into protected Document ROM without borrowing live file/Writer scratch or weakening owner/CRC gates; then direct Editor/Writer/Calc launches, graphical Files, proper return paths, and persisted boot mode. Test actual MODE writes for *all* actions. Experimental menu alone is not RC1.
- [x] Independent real RTL 720p raster (randomized two-state) for corrected baseline and explicit menu experiment; all four frames exact, zero misses; actual typed HID keyboard/old X/drag/deliberate menu confirmed. Four-state final raster remains a separate gate.
- [x] Native protected Terminal unavailable modal functional experiment. Does not convert the remaining Editor/Writer/Calc/Files launch paths. Common space now only 25 words; next relocate the checked GUI renderer (keeping shared record reader/common and editor lex page) before larger direct-launch integration.
- [x] Recover common ROM space for direct-launch integration: checked GUI renderer page0 relocation retains shared hit-record routine and local editor lexer, 1,297 words recovered, eight selector/pixel cases, failed return and owner-phase guard checks.
- [ ] Use recovered common headroom to integrate verified app file preflight and graphic-only start/return; discriminate missing file versus malformed/I/O failure with native error dialog. Keep old file authority, protected writer identities, and independent timing/board acceptance.

### 2027-01-01 — native graphical and physical-source checkpoints
- [x] Strict Icarus four-state physical-baseline cold-clear raster: 921,600 exact RGB pixels, zero misses, exact typed pin evidence reviewed; source pin review authorized, board/provider not authorized.
- [x] Experimental protected Terminal popup, direct native Editor/Writer/Calc through validated sectors, modal errors (12), GUI/Text F1 state and exact return in functional model.
- [x] Randomized two-state actual RTL Terminal and cold-mounted Editor end-to-end over real HPS sector MMIO; three pixel-exact 720p frames per case and no transient TEXT.
- [x] Writer native full-frame cycle baselines, independent narrow tail-damage reference, 593 isolated RTL masked-word operations; documented resource collision and separate integration plan.
- [ ] Complete production-source exact new/old pin tests, actual 45 MHz Qsys/PLL + Fit/STA/CDC and protected provider/boot acceptance before FPGA programming. Extended GUI prototype requires separate four-state and authority proof before physical inclusion.
- [ ] Protected Writer partial-render capture/receipt and immutable region integration (allocated separately from existing DOS/document scratch), exact native/full raster and integrated latency proof; retain full safe fallback.
- [ ] Native file manager and terminal (currently graphical placeholders), protected Window/MenuBar services, full RC1 application catalog and native hardware acceptance.
- [x] Rebound exact cold-clear baseline pin in actual source loader, host CLI, witness and source kit after four-state gate; actual new/old typed-loader tests and source-phase regression pass. Retain all physical acceptance gates.
- [x] Immutable read-only boot image with duplicate SHA readback and kernel seals, guest write payload denied, typed sector-policy + actual PC/ARM RTL co-simulation and prior-generated/45-source resource proposal audit.
- [ ] Actual qualified HPS provider/boot binding of the restricted boot-sector window and lifecycle fence; no legacy raw mailbox fallback. Actual current generated Qsys and system PLL evidence still required for fit-only packet.
- [x] Compose immutable boot-medium, typed sector guard and read-only service into one-shot local lifetime; test PC/ARM, negative variants and actual ARM/RTL 27-sector data path with identical transaction counts. Real independent provider qualification still required.
- [x] Audit proposed Writer receipt/operation bank against known fixed ranges and sampled exact application lifecycles; demonstrate generic access is still possible, no exclusive allocation. Check compact 3-word operation codec and 3,739-word proposed layout with 357 spare words. Native protection and capture-only receipt integration remain open.
- [x] Actual randomized clocked RTL cold-launch and close of native Editor, Writer and Calc from a common immutable boot image, exact three frames/app; Writer actual key-to-present baseline measured. Extended four-state/source/provider qualification and bounded partial redraw remain open.
- [x] Capture-only two-surface reference lifecycle with exact owner/epoch/font/frame/generation and irreversible invalidation; 36 cases, 3 mutations, nine actual functional frames, unchanged 593-op RTL helper ledger. Native storage and independent real witness remain open.
- [x] Actual native packed damage decoder and isolated synchronous CPU/bank replay with exact old operation ledger, exhaustive functional address/flag and four-state native vectors, malformed packets denied before selector. Capture/plan/repair ROM integration and actual physical qualification remain open.
- [x] Isolated capture-only native slot store, bounds/metadata/context/readback/restore and actual synthetic bus-fault tests. Exact font snapshot and integrated native callsite/ownership proof remain open.
- [x] Isolated native font snapshot and compare-only exact word check, both slots, second full compare, readback/error/mutation tests; no target writes in verification. Native caller and exclusive actual scratch lifetime still open.

2027-01-01 Writer experimental partial redraw: source-only native glyph normalization and per-row word-mask plan verified; 204 actual functional glyphs feed seven plans, 593 prior operations exact. Separate genuine 4-state RTL (3193+789 cases) and eight negative mutations pass. Remaining integrated production receipt/lease lifetime, font read/address and packet generation/replay/present. No physical change.

2027-01-01 Writer source-only logical RGB332 address planner verified (9898 native RTL cases), composed functionally with tested glyph and mask planners. Native packet production and trusted allocation/lifetime/real caller still open.

2027-01-01 Writer experimental single native ROM address/mask/packet row composition passed; actual 593 packed operations exact with genuine 4-state CPU. Native font source, bounded row packet storage, exclusive bank/scratch and receipt lifecycle plus complete guarded replay/present remain.

2027-01-01 Writer candidate transient scratch: bounded functional dynamic audit and simulated poison/scrub confirm RAM5500..6011 unused in four verified GUI draw lifetimes, but used in other phases. Prove save/error/IRQ/font lifecycle, actual native exclusion and cleanup before allocating; no global reservation.

2027-01-01 Writer opt-in unreachable page4 helper link verified (2445 extra words; 2794 still free in page4; unchanged common). Temporary scratch relocation tested but not allocated. Next capture-only authenticated native lifetime distinct from Writer save gate, then actual bounded packet storage/replay/present.

2027-01-01 Writer opt-in actual render-only exact identity at confirmed GUI_OK verified functional. Separate from original document save authority, no persistent grant or external writes. Next independently verify/capture bounded actual frame/view, safe transient scratch lifetime and true RTL IRQ/return path; only then proposed bank storage.

2027-01-01 Writer source-only bounded native read-only actual frame view extractor verified with exact observed layout, real delayed bank RTL and two true Timer ISR interruptions. Next guarded live actual GUI proof→extract→scrub, no persistent receipt or external data write.

2027-01-01 Writer opt-in actual read-only GUI capture-path functional integration verified: proof→active protected frame extraction→transient scrub, exact full-render fallback. Next actual synchronous linked IRQ/overlay/bank evidence, establish exclusive persistent receipts and invalidate on owner/renderer changes. No persistent state or physical release.

2027-01-01 Actual integrated linked CPU/overlay/IRQ/bank RTL proof→active-frame read→scrub passed (7 cases, full ROM readback). Next scoped persistent receipt allocation/invalidation and native packet replay/present; 45 MHz vendor hardware remains independent.

2027-01-01 Writer phase-local candidate inactive queue marker and actual font change functional audit passed; exact optional all-font reference disk tested, base disk unchanged. Establish native ownership/marker initialization/invalidation for all entry/error/save/raw lifetimes before persistent receipt use. Extended four-state real GUI desktop and Writer initial frames individually exact; closing still pending, physical Qsys/PLL unchanged.

2027-01-01 Proposed 16-word receipt marker reference verified (1437 checks, 500 mixed transitions). Needs actual protected lifecycle begin, prepare-before-draw, exclusive bank and real readback/commit plus native tests; no persistent allocation.

2027-01-01 Native isolated marker validator and all lifecycle transitions now pass actual four-state CPU, including strict generation overflow/target invalidation/verified commit. Need actual phase-local allocation and native prepare-before-draw plus persistent receipt write/readback and commit caller, no board claim.

2027-01-01 Marker confirmed-Present/no-receipt Drop/Rebind transitions and opt-in actual relocated page2 code verified. Prepare-before-draw and actual post-proof generation tracking remain to be tested with phase-local ownership, no persistent receipt.

2027-01-01 Opt-in actual protected Writer pre-/post-full-draw marker tracking verified with all validity bits zero; native queue phase/scratch gated, forged launch marker cleared. Next explicitly synthetic reservation-only capture storage and native verified commit; real bank ownership/RTL/physical separate.

- Writer partielle Redaktion: vollständiger Vierzustands-720p-Lifecycle und timerqualifizierte isolierte Helfer bestanden; verlinkter synthetischer Capture-Versuch schreibt und prüft Font/Receipt ohne Validitätsfreigabe. Nächste Schritte: explizite test-only Commit-/Compare-Kette, Scope-/Lebensdauer-Nachweis für echte Bankreservierung, tatsächlicher RTL-Damage-Replay mit messbarer End-to-End-Beschleunigung; Quartus/Board-Abnahme separat.

- Writer Capture/Commit/Compare: vollständige native Funktionskette und exakte gelinkte 8-Overlay-Vierzustands-Gate-Simulation für synthetische Bank bestanden. Nächster Teilbildschritt ist ein ausschließlich lesender, streng gebundener Abruf beider gespeicherter Receipts vor der Zielinvalidierung (Header/Text/Generation/Epoch/Font), dann native Damage-Planung/Replay. Kein produktiver Bankbesitz oder hardwareseitiger Commit; reale Autorität und Ausschluss separat nachweisen.

- Der isolierte native Receipt-Paarprüfer ist vorhanden und verifiziert; als Nächstes zeitlich gebunden vor Zielinvalidierung verlinken, unabhängige Markerreferenzen übertragen und anschließend neue Frame-/Font-/Damage-Daten prüfen. Kein produktiver Zugriff auf Bank222.

- Vor-Draw-Paarabruf im synthetisch autorisierten nativen Overlay jetzt gebunden und geprüft. Nächster Schritt: tatsächliche aktuelle Writer-Identität und exakter aktiver Font gegen gespeicherte Kopie **vor** Wiederverwendung erneut prüfen; dann aktuelle Frame-/Text-Damage-Planung. Der aktuelle Vollbildrenderer bleibt als einzig genutzter Ausgabepfad.

- PRE-Proof aktuelles Writer-Image und vollständiger Font/Receipt-Vergleich verknüpft und geprüft. Als nächstes tatsächlichen aktuellen Frame vor Draw extrahieren, eng begrenzten Append-Tail (zwei neue Zeichen) mit sicherem Zell-/Glyph-Geometriebeweis und vorhandenen Blitter-Fill/Glyph-Routinen auf den zuvor invalidierten inaktiven Surface anwenden; jedes unbekannte Muster bleibt im Vollbildpfad. Danach echte pixelgenaue RTL und Leistungsmessung; physischer Scope separat.

- Erster tatsächlicher nativer Tail-Draw bewiesen, eng begrenztes zweifaches Append, Generationen-/Blitterfehler abgesichert, alle Backbuffer-Wörter in echtem Vierzustands-Blittertest exakt. Noch offenes Ziel: vollständige 720p End-to-End-Tastatur-/Present-/HPS-DDR-Simulation, reale geschützte Speicherzuteilung und physische Messung; weitere Edit-Muster, insbesondere Löschen, bislang konservativer Full Draw. Common/Overlay4 fast voll, weiteres ROM-Budget gezielt auf andere Seiten verlagern.

- Reservierungsbereich Bank222 isoliert in existierender registrierter Arbiter-CHECK-Stufe geprüft; echte unabhängige PC-/ROM-/Owner-/Lebensdauer-Scope-Quelle und HPS-Exklusivität vor jeder produktiven Zuteilung nachweisen. Keine Änderungen am bisherigen 45-MHz-Quartus-Paket.

- End-to-End A/B RTL für erste beschleunigte Writer-Eingabe bestanden: identische sechs Frames je Lauf, 272,575 → 55,909 ms modellierter Tastenweg. Jetzt echte geschützt nachgewiesene Bank-/Scope-Ermächtigung, sichere HPS-/Quartus-Freigabe; kein stilles Aktivieren des experimentellen Pfads auf dem Board.

### 2027-01-01 — RC1 internal hardware foundation
Freeze the verified Document45 R8-Seed3 internal 45-MHz design, subject to remaining external I/O and physical acceptance. Actual RBF and handoff generated, exact QTS and isolated Linux diagnostic prepared. Prioritize first cold-start evidence on separately approved spare media, actual protected HPS provider and ordered LW/DDR lifecycle, native disk/HID and combined AtlasOS validation; defer further hardware additions.

- R8 (2027-01-01): Exakte fünf QMR3-Fenster, geordnete Reservierung und Rückabwicklung als inaktiver ARM-Provider-Quellbaustein getestet. Nächster Freigabeschritt: unabhängige Board-Worker-Eligibility, nachweislich schliessbarer Lebenszyklus, isolierter physischer Boot.

- R8 actual isolated boot begins at SPL, not yet main U-Boot. R2 UART-only source trace adds twelve stage markers; test before further provider admission.

- R8 next physical gate R3: stack/GD/DM relocation and board_init_r, exact evidence before any provider admission.

- R8 R4: localize `spl_common_init` FDT/DM fault with read-only marker evidence; do not change DDR or card-size assumptions.

- R8 physical isolated HPS boot R5 achieved after linker-list fix. Next independent post-boot kernel observation, then qualified provider/FPGA activation and RC1 board I/O acceptance.

- R5 next: opt-in read-only kernel bridge observer object verified; build isolated kernel image, pin it and collect physical post-probe state.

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

Classic RC1 package step PASS: original .hack → flat 32K-word
artifact → actual CPU/ROM-store test. Next protected Classic
transport, integrated mode/HID routing and full fit/board test.

R10 physical preflight PASS: pinned isolated boot, MMC idle/
disable/reset and all three GP acknowledgements verified.
Next independent debug/MPU and cold-empty LW/no-aperture
witnesses, then separately qualified LW-only control test.

R11 physical CPU1/ETR preflight PASS. R12 no-aperture
mapping guard, independent walk, receipt and scoped LW
authority offline linked fixture PASS. Next supervised,
cold-cycle per-image qualified candidate; no aperture data
or ownership grant, no RC1 promotion.

- BASIC batch 0.7: checked statically allocated integer arrays,
  literal DIM 1..32 and dynamic indices via balanced local-slot
  dispatch, SDK ARRAY.BAS and ARRERR.BAS now compile. Full native
  BASIC interpreter retains its larger dynamic DIM model; batch
  compiler still runs on PC. See Spec/atlas_basic_batch_array_v1.md.

- DOS2aj3j: source-only composite internal storage guard,
  exact canonical whole-disk layout tied to actual partition-3
  ext4 mount identity. Wrong identically formatted card and
  later identity loss refused in generic ARM QEMU. No target
  boot-origin attestation or actual provisioning/mount grant.

- DOS2aj3k: canonical layout combined with actual Linux SD CID
  consistency. Real generic PL181/MMCI virtual SDHC and identical
  non-MMC alternate compare; same CID but changed MBR denied.
  Target boot receipt and privilege integration still required,
  CID not authentication or authority. See Spec/atlas_sd_boot_card_v1.md.

- DOS2aj3l: optional SD-only end-to-end diagnostic scope uses the
  independently supplied CID, full canonical SD layout and exact
  internal ext4 journal mount. Actual generic ARM MMC card VM
  and alternative disk verified, target trusted boot receipt
  and actual provisioning/mount remain outstanding.

- Sheet 0.1: first native nine-cell spreadsheet and shared
  TEXT/GUI with BASIC compiler optimizations verified in CPU
  simulation. Next: bounded verified worksheet persistence/ODS
  exchange, and eventual physical native app acceptance.

- AtlasDB 0.1: native fixed-key two-table CRUD/foreign-key
  restriction/inner join prototype, host filtered query and
  CSV/ADB1 exchange. Next: generic table types/query UI,
  shared protected app storage and physical qualification;
  not ODB or SQL compatibility.

- OfficeLinkN1: test-only cold Office SAVE gate linked in the complete
  protected GUI ROM. Linked retired RTL witness, coherent HPS query and
  same-ROM managed re-entry verified. Next: actual ordinary UI request
  path and inverse OPEN, then physical hardware acceptance. Existing
  Writer route remains independent.

- AOW3 offline complete: native inverse Office OPEN retired witness and
  dual-clock client. Next: ordinary UI request/chooser/admission and
  source-only integrated authority, then physical HPS/FPGA acceptance.

- OfficeIntent1 source-only native F6/F7 markers and independent
  CPU-domain notice scope tested. Next independent coherent HPS
  notice, file choice and exact protected authority integration.

- AOI1 read-only HPS intent observation tested in full-ROM offline
  simulation. Next: normal file-choice UI, independent selection and
  existing grant admission, then actual native OPEN/SAVE dispatch.

- OfficeSelection1 guarded catalog and one-shot choice proposal complete
  in offline RTL/C chain. Next native dialog rendering with choice
  authority, fresh proposal-to-grant binding and native dispatch.

- OfficeDialog1: actual native keyboard-controlled four-row graphical
  chooser experiment. Next independent retired choice/abort proof,
  protected HPS paged transfer, native paging/name/overwrite dialog,
  trusted selection/admission and actual dispatch.

- OfficeDialogChoice1 independent retired key/row witness and exact
  issued-page-to-proposal binding tested. Next protected coherent HPS
  page staging/result transport, exact fresh admission to OPEN/SAVE
  cold gate, paging/new-name/overwrite and physical integration.

ADP1 (source-only): protected page delivery to CPU-clock RAM simulated.
Next: native CPU ordered capture and independent retired scope proof, then
GUI page admission, actual file grant/dispatch and production integration.

ADPC1: native page capture and GUI parsing from real staged HPS data
simulated on actual CPU. Next normal modal admission and proof lifetime,
end-to-end choice, then separate file authority and dispatch.

ADPH1: ordinary GUI F6/F7 source-only key-to-parser chain and functional
selection tested. Next coordinated clean rearm (notice, stage, capture,
modal provenance), exact proposal/guard and real file dispatch, then
production map/integration and actual board evidence.

ADR1: standalone clean-rearm supervisor and render trace coupling tested.
Next connect actual stage release acceptance and post-clean rearm to
capture/hot/admission scopes while preserving monotone state, verify
repeat key/notice/catalog/choice in one actual integrated session.

ADR2: clean repeated native OPEN/SAVE selection, stage release, result
ACK, notice ACK and rearm are integrated in the source-only CPU+C
co-sim. Next bind the actual independent selection to the trusted
catalog proposal and dispatch, add paging/new-name/overwrite and
bounded visible refusal/timeout; then canonical map and physical
integration. No board-side test until the separate RC1 path permits it.

ADR3: real guarded broker consumes the actual independent native
selection through a qualified test-only held snapshot. Next separate
read-only coherent result CDC/transport (not result ACK), result
drain, one-shot proposal-to-job binding and exact native receiver
verification; then actual file dispatch and production integration.

AOR1: actual result CDC/client and clean closure/drain attached to
native guarded dialog in co-sim. Next revalidate existing native
cold OPEN on the identical ADPH1 combined ROM (no arbitrary pin);
bind the exact guarded proposal to independently granted job/ingress
and native receiver. Explicitly refuse unconfirmed overwrite,
preserve UI/error and physical production gates.

AOD1: verified exact ADPH1 cold OPEN receiver, explicit AOW3 source
fixture pin and guarded one-shot proposal-to-job controller. Next
unify native modal/ordinary app restoration and cold receiver in
one continuous actual CPU run, with independently qualified result
closure and file grant; then integrate native SAVE new-name,
explicit overwrite/refusal, bounded visible errors and production
map/board acceptance. No user storage action implied.

AOD2: one actual CPU dialog-to-cold-OPEN chain, with real AFSB typed
read and AOW3 retired witness, exact app banks and visible redraw.
Next use a protected ordinary scheduler entry and independently
admitted, one-shot read grant instead of the explicit test invocation.
Retain prior exact ROM pins and qualify native refusal, timeout,
ownership loss and replay before any physical MMIO or storage trial.

AOL1: source-only pinned ordinary scheduler branch and one-shot
admission verified, common ROM fits (24575/24576). Next integrate
actual selected C job and independent granted transport on the new
exact receiver pin, replacing legacy grant RAM fixture; native denial
and SAVE progress, physical profile and board qualification follow.

AON1: three actual ordinary dialogue-to-OPEN imports verified. Next
transport the actual selected-job proof through HPS/CPU CDC rather
than the direct CPU-domain offer fixture, observe safe refusal and
drain, then production owner/receipt and storage integration.

AOF1: actual selected offer crossed and accepted, three complete
native OPEN imports and wrong-owner fail-closed native path verified.
Next qualify relative HPS offer staging/producer with exact code
proof and joint drain, then same-CPU repeated jobs with fresh
managed grant and unchanged receipt; native SAVE follows.
