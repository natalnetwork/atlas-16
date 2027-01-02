# Architekturentscheidungen
- D001: Upstream b9b0691 als reproduzierbarer Ausgangspunkt; Branch lokal, kein Remote-Push, keine destruktiven Git-Operationen.
- D002: Hack-Kern zuerst verifizieren; Erweiterungen nicht in klassische Semantik mischen. 16-Bit-Worteinheiten explizit.
- D003: Zwei weiterhin getrennte FPGA-Tops erkennen: Stage A ist das vorhandene Quartus-Projekt; erweiterter Top ist Integrationsentwurf bis zu Tests.
- D004: Bestehende MMIO-Lage und Bankfenster vor neuen Vorschlägen schützen. Keine stillschweigende Adresserweiterung.
- D005: HPS und externes SDRAM sind verschiedene Speicher. SDRAM-Pin/Timings nur aus konkretem Modul und geprüfter Dokumentation. Bis dahin abstrakter Buspartner/Testmodell.
- D006: Keine fremde IP, Musik, Fonts oder Software ohne Lizenzprüfung und erforderliche Freigabe. Vorhandene Hinweise behalten; GFA-inspirierte eigene Sprache, eigene GUI und eigener Writer.
- D007: Statusstufen: implementiert, simuliert, synthetisiert, auf realer Hardware validiert. Ein Host-Test ist kein RTL-PASS.
- D008: Klassischer Hack-Referenzvertrag unabhängig vom RTL und Assembler; vollständige 16-Bit-Arithmetik, alte A-Adresse bei gleichzeitigen Zielen und Sprüngen, 15-Bit-Adress- und PC-Semantik. Strikte Hostdiagnose auf reservierte Speicheradressen und ungültige C-Präfixe; Hardwareverhalten dort nicht behauptet. Nullinitialisierung ausschließlich für Fixtures.
- D009: Beide Assembler prüfen dieselben A-Operand-, Symbol-, Label-, ROM- und Variablen-Grenzen. Keine stillschweigende Umwandlung eines Überlaufs in C-Wort oder Variable; PAD_CONNECTED als Datenmaske erhalten. Compiler-Fallback über vorhandenes JDK-Modul gilt nur als Host-Build für die tatsächliche Java-Runtime.
- D010: 16-Bit-CPU-Datenadressport als Integrationsschnittstelle behalten, für klassischen Hack auf 15 Bits null-erweitern. Reset blockiert Speicherwrite; bestehender A/D/PC-Reset bleibt. Separater CPU-Porttest statt unbelegter System-PASS-Aussage. Lokaler Icarus-Fallback aus Debian-Paket ohne Systeminstallation.
- D011: Stage-A-Screen-Readback zunächst durch deckungsgleich beschriebene MLAB-Lesekopien; tatsächliche Einpassung und Porttiming offen. Logisches Verhaltensmodell mit ausdrücklichem Simulationsdefine; keine Vendor-Garantie. Erweiterter Decoder CPU-Mono-Screen vorläufig lokal; vor externen Grafik-/DMA-Schreibzugriffen gemeinsames kohärentes Speicherinterface erforderlich. Keine Reset-Löschung von RAM; Reset-Write-Sperre an Decodergrenze.
- D012: Synchrone ROM-Latenz mit zwei expliziten CPU-Phasen und Clock-Enable statt erfundener asynchroner BRAM-Fähigkeit oder zusätzlichem CPU-Takt. Board-Tops wählen SYNC_ROM=1, direkt gespeister Kern bleibt standardmäßig ein Instruktionstakt. Reset/Loader-Write verwirft ausstehende Ausführung. Qsys-/Vendor-/CDC-Abnahme und VGA-Taktinitialisierung separat.
- D013: Stage-A-KBD verwendet vierten bereits im Qsys-Fenster verfügbaren Slot (+0x800C), CPU RO an 0x6000. Bestehende Loaderregister unverändert; neue Conduit-Leitung erfordert Qsys-Regeneration. Explizite Daemon-Map-Wahl zwingend statt stillschweigendem Schreibzugriff auf inkompatible Register; Fake-MMIO-Prüfung ohne Hardwarezugriff.
- D014: Freilaufenden 50→25-MHz-Teiler mit explizitem FPGA-Konfigurationsinitialwert und separat asynchron gesetztem/synchron freigegebenem Pixel-Reset verwenden; nicht den Pixeltakt während Reset anhalten. Board-/Loader-Reset getrennt, bisherige I/O-Polarität unverändert. Verwandte Clock-Domains nicht pauschal als asynchron aus Timing herausnehmen. Vollrahmen-Simulation ist keine TimeQuest-/Hardwarefreigabe.
- D015: SW[0] übernimmt nur bei Konfiguration/Boardreset nach drei Systemtaktflanken den synchronisierten stabilen Schalter (0 Hack, 1 Hack+); keine Resampling-Reaktion auf CPU-Loaderreset, keine Live-Mode-Umschaltung. Klassisches MMIO-Fenster inert, Erweiterungen in Reset, HPS-ROM/KBD ausgenommen; unabhängiger klassischer VGA-Leseport aus dem CPU-Screen. Manual logische Switch-/Pin-Angaben überprüft, keine offizielle Board-QSF erweitert. Logisches M1-Gate vom physisch noch offenen Kompatibilitäts-Gate trennen und M2-Arbeiten fortsetzen.
- D016: JSON-Map v1 kanonisch, Generator Python/Java-Symbole und HDL-Selects, historische Werte/Aperturen unverändert. Rechte/Reset/Implementierung getrennt. Exklusives 0x7000–0x7FFF Bankfenster; 14 Bankbits, WP Bit14, Bit15 RAZ/WI an 0x6430. 128 MiB logisch 26-Bit-Wortadressraum; keine Aliasbildung, keine physische Modulannahme. Optionale OPL-Belegung erst später kollisionsfrei.
- D017: Standalone Bankadapter mit genau einer ausstehenden Operation, je zwei valid/ready-Kanälen (Request/Response) und explizitem Fehlerbit; backend schreibt/liest 26-Bit-Wortadresse. WP-Writes erfolgreiche No-ops, Classic kein Backend, Fehlrouting Fehler statt Alias. Shared Boardreset cancelt Transaktionen gemeinsam mit Backend, kein Rollback eines Writes und kein Bankreset durch CPU-Loader. CPU-Hold und RMW-Integration als eigene Abnahmeschritte vor Aktivierung im Top.
- D018: CPU-Option STALLABLE=1 für Hold/Retirement, Default kompatibel ohne Wait-Cycles. Qualifizierte read/write-Intents bleiben bei gültigem gehaltenem EXECUTE sichtbar, aber Legacy-Write und Retirement nur bei freigegebener Flanke. Kein neuer Opcode. ALU nicht gepuffert, Controller hält bestätigten M-Wert bis Retirement. Core-Reset vor Hold; M2d verarbeitet Bus-Completion und Reset-Drain, nicht im Core.
- D019: Bank-Bridge hält CPU bis bestätigtem Read/Write-Abschluss; Read→ALU→Write mit altem A, kein Legacy-Doppelstore. CPU-only Reset löscht das Programm, nicht Bankregister/Backend: Request nach valid-Angebot niemals zurücknehmen, Completion drainen, danach neue CPU-Ausführung; noch nicht angebotenen Write bei Reset stornieren. Fail-stop bei Antwortfehler bis Reset statt undefinierter Ausführung; kein neuer ISA-Opcode/Register. RMW nicht als atomar gegenüber DMA oder als rollbackfähig behaupten.
- D020: Bankpfad jetzt logisch im erweiterten Top aktiv, Legacy-Write mit !bank_owned sperren. Unavailable-Backend quittiert echte Anforderungen mit explizitem Fehler (kein erfundenes Speicherarray, keine vorgetäuschte erfolgreiche Completion). bank_fault bleibt Diagnoseausgang des Controllers; spätere Software-/HPS-Fehlerdiagnose als eigene ABI-Entscheidung. Kein physischer SDRAM-/DMA-Datenpfad bis geprüfter Controller/Arbiter.
- D021: Mehrmaster-Bus round-robin, ein global ausstehender Transfer mit gepuffertem Payload und Owner-gebundener Completion. Kein pauschaler fester Vorrang für CPU, der Video/Audio verhungern lässt; Fairness als Grant-Bound unter endlichen Handshakes. Deadline-/Burst-/Bandbreitenstrategie erst anhand geprüfter Controller- und DMA-Anforderungen. Gemeinsamer Boardreset, kein CPU-only Arbiterreset; kein atomarer RMW-Lock, kein neues Register.
- D022: Speicherinhaltsprüfung mit explizit sim-only sparse Model (volle Wortadresse, keine Aliasbildung, neue Writes bei vollem Modell fehlerhaft, keine Eviction). Künstliche Latenz-/Refresh-artige Stalls sind ausschließlich Handshake-Stimuli; keine Werte für physische SDRAM-Initialisierung ableiten. Shared Reset cancelt offene Operation, lässt abgeschlossene Write-Commits im Fixture bestehen. CPU-RMW gegenüber DMA bleibt bewusst nichtatomar.
- D023: Same-clock DMA-Bridge mit explizitem Front-Handshake (dev_req && dev_ready), dev_done + dev_error statt Fake-Ack, stabile bestätigte Read-Daten über nachfolgenden Store; parametrierbares Re-Arm für Pulse/Level. 27→26-Bit-Wortadresse nur nach Bit26-Prüfung, lokale Fehler statt Alias. Device-only Reset draint bereits angebotenen Request, Shared Reset cancelt allseitig. Keine Top-Anbindung ungeprüfter Consumer oder über Taktgrenzen.
- D024: Blitter-FILL/COPY zuerst mit echter Completion, Fehlerbit im vorhandenen RO-BLIT_BUSY Bit1 (Bit0 unverändert), voller Geometrieeingabe und 28-Bit-Vorprüfung der Rechteck-Endadressen. Odd width und STAMP bis echter Ziel-RMW explizit ablehnen; keine falschen Erfolgsmeldungen, keine implizite memmove-/Atomizitätszusage. CPU und Blitter teilen logischen Arbiter im Top, vorerst expliziter Error-Responder ohne physisches Speichergerät.
- D025: 8bpp-Pixelwort high-byte links, low-byte rechts; 1bpp Hack LSB-links. Blitter-Rechteckstart wortausgerichtet, odd Tail bewahrt Low-Byte mittels echtem Ziel-Read. STAMP nutzt tatsächliches Zielwort und byteweises COLORKEY, bei Tail Vorrang der Maskierung. Keine RMW-Atomizitäts- oder memmove-Garantie. Andere Grafikgeräte müssen denselben Pixelvertrag durch eigene Datenpfadtests verifizieren.
- D026: Scanout positionsgetaggt statt SDRAM-ACK-gesteuertem Pixelshift; genaue 8bpp-/1bpp-Offsets und kanonische Byte-/Bit-Auswahl. Same-domain Frame-Start-Übernahme und Endadressprüfung; fehlendes oder falsches Wort schwarzer Hintergrund + per-frame sticky Unterlauf, Sprite nur passgenau getaggt. Lookup ist kein DMA-Request. Keine asynchronen Multi-Bit-Shadow-/Sprite-Daten im Top; Puffer und kohärenter CDC-Commit folgen. Frame-ID Wrap/Reset erfordern Validity-Invalidierung.
- D027: Expliziter Frame-Commit statt automatischer Übernahme einzelner Shadow-Writes. Ein ausstehendes unveränderliches Bundle und Request/Ack-Toggle, Ack erst bei Frame-Start-Aktivierung, Busy/Reject/Invalid in neuem RO-Status 0x6007, Commit 0x6006 Bit0. CPU darf nächste Shadow-Werte vorbereiten, nicht den ausstehenden Auftrag überschreiben. Shared Boardreset statt CPU-only Reset. Invalid-Status aus gehaltenem Snapshot bei Ack berechnen, nicht asynchronen Pixel-Status abfragen. Keine physische CDC-Freigabe ohne Timing-/Placement-Nachweis.
- D028: Eigenständiger Dual-Clock-Line-Slot mit 256×16 Bit und strikt exklusiver System-/Pixel-Ownership. Vollständiger linearer Fill vor Publish, Teilzeile kann explizit verworfen werden, keine Veröffentlichung unbestätigter Daten. Gehaltener Descriptor und Request/Ack-Toggle, Read synchron registriert, Release vor Read, RAM-Inhalt ohne Validität nie sichtbare Nutzdaten. Mehrere Instanzen später statt ungeschütztem Multiport-Array. Frame-Tag-Wrap nur mit aktiver Stale-Entsorgung/Drain; physischer RAM-/CDC-/Deadline-Nachweis bleibt offen.
- D029: Zwei unabhängige Line-Slots mit Pixel-seitiger Auswahl nach exakter Frame-ID, Mode, Zeile und zugehöriger Base. Erstes gültiges Slot-Angebot wird für verbleibende Zeile gelockt; Duplikat nicht vorziehen. Same-frame zukünftige Zeilen behalten, alte/fremde/ungültige sofort freigeben; kein zukünftiger Frame vor aktiver Config. Synchronen RAM-Read einen Pixeltakt vor Lookup ausgeben und letztes Wort vor Release konsumieren. Missing/Late führt nur zu positionsgenauem Schwarz, nicht Rasterstall. System-Prefetch muss Frame-Boundary-Drain und Wrap-Sicherheit gesondert sicherstellen.
- D030: Aktive Frame-Konfiguration nach Renderer-Registerflanke (ein Pixelclock nach Frame_Start) als 44-Bit Snapshot zu Sys übertragen. Unveränderlicher in-flight Descriptor und ein latest-waiting Eintrag, ACK bei Sys-Valid/Ready; Pixelraster wird nicht gestallt, ersetzter wartender Frame setzt sticky Overrun. Invalid-Flag kohärent, Sys-Overrun separat stabil synchronisiert. Künftig bei neuem Descriptor alte Prefetch-Teilzeile abortieren/angebotene Busoperation drainen, Overrun kontrolliert bis Boardreset sperren. Keine physische CDC-/Wrap-Freigabe aus logischer Fixture ableiten.
- D031: Prefetch-Scheduler mit einem ausstehenden Read, vollständiger Frame-Endadressprüfung, exakt 32/256 bestätigten Wörtern je Slot und Zeilen 0..255. Neuer Descriptor wird auch bei BUSY angenommen, bricht alte Teilzeile ab und drainiert bereits angebotenes Request auch vor dessen Annahme; keine stale Put/Completion-Zuordnung. Memory-Error abortiert betroffenen Frame, nächster gültiger Descriptor ermöglicht Neustart. Mailbox-Overrun setzt sticky Fault bis gemeinsamem Reset. Keine neue CPU-MMIO-Belegung; physische Bus-Deadline und End-to-End-Rasterprüfung getrennt.
- D032: Wiederverwendbarer Video-Pipeline-Wrapper für Frame-Mailbox/Prefetch/Line-Pool, separater Renderer, read-only 26-Bit-Bus. Nominale Raster-/Arbiter-End-to-End-Tests mit abstraktem Backend belegen korrekte Bilddaten/Unterlauf/Fehlererholung, nicht physische Fristen. 8bpp unter künstlicher Last verfehlt Deadline deutlich; veraltete Zeilen künftig prioritäts-/deadline-bewusst überspringen statt sequenziell nachzuholen; Burst-/Arbitration-Design anhand konkreter Serviceanforderungen und Speicherparameter prüfen. Kein stiller Mehrfarbmodus-PASS.
- D033: Produktiver erweiterter Top verwendet den logisch geprüften Pipeline-Wrapper als read-only Arbiter-Master 2; bisherige Bank-/Blitter-Slices 0/1 erhalten. Kein Videobackend vortäuschen: bestehende Error-Completion stoppt nur Prefetch-Frame (kein CPU-Fault), Renderer zeigt Schwarz. Shared Boardreset/Mode-Isolation, kein CPU-only Videoreset. Keine neue MMIO-Diagnose ohne bewusste ABI-Festlegung. Physische Speicher- und Deadline-Gates getrennt.
- D034: Coalescing Raster-Watermark statt FIFO aller Zeilenereignisse. Frame-ID und früheste noch verwendbare Zeile gemeinsam übertragen, old-epoch Frame_Start unterdrücken, Floor256 Ende, nur exaktes Frame-Match. Bei Rückstand stale Line-Fill abort/drain und nach min(floor+2,255) vorziehen (best-effort Recovery, kein festes Prioritäts-/Deadline-Versprechen), normale missfreie Ausführung unverändert. 8bpp-Stress verbessert, weiterhin nicht missfrei; nächste Arbeit begrenzter Read-Burst-/Stream-Vertrag mit Legacy-Single-Word-Kompatibilität und nachvollziehbarer Fairness.
- D035: Begrenzter Burst-/Stream-Vertrag als separater Arbiter statt Veränderung aller bestehenden Single-Word-Consumer auf einmal. 6-Bit tatsächliche Wortzahl 1..32 Default; nur Reads dürfen mehrere Worte, Adresse+len−1 vorab prüfen. Owner bis terminalem Beat, ein elastischer Rückgabeeintrag mit Consume/Refill, RR-Kommandogranularität. Error+Last beendet Burst, malformed Last/Error führt expliziten terminalen Error und Fail-stop bis Shared Reset (keine Neuzuordnung alter Beats). Legacy len1; physische Service-Rate/Refresh/Deadline bleiben offene Messparameter.
- D036: Burst-Prefetch als separater Consumer mit direktem Beat→Slot-Ready/Valid, bounded Quantum bis Zeilenende; bei neuem Frame/stale/error vollständiger Drain bis terminal Last statt eines Einzelbeat-Acks. Malformed/Bus-Protocol-Fault sticky, fehlendes Last darf keine neue Busarbeit freigeben. Pipeline-Parameter default1 erhält Legacy-Tests/Top; explizite Opt-in-Burst-End-to-End-Abnahme vor Aktivierung.
- D037: Hack+-Interruptarchitektur verbindlich vor Kernel-ABI einplanen (M4a); maskierbare Geräteereignisse, präzise Entry/Return-Grenzen, Classic vollständig unverändert. Register-/Instruktionscodierung noch offen, zuerst Controller-/Kontext-/CDC-Vertrag anhand Spezifikation festlegen. Grafiklast-Deadline bleibt zuerst zu bearbeiten; keine ungeprüfte Erweiterung des Hack-Befehlssatzes.
- D038: Q16 als gemessenes Video-Lesequantum auswählen: vollständige 8bpp-Rasterframes im sim-only Lastprofil mit zwei weiteren saturierten Single-Word-Mastern und First-Word-/Beat-Stalls missfrei; begrenzt Konkurrenzunterbrechung kürzer als Q32. Nicht als Deadline-Garantie für tatsächlichen SDRAM deklarieren. Top-Aktivierung und eigenes Board-Gate separat.
- D039: Top verwendet den logisch bestandenen Q16 Video-Burstpfad, Legacy CPU/Blitter bleiben len1 und terminale Completion. Absent-Backend Error+Last ist gültiger früher Burstabschluss, gemeinsame Reset- und Classic-Regeln erhalten. Kein physischer Speicherzugriff bis Modul/Controller geklärt. Separates Board-Selbsttestprojekt mit internem Muster liefert frühen Hardwaretest der Grafiklogik ohne Vorgabe externer SDRAM-Pins.

## 2026-12-26 — M3e10 — Hardwarebasis und Release 1.0
XSD v2.5 ist das verbindliche Ziel für die externe SDRAM-Anbindung, nicht die generische XS/XSDS-Pinannahme. Separater synthetischer Grafiktest erlaubt unabhängigen Fortschritt, ist aber kein SDRAM-Nachweis. Release 1.0 umfasst alle vorgesehenen Hardwareblöcke einschließlich IRQ vor Kernel-ABI; M11 C-Compiler optional nach 1.0.

## 2026-12-26 — M3e18
XSD-Top nur explizit per USE_XSD_V25=1 bis physische Freigabe,
Default und Classic behalten alte Semantik; separate
SDRAM-CKE/DQM und GPIO0-Audio niemals mit XSD-Pins binden.

## 2026-12-26 — M4a3
IRQ_RETURN ist bestehender C-Instruktions-MMIO-Write, kein neues
Opcode. Kanonische Adressen 6470–647F; Priorität niedrigster Bitindex,
explizites ACK, Set-Wins und nonnested context. Interruptquelle
VBlank bezieht sich bewusst auf Anfang vertikaler Blankphase h0/v480,
nicht Rasterframe-Start. CPU-/Loader-Reset löscht Kontext/Controller,
aber nicht board-reset-basierte Source-Toggle-Synchronisierung.

## 2026-12-26 — M4b1
DEDIZIERTE HDMI-I2S-Pins als erster Audio-Transport statt GPIO0
PWM bei XSD (Terasic Manual Table 3-13); Stereo-Transport mit
aktuell dupliziertem Monomix, kein Panning. 50→12.288MHz
Fractional PLL noch erzeugen und prüfen. Musik-/Audioinhalte
nicht Bestandteil der Hardware-Fixtures, nur digitale Testmarker.

HF3 diagnostic-only pixel-clock phase: physical falling-edge toggle
and matching generated clock SDC; existing Stage A/full top defaults
remain unchanged pending actual validation. See TEST_REPORT M3e10-HF3.

M4c3c1: Linux-only O_PATH verified regular-file backend; explicit
opt-in write to preexisting image, no block device, flock for
cooperative ownership. Staged full reads, fdatasync before successful
write response; possible partial mutation is uncertain fail-stop.
Image open/reopen is an explicit host service action, never a
guest-requested file path or resize.

- M6p1: start with interpreted ATX1, not direct executing of file bytes
  from data RAM. Use bounded private resources and transactional
  buffered text; reserve guest workspace only in a new opt-in ROM
  profile. Keep AtlasFS v1 unchanged and read-only; no new HW opcodes.

- M6p2: append the native ATX interpreter only in the opt-in program
  ROM profile; preserve previous shell-dir image byte-for-byte.
  Use explicit trusted continuation and status, with no executable
  data RAM and no shell dispatch until M6p3.

- M6p3: reuse verified filename lookup and file-read state machine
  for RUN. Preserve mount on interpreter errors; discard all staged
  output unless HALT succeeds. Report native hexadecimal return.
  Distinct opt-in ROM and offline runtime 0.3; earlier profiles
  remain byte-identical.

- M3h4k: match factory MSEL FPP x32 with explicitly compressed SoC
  RBF; no MSEL change. Distinguish each reviewed image with compile-time
  runner digest and invocation label. Recheck digest after probe.

- Display name Atlas16 for the HPS appliance. Keep DNS hostname
  lowercase atlas16, original kernel release/base OS version, and
  upstream attribution; do not modify an in-progress physical test.

- M7a1: a constrained RGB332 software surface contract, half-open
  rectangle clipping and exact packed-word boundaries. Odd x handled
  by serialized edge RMW and aligned blitter; no new hardware opcode.

- Dedicated physical DDR proof is not full build acceptance. Retain
  no-map reservation after revoke; new complete image must be
  independently fitted, pinned and probed.
- Full first-boot session uses an embedded reviewed native ROM,
  not arbitrary executable input; keep read-only probe separate
  and require explicit revoke.

## 2026-12-26 — M6n early networking
Prioritize Ethernet/Internet and a compact Atlas terminal after
stable physical boot and essential input/filesystem services,
before additional desktop/BASIC/Writer work. Prefer the already
present HPS Ethernet and a narrow socket service, with native
AtlasOS client/terminal. The terminal is native AtlasOS software, not additional hardware.
Integrate file operations, text editing, Hack/Hack+ assembler and
disassembler, RUN and outbound SSH as a developer console. No external service exposure
or new FPGA networking registers approved by this planning alone.

## 2026-12-27 — period-appropriate NE2000
Refine M6n: build an NE2000-compatible logical FPGA NIC (DP8390
interface), with the HPS Ethernet backend instead of real ISA card,
Token Ring hardware or a purely high-level socket proxy. Native
AtlasOS driver/network stack, with modern HPS cryptography as a
separate service. Preserve Classic and existing IRQ ABI.

### M6n1b bounded frame semantics
Use FCS-free untagged frame snapshots (60–1514 bytes) at the host
boundary; receive ring generates the FCS and packet header. Protect
BNRY and next-header page, reject overflow atomically; use nonreused
TX completion tokens across STOP/reset. Deliberately model exact
unicast/broadcast and monitor instead of unsupported filters until
verified. Keep offline reference independent of physical integration.

### M6n1c1 staged RTL
First independently implement the probe/DMA subset before
adding frame SRAM ownership. Two byte banks enable mixed byte
and word transfers without read-modify-write, one outstanding
request prevents multiple side effects during backpressure.
Use registered RAM response, no array reset; require Quartus
fit to establish actual inferred blocks. No new address/IRQ
assignment before integration.

### Systembuch Block 5 — Treibergrenzen und Sprachbeispiele
Register-Lese-/Schreibnebenwirkungen dokumentieren, insbesondere
UART retired reads, zwei getrennte IRQ-Quittierungen, Timer erste
Phase und Ereigniscoalescing. PAD_TRG ist ausschließlich zwei
Triggerbytes, verbunden in PAD_BTN. Jack-Ausdrucksaufrufe nach
reproduzierbarem Compiler-Red/Green korrigiert; Sprache/VM/OS
erst nach eigenen Abnahmestufen als nativ bezeichnen.

### M6n1c3c1 — receive register boundary
Keep probe default unchanged; optional commit updates all
three register fields at one edge only while exclusive lease
is idle and owned, and blocks second commit/byte operation
until release. CPU cannot write geometry/ack during the lease.
Enabled geometry start/stop/CURR stop-only; RCR supports AB/MON,
not broader unimplemented filtering. Trusted writer proves exact
payload and planner; descriptor shape guard is not a replacement
for those guarantees. Scheduler error policy remains separate.

### M6n1c3c2a — bounded ingress composition
Use real probe lease-ready as initial admission predicate;
accept+reject stopped, busy, invalid ring before consuming data.
Own the ingress descriptor until result consumption. Capture
actual MAC/AB/MON at descriptor handshake, recheck after claim.
Separate consecutive-source-idle and blocked-claim limits;
sticky STOP cancels preclaim, never interrupts leased writes.
No external backpressure between internal SRAM and commit.
Keep error flags for a subsequent explicitly serialized step,
rather than writing guest status asynchronously after release.

### M6n1c3c2b1 — fault events inside the lease
Use a distinct two-kind trusted handshake instead of reusing
success descriptors or an asynchronous wrapper write after
release. Share the one-publication latch and response drain
barrier; malformed/overflow cannot advance the receive pointer.
Defend geometry and monitor-mode constraints; the producer
remains responsible for exact reason/precedence. Default off
behavior and all port/address contracts remain unchanged.

### M6n1c3c2b2a — distinguish malformed input from intentional cancellation
Trusted scheduler supplies stable suppress_fault only for explicit
source abort/timeout. Suppressed stage0 never claims or publishes.
Other stage outcomes claim to sample current valid ring, then
malformed before filter, stale filter before filtered/accepted,
overflow only for valid accepted frame. A stale filtered packet
is dropped (result 4), never reconstructed from missing data.
Trusted internal errors do not misrepresent malformed Ethernet.

### M6n1c3c2b2b — composed source reason and bounded claim
Distinguish intentional source abort and idle timeout from wire
malformation at their actual receiving edge. Initial descriptor
rejection unchanged. Apply blocked-claim limit to every
nonsuppressed stage outcome, not only accepted payload. Keep
source completion separate from sticky guest events and preserve
real W1C/IRQ semantics across consecutive frames. TX and external
address routing remain separate.

### M6n1c4a — isolate TX packet snapshot from guest SRAM
Validate widened half-open transmit range below PSTART, then copy
FCS-free packet into a synchronous private stage under the
existing exclusive read lease. Host/consumer backpressure may
hold the snapshot, never the NIC SRAM. Cancellation before
claim is bounded by trusted scheduler; after ownership drain
reads before release. CR.TXP reservation at acceptance, actual
status and ticket completion remain an explicit later gate.

### M6n1c4b1 — separate reservation from local lease and TXP lifetime
Reserve on guest command acceptance before any possible SRAM
mutation; let response drain despite reservation. A distinct TX
owner uses the existing RAM read/response FSM, never exposing
RX ownership. Restrict TX reads to the frozen descriptor. Release
only after byte response drain, but do not clear TXP or claim send
success: future matched completion or STOP/reset determines that.
Keep feature default-off until actual snapshot and ticket/status
controller is composed and verified.

### M6n1c4b2 — stage readiness and same-edge cancellation
Direct one-time launch from frozen reservation; stage cannot
return IDLE before copy lease release. Admit only idle stage.
No premature claim timeout, because held CPU response owns
progress until drain and no host may strand the reservation.
Gate result/read handshakes on actual accepted legal guest
STOP/reset, not raw request bits; consume canceled result
regardless of consumer readiness. Copy result release remains
separate from later matched transmission completion.

### M6n1c4c1 — never reuse a TX ticket in a local reset session
Allocate from saturating sequence, no guest reset reuse; shared
reset requires coordinated peers and future external session
identity. Separate trusted snapshot report and later matching
completion, accepted means mutation, ready consumes even stale
report. Copy-failure TXE is not external send completion.
Serialize register mutation with guest accepts and SRAM ownership,
not held responses: a registered read can return its old value
while a later status event updates the real register bank.

### M6n1c4c2 — distinguish raw copy completion from exposed ticket
Offer stage result to actual probe before exposing immutable
payload. Do not let eager ready discard unreported stage.
Matching report arms the later completion; local copy failure
is a guest TXE without host ticket/payload exposure. Cancel
and accepted completion invalidate read/result handshakes
on the same edge; pending ticket may survive private result
release until later matching completion.

### M6n1d — compose rather than duplicate packet memory
Keep the tested RX-only default and opt in to a TX-capable probe
via the existing standalone TX wrapper. Private RX/TX stages
are distinct, all DMA and commits act on the same packet SRAM.
Increase combined default RX claim wait budget to 8192 clocks
to cover a maximum-length TX copy while preserving a finite
timeout for undrained CPU responses. TX consumer readiness is
not an SRAM lease; no host or wire authorization follows from
local readiness.

### M6n2a — make transport identity and delivery stages explicit

Use separate typed RX and TX keys, each with a nonzero 64-bit
session plus nonwrapping transaction ID. Session lifetime
belongs to trusted supervisor; volatile restart cannot establish
global uniqueness. Received bytes cannot act as control messages.
One bounded frame in each direction and exact acknowledgement
rather than queue growth. TX success follows definitive trusted
sink outcome, not capture/release; after ambiguous failure do not
guess success, retry, or claim exactly-once external delivery.
No direct MMIO/ETH0 in the functional model.

### M6n2b1 — explicit closed and armed session controls
Use a one-shot administrative offer rather than streaming session
writes: low valid observed after quiesce/reset or consumed offer,
then accept only closed and drained with trusted peer proof.
High-water strictly increases, no increment/wrap, revoke masks
authorization on its own edge while retaining high-water.
Opening evidence is not a substitute for explicit later link-loss
notification. No assumption of non-reuse across power-cycle or
independent reset; enforce it in the external supervisor.

### M6n2b2a — withhold LAST rather than duplicate frame RAM
Forward nonfinal bytes under real peer ready, capture final byte
in one register, then forward final only on matching explicit
commit. Matching malformed precommit input intentional abort,
wrong identity rejected without mutation. After final no rollback.
Preserve actual NIC terminal code independently from host framing/
abort cause; terminal wins concurrent input. Quiesce hides results
and blocks offers but must continue internal drain; no new
session until all live local owners have drained.

### M6n2b2b1 — prove RX-only drain first
Bind existing synchronous RX interfaces without adding packet RAM
or modifying guest register/IRQ semantics. Use actual RX IDLE and
start-ready as local receive drain evidence; leave TX explicitly
disabled until its independent lifecycle can be guarded. Preserve
guest side effects after actual commit; revoke only suppresses old
host messages/results, not already accepted writes or PRX.

### M6n2c1 — one-byte ordered TX bridge, real terminal authority
Use the existing immutable packet snapshot rather than another
packet buffer. Advance the host index only when the returned
byte is consumed. Release and definitive send completion are
different handshakes; consume actual terminal acceptance, not
just ready. Cancel/revoke or ambiguous transport failure may
require explicit local cancellation or coordinated reset; no
invented TX result, retry, or claim that old transmission never
happened. Drain must include actual peer pending ownership.

### M6n2c2a — explicit local abandonment and actual drain

Do not derive guest pending identity from immutable snapshot
visibility. Expose actual lifecycle directly, gate new TXP and
normal completion in optional controlled profile. Closing alone
does not mutate the active packet. Explicit local abort, exact
ticket and closed admission, waits for actual reservation and
lease drain. Report local ABT/TXE without claiming external
packet transmission succeeded or failed on the wire. Do not
discard held guest responses or force lease release. If a
guest response never drains, only separate coordinated recovery
can unblock it; do not pretend progress or reset implicitly.

### M3h5h — real critical-path evidence, not relaxed constraints
Physical reports showed old sector memory lowered to a register
mux, a grant/selection/range path through a DSP multiply, and
a cross-clock system-mode fanout feeding pixel composition.
Use one synchronous sector SRAM port (M3h5g), static one-hot
selection and actual registered validation, local pixel-mode
registers. Keep 50 MHz system clock and 25 MHz pixel clock;
do not mask violations or program an unverified bitstream.

### M6n2c2b — independent terminal offer, real local ownership
When binding the guard to the actual NIC, a priority chain
through snapshot-dependent READ/RELEASE incorrectly introduced
a structural cycle through the peer's accepted terminal mask.
Even mutually exclusive FSM states do not excuse a combinational
netlist feedback loop. Use independent operation equations and
derive acceptance from the actual peer, not snapshot state or
ready alone. Verify the flattened hierarchy and reject a mutation
that reintroduces snapshot-dependent terminal valid. Distinct
trusted administrative cancellation remains independent.

### M3w2 — actual PLL-generated 27 MHz clock and separate fit
Do not use a clock-enable or fractional toggling divider as
a substitute for a real HDMI pixel clock. Cyclone V PLL IP
must be generated and reviewed in Quartus. Keep legacy QSF/SDC
unchanged and target 480p 4:3 video-only first. The HPS clock
interlock revokes and drains, not automatic guest reboot or
independent transport reset on loss. Synchronize stretched lock
loss before host arbitration to avoid asynchronous acceptance
signals. Derive the fitted PLL clock; missing/ambiguous targets
or wrong period/phase/duty cause a constraint error. No blanket
false paths; CDC and PVT follow actual fit. Audio transport
stays simulated until its own 27 MHz N/CTS and physical gates.

### M3w3 — characterize service as a deadline, not average throughput
Separate native acceptance wait from measured accept-to-response delay.
Keep the complete frame and PCM/sprite assertions strict. Classify only
actual pixel count or explicit PCM deadline failures; unrelated faults
remain errors. Periodic jitter/wait correlation is not a worst-case
guarantee. D12/W2 returns all words but misses the pixel deadline.
Next compare optional alignment of Q32 bursts to native 16-word lines
without changing the issued fit candidate until independently measured.

### M5-EXCHANGE1 — common PC folder, one protected guest snapshot

Use the HPS as the owner of the V1.0 SD FAT32 exchange folder and later
an authenticated local network service, instead of implementing host
FAT/ext4 parsing directly on the 16-bit guest in this milestone. Use a
separate immutable verified AtlasFS image, opened read-only, with an
explicit run epoch; never replace the active file or auto-rearm a stale
session. This deliberately trades immediate writable live mount for a
bounded and independently testable transport. Direct guest writeback
requires a distinct transaction/export contract and acceptance tests.

### M5-API1 — compilation target, not CPython or third-party host calls
Use one explicit AtlasOS API version independent of executable-format
version and source-language syntax. A distinct ATX2 magic/version
keeps previous ATX1 binaries and physical ROM profiles unchanged.
Initial API uses stack words and transactionally buffered output,
no raw pointers or MMIO. The first AtlasPython dialect compiles a
narrow static grammar on a modern host, then executes its actual
guest bytecode on AtlasOS. Atlas C and BASIC gain intrinsics to the
same service IDs rather than independent hardware-dependent APIs.

### M5-TEXT1 — text-only monospace constraint
Use true Linux fixed 8×14 Terminus bitmap and yellow/dark blue
CPC-inspired theme, not a resampled or cropped scalable glyph set.
106×34 cells, complete Latin-1 display. Separate dedicated text plane
with frame-coherent double buffering avoids external DDR read load.
Graphics and Writer may later use proportional fonts (FreeSans Regular
initial preferred UI font). Existing selected physical profile not
changed; text-specific ROM and runtime are opt-in.

### M5-TEXT2 — opt-in aperture before changing the board HDMI mux

Keep the canonical board address map and issued fit packages
unchanged. Expose a compile-time-default-disabled CPU text port
on the full logic top, rather than automatically changing video
mode or introducing a new runtime physical DMA access. This
permits native full-guest integration verification with the
actual HPS ordered sector service and text RAM banks, while
deferring the physical pixel PLL, pin assignment and timing
qualification to a separately named candidate.

### M5-TEXT720-FIT — qualify the HDMI clock without external memory

Start with a separately named 38-pin, FPGA-only native text-ROM
candidate instead of combining new PLL, external DDR, HPS and
software in one first fit. Text is entirely local BRAM, so any
first physical display/timing failure cannot be attributed to
DDR service or the network. The existing HPS/Classic packages
stay independent. Let the actual Quartus Altera PLL generator
choose achievable dividers/fractional mode; no fabricated
integer divider or behavioral source in the physical project.
Use strict derived clock checks and retain the board skew
assumption as provisional, not measured. The independent
report audit is a preliminary gate, never programming approval.

### M5-EXCHANGE2 — content-addressed images, no active pointer

Choose an atomic no-replacement hardlink on a private native Linux
filesystem, rather than writing or renaming over a current image.
The PC-facing FAT32 exchange folder is not that catalogue.
Deterministic bytes give deterministic SHA256 filenames; no mutable
"latest" file, no auto-rearm and no new network service. A hash names
content, not the publisher's identity. Existing catalogue objects must
be regular, read-only and byte-identical. Linux-only publisher;
portable snapshot/export remains available to Windows.

### M5-API2 — Atlas BASIC and AtlasPython share a binary contract

Use a distinct line lexer/parser for a bounded word-oriented BASIC
dialect; no line-number or GFA compatibility promise. Source text stays
data. Produce the same ATX2 bytecode as the already accepted AtlasPython
example instead of adding CPU opcodes or native RAM access. First BASIC
compiler is host-side; editor, loops and a native compiler remain later
software milestones, not hardware changes.

### M5-TEXT720-FIT-R2 — targeted path exceptions, not timing suppression

Use real vendor-derived VCO and output-divider names (R1 failed an
ambiguous wildcard). From the actual fitted path details cut only the
four first-stage asynchronous data endpoints and two reset release
chain endpoints, guarded by unique collections, retaining same-domain
and HDMI analysis. Move gating before a common output FF and request
fast output register placement; preserve asynchronous blank assertion.
Do not declare a physical pass until all revised timing, CDC/MTBF,
pin and I/O packing reports have been reviewed.

R2 actual fit demonstrates benefit of registering the whole parallel
HDMI output and focusing exceptions on the verified first-stage CDC
endpoints, rather than reducing the FPGA display clock. All four
timing corners passed. Accept specifically the isolated volatile
JTAG experiment, with physical display observation as a separate
gate; not the HPS full profile or production reliability.

M5-TEXT720-DISPLAY: separate font design acceptance from functional
HDMI acceptance. Real monitor showed the second native frame but
fractionally rescaled text was disliked. Prefer direct native
720p fixed cells (12×21; 106×34) over non-integer glyph scaling.
Font choice from native pixel previews, then dedicated raster tests.

M5-TEXT720-NATIVE-FIT1: choose user-approved Liberation Mono Bold
18px binary raster as Atlas Native Bold, 12×21 native cells.
Retain existing cell count and APIs; separate physical fit
candidate from working scaled R2, carry over actual vendor PLL
and exact output-register/CDC constraint architecture without
changing the prior accepted configuration.

M5-TEXT720-NATIVE-FIT1-ACTUAL: retain the old scaled 854×480
Terminus profile as fallback, user accepted it for a scaled mode.
Prefer direct native 1280×720 text for AtlasOS; physical font
acceptance remains open. Use one fixed HDMI timing when switching
sources; do not reprogram FPGA or switch raw clocks.

M5-MODE720-EXPERIMENTAL: separate source selection from VGA
layout. Prefer fixed 720p sync over dynamic clock reconfiguration
and mode register independent of text bank publication. Unknown
profiles stay inert; do not claim a new mode until actual ack.
The command/status path is opt-in until full DDR/HDMI verification.

M3p-BLITTER854: match logical 854×480 framebuffer, not the
1280×720 physical raster, to avoid mismatched row strides.
Keep all three explicit, tested geometry profiles; the old
bitstreams and default register contract are unchanged.

M3p-NATIVE720-SHARED: retain two complete continuously running
rasters on one common qualified pixel clock; the selector
changes only RGB and acknowledges frame boundary. CPU-only
halt cannot reset outstanding DDR or raster, so abort only
partial text ownership and restore text on safe boundary.
Classic keeps original word layout and requires no DDR.
Native sprites use real rational logical lookahead rather
than approximate x+1; new opt-in geometry changes neither
legacy VGA nor Classic. Physical profile needs separate fit.

M3p-NATIVE720-AV-BOARD: retain the demonstrated standalone native
pixel PLL arrangement, add independent audio PLL rather than
deriving an inaccurate audio clock from 50 MHz by fabric logic.
Reuse the existing stereo configuration sequence following HD
fields; disable packets before programming and enable AVI/NCTS/
audio together only on the last write. Keep audio mute while
configuration is invalid; pixel relock cannot grant memory access.
Add source-synchronous video launch FFs as in the isolated timing
profile, constrain SCLK/LRCLK/I2S from the actual audio PLL as
provisional timing intent. No broad cross-domain exemptions until
actual fitted endpoints and bundle/reset contracts are reviewed.

M7a-NATIVE854-PLAN: place both future GUI surfaces above the
continuously read reset scanout, not overlapping its default base
zero. Require complete back frames and staged API commands;
defer presentation until trusted completion after interpreter
success. Commit ACK is not proof of old reader retirement.
Prior API 1.0 retains exactly the existing SYS service IDs.

M7a2a-NATIVE854-CLIP: use fixed binary contribution tests in pure
Hack code, not expensive repeated addition/division, while keeping
the clip preflight side-effect free. Signed clipping uses opposite-
sign addition only and available-space subtraction for positives.

M7a2b/M7a3/M7b: implement native FILL as trusted machine code,
preserve bank WP and odd edge/neighbor values. Model full-frame
completion separately from physical timing. First PRESENT uses
conservative VBlank retirement and quarantine on unknown front.
Untrusted bytecode only stages typed commands; executor consumes
successful sealed batch before caller publication. Keep new APIs
explicit reference/test-only until safe boot/reload initialization
and actual core executor acceptance are complete.

- CPU-only ROM reload cannot imply VGA ownership. Restore TEXT and
  reset/scratch base zero by coherent acknowledgements and retirement,
  never just zero RAM flags. Prior graphics can still be fetched with
  text selected, so source acknowledgement alone cannot free a surface.
- Opt-in native shell graphics API 1.1 admission: quarantine and
  hardware capability checked at run time; normal ROM bytes unchanged.
  Native shell retains timer IRQ service, strictly conditional on
  exact mask4 and trusted TIMER_ISR vector2; no general ISR assumed.
  VBlank remains masked, separate ACKs preserve unrelated pending bits.
  Host instruction oracle verifies dispatch; dedicated actual RTL
  concurrency/AtlasFS test must pass before release.
- Atlas C 0.1 is a bounded crosscompiler subset using a pinned
  optionally installed C syntax parser rather than pretending
  full C89 or translating arbitrary C into Python. Same ATX2
  emitter and explicit graphics profile; strict unsupported
  syntax errors, no arbitrary header access or execution.

- Graphical text is variable-width transparency, not fixed text cells.
  First implementation uses proven FILL runs; masks prevalidated,
  transparent packed byte neighbors preserved. Proportional metrics
  imported at 14 logical px, FreeSans Regular local preferred;
  keep text font unchanged. Keep separate GPL font software out of
  MIT repository, locally source/generate from licensed font.
- Desktop first milestone is actual guest rendering and a guarded
  DESKTOP/Esc entry/return, not fabricated clickable menu actions.
  Use actual 854 logical pixels scaled to native 720p, exact
  observer reference and complete-frame comparison. Preserve
  validated normal graphics ROM as a distinct build profile.
- Esc140 on the protected exchange is an explicit bounded key; do
  not admit arbitrary special codes or bypass session/epoch checks.
  Use shared logical 854×480 desktop geometry for mouse hit tests,
  not 1280×720 HDMI physical positions or legacy 512×256 clamp.
  Trigger no actions for uncertain sample or drag-out.

### Native monitor phase 1

Use an opt-in single-word translator rather than a host RPC or native
code execution. It teaches the exact Hack bit fields and has no new
addressable hardware. Accept canonical mnemonics and reject undefined
encodings; stage program editing, symbols and file export separately.
Inherited text console uses the bounded output queue and ordinary
keyboard scheduler. ROM budget is checked in the combined profile.

### Native monitor phase 2

Use a fixed 128-word private staging buffer to avoid unbounded RAM
allocation or code execution. Only canonical translated words append;
LIST takes a zero-based bounded index, never a memory address.
Clear resets the valid count and does not overwrite unrelated RAM.
A file format and loader remain separate reviewed contracts.

### Monitor phase 3: labels and export

Use a separate optional named-label profile to preserve the exact
previous monitor ROM. A fixed 16-slot table and per-word fixup tags
make forward references possible without arbitrary pointers or heap.
Bounded restricted name grammar; reserved classic names cannot be
redefined. The browser export copies fully resolved native words as
standard .hack ASCII only on explicit user action. Reject unresolved,
out-of-range and noncanonical words. No execution or writeable
AtlasFS claim. Combined ROM is still below 32K, but further library
features need budget measurement.

### Exchange profile

Keep PC-side bounded .hack validation separate from native
PUTHEX validation. Import only into an explicitly empty monitor
buffer rather than discarding unsaved work. Queue native commands,
confirm each result and stop safely on failure or cancellation;
never poke guest program RAM from JavaScript. The same standard
ASCII .hack format can round-trip through the offline browser.
This is not a new physical storage protocol.

### SDK 0.2 and first Jack client

Extend host language front ends rather than growing the base OS
ROM. Structured, bounded control uses existing ATX2 branch
opcodes with checked fixups. Require top-level variable
initialization/declarations and terminal return, exclude arbitrary
host calls and nested returns. For explicit unsigned C comparisons
flip bit 15 before signed LT; preserve documented modular words.
Format decimal digits using existing bounded arithmetic and
transactional SYS4, reserving three interpreter-local slots.
Keep first Jack-to-ATX2 subset distinct from full Jack-to-VM
compiler. Make SDK packages deterministic and reproduce the
same guest binaries on all three original languages; Jack uses
its canonical syntax, with equivalent behavior.

- Native-pointer first fit is an evidence-only milestone. Reuse the
  existing HPS audit and require distinct PLLs, same-report DDR PVT
  margins and exact Qsys custom source receipt. Never infer board
  programming permission from parser PASS; manually review fitted
  sources and timing/CDC/initialization/ignored assignments first.

- NE2000 view binding is opt-in; retain direct typed word profile at
  default. Keep passive RX/descriptor view release distinct from
  actual RX ACK, TX release and TX completion. In view mode consume
  actual TX byte only with lane-2 accepted RELEASE. Include every
  output view drain in the actual session guard. Defer physical
  CDC/HPS register/board mapping.

- Begin NE2000 host envelope with one synchronous registered
  transaction slot, immutable complete identity and selected peer
  response. Preserve command verdict as a separate passive keyed
  lookup, never implicit ACK. Mismatched peer identity faults
  until revocation; do not replay lost replies after session loss.
  Compare physical throughput only after actual binding.

- Bind the envelope in a dedicated wrapper, not in the default
  direct NIC profile; force views and optional external drain.
  Preserve legacy tests with external drain zero (ignored by
  default). Keep actual accepted session-open as sole epoch
  authority. A lost accepted TX-byte reply never proves TX
  completion; wait for real pending ticket and trusted abort.

- Choose one coherent bundled-data CDC request/reply slot before
  physical mapping; hold launch banks until full round trip.
  Synchronize control toggles, not individual payload bits.
  Coordinate reset across both clocks; inhibit host admission
  for normal drain, never infer global drain from destination
  alone. Actual NIC loss handling and peer reset proof remain
  separate trusted protocol; lost verdicts are ambiguous.

- Bind full-width ordinary envelope through actual CDC profile,
  retaining default legacy direct and synchronous profiles.
  Use NIC-domain four-phase run/ack protocol rather than an
  independently synchronized destination idle hint. Host ACK
  stays high until stop gate closes and final reply retires.
  Explicit transport-reset loss revokes actual NIC session
  but does not reset real packet ownership. Require fresh
  low/high peer confirmation and new session, not a stale
  level or held old open. Keep administration NIC-domain
  local until separately designed and verified.

- Register the NIC-domain run-control launch rather than sending
  a combinational state decode. Constrain eventual six exact
  first-stage paths only; never cut full clock groups or
  bundled data. Candidate max/min and skew budgets derive
  from real destination clock, with independent routed-delay
  inequality and TimeQuest endpoint coverage mandatory.

M6n2d6a: keep administrative transport independent of ordinary
packet loss/reset, and distinguish admission verdict from a
current drain proof. Monotonic IDs reject already accepted
requests, invalidation epochs reject stale queued commands,
and epoch overflow locks out rather than wrapping. Registered
revoke/reset avoids feedback through actual active/drained;
true peer reset is an external trusted input, not inferred.

M6n2d6b: isolate all raw privileged controls inside the optional
supervised wrapper. The actual NIC provides acceptance, drain,
pending ticket, session and ready instead of synthesizing
predictive values in the wrapper. Distinguish the immutable
administrative reply from live epoch/status even across loss.
Only coordinated system reset clears both independent owners.

M6n2d6c1: use the proven one-slot bundled mailbox separately
for trusted administrative traffic, only coordinated full
system reset; gate both request handshake directions through
the required post-loss rearm edge. A queued stale request
returns an actual keyed STALE verdict rather than disappearing.
Already accepted response is immutable and can cross during
loss. Discovery uses zero epoch/ID STATUS; admin ID allocation
must remain monotonic for coordinated lifetime.

M6n2d6c2: bind admin CDC and actual supervisor without raw
admin bypass; separate trusted admin source and ordinary
host clocks. Use explicit epoch discovery and immutable
keyed responses, not unsynchronized NIC status. Preserve
packet and admin ownership semantics across ordinary loss.

M6n2d6d: distinguish 971 functional crossings from intentional
ordinary reset fanout (ten generic sequential-input sink
entries, shared EN/ARST counted once). Prove reset_q/loss
cannot bypass the reset net and admin reset remains separate.
No broad clock or reset cut; preflight exact endpoints/clock
identity and all six reset release chains. Physical reset
pulse, recovery/removal and mask timing remain review gates.

M5-APP2a/b: isolate ATX3 from shipped ATX1/2 and combined ROM.
Verify whole input before authorized executable copy, use
explicit trusted serialized caller and bounded bank staging.
Preserve old published state on any event fault. Avoid fake
UI success: only empty frame seal/yield accepted until typed
UI implemented; unsupported services return dedicated fault.

AtlasOS desktop common controls (windows/dialogs/menus/buttons/
scrollbars/text fields, focus and rendering) are ROM-resident
shared services, not bundled implementations per application.
All language clients target the same bytecode/OS service ABI;
same-bytecode performance can be measured, not inferred for
interpreted source. Preserve existing functionality while
reviewing 32K ROM usage and compact resident data/routines.

M5-APP2c: shared typed UI data fully implemented in isolated native
loader/event interpreter; no per-app renderer. Frame and memory
switch through same selector. Measure exact ROM spans before
integrating; new 2,101 words plus old 31,251 exceed 32K by 584
before further UI/launcher code. Compact common routines and
resident data; reconcile isolated RAM ownership with existing OS.

Choose Atlas BASIC as first documented high-level app dialect.
Keep existing batch ATX2 distinct from new opt-in APP ATX3.
Compiler provides checked array bounds, shared formatter and
common TEXT/GUI event model, not app-specific widget renderer.
Configurable language syntax/indent setup is declarative JSON;
host preview explicitly separate from future native IDE.

M5-APP2d1 preserve exact default combined ROM. Opt-in compact
cursor data setup reduces repeated literal code with common
readback loop; retain each write, read and fail/restore
semantics. No feature or board gate removed.

M5-APP2d2: preserve legacy ROM default, retain exact rendering,
ordered publication, and failure handling in optional scene/shell
compact profiles. M5-APP3a: use real bank window and paired
immutable committed state/frame instead of overlapping shell RAM;
do not expose new native app profile to board until integrated.

M5-APP3b uses existing native text plane and fixed-width cells
instead of another framebuffer or new hardware. Native GUI and
console lifecycle need separate integration and tests.

M5-APP3c uses a reserved bank for saved console rather than
overlapping local RAM; route TEXT-only and BOTH apps into
TEXT first. GUI-only native launch will follow separate tests.

M5-APP3d: font masks are a checked resource, not duplicated
widget code or untrusted native pointers. All widget layout,
input routing and geometry stay ROM-resident. Choose deterministic
whole-glyph clip and full backframe redraw first; optimize after
correctness and real hardware performance measurements. No new
RTL/MMIO needed for the logical GUI candidate.

M6n: separate protected ordinary/admin ingress ports; do not make
reading a mailbox consume it. Exact ACK after full coherent readout
keeps actual drain semantics valid across service loss, ordinary
STOP and replacement. Do not equate transport loss with external
Ethernet side-effect cancellation. Use trusted greater accepted
session for local recovery; no auto-replay. Keep physical base
addresses unassigned until authorization, CDC and measured service
latency are validated. MMIO multiword exchange needs explicit
RX final-byte/COMMIT idle-budget analysis.

M8-NATIVE2: build and match all structured control records before
execution, bound reached lines, preserve private output until success.
Separate published status outside staging; no host eval/compile
for BASIC source. Keep app compiler distinct. Reuse exclusive
foreground RAM and compact static ROM initialization to fit native
GUI + numeric BASIC in one profile rather than remove widgets or
expand physical CPU. Compact banner must not overwrite application
RAM even on failed verification.

- SDK0.10: compact exact foreground tails (static unconditional jump,
  first A-load, no internal label/jump) rather than remove native
  features or extend hardware ROM prematurely. Explicit opt-in and
  independent baseline unaffected.
- Native FOR uses matched source records for frozen bounds/steps;
  signed range/overflow checked before updating control variable.
  Native PRINT literal stores validated immutable source descriptors
  with output tags rather than copying strings, retaining atomic output.
  Dynamic strings and on-target APP compilation remain separate.

- Writer shares native bounded editor state/commands and uses a
  separate exact program identity. Plain text does not invoke
  programming indentation/lexing. First printing stage is explicit
  offline A4 copy from verified source and active AFN1, without
  a network or physical printer operation; no claim of full
  paginated WYSIWYG. Preserve distinct future rich document format.

- SDK0.11 flat ROM only 40 free words. Prefer separate fixed common
  region and upper instruction pages to widening the 15-bit PC or
  executing arbitrary RAM. Preserve old complete flat image; opt-in
  partition not a release. Exact held sequential write/readback
  before publishing, common-only selector and IRQ vectors; no
  dynamic instruction execution from untrusted data.
- Split existing exact source at BASIC/SETUP service boundaries
  and check all cross-page direct symbolic branches; use checked
  common gates that restore D. Explicit scratch, not an implicit
  assembler variable; reject cross-page near symbols; arbitrary
  indirect jumps remain trusted code requiring review.

SDK0.12: continue only in the opt-in banked emulator preview until
physical top/loader/timing qualification. ATLAS.CONF names a default
image, not an arbitrary host path; auto mount is an explicit boot
adapter policy and never bypasses mount/font validation. Writer Sans,
Mono and Serif use GNU FreeFont AFN1 resources, with persistent per-user
WRITER.CONF deferred. Retain the native shell as the sole author of the
eight-entry history; desktop launcher reuses the established app API.

M10-ROMBANK3: recover common capacity by moving the whole monitor
as a coherent overlay rather than splitting callbacks or deleting
functionality. Preserve SDK0.12 binary; new partition opt-in only.

SDK0.13 native DIM uses the same element-count convention as existing
App BASIC, not an inclusive last index. Up to 32 elements per each
A..Z and dynamic numeric count evaluated at runtime. String assignment
copies immutable source descriptors; dynamic allocation/concatenation
and native APP syntax remain explicit future work. Direct test uses
a second functional Hack+ guest and independent one-file image rather
than overwriting original editor state or pretending to run source on
the target while an active app owns its workspace.

M10-ROMBANK4: integrate the existing instruction store into the real
CPU top behind default-off parameter, keep legacy loader hierarchy for
non-overlay builds. Logical loader ports and selector fixture remain
unbound to board/Avalon. Runtime illegal selector and noncommon IRQ
latch a halt; explicit host-held recovery only. No pin or timing waiver.

M10-ROMBANK5: choose a 64-round iterative SHA-256 block compressor over
hashing only the host's intended bytes. Compute from captured, successful
RTL memory readback; retain independent host hash and immutable external
pin. Separate COMMIT from explicitly acknowledged RUN. Volatile epoch and
sequence enforce in-session order, not anti-replay across cold reset;
a fresh trusted external lease and flushed outer transport are required.
No physical HPS address, CDC or new board profile inferred. Default QSF
excludes these standalone logical modules until separate qualification.

M10-ROMBANK6: choose a separate relative ATB1 32-bit bridge instead
of expanding the legacy HPS mailbox undisclosed. Require all twelve
request staging fields and identity-paired explicit ACK, including
RUN. Preserve existing flat board; actual bus allocation, ordering
and CDC/lease supervisor require separate review. Host backend is
abstract; only offline co-simulation supplied.

SDK0.14: choose immutable decoded-character slices over mutable heap
strings. LEFT$/RIGHT$/MID$ reference original validated slices; strict
one-based MID and exact bounds, zero-length permitted, status 10 on
out-of-range or ASC empty. Numeric expressions reused; no implicit
clipping, nested string expression or INPUT claimed. Separate PC-only
SDK14 profile; original SDK11/SDK13 reproduction unchanged.

SDK0.15 choose native IF/WHILE string relations (simple literal/variable)
instead of only a nonstandard STRCMP function. Case-sensitive ASCII,
strict type boundaries and no bare string truth value; unsupported
mixed/nested expressions error2. Use original decoded source spans,
no heap or mutable string state. Separate PC profile, SDK14 reproducible.

SDK0.16: cooperative INPUT rather than a host interpreter or a blocking
guest busy-loop. Prompt and echo are explicitly nontransactional,
whereas PRINT keeps the prior commit-on-success semantics. Native
decimal parser accepts only a bounded signed scalar; bad input
re-prompts, Esc cancels and records source line. A visible native text
commit precedes key acceptance. Same guest semantics in direct editor
TEXT and GUI; host forwards keys only, never evaluates numeric source.

SDK0.17: explicit literal INPUT "label";A instead of making ordinary
PRINT immediate. Keeps transactional output/error semantics, avoids
dynamic allocation, enables useful interactive calculator prompts.

SDK0.18: signed truncating remainder MOD with mandatory
horizontal separators; same precedence as * and /. Reuse
native divider, preserve zero-divisor transaction semantics.
PC APP compiler remains separate.

SDK0.19: bounded append-only immutable text INPUT arena rather
than overwriting variable slots. Preserve aliases/slices and
transactional PRINT snapshots; explicit capacity6 before mutation,
reset per run. Distinct source/arena range checks, no GC or host eval.

SDK0.20 VAL deliberately accepts only a scalar string variable,
signed decimal integer and optional surrounding spaces. Strict
conversion uses existing native errors, not partial parsing or
host floating point. Keeps immutable descriptors and old ROM profile.

STR$ uses signed decimal without leading zero, plus or whitespace,
reuse bounded immutable input arena, no in-place modification of
published data. Separate STRCAP fixture preserves earlier SDK.

SDK0.22 concatenation restricted to literal/scalar typed
operands, explicit intermediate variables for functions.
16 descriptors reuse exclusive input buffer. Expand raw bound
to212 for slice/compare while preserving individual span checks.

M10-ROMBANK7 reuse verified bundled-data CDC for individual relative
bus accesses, not unsynchronized multiword status. Reset-qualified
host armed/fault levels; fresh idle and fresh trusted low-before-high
grant; spent lease requires coordinated reset. Host bus must abort
upstream transaction on reset. Never claim clock-ratio simulation is STA.

Move complete numeric expression module to common after
monitor extraction; no bank-selector change on common execution
and same page1 continuation. CHR$ restricted to printable ASCII
32–126; quote pair encoded and control characters rejected.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

## M10-ROMBANK8 — avoid another pipelined bridge

Choose a separate LW slave immediately outside the earlier
`mm_bridge_0` range, instead of reusing its pipelined command
path. This leaves existing peripherals unchanged and avoids an
unnecessary buffer before ATB1. Vendor-generated conversion
can still contain buffering; actual complete-transfer semantics
must be tested. Retain the distinct external trusted device-clock
lease and fail closed on missing source/generated evidence.

SDK0.25 APP strings choose checked fixed-capacity mutable storage
over an unconstrained dynamic heap or new native widget service.
This enables useful shared text entry and exact Python/JS
crosscompiler parity while preserving the original native VM and
transaction semantics. App assignment copies values; self-append
and bounded LEFT$ avoid temporary aliasing. Broader string
expressions and string arrays remain later separate work.

SDK0.26 keeps native error codes distinct from source-compiler
diagnostics and normal APP closure. The preview does not attempt
to invent a line traceback from the native VM status.

SDK0.27 uses strict RIGHT$/MID$ semantics with one-based MID
position, keeping legacy LEFT$ clamp unchanged. Bare RIGHT$/MID$
variables remain legal; new calls require an opening parenthesis.
No implicit heap, general expression or additional native service.

SDK0.28 APP VAL validates complete signed decimals, optional
outer spaces and sign; invalid syntax/range maps to APP_MEMORY
rather than silently converting to zero. STR$ is canonical signed
format; ordinary arithmetic remains modulo 65536.

SDK0.29 conditions compare ASCII case-sensitively, with shorter
equal prefixes before longer ones, not locale sorting or implicit
numeric conversion. General string expressions remain separate.

SDK0.30 allows exactly two whole-string/literal operands for
new general concatenation; old self-appends with CHR$/STR$
are retained. Alias-safe copying avoids additional heap/RAM.

SDK0.31 APP MOD is signed truncated remainder, not always-positive
modulus. It is contextual to preserve legacy identifiers named MOD.
The quotient-only emitted routine is unchanged.

M6n2d10a: an uncertain submit is never replayed, and retired idle
history alone cannot prove a new submission. Uncertain ACK is
not repeated; only exact retired history under the same continuous
exclusive lease is local retirement evidence, not Ethernet success.

M6n2d10b/c/d: command transport acceptance is distinct from actual
NIC terminal; view identity/bounds validated before consuming. No
singular command retry, only passive result/acquisition polls on known
refusal. One serialized frame service, fixed private buffer. TX hands
out immutable snapshot but calls no sink; a separate trusted provider
must independently fence external effect and report exact definitive
outcome. Uncertain TX faults, no fabricated completion.
M6n2d11a offline loopback consumes accepted queue ownership exactly
once; TRANSFERRED means queue-to-RX only, not guest or wire delivery.

M6n2d11b/c: consistency tags never confer authentication. Separate
h_clk boot identity avoids raw admin-domain crossing. Observed
revoke requires fresh grant; pre-word loss is known refusal, post-
word loss uncertain even after provider OK, no stale read publication.
Actual accepted envelope survives service replacement; explicit
fresh owner may reconcile exact held state, never replay.

M6n2d12a: keep ordinary lease high-water in retained FPGA logic,
not a killable user process. No implicit allocation or wrap; source
session change/withdrawal and coherent fence close admission instantly.
Boot uniqueness, actual accepted-session source, external authority
and physical CDC remain separate proofs.

M6n2d12b: bind a coherent source snapshot instead of torn live
identity words; release returns final status and invalidated snapshots
never publish an identity. Treat observer transport ambiguity sticky,
never guess/retry release. Keep default source timeout: fully guarded
per-word view path exhausted 16,384-clock test budget before first RX
byte, actual code10 safe terminal. Optimize transport rather than
pretending per-word software observation qualifies line rate.

M6n2d12c: use held coherent status for one lease, not an unchecked
cached grant. Actual diagnostic max idle 98,738 -> 15,589 clocks,
existing 16,384-clock fixture passes, default 4,096 still not
qualified. Do not raise production deadlines; bulk path remains needed.

M6n2d13a separate pre-effect block upload before actual NIC ownership.
Contiguous canonical words and immutable seal, both source and reader
exact tags; a fenced local snapshot may be discarded, but no claim
about a later already accepted NIC descriptor is made.

M6n2d13b: use existing RX-only host guard rather than creating a
second NIC owner. Borrow one immutable stage exclusively and prove
matching sealed length before any BEGIN. Retire only on exact actual
terminal ACK, then discard stage. Local error visibly distinct.
Fence can discard pre-effect stage but never retract real accepted
writer. Keep deadlines/default physical profiles unchanged.

M6n2d13c: reuse the existing combined guard/arbiter through an opt-in
parameter, not an additional NIC. TX ordinary data/reader exact
tags separately checked; local admin cancellation remains trusted
and distinct. Keep RX-only default, existing 4096 source-idle and
full-duplex 8192 claim budgets (not a relaxed production deadline),
all physical profiles untouched.

M6n2d13d: collect up to four actual guard bytes into one held
word rather than duplicate immutable 1514-byte TX snapshot. Only
exact reader may consume; explicit RELEASE and COMPLETE actual
edge accepted. A revoked private word can disappear, the real TX
ticket cannot. Use registered progress evidence for outgoing guard
offers rather than combinational snapshot visibility (feedback
detected in flattened synthesis). All default physical profiles
and deadlines unchanged.

M6n2d14a reuse existing one-owner bundled mailbox, never sample
raw remote authority. Exact coherent local source/destination
authority supplied by trusted management; status reports historic
actual pre-effect acceptance, not current remote permission.
Loss while outstanding quarantines old source grant, no silent
retry. Four-phase stop/drain needed before actual launch.

M6n2d14b: actual local launch only after completed four-phase stage
transport stop/drain plus matching recorded healthy source grant.
Destination empty alone is insufficient; capture exact grant
with falling ack, not live raw source signals. Startup independent
idle proof, fresh peer confirmation, retain actual old owners on
transport reset. No physical alias/clock/pin assumptions.

M6n2d14c: separate one-owner launch/terminal mailbox rather than
reusing staging lane after its mandatory stop. Actual launch
acceptance retained; actual terminal ACK only exact matching
frame. A later revocation cannot rewrite a genuinely observed
historical result. Unknown accepted outcome is distinct from
no acceptance, never implicitly retry or reset NIC ownership.

M6n2d14d: require independent stage and operation run/stop/drain
plus actual owners; raw peer proof must not be masked into a
synthetic low during transport drain. A true old terminal may be
read while session inactive; new open waits raw reply discharge
or authorized coordinated loss, never implicit replay. Existing
default local/physical profiles unchanged.

M6n2d14e: independent TX lane reuses one-owner CDC mailbox,
rather than allowing raw snapshot reads or overloading RX
stage/launch. Query only observes, READ requires real exact
word take, RELEASE/COMPLETE require actual accepting edge.
A lost data observation is not a replay permission; status3
and sticky source quarantine. Preserve historical accepted
terminal operations, never fabricate PTX/TXE. Common transport
reset is not actual NIC reset; old ticket explicit drain.

M6n2d14f: compose existing remote RX and isolated TX modules,
not a second NIC. New TX-independent four-phase lifecycle
tracks startup idle and actual transport discharge; a formerly
accepted held historical reply blocks real fresh session until
drained. Extra proof optional in dual-RX wrapper and applied
after true raw peer tracking, never mask high peer confirmation
into false fresh low. Common transport reset never retires
actual RX/TX owners. No external pin, address or clock assumptions.

M6n2d15a: use a distinct privileged prepare/echo/commit
handshake, not ordinary data commands or raw remote tags.
A plausible corrupted captured tuple must also be rejected
by exact returned echo before commit. Burn observed attempt
even if canceled to preclude replay; destination independently
retains high-water; transport reset is not boot reset. Require
true local quiescence and raw fresh peer proof. Separate
historical reader from request admission. Local fences immediate
in their own domains; remote notification explicitly synchronized.

M6n2d15b: do not expose allocator's raw tags at NIC clock, and
do not collapse request admission into old-reader authorization.
Gate both valid and ready, leave history visible only for exact
old reader. Use real aggregate owner/transport drain as grant
quiescence, not a local idle approximation. Distinct raw peer
confirmations for grant and actual NIC session. No address or
hardware integration change.

M11a: start C as a bounded C89-inspired PC crosscompiler while
M10 physical acceptance remains open. Preserve ATX2 prior
program bytes and shared OS service numbers. New C comparison
values are 0/1, not the internal FFFF/0 branch representation;
short circuit still validates both source operands. No arbitrary
pointer or host file features. Maintain a separate C beginner
volume and clearly identify limits and PC vs guest execution.

M6n2d15c: resolve both authorized-NIC child timing plans and validate
the whole role inventory before making the first exception call.
Retain standalone compatibility entry points. No wildcard fallback
for absent/aliased registers, no blanket clock-group/reset cuts,
and no rollback claim if a vendor command fails after application
begins. A failed STA session must be discarded and restarted.

DOS1b: reuse the validated actual parser instead of inventing metadata
from a nine-word name cache or changing its stride. Owner-bound match
must be re-proven by exact directory order/name and metadata fingerprint;
status written last, errors revoke all handles. CRC fingerprint covers
only five variable metadata words per slot because all others are
checked exactly by the parser and cache comparison. Retain full-sector
comparison profile for measured evidence. CRC is not authentication;
immutable media lease and real protected metadata snapshot remain gates.

M6n2d15d: keep ordinary C host provider typed and separate from
supervisor grant/peer controls. Read/validate actual held response
before ready; exact authority again after each accepted/observed/
consumed edge. TX handoff one-copy-only with reserved completion
step; uncertain outcome never completes. Use explicit Linux
durable monotonic ledger candidate for cold lifetime provisioning,
not random or reused values. Require trusted board-specific
non-rollback storage; no file-based anti-rollback claim.

DOS1c: use a mount-private full 4,096-word candidate bank rather
than repeated directory scans or enlarging DIR name-cache stride.
16 words/record permit exact name duplication plus lease/index
CRC and five metadata words, simple shift-by-four indexing.
Readback after stage writes and WP snapshot reads; actual
canonical parser remains source of validation. CRC is not
authentication; trusted immutable-media lease and exclusive
CPU/DMA/HPS ownership remain separate requirements. Reviewed
RAM/overlay placement is candidate only, no ABI freeze here.

DOS1d1 uses fixed common parser-hook continuations rather than a
caller-provided return address. Legacy lookup revokes the private
snapshot instead of silently reusing or restaging after refreshing
its name cache. On absent/changed fixture lease, private stage is
unavailable while ordinary parser checks/states remain authoritative.
Cold bootstrap never provisions a fixture lease. Only exact checked
return-site PC is added to the test runtime selector guard; original
scratch and IRQ write restrictions stay unchanged.

DOS1d2 fixed QUERY is fixture-only. App data cannot assert ownership
or teardown; production supervisor binding and reset lifetimes remain
future. No query-supplied mount/unmount. Reader reuses verified
DOS1a iterator and DOS1c protected record path, but outputs only
private fields, never legacy raw status/extent. Revalidate exact
header, staged count, cache, nonzero retained lease and bounds
through final status publication. Keep high-water over remount/
revocation, reset only at disarmed cold boot. Benchmark same linked
legacy parser separately from stronger isolated predecessor.

M11c: no additional hardware division unit or incompatible ATX2
opcode. Define truncation toward zero, remainder sign of dividend,
mixed unsigned and modular wrap in compiler. Explicit runtime
zero-divisor failure through the existing stack-fault path; 65 DROP
attempts maximum, normal budget applies first. No partial output
or arbitrary quotient. Dedicated source-level runtime exception
diagnostics may be specified later with an ABI review.

DOS1d3a: verify the entire <=4096-byte file before allocating an
accessible file slot. Reuse verified native parser semantics and
real sector HAL; keep staging outside the legacy file buffer.
Only fixed word index/valid-byte response, no raw pointer. On lost
lease drain existing HAL ownership before rejecting; external bus
fault stops before publishing. sum16 is not an authenticity proof.
Trusted supplier, exclusive sector ownership and retained bank
protection are prerequisites not yet established in production.

DOS1d3b: use one-use matching STEP proof rather than accept raw
extent/name supplied by an app. Re-read same protected metadata
record and compare exact previous match. Distinct FILE event and
result; don't expose physical pointer. During active file scan,
defer ordinary FS_STEP (preserve command) and reject queries;
drain actual HAL before revoking on queued legacy command or
lease loss. Forced parser/stale bank-busy gate fail-stops. Fixture
supervisor is not yet a productive kernel scheduler or authority.

M11d: choose bounded explicit local-slot dispatch instead of exposing
indirect guest-memory operations. All unmatched word indices fault
through existing ATX_STACK, and budget/stack limits still apply.
Source/compiled fixtures remain on the embedded C06 image by default,
following the C05 R2 startup correction.

GFX1a: use exact used descriptor words rather than a collision-prone
hash. Do not conflate two frame banks with two pixel surfaces or
give the existing presentation token to an unrendered back buffer.
Any unknown presentation provenance forces full redraw.

GFX1b: only authorized acknowledged-front provenance lets a matching
descriptor bypass the renderer. Recheck VGA/BLIT/context after bank
reads; retain existing visible plane without a PRESENT or ready token.
Narrow existing flat unpatched profile: IRQ-active, editor/Writer
patched and unknown render contexts are not approved by this candidate.

GFX1c: exclude all resident Editor/Writer and TEXTVIEW render paths
until their non-descriptor dependencies are independently bound.
Allow only existing common timer IRQ configuration, reject ambiguous
overlay restore by fail-stop. The generic path yields measurable
improvement without changing public SDK, app format or hardware.

M11e: choose acyclic static inline expansion before a real CALL/RET
ABI. Pass typed word arguments by value, evaluate left-to-right,
and prohibit recursion, global variables, early returns and ambiguous
name shadowing. Separate per-site slots avoid accidental aliasing;
conservative code/slot growth deliberately rejects larger examples.

M6n2d15e: build explicit source-only host archive before physical
deployment. Use static ARMv7 Cortex-A9 hard-float binaries for
offline tests, validate actual ELF and member inventory, and never
equate QEMU syscall execution with verified board kernel, peer
proof, monotonic storage or physical HPS capability.

GFX1d: shared ROM performance is evaluated by actual system clocks
under identical input/output, not instruction count alone. Track
retirements, retired memory intents, real requests, bank stall,
IRQ and Blitter busy/present where relevant. Keep hot movement
common while freeing 475 common words by moving cold init; accept
measured cold overhead without claiming speedup. At 50 MHz/60 Hz
theoretical budget ≈833333 clocks per frame, not physical measurement.

GFX1e: admit only plain Writer view mode to exact-frame reuse
after actual renderer dependency proof, not filename trust or
unqualified TEXTVIEW. Keep common renderer and font bank ownership.
Measure functional complete-event and logical RTL guard separately;
report changed-frame overhead instead of implying a universal
speedup. Next use same discipline for real partial redraw.

DOS1e: local owner derives from actual validated loader and
native key-wait lifecycle, not application arguments.
Exhaustion denies access, cold reset disarms lease. Do not clear
live stage or pretend underlying transport retired when owner
cancellation cannot drain; explicit fail-stop, no physical
recovery claim. Measure real logical gate clocks independently
of model/host media delivery.

M11f: preserve ATX2 and emit one explicit per-inline-site return join,
rather than adding another HALT or a speculative CALL/RET ABI.
Require a value on every syntactic fall-through path, conservative
for loops. Keep previous valid source binaries identical. Measure
equal-input/equal-output source forms in an identified test domain;
do not infer physical performance from no-hold CPU fixture clocks.

DOS1f0: deduplicate fixed sparse common zero-store sequences instead
of introducing an indirect pointer loop or new overlay switch.
The checked owner FAIL continuation no longer repeats those
idempotent stores. Shared normal/fatal dispatch uses preserved D,
does not change guest RAM layout. Accept +6 normal and +10 fatal
fixture clocks for 206 common words; global FAIL saves 206 clocks,
pending fail-stops unchanged. Exact paired state/cycles required,
not a blanket speed or physical timing claim.

HPS-PERF1: measure the real -O2 Cortex-A9 C baseline first.
Word-chunk C removes most redundant operations, explicit bounded
one-to-three-word C slices remove the loop as well. Choose the
smaller/faster portable final C, not a gratuitous handwritten
assembly/NEON dependency. No new or speculative MMIO operations.
Pinned QEMU guest trace-unit maximum per identical input is
a regression gate, not a physical CPU cycle measure. Actual
board benchmark and bus timing remain separate.

M10-ROMBANK9a: extend the existing isolated overlay using an
explicit 8-page profile, rather than enlarging the Hack PC or
creating an executable data-RAM window. Default 4-page widths
and behavior remain exact; address and terminal counter widths
increase together. Keep the 8-page format/loader and physical
integration separate until each is verified. Capacity alone does
not establish M10K placement or fit.

M10-ROMBANK9b: explicit opt-in profile 8 and versioned ATLAS-IR2
rather than silently upgrading ATLAS-IR1. Trust caller's chosen
profile, reconstruct exact canonical image and manifest, refuse
cross-profile before logical transport. Preserve all old file
bytes, default link results, CPU addresses and gate ABI. No
manifest authenticity/physical-readiness claim.

M10-ROMBANK9c: keep existing ATO1 behavior and capability
unchanged; ATO2 explicit separate elaboration rather than
overloading its narrow wire types. All address/count paths
and SHA length extend together; held/verified/run and lease
failure ordering preserved. Pin exact logical fixture cycles
instead of implying measured physical performance.

M10-ROMBANK9d: require explicit profile selection, canonical image
verification and pinned SHA before reading status. No capability
negotiation or fallback, no profile inference even for equal-length
IR1/IR2 images. Do not overload the legacy test/physical adapter.

DOS1f1: keep host content identity distinct from guest owner
and native parser snapshot. Never derive immutable media
authority from guest-supplied generation. Source-only private
provider and actual sector source first; no public read/write
syscall or physical device permission from emulator testing.

GFX2a: favor independent per-surface caret-underlay receipts over
full front-to-back copy. Same scene is proved by exact bytes/font,
not hash alone, and current visible receipt cannot certify the
inactive buffer. Restore glyph bits rather than painting white.
A known target may use present-only; failure falls back or
quarantines. No new public service or physical capability.

ERR1: do not overload a raw result number globally; bind domain,
producer and phase, and use stable short code with honest cause,
recovery and data validity. Unknown/ambiguous cannot imply success.
Keep formatter paths cold, short native error and optional detailed
catalogue; no arbitrary guest text or credentials in developer trace.
635 page1 words accepted for the opt-in BASIC pilot; no added
successful event work and recorded full-error output cost.

DOS1f2 chooses explicit one-use authorized remount of the same
verified immutable private byte copy instead of asynchronous
pause/re-hash mid-mount. Ordinary pin receipt is still invalidated
on new generation. A fresh host evidence receipt needs actual
complete directory and completed native MOUNT; LOOKUP suspends
it until exact full revalidation and result. No digest-only or
guest-value native grant; file checksum and padding remain separate.

GFX2b: amortize bank selection/preflight over a bounded two-pixel strip
rather than the single-word helper. Capture actual underlay before paint,
preserve neighbor bytes, verify saved selector+WP before success, pending
on bus fail-stop. Accept 416 isolated words versus 199 for lower repair
cost; no production linkage or scope expansion to arbitrary rectangles.

M11g: keep existing per-call inline expansion by default for runtime
speed; expose opt-in shared function bodies to reduce static code and
local frame duplication. Paired RTL profiles quantify slower execution
with smaller binaries, not a general speed improvement. A statically
enumerated return-site dispatcher avoids arbitrary return addresses/
new VM opcodes while recursion remains expressly unsupported.

HDL-NAME1: use nonreserved instance names and atomically adapt all exact
Quartus/Tcl and flattened Yosys hierarchy references, never broaden
wildcards or relax timing exceptions as a workaround for a missing name.
Paired before/after Icarus and structural evidence fixes the renamed
hierarchy while preserving existing behavior.

ROMBANK9e: distinct ATB2 signature and explicit ATO2 gate rather than
overloading ATB1's packed 16-bit address/word and count. Preserve both
protocols; add thirteenth mandatory word field and separate 17-bit
count reads. Same-clock logical proof first, independent protected
CDC/client and physical HPS integration later.

DOS1f3: never conflate completed staging with authorization. A host
receipt and native pending state are evidence only; actual checked
publication is a separate step. Keep legacy default mount and lookup
cycles exactly as before; document the opt-in cold-stage cost.

ROMBANK9f: deliberately separate ATB2 client from ATB1; require
two bracketed complete split-count/digest snapshots, fail closed on
incoherence and reject a visible reply before readback drains.
Never retry GO or an uncertain RUN ACK; require actual external
lease revocation and held/unpublished state. Extra cold boot
register reads are measured; they are not app/OS cycles.

ERR2a: establish fresh diagnostic evidence before adding a new native
record ABI/ROM service. A genuine shell status writer alone is not
completion; wait for its exact response counter and drained idle.
A native quarantine/fail-stop is not a normally returned command.
Record the verified condition, not an invented root cause or safe retry.

DOS1f4a: do not make a trusted host stage receipt native read authority.
Use separate cold publication preflight (one-use marker3, native
marker4 then state4) and witness actual native execution, not status
alone. Six extra guest retires on an ordinary completed response are
explicitly measured in the isolated profile; no extra hot KEY_POLL
instructions. Live native grant and physical media remain separate.

ROMBANK9g: preserve the profile-neutral CDC and existing typed
bridges; distinct wide source-only test composition, no implicit
ATB1 upgrade. Measure exact source/target payload correspondence
and distinguish bus completion from typed ACK. A malformed host
may have already caused one original staging write before fault
recognition; document, revoke and reconcile rather than claim no
effect. Keep logical-only ATB2 out of default board project sources.

ROMBANK9h: explicitly link eight-page IR2 only and preserve all
legacy IR1 images/report shapes. Relocate a whole cold proof routine,
duplicate its same-page indirect CRC return target, and use validated
far gates back to the original page3 return/error paths. Accept
34 cold guest retirees for 495 freed bank3 words; ordinary workload
retirements must remain exact. No native file permission until
current provider and actual owner lifecycle separately verified.

### DOS1f4b1 — re-establish proof, do not preserve authority

Choose explicit one-use successful LOOKUP recheck over keeping checked
state across the legacy parser or using a second host-only assertion.
Observe actual result stores, compare immutable provider data, derive
count natively, reread protected records and independently compare after
native CRC. Cold ROM bank4 keeps ordinary overhead bounded. The new
receipt is deliberately withdrawn during file load; grant conversion
requires a distinct future validated owner/payload lifecycle.

### GFX2c: capture before optimization, status last

Select exact native pre-caret read-only, write-protected capture before
replacing the full renderer. Record pending target/owner/geometry and
publish only after original coherent PRESENT and restored instruction
selector. No reuse even if metadata looks valid; exact scene proof and
phase ownership required first. The real long BASIC collision in older
DOS1f0 demonstrates a release blocker; preserve/revoke service state
explicitly around exclusive BASIC, never infer authority from its index.

### BASIC1PHASE: deliberate exclusive lifetime, not a busy-bit reset

Acquire before the native BASIC index may overlap services. Save exact
unsigned counters, refuse unknown ownership and outstanding transactions,
retain marker during INPUT. Only validated terminal context may sweep
the shared region; no clearing unknown state on failure. Separate
baseline and combined capture profiles preserve prior default images and
defer distinct host-recheck adaptation.

### M11h: measure a direct checked return, retain both existing profiles

Use SUB + JZ to branch on exact unsigned-word equality. Never treat
return identity as an indirect address. Preserve old C09 shared output
and standard inline output; choose optimized shared mode explicitly.
Actual six paired RTL workloads save 4.67–7.73% vs shared, but remain
slower than inline, so keep the speed-oriented default.

### DOS1f4b1-PHASE: distinguish inert evidence from live authority

An old checked query may leave RAM3521=4 plus its bounded directory
count after its marker and JS proof have been revoked. In the actual
native load path this is inert, not READY. Accept only with full native
drain and exact legacy count equality, revoke before BASIC acquisition;
never clear unknown active state to make progress. Host generation
withdrawal must not write reused guest index words, including during
INPUT suspension. Accept the measured bounded cycle cost of this
safety boundary; the 0.78% long-program and 0.47% full workloads are
paired functional evidence. Keep checked publication and GFX repair
separate until tested with intact ownership.

### DOS1f4b2a: proof of actual program load before native publication

A checked directory record or checksum cannot authorize app payload
by itself. First prove the exact file and requested mode through actual
native request/line/read/store, full validation and copy, actual owner
issue and first render state14, with independent bytes and media
generation. Keep this explicit host-only candidate separate, no native
permission or new ROM; verify exact guest cycles and reject simulated
same-checksum/forced-return/falsely restored-memory faults. Next native
cold grant must be a distinct checked protocol with owner and phase
isolation, not a relabeling of this receipt.

### DOS1f4b2b: cold native publication bound to live owner

Keep prior host app proof separate from native lease. Only explicit
owner-publication opt-in at actual state14 may request marker6. Check
actual owner/mode/phase/lease/header/count before and after the full
protected CRC scan and commit READY2 last. Retire on mode change or
owner lifecycle, preserving pending HAL fail-stop and inert checked
state4 until publication. Trusted host independently witnesses exact
record/commit sequence and rejects CRC-valid changed metadata. Private
fixture only, no public API or physical release; three spare common
words mandate cold placement before further integrated work.

### ROMBANK9i: cold message code in bank4, hot paths stay common

Trade 1,072 additional page4 words for 267 recovered common words.
Reuse the exclusive DOS gate scratch, guarded before first access,
rather than allocate words that may alias the BASIC/editor workspace.
Move only audited literal prefix and static tail chains with fixed
direct targets, not the shared hot renderer. A balanced bounded ordinal
dispatch avoids a linear worst case; selector readback on entry and
return is mandatory. Accept measured +192–198 foreground instructions
only on the cold path; the tested hot paths remain identical.
No new physical register map or runtime code-loading claim.

### DOS1f4b2c: independent file-data reference, not checksum-only

The actual preceding private native gate accepts a same-sum two-word
substitution in HAL RAM. Pin an opt-in host witness to immutable
expected record/extent/data and actual decoded effects, status-last
and return; do not make a public native file grant from the old
status alone. Preserve the existing ROM and unarmed behavior. Future
persistent writer must independently qualify failure/restart policy
and never mark transient I/O failure as permanent bad media.

### DOS2a: persistent copy-on-write generations before guest writes

Keep v1 immutable and preserve previous file image. Linux host
transaction tested on regular files with exact sector readback,
file and directory fsync, atomic marker and explicit uncertain
commit outcome. Caller compares exact prior/proposed receipts
after recovery; no automatic replay or orphan deletion. Require
supported host filesystem, not FAT32. Blocked v1 logical sectors
fail closed because canonical contiguous extents cannot skip
them; native writable layout and FAT32 bad-cluster allocation
are independent future designs.

### CODE1: optimize a measured CRC workload before changing ISA

The actual once-per-owner CRC consumes 95.89% of extra retirements
in the checked fixture. Local serial CRC test peripheral completes
the same work with almost the same modeled time as parallel CRC,
despite 16-bit-wide core's nominal word throughput. Prefer serial
first, preserve CRC exact polynomial/init/bit order and all existing
owner/lease/checks independently. Optional integer arithmetic also
shows large paired savings; keep zero-error software fast path,
wrap/truncation semantics, classic ISA and capability fallback.
FPU decision remains separate: compare actual end-to-end binary32
HPS/VFP vs local FPGA before allocation. Prior full fit stale,
target ALM reserve and independently budget DSP/M10K/PLL/STA.
No production address or hardware integration is approved by
these isolated measurements alone.

### CODE2a: bounded optional CRC protocol before top integration

Prefer a fixed 19-word serial session with full accepted-count
and status comparison, explicit abort, capability absence and
bounded software fallback, not an indefinite CPU hold. Reuse
the original exact native CRC routine for fallback and preserve
the immutable input. No file authorization from arithmetic
engine and no change to global register map. Actual isolated
CPU driver clock cost is measured, not the earlier direct
stall-only research model.

### CODE2b: default-inert actual CRC decode, preserve owner witness

CRC experiment 0x6600..0x6607 has explicit top parameter default 0,
Classic/reset/IRQ isolation, retired writes only and illegal RMW
routes to FAULT. All overlapping optional selector addresses
rejected; no canonical allocation. Link optional CRC in both
private pages of the explicit cold eight-page owner profile only.
Keep old exact software fallback and every owner/lease/protected
record/status-last comparison; the CRC is arithmetic, not authority.
Independent actual host continues to deny even a CRC-valid changed
record. Measured complete owner path improvements justify further
integration, not physical release.

- AES1a: prefer typed native alert generation via existing shared LABEL,
  BUTTON, fill, glyph, PRESENT and coherent pointer code over a separate
  app UI renderer. Enter on two-button confirmation defaults to Cancel;
  resolve only after presentation and confirmed input, restore scene before
  app resumes. Keep fixed finite profile private until full shell binding.
- Architecture review follow-up: measure existing DMA/cache/DDR and HPS
  VFP/NEON before custom logic, investigate small bounded memory protection
  rather than full MMU and HPS media decoding first. No additional feature
  allocation or physical performance claim from those exploratory ideas.

- AES1b: integrate a non-destructive, native F2 help in generic GUI apps
  first, rather than public arbitrary modal SYS or hidden destructive action.
  Use the existing typed frame/decode/renderer/PRESENT, private page5 and
  compact phase-local scratch with explicit lifetime. Restrict lease-armed
  and Editor/Writer until their real owner/dirty-render interaction is proved.
  Accept only exact presentation/restore receipt before resuming app;
  rearm input, preserve old descriptor and state, no production ABI claim.

- ROMBANK9j relocates immutable desktop scene setup, not hot draw code;
  checked single page6 bank entry/return reclaims 2595 common words at
  +195 logical guest retires per staging without IRQ.
- AES1c keeps initial read/lookup errors graphical; existing verified
  file bytes reused across confirmed mode switch, not reread. Terminal
  placeholder explicitly unavailable, missing file and invalid/unreadable
  data have distinct native text. First safe modal redraws entire desktop;
  measure and qualify retained-surface optimization later. Existing explicit
  mode-change commands unaffected; no general API or deeper loader claim.

- AES1d: loading/restoring console memory does not imply a TEXT display
  switch. Retain proven graphics mode for native verified desktop-origin
  GUI start/close. Explicit app F1 remains its own frontend choice; visible
  Text mode menu is the sole desktop-to-CLI return. Remove misleading X;
  Files and Terminal honest placeholders until native applications.
- Boot TEXT/DESKTOP selection in ATLAS.CONF by user decision; system settings
  GUI intentionally deferred until near project end. Not yet native boot ABI.

- BOOTMODE1: exact single-line native BOOT_MODE=TEXT or DESKTOP; valid
  checked disk file takes precedence, missing preserves preference, invalid
  or unreadable produces native safe-text error. GUI settings still later.

- ROMBANK9k: relocate three cold boot helpers to page6; common hot routines
  unchanged. Additional startup cycles accepted to free common ROM.
- Window owns Closable and Maximizable properties and normal/maximized
  state, saved normal geometry and native titlebar behavior. A compact
  typed object table with 16-bit handles backs common ROM services;
  language syntax is a binding decision, not a mandatory OO runtime.
  Minimize/background processing waits for actual multitasking.

- AES2a isolated Window core: four 16-word records, one active, no
  multitasking/minimize. Handle/owner/revision checked, close request vs
  explicit deletion, max area excludes current 26px menu/status bars,
  native mask icons and exact saved geometry.
- MenuBar typed menu groups/items/object links/separators, separator never
  selectable; system-only Shutdown requires safe document/file flush and
  controlled HPS action. Until qualified, unavailable/disabled.

- AES2b: programmable Window Movable/Resizable and MinWidth/MinHeight
  in typed table. Exterior 5px border owns eight resize grips in normal
  resizable state; interior controls keep click semantics. Native probe
  gives hover cursor/confirmed control candidate. Capture is exclusive,
  preview from original geometry, release commits once, abort leaves it
  unchanged. Programmatic geometry obeys properties and minima.
  No disk persistence or multitasking implied.

- AES2c: protected dual snapshot publication for Window objects. No writes
  on nonmutating requests; exact readback on inactive bank and selector
  restoration before publishing result. On error old authoritative bank
  preserved and quarantine/failstop. Conservative load cost accepted for
  proof; optimize after actual owner/phase and scratch lifetime audit.

- AES2d: first bind real Calc with bounded client coordinate transform
  shared by render/hit-test and native close. Preserve old SDK app,
  mode/receiver lifecycle and protected committed frame. Explicitly
  distinguish F2 drawing from F2 pointer polling (modal phase2);
  on return reconstruct ordinary client. Never use guest button event
  for native X. Fixed geometry precedes dynamic protected descriptor,
  so this is not yet a full app-level Window manager.

- DOS2b: staging authority is opaque trusted owner plus exact immutable
  generation, one sequential file transaction, no duplicate COMMIT,
  digest and explicit replacement, unknown completion fenced rather
  than retried. A current visible generation observation after uncertainty
  is not proof of power-loss durability.
- Complete reliable filesystem before further product applications.
  ODT/ODS interoperable supported subset; compact native model + HPS
  codec. FAT32 USB via HPS as separately qualified storage path, not
  equivalence with POSIX AtlasFS generation semantics.

- DOS2c: separate file-level C RPC, independent trusted ingress and
  exact generation receipt, fixed canonical little-endian frames;
  CRC detects envelope corruption but never authorizes or replaces the
  file SHA-256. Require separate current receipt read after a backend
  reports successful commit. UNKNOWN is immutable and fences until
  exact read-only recovery, never a repeated write.
- DOS2d: one exclusively owned word buffer reused only after complete
  request capture. Fresh trusted recovery proof and distinct identity
  needed after claimed cancel/revoke/failure. ID exhausted at
  0xffffffff cannot rearm/reuse. No physical register allocation from
  this isolated one-clock co-sim; original sector READ/WRITE unchanged.

DOS2e–g: pure retired write strobes and explicit FETCH/DATA consumption,
not combinational destructive reads; ACK only after every word read.
Do not derive trust from a packet or guest memory marker. Exact opaque
native owner and prior mount, independent current receipt, distinct
nonwrapping one-use lease, explicit revoke completion. Generation-zero
disk receipt is valid, unlike a zero boot/lease. Native CRC/echo check
pre-ACK and fail scrub/cancel; CRC not cryptographic authority and
transport completion not save success. Measured +53,180..54,396
retirements in six exact pairs motivates a reflected CRC accelerator
evaluation; preserve correct software fallback. No production map,
physical trust boundary or implicit remount.

DOS2h–j: independently validate canonical image and receipt in native C;
the journal must durably contain exact proposed receipt before CURRENT
replacement. Unknown outcomes never trigger automatic replay. Retain
prior proof, accept only exact prior/proposed on restart and clear only
after trusted drain; other generations remain fenced. Generation zero
is valid; boot and one-use leases must be nonzero and never wrap. POSIX
regular-image service is reference scope, not FAT32 or power-loss proof.

DOS2k: decode a typed request in one real private native bank gate before
giving authority to any transfer; never copy a raw guest frame/CRC or
pointer. Boot and grant epoch in AFW1 are echoes, not host authorization.
Check canonical result shape as well as CRC before ACK; status1 means
verified reply (possibly error), status2 local denial, status3 transport
or semantic failure, no automatic repeat. Foreground staging scrub and
selector restore precede result publication. Fail-stop on unsafe phase.
Full chunk 328,107 retires motivates actual reflected CRC comparison;
HPS cannot replace independent guest check. No physical speed promise.

DOS2l paired hardware/software review: 328,107 → 37,470 native retires
for full chunk, exact bytes and image, serial/parallel CPU and total
simulation clock counts equal. Provisional serial for polled native
CPU (113 vs133 generic 6-LUT proxies, with 66 vs45 FF); revisit parallel
for DMA/burst only with measured advantage. No HPS offload of guest's
independent check. Exact software fallback guarded by recognized
capability and verified abort/idle; result disagreement independently
rechecked, unknown session fail-stop and trusted recovery. Formal
binary mapping/reset proof is not physical ALM/Fmax or board reset.

DOS2m: keep transport lifecycle in one bounded host C supervisor;
do not let individual guest RPC handlers arm or drain hardware.
Require separately observed revoke/quiescence and explicit
prior/proposed recovery on unresolved/startup/unacknowledged
durable results. A timeout/lost response never implies no save
and never triggers automatic replay. Keep a portable adapter
contract pending real HPS/FPGA coherent CDC and boot authority.

DOS2n: use existing generic bundled CDC with stable accepted-edge
status and independently synchronized STOP; no synthetic guest
AUTH. Do not equate transport ACK/reset with durable drain.
One-clock transport baseline 540 LUT6 proxies/234 FF, whole
two-clock relative window 2164/1965; one 282×16 memory retained.
Slow HPS model consumes 94.2% of native polling clocks without
storage latency. Next full-frame bulk and bounded asynchronous
native continuation rather than unbounded spinning or blindly
increasing timeout. Physical Quartus timing/ordering separate.

DOS2o: choose bulk AFSB candidate for the intended real host path,
retain AFSM reference until target qualification. Generic overhead
+794 LUT6 proxies/+454 FF/+5504 RAM bits over AFSM, for modeled
6.45–20.70× bridge time improvement. Real guest timeout after
durable COMMIT mandates explicit pending/resume and independently
verified abort/recovery; never infer no save from timeout.

DOS2p: use a protected fixed pending continuation and actual timer deadline,
not a longer tight loop; retain exclusive ticket while waiting, require
original ROM selector and owner/phase recheck on resume, reject uncertain
COMMIT and recover independently. No arbitrary resume PC or public API
until actual dispatcher and application buffer lifecycle are established.

DOS2q: replace externally positioned resume with fixed native
render-boundary/return, use existing CPU hold only at validated private
pending PC; sticky IRQ/ready wake, watchdog release, independent stale
tick bound. No general scheduler, public ABI or production trust
shortcut; actual app event staging/receipt next.

DOS2r: recover common ROM by relocating cold ATX3 loader, not hot VM.
Accept +294 retirements per cold load (paired exact), identical seven
START execution costs. Redundant saved selector and known IRQ/scope
boundaries take precedence over a few additional freed words.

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

### DOS2au: fixed-slot SHA stream, hardware placement deferred
The 512-bit input block uses 32 fixed word slots and decoded local byte
enables instead of general variable part-select updates. Measured isolated
cycles are identical; initial mapped estimates fall from 5,279 to 3,428
ALUT primitives. This is not a finalized resource allocation. Physical
fit, HPS EVP comparison including transfer cost, and immutable owner-bound
source proof decide deployment; existing pinned ROM and file digest paths
must not be weakened.

### DOS2av: review actual shared-reset serializer before synthesis
Allow the Quartus 25.1 alternate reset-port naming only when each
protected fabric endpoint's clock/reset and data translator binding
can be traced in the actual referenced fabric HDL. Inventory narrowly
permitted generated vendor assignment types as data, not executable
authority. Separate Analysis & Synthesis from fit/board programming;
run first without PLLs. Exclude standalone SHA stream experiment
from existing production project source glob.

### DOS2aw
Preserve original parameter semantics: derived widths are not exposed
as independently overrideable parameters. Place localparams in body
and use exact constant expressions at ports for SV2005 parser.

### DOS2ax
Do not infer fitted resources or timing from Map estimates. Preserve
two-stage source/Qsys/evidence validation and Fitter+STA-only separation
from assembler/programmer. Mixed-clock memory warning addressed by
stronger ownership test evidence, never automatic warning or timing
waivers. Actual hardware remains unapproved.

### TimingFix R1 — maintain real 50 MHz target
Remove the general modulo chains in RTC via exact congruence and
parallel constant comparisons, not clock derating. Register the
SHA-derived pinned ROM identity at the same edge as the verified
readback digest, with the same clear/reset/revocation edges. Keep
dynamic faults, state, lease, image counts and owner checks unchanged.
Measured physical slack in the next fit must determine whether the
new structure meets timing, independently of unchanged RTL cycles.

### DOS2ay
Do not relax FWR's expected digest requirement for live documents.
Capture exact bounded source bytes into an owner/receipt-bound immutable
private HPS object before generating the digest, then send copies of
those same bytes. New owner/lease/generation loss revokes the object
permanently. Source-version consistency and independent live admission
must be provided by the real supervisor before native integration.

### TimingFix R2
The R1 detailed critical path is an owner identity/control path, rather
than the prior RTC general divider or ROM digest comparison. Separate
the equality comparison from synthesis sharing with the high-water
ordering logic using vendor-supported keep nodes in 24 parallel six-bit
groups. The exact 144-bit relation remains combinational; do not insert
a delayed privilege revocation, waive timing or change the CPU clock.
Actual R2 Quartus STA must establish the benefit.

- TimingFix R3: do not delay immediate withdrawal or mask a timing path.
  The AFSB frontend rejects M-read/write instructions. A separate
  combinational A/D-only ALU output is used only by the file transport;
  all guards and the architectural ALU/CPU state transitions are retained.
  Additional logic is preferable to a false-path waiver or extra guest cycles.

- DOS2az: source snapshot serialization in existing native software,
  not new FPGA logic. Keep packed bytes separate from mutable VM state;
  require actual caller freeze and protected consumption rather than
  accepting a raw guest address, version or digest as authorization.

- TimingFix R4: exploit actual CPU MMIO offset exclusivity only in its
  wrapper. Sector stage marker sees registered index and actual data
  write; generic transport still handles overlapping command/IO exactly
  as before. No exception, delay or access weakening; RAM controls and
  real data semantics independently compared.

### DOS2ba — source capture at verified commit
Capture the committed banked app state before ordinary event return, not
an arbitrary subsequently exposed work pointer. Test hook only: actual
production must use an explicit cold save boundary (no per-keystroke
cycle penalty) with distinct or proven phase-exclusive storage. Deny
coexistence with modal/loader/BASIC access until that proof. Preserve R4.

### DOS2bb — cold bank capture rather than a key-path hook
Use the protected published bank after successful event return. The
separate operation avoids a request check on ordinary events; select WP,
read exact bounded source, restore/readback before marker publication.
Any backend error fail-stops, not a successful save. This only tests the
source path, not actual media or admission.

### DOS2bc — private fixed-slot ingestion and sealed host ownership
Read only two bounded fixed 256-word blocks, independent coherent
identity/version/lease checks around transfer and hash. Validate full
padding, then version-bound source scrub/release and inspect before
returning a detached sealed capture; uncertainty revokes, no blind
retry/release. Exact actual native fixture bytes reached FWR without
relaxing its independent digest or outcome checks. Physical provider
still separate; no ordinary event-path changes.

### DOS2bd — native exact Writer image, not filename/digest assertion
Use expected-literal group OR/AND exact matching on the actual copied
code under the cold owner/phase gate. 6,346 proof words instead of 7,686
straight comparisons; no external reference table or new hardware.
Result D is ephemeral after selector restore, not reusable authority.
Normal event path bytecode and retirements unchanged; pin exact image.

### DOS2be — serialized cold lifetime, not persistent shared staging
Native owner-scoped nonwrapping counter, genuine code proof, fixed gate
retained across capture and bounded wait; no normal scheduler with ready
marker. Release withdraws marker then zeroes and reads back all words,
clears metadata and restores selectors. Wrong ACK/timeout/failure stops;
live revoke withdraws marker/owner without blind overwrite. The model
provider drives real native release through actual C ingest; production
HPS route remains separate and may reuse typed transport.

### DOS2bf — distinct capture wire on existing fixed-size transport
ADC1/ADR1 564/124, two fixed padded blocks and separate scrub/release.
Independent live witness and actual reply delivery required; no file
mutation through capture route. FWR idle/durable journal clear required
for capture, capture state blocks AFW; never route AFW via new callback.
Retain source-only candidate until physical HPS witness is qualified.

### DOS2bi — independently authenticated coherent metadata sample
Reuse bounded single-outstanding CDC for an explicit source-only query
rather than bitwise synchronizing metadata or exporting CPU RAM. Exact
HPS and CPU association and nonce, canonical role/state, scrub/delivery
proof and coherent immutable response; host denies on observed revoke.
A sample is momentary evidence, never authority to mutate storage.
Require actual current transport and mount authority plus physical
constraints separately; no active R4 change.

### R5 and DOS2bj
For the measured R4 hot setup deficit of only 0.101 ns, use one
placement-only Fitter seed change before further RTL changes.
Keep actual R4 50 MHz clocks and constraints unchanged.

ADW1 exposes only a fixed-size held witness response with no host
writable access tags. C validates current actual AFSB/live/ROM/receipt
before and after, duplicate reads, fields and exact ACK; ambiguous
access permanently poisons the client. A successful capture is not
authority to write storage. Physical board mapping remains explicit.

R5 actual fit met 50 MHz. R6 reduces reset fanout structurally rather
than hiding raw KEY0 paths with a blanket false-path constraint.
A private host save entry consumes the exact delivered source from the
attached route; destination policy remains host-selected and no guest
may submit arbitrary host paths. Use the existing FWR/journal rather
than a separate persistence implementation; never replay uncertainty.

### R8 QSF target syntax
Use raw literal target spelling as in the fitted board pin QSF, not Tcl
brace quoting in QSF. Actual R7 report proves the braces survive as
part of invalid names. Target seven known FPGA first registers only;
never broaden timing exceptions or change RTL merely to force MTBF.

### DOS2bn: bind destination before native capture
Use opt-in serialized host control, not the guest ADC1 data frame, to
pin name, replace, exact grant/prior and native version. One receipt
and one outcome per monotonically increasing route-local request ID.
Expose repeatable read-only result retrieval; acknowledged result may
retire only after actual finish/drain, and UNKNOWN remains original
even after read-only reconciliation. Durable restart and trusted issuer
are separate requirements rather than hiding them in a volatile ID.

### DOS2bo: outer managed joint drain
Keep ordinary FWR service behavior unchanged unless document mode is
explicitly opened. The managed service owns the pinned observation
wrapper, exact current ingress/prior/epoch, and joint finish operation.
A terminal job blocks new grant/release/close and ordinary pump. For
job finish, AFGE stop/readback precedes AFSB finish and journal release;
ambiguous AFGE means AFSB withdraw without journal release. Keep the
initial terminal outcome immutable during recovery. Use actual dual-port
status/clear-journal check again before allowing result acknowledgment.

### Teaching simulator distribution
Include a public stable version-specific simulator address and offline
artifact in the final book and language volumes, with identical version
and exercise files. The simulator learning route is a full first-class
choice for readers without FPGA. No claim that an unverified mutable
URL or current intermediate SDK is a final course release.

### DOS2bp: ADW1 nonce is not a per-file counter
Preserve nonzero monotonic nonce high-water within the same coordinated
hardware reset generation and durable boot, even across a managed lease
change. Independent actual withdrawal and both drain sides are required,
not a caller flag. Reject old lease/boot or ambiguous lifecycle proof;
poisoned client never rebinds; do not reset hardware automatically.

### DOS2bq
Do not use cached CLAIM metadata as a second independent ADW1 witness.
Opt in to a tightly qualified read-only SNAP in WNS1; keep the existing
R8/default profile unchanged. Put joint-drain decision at the durable
supervisor release/recovery boundary, not only in the UI job receipt
handler. The service-owned witness client preserves nonce high-water;
changed reset identity is sticky and must not silently restart.

DOS2br: capture exact consumed native state before the authenticated
grant STOP can independently fence the mailbox. Preparation stops
all trusted operations, not the physical CPU; later requests cannot
be processed. Never substitute preparation for independent drains.

DOS2bs: do not copy CPU-domain context into HPS through a raw
multibit wire. Use existing coherent returned CDC SNAP and exact
ACK plus synchronized AFGE activity; mask all invalid fields.
Separately check the proposed ADW1 relative aperture against
existing generated metadata without assuming it already exists.

DOS2cg3b: a boot-lived built-in kernel anchor, not an unloadable
module, process counter or user-supplied receipt, consumes monotonically
increasing events and independently random sessions. Hold exact
resource identity and provider references until safe retirement;
reset assertion alone never certifies previous I/O drainage. A
failed or stale event cannot be repaired by reopening a device.

DOS2cg3c1: hold the FPGA manager's owner-thread mutex for the full
event in a dedicated kernel worker, never unlock it in a user's
ioctl context. Do not equate an operating FPGA with the expected
image: only the verified one-shot exclusive load plus continued
hardware state and independent continuity can establish provenance.

DOS2cg3c2b–d: use a distinct pinned 5.15.1 protected kernel source
profile rather than assuming stock MiSTer can enforce transport
ownership. Build core wired Ethernet, USB and filesystems in; avoid
promoting stock wireless modules with colliding symbols into the
kernel. Target bridge query reports raw reset status/advisory remap
and exact SDRAM bits/handoff, not generic enabled/physical isolation.
A DT node being available only prepares a driver binding; never
enable or disable traffic from a DT property before drain is proven.

- DOS2cg3c2e0: the actual Qsys reset wiring establishes common admin/ADW
  reset, not independent reset evidence. The physically protected
  continuity design must use the actual native service/CPU reset and
  preserve loader bootstrap before CPU release. The generated 0x1FF
  SDRAM mask is not the live handoff; reject unknown runtime masks.

- DOS2cg3c2f0: do not use the legacy MiSTer U-Boot menu image/autoload
  path for protected Atlas16. The generated 0x1FF declaration and the
  upstream QTS 0x3FFF are source observations, not live port state;
  use a separate auditable preloader and independent all-port isolation.

- DOS2cg3c2f1: build a distinct isolation-only preloader before any
  bootable release. Exact generated mask is a handoff declaration,
  while live reset-not remains zero; no FPGA-ready auto-release, boot
  environment or CLI. Do not boot until full generated QTS and target
  kernel/DTB/rootfs/firmware provenance and physical lifecycle qualify.

- DOS2cg3c2e2: AFSM v4 loader bootstrap precedes CPU release/arm;
  raw actual reset immediately inhibits manager/owner, sticky guard
  fences loader without a combinational loop. Configuration lifetime
  diagnostic status is separate from service reset but does not prove
  physical bus reachability. Existing v1–3 remain distinct.

- DOS2cg3c2e3a: only a protected kernel path can arm CFG4, after
  exact monotonic status, current anchor receipt and typed manager
  sequence. Lost reply permanently fences, not a second arm. Separate
  v4 registration/dispatch from the existing v3 transport.

- DOS2cg3c2e3b: QMR2 exact pinned digest and canonical v4 header
  select the AFSM version; no untrusted device autodetection or
  userspace profile claims. The anchor retains the selected version
  for its single event and revalidates it before binding. Kernel-only
  word 22 arm is intercepted only for a valid START_MANAGER. The
  v4 client requests independent withdrawal after confirmed manager,
  owner and native drain, not legacy STOP_ALL. A successful request
  is not proof of actual physical drain or safe media removal.

- DOS2cg3c2f2a: use a small static, non-device-access diagnostic
  initramfs embedded in a distinct ARM kernel instead of relying
  on a mutable external root or initrd. Keep the existing halted
  U-Boot path and normal target kernel intact. Exact command line
  and hostname are compiled; no authorization inferred from build
  provenance. Kernel fallback must be explicitly fenced before
  a physical boot candidate can be considered.

- DOS2cg3c2f2b1: require one distinct patched source profile for
  isolated diagnostic startup. Exact /init must be accessible, no
  alternate init command, one execution attempt. Panic instead of
  mounting an alternative root or running any shell on failure.
  The normal upstream Linux startup remains separate.

- DOS2cg3c2f2b2a: require separate v4 analysis before any new fit.
  Source-only private kit copies the exact previously reviewed
  generated Qsys data from the owner's existing directory or original
  tar.gz. No new pin or broad timing exception. Preserve prior
  default/AV project source sets; do not silently include new
  document modules. Collect BSP sources separately without running
  uploaded vendor code or exposing private metadata.

- DOS2aj2a: replacement requires explicit equivalent old bytes. The
  pinned Linux vfat does not implement RENAME_EXCHANGE. Preserve
  original bytes via a separate backup with two NOREPLACE moves,
  no destructive rename or implicit resolution of unknown artifacts.
  Document interim absence of original name and lack of FAT32
  power-loss atomicity. Existing create-only operation unchanged.

- DOS2aj2b: independent read-only recovery classification uses exact
  expected bytes and complete repeated directory snapshots. Never
  revive an old writable session; no atime-changing fallback.
  Explicit AtlasFS export-replace retains exact source generation
  receipt and independently expected destination data.

- Actual Cyclone V Map R1 proves that asynchronous preset plus
  contradictory initial 0 is not accepted. Use only a matching
  init-0/async-clear-0 retention marker; pre-release raw pulses
  not independently sampled are not real reset proof, post-release
  asynchronous loss remains sticky. Treat zero-error Map as
  insufficient until actual retained CPU/ROM/bridge checked.

### 2027-01-01 — DOS2aj2s–x
Prefer detached read-only mount for external file selection/import: no namespace attachment or writable external capability needed for reads. Keep FAT32 exchange and AtlasFS durable generation transaction separate. Capture complete file with SHA-256, then reuse existing AFW1 on already-qualified, idle ingress; no implicit replacement, owner creation, release or retry. Bounded DIR uses same ASCII wildcard semantics, reports skipped categories rather than silently dropping unsupported portable names. For 4MiB, 64KiB capture batches reduce actual mount-witness call count to 130 vs 16,384 single-block pre/post checks; no physical speed claim. Kernel random readiness checked before BEGIN; no predictable fallback.
- AFSM5: preserve the exact isolated R7 kernel configuration and initramfs for the linked-only candidate; no automatic registration or physical provider implied by successful linking. No changes to the ABI, source gates or actual target access are needed for this proof.
- 45-MHz full 854x480 FILL RTL bus measurement supports dirty regions and back-buffer updates: 69.14 ms under synthetic mean native-row read demand, not 60 complete repaints/s or physical measured speed. A saturated read master costs 247.98 ms in the model. Preserve bounded error and quarantine; evaluate aggregated masked line writes after RC1, only with evidence.
- Protected GUI integration is opt-in and separate from admitted ROM until tested. Reuse the existing exclusive DOS scene gate and its complete ownership invariants; move the old close hit region to the explicit visible Text mode menu instead of allocating more common ROM. Do not select mutually exclusive AES/DOS phase profiles or bypass their scratch checks. Remaining modal/direct launch functionality needs a separate reviewed partition.
- Native protected Terminal popup is a separate opt-in (not the same disjoint PC modal profile): stage immutable extra dialog records with signed phase guard under existing DOS scene gate, render only the normal prefix when idle, isolate input hit testing and restore via normal acknowledged native redraw. Extra normal scene retirement 0.155%; keep Writer hot event cycles exact. Common ROM space now requires a checked relocation before adding full direct launch.
- Relocate native GUI renderer only into page0 with existing editor lex code, not cold banner (Classic cannot use the Hack+ instruction selector). Keep AG_RECORD common for the independent hit test. Fixed checked return and exclusive selector token; no new public API or change to accepted ROM identity. Recover 1,297 common ROM words at measured 205–221 retirement overhead per full render (~0.23–0.35%), preserving ordinary Writer event cycles.

- Require complete four-state native baseline raster evidence before the cold-clear source pin rebind; the exact image now meets this gate (all 921,600 visible pixels, no underflow). Pin review remains a source-only milestone independent of actual vendor fit, physical HPS provider and board release. Do not silently include the newer extended GUI experiment in that pin.
- For Writer dirty region, use a small checked banked service with exact owner/frame/font receipt and independent full-frame comparison. Do not reuse the older phase-local RAM3616–3839 that now has protected DOS/document use. Test isolated masked-word primitive before integration; its measured clocks are not end-to-end physical speed.
- 2027-01-01: rather than allow an application or generic sector-service retry after a stale tag, the immutable boot medium uses a noncopyable one-shot host session. Only an expected `READ_ONLY`/`BOUNDS` guest request may continue; all uncertain states retire locally. A fresh independent platform lifetime must precede any new session. Local retirement is distinct from physical bridge/reset ownership.
- 2027-01-01: use three 16-bit words per candidate damage operation (18-bit address, two mask bits, masked value) instead of four; 512 ops fit together with exact font and three text receipts inside one 4096-word candidate bank. No allocation until lifetime/ownership proof; structurally valid but different payloads require independent plan equality.
- 2027-01-01: actual native Writer hook trace distinguishes own full Back-renderer (FILL/GLYPH) from other graphics producers. Invalidation must be target-only inside the verified renderer context, both receipts elsewhere including app/font/mode/owner change; capture new target only after acknowledged PRESENT with verified restore. This remains a source-only design gate, not implemented in the physical ROM.

- R8: retain internal 45-MHz hardware with positive audited timing instead of further seed hunting. Separate external I/O and physical qualification.
- Board provider scope: only lightweight HPS-to-FPGA and exactly nine F2SDRAM port bits; full HPS-to-FPGA / FPGA-to-HPS held reset. Independently qualified witnesses mandatory before each ordered transition; no blind reset or retry on failure.

- R8 Fenster-Lease: exakt QMR3-Profil 5 und fünf fest definierte Bereiche, unabhängiger Eligibility-Zeuge, keine Registerzugriffe im Mapping-Baustein. Ressourcen- und Task-Referenzen bleiben bei unsicherem Close erhalten; Teilakquisition wird rückwärts ohne MMIO zurückgerollt. Keine automatische Treiberregistrierung.

- R8 physical first boot: do not infer DDR fault from four SPL banners. Instrument original pinned source after UART initialization, preserve all original isolation operations, exact QTS and subsequent main U-Boot/Linux payload. Trace determines the last observed operation only.

- R8 R2 actual all twelve markers plus known-good control boot shift diagnosis after SPL board initialization. R3 observes existing sequence with bounded raw UART0 only; do not change stack policy or DDR parameters until the next evidence.

- R8 R3 real 16-GB result narrows failure to `spl_init`, not SD capacity or DDR-stack transition. Keep existing control path and observe exact FDT and DM results in R4.

- R5 fix actual compiler-optimized empty section loop via opaque integer linked addresses, check range before dereference; preserve existing nonempty/error semantics. Both stages corrected, FAT and pinned Linux/DTB unchanged. Actual isolated boot evidence does not authorize provider activation.

- Post-R5 bridge evidence: actual bootloader observations are not kernel state. A one-shot diagnostic worker uses existing exact exclusive references/readback only; no hardware effects or provider admission, option default n and explicit config gate.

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

- Classic RC1 accepts original .hack through a strict offline
  builder; a manifest/digest records integrity, never authority.
  Native file-service grants cannot authorize Classic ROM loading.

- R10 isolated preflight physical test is complete. Treat
  peripheral isolation as one independently measured
  prerequisite, never as proof of full master exclusion
  or as authority for physical LW transactions.

OfficeLinkRTL/AOW2: reuse the fixed ADC1/ADR1 v2 mailbox sizes and
existing protected GUI ROM overlay, but use distinct Office gate and
witness capability. Preserve independent monotone nonce and transport
epoch, require exact return and scrub before durable commit. No physical
bridge authority is inferred from the new RTL or C tests.

ADPH1: preserve all existing ROM pins; compact only common unsupported-key
path and move cold dialog admission to page5, no printable-cycle penalty
in checked vectors. HPS-selected metadata is independently witnessed
rather than trusting the staged catalog page. Bounded refusal before
capture and sticky quarantine after partial mutation take precedence over
unverified availability. New common ROM is full; future feature requires
relocation/compaction. Source-only, not a hardware release decision.

AOR1 actual result observation is separate from terminal
acknowledgement and file authority. Exact serial AND ticket bound to
independent epoch/app context; result C high-water spends denied
identity too. Make host closure and drain a single independently
synchronized witness before native ACK. No production physical map.

AOD1 uses explicit opt-in exact ADPH1 AOW3 witness factories,
never arbitrary ROM repinning. One-shot private OPEN proposal
may only select a route already bound to independently proven
matching grant and receipt after completed exact native rearm.
Failure revokes and never retries job creation. Serial:ticket ID
is derived, not externally chosen.
