# Atlas NE2000-compatible device — M6n1a reference contract

Status: **offline functional probe/remote-DMA subset tested; no hardware
or network connection, no complete NE2000 compatibility claim**.

## Purpose

Reproduce the I/O architecture of a widely used 16-bit PC-era Ethernet
adapter, independently of the physical transceiver. Atlas CPU executes
the guest driver, Ethernet/IP protocol stack and terminal. An FPGA NIC
will own its packet SRAM and expose the NE2000 register/data-port
semantics. The HPS will subsequently transfer bounded Ethernet frames
through the existing board Ethernet controller. No extra ISA connector,
PHY, Token Ring interface or electrical I/O is needed. A separate HPS
socket/TLS/SSH helper remains suitable for modern cryptography and
application-level services.

Historical primary references (description, not copied implementation):

- National Semiconductor DP8390D/NS32490D NIC datasheet, July 1995,
  sections 9–10: [DP8390D](https://gramlich.net/projects/datasheets/national/dp8390d.pdf).
- National Semiconductor AN-897, AT/LANTIC board user guide, §2.2.1:
  [NE2000 I/O and memory organization](https://www.bitsavers.org/components/national/_appNotes/AN-0897.pdf).
- Independent contemporary driver-behavior reference: Linux ISA
  [ne.c](https://github.com/torvalds/linux/blob/master/drivers/net/ethernet/8390/ne.c)
  (duplicated station PROM bytes, signature bytes 14/15, 16-bit remote DMA).
  The reference model is original and does not incorporate driver code.

## Original port model and Atlas mapping proposal

NE2000 has a 32-address I/O aperture. The first 16 offsets are page-
selected DP8390 registers, normally byte-wide. The canonical data port
at offset 0x10 handles programmed remote-DMA byte/word accesses;
0x1f is the reset port. The 16 KiB adapter SRAM uses *NIC byte addresses*
0x4000 through 0x7fff. These addresses are not Atlas physical addresses.
Words on the data port carry the earlier byte in bits 7:0.

Atlas is word-addressed, not x86 ISA byte-addressed. A candidate unused
aperture 0x6500–0x651f could map one Atlas word per NE register, low
byte for byte registers and all 16 bits for the data port. This is
a proposal, **not an allocation**: all 32 words must remain reserved
until canonical map/code generation and Classic-isolation tests
change them deliberately. Byte vs word DMA access width is then set
by DCR and the Atlas data-port wrapper; a byte transfer uses the low
byte only. Specified read strobes must act once on CPU retirement,
never during speculative/held fetch. A synchronous SRAM read may
require a hold/response protocol or buffered port; do not infer large
asynchronous memories.

All eight current IRQ lines are allocated to existing devices.
NE2000 IRQ integration must either add ABI-compatible IRQ expansion
or a documented secondary I/O dispatcher preserving the UART IRQ line
and old masks. No IRQ number is allocated here. The existing HPS
mailbox remains independent; a versioned frame service must have its
own negotiated space/identity, explicit session and no ability to
touch arbitrary DDR.

## M6n1a testable subset

| Port/feature | Contract |
|---|---|
| 0x00 CR, page 0/1 | STOP/START, remote read (0x08), write (0x10), abort (RD2); page select |
| Page 0 / 0x07 ISR | RST is status, RDC is sticky, W1C low 7 bits; IRQ is ISR & IMR & 0x7f |
| Page 0 / 0x08..0x0b | RSAR and RBCR low/high writes; 0x08/0x09 read current remote DMA byte address |
| Page 0 / 0x0e,0x0f | DCR word-width and IMR writes; little endian, no auto-init |
| Page 0 / 0x01..0x06,0x0c..0x0d | staged config writes, no packet processing |
| Page 1 / 0x01..0x06, 0x07,0x08..0x0f | station MAC, CURR, multicast-mask byte read/write storage |
| 0x10 | one transfer consumes 1 or 2 bytes; address/count track accepted bytes exactly; zero bytes completes with RDC |
| 0x1f | offline immediate reset on read, following write is acknowledged; RAM contents retained, PROM immutable |

The station PROM consists of 16 logical bytes repeated twice in the
physical byte address space: six caller-supplied locally administered
unicast MAC bytes, eight zero fixture bytes and two 0x57 signatures.
The fixture is not a Novell-assigned MAC or a network identity. A
live configuration must ensure uniqueness before enabling a backend.

The reference validates the complete DMA descriptor in widened
arithmetic before accepting data. Only read-only PROM or the full
16 KiB local SRAM byte range are valid. Word-mode descriptors must
be even aligned and padded to even count; odd byte-count transfers
use byte mode. No address wrap, partial write on violation or alias
into host memory. An outstanding operation cannot be reissued or
reconfigured until completion/abort. Abort retains the current
address, with no manufactured completion. Invalid directions,
widths or unsupported offsets throw in the offline reference.

These are deliberately stricter and partly simplified Atlas
model rules, not a cycle-accurate literal implementation of all
DP8390 silicon (e.g. original bus timing, reset pulse/ack,
page 2 diagnostics, PROM alias variants, multi-command overlap,
remote-write silicon errata, receive-ring wrap, TXP, filtering,
CRC/error/tally registers and duplex/collision behavior remain open).
No real network frames are sent or received in this model.

## Next stages and acceptance

1. M6n1b: add deterministic RX ring / TX frame ownership model,
   page bounds, wrapping, overflow, length, packet completion/fault
   interrupt and explicit FCS boundary. Test local fixtures only.
2. M6n1c: synchronous SRAM RTL for the validated register/remote
   DMA and frame contract, differential port vectors, reset/held
   access and backpressure; no live frames or top-level MMIO yet.
3. M6n1d: canonical map, IRQ expansion/dispatcher and actual CPU
   driver integration with mocked Ethernet endpoint; full Classic
   isolation, synth/timing report gate.
4. M6n2: bounded HPS frame service, loopback and local LAN test.
   A private virtual segment with explicit routing is default;
   do not bridge arbitrary guest traffic onto a production LAN
   without configuration. Do not copy HPS host credentials or
   open/listen on ports automatically. Native ARP, IPv4, ICMP,
   UDP, eventually TCP/DHCP/DNS. HPS SSH/TLS helper remains separate.
5. Native development console and network apps per M6n3/M6n4.

Physical full-board boot remains the preceding gate. No changes
to the active R2 image or already fitted full profile are implied.

## M6n1b — packet ownership / FCS contract (offline)

The independent extension `Tools/atlas_ne2000_frames.py` retains
the probe model and adds bounded atomic RX and TX endpoints, not an
electrical Ethernet controller. Frames passed across the future HPS
endpoint are immutable Ethernet layer-2 bytes **without FCS**, 60 to
1514 inclusive (untagged maximum). Short-frame padding, VLAN extensions,
wire errors, collisions and multicast hash filtering are deferred.

- PSTART/PSTOP define a half-open packet-page interval strictly inside
  the NIC RAM, with the preceding bytes reserved for TX. PSTART, PSTOP
  and CURR may only change while stopped. BNRY can advance while
  running. Both BNRY and CURR must lie in the ring before use.
- RX accepts the programmed PAR unicast address and broadcast only
  with RCR.AB. Monitor mode drops frames. Other RCR bits are explicitly
  unsupported. Stopped, active remote DMA, invalid ring, filtered,
  invalid-frame, overflow and accepted outcomes are distinct.
- RX writes a 4-byte header: receive status (PRX, plus group-address bit
  for broadcast), next page, low/high byte count (frame plus FCS, no
  header). Append IEEE reflected CRC-32 FCS little endian; wrap bytes
  at PSTOP to PSTART. CURR advances by ceil((frame length + 8)/256).
  The boundary page and potential next-header page remain guest-owned:
  reject if the required next page reaches BNRY. No packet bytes or
  CURR change on rejection. This conservative guard is intentional.
- PRX, RXE and OVW latch in ISR with existing mask/W1C semantics.
  The overflow reference permits retry after the guest frees pages and
  clears OVW; actual DP8390 recovery/loopback/overrun procedure and
  receive error counters are not modeled.
- CR=0x26 (started, page zero, TXP, remote-DMA abort selection) submits
  a TX only when no earlier TX or remote DMA is active. TPSR/TBCR
  must describe a complete bounded frame within the TX partition.
  A backend receives a snapshot and monotonically increasing ticket;
  guest writes cannot change accepted bytes. CR.TXP remains visible
  until matching completion. A success sets TSR.PTX and ISR.PTX,
  a failure TSR.ABT and ISR.TXE. Duplicate/wrong/stale completions
  are ignored. STOP and reset cancel the pending snapshot; reset
  does not recycle tickets. No physical transmission acknowledgement
  or timing is implied by the offline completion.
- A single atomic ownership event is modeled at a time. Future RTL
  must implement SRAM port arbitration, backpressure and reset/drain
  behavior explicitly; ticket width/wrap must be bounded by protocol.

Tests: `python3 Tools/test_atlas_ne2000_frames.py` uses known FCS
fixture, transmit boundary/length/stale-ticket checks, receive wrap,
filtering, overflow and busy rejection, and 1,000 full-RAM comparison
cases across all 10x10 CURR/BNRY page combinations and ten frame-length
edge values. The previous probe/DMA suite remains independent.
No live eth0, RAM/MMIO access, NIC RTL or network connection is added.

## M6n1c1 — standalone synchronous probe / remote-DMA RTL

The module `Hardware/atlas_ne2000_probe.sv` realizes the M6n1a
subset only, independently of the M6n1b atomic frame model.
No CPU address decode, clock crossing, automatic IRQ allocation,
frame engine or actual Ethernet endpoint is present. The MAC
parameter is an offline locally administered fixture; no live
identity or uniqueness is implied.

### Transaction interface (one clock domain)

| Signal | Direction | Meaning |
|---|---|---|
| clk, rst | in | rising-edge state, synchronous active-high reset |
| req_valid, req_ready | in, out | exactly one accepted port access when both high |
| req_write, req_word | in | write (else read), 16-bit (else 8-bit) |
| req_port | in, 5 bits | canonical NIC port offset, not Atlas address |
| req_wdata | in, 16 bits | byte write requires upper byte zero |
| rsp_valid, rsp_ready | out, in | hold one response until consumed |
| rsp_rdata, rsp_error | out | zero-extended byte or word, explicit rejected access |
| irq | out | active level, sticky ISR & IMR & 0x7f |

An ordinary access produces a registered response; SRAM data
reads have an additional registered response stage. Requests
must remain stable until acceptance. While a response or SRAM
read is pending, ready is false; the response data/error and
IRQ status are stable until consumption or reset. A held valid
does not repeat the accepted operation while busy. The master
must retire the accepted request before offering a new one
when ready is asserted again.

The SRAM is two 8,192x8 independent byte lanes sharing the
word index ptr[13:1], one synchronous read or write per lane
per accepted data access. Little-endian byte order: odd byte
writes route the low data byte into the upper lane, word
writes route both. No reset or combinational reads on the
arrays. Descriptor arithmetic is widened to 17 bits before
validation; RSAR/RBCR/DCR changes that would alter an
active transfer are rejected. The read pointer and count advance
on the accepted data-port operation, not on response consumption.
The PROM is generated from the MAC parameter and remains
read-only. Word transfers require even address/count.

Reset cancels pending responses, clears command/mask/descriptor
state and leaves SRAM untouched. Requests during reset are not
accepted. Reading port 0x1f resets registers with its own
acknowledged response. Errors return zero with rsp_error,
without a partial write or pointer advance. Page 0 configuration
register writes are staging only; they have no frame effects
and may be optimized out until the frame engine uses them.
A downstream wrapper must respect the ready/valid contract
and give error / reset precedence; do not connect the port
directly to an unqualified CPU strobe.

Verification: `python3 Tools/test_ne2000_probe_rtl.py` compares
75,799 generated transactions to the independent Python probe,
plus 33 directed reset/cancel/retention operations. Total
75,832 transactions / 268,969 checks PASS in Icarus 12.0,
including all 16 KiB SRAM cells in word and byte mode, PROM,
IRQ, wrong widths and direction, range overflow, page isolation,
descriptor mutation, random accesses, response backpressure
and canceled synchronous read. Wrong high-lane mutation is
caught by differential comparison. Existing probe/frame suites,
memory map and Hack oracle pass. No Quartus fit or actual RAM
inference claim.

Next M6n1c2: add bounded deterministic frame SRAM ownership
(read/write arbitration against remote DMA), then RX/TX ring
controller, related IRQ sources and matching reset/drain
contracts. Keep network exposure and canonical address window
unallocated until M6n1d.

Generic inference gate: `python3 Tools/test_ne2000_memory_shape.py`
(Yosys 0.52) performs process conversion and memory collection
without technology mapping. The two packet RAM lanes are each
confirmed as an 8,192x8 memory, with single clocked read/write
ports and uninitialized contents. A deliberately added
asynchronous read port fails the shape gate. Moving a read
to the late address can still collect into a clocked memory,
but is rejected by differential functional tests. These are
complementary checks; neither establishes actual M10K
mapping, device utilization or TimeQuest slack.

## M6n1c2 — internal frame SRAM lease and receive layout

The probe's optional `ENABLE_FRAME=1` parameter enables a private
single-clock byte port sharing the existing two synchronous SRAM
lanes. Default zero leaves all frame requests inert. It does not
expose any host or CPU address, or a mechanism to select other memory.

| Interface | Contract |
|---|---|
| frame_begin_valid/ready | claim on an edge, only started, DMA inactive, CPU state IDLE and no CPU request |
| frame_owned | exclusive ownership; all CPU requests blocked, even reset-port reads and configuration |
| frame_req_valid/ready | one byte access to NIC address 0x4000..0x7fff; read/write selected by frame_req_write |
| frame_rsp_valid/ready | one stable response until consumed; invalid range returns error and zero, no write |
| frame_end_valid/ready | release only with no pending byte operation or response; takes precedence over new RAM access |

CPU wins simultaneous idle claim/request, and a pending CPU DMA
descriptor must finish or abort before a claim. This policy may
delay a frame indefinitely under continuous CPU demand; a later
bounded frame scheduler must decide admission/fairness. Ownership
is held across the whole *trusted internal* frame operation, not
released between individual bytes. There is no timer, autonomous
end, or complete frame admission mechanism in this module.
A frame controller and probe must share synchronous reset. Reset
drops ownership/pending response without erasing any SRAM: partial
physical writes before reset are not rolled back. The future ring
controller publishes CURR/status only after complete successful
packet writes; it must not expose stale/partial packets after
reset or failure. No partially written frame is yet deliverable.
The CPU-facing probe/register behavior is otherwise unchanged.

`Hardware/atlas_ne2000_rx_plan.sv` independently implements the
M6n1b RX ring geometry and byte layout. Accept only 0x40 < PSTART <
PSTOP <= 0x80 with both BNRY and CURR in the ring, and frame length
60..1514. The number of pages is ceil((length+8)/256); reject when
it reaches the forward distance from CURR to BNRY, including
the next header page. Accepted descriptors produce the next page,
header byte count (length+4), initial NIC byte address, number
of bytes before PSTOP, and remaining bytes at PSTART. A 9-bit
page calculation prevents address alias; a single subtraction
wraps the accepted next page because accepted pages are strictly
fewer than the ring size. Result encoding: 0 invalid ring,
1 invalid length, 2 overflow, 3 accepted. All output fields
other than result are zero for rejections. Neither destination
filtering, FCS construction, SRAM writer nor ISR/CURR commit
is wired into this helper yet.

Verification: `Tools/test_ne2000_frame_ram.py` 172,145 checks;
all 16,384 bytes written through CPU, read and rewritten by
frame owner, read back via CPU, includes invalid address alias,
backpressure, simultaneous claim/CPU, active DMA, end priority,
queued CPU request, reset cancellation and disabled feature
(probe regression). `Tools/test_ne2000_rx_plan.py` 129,944
independent geometry/length vectors using a page walk, not
the RTL arithmetic. Mutants allowing CPU access during ownership
and allowing next-page==BNRY both fail. The generic memory shape
gate passes with and without ENABLE_FRAME (one clocked read/write
per byte lane). Generic Yosys check of planner: zero problems,
no state/storage cells. These results are not physical inference,
timing or actual Ethernet proof.

Next: M6n1c3 frame controller with packet input staging, destination
filtering, CRC32/FCS, bounded receive writer, atomic CURR/status/IRQ
commit, then TX snapshot and matching completion; integrate the
lease and geometry helper. Preserve the existing conservative
frame-reference behavior, reset/drain, and standalone regressions.

## M6n1c3a — bounded receive staging and FCS

`Hardware/atlas_ne2000_rx_stage.sv` is a private single-clock helper
between a future framed transport and the ring writer. It stages a
maximum of 1514 bytes in one synchronous uninitialized 1514x8 RAM.
It owns neither guest packet SRAM nor guest registers. Its caller is
trusted internal logic, not the HPS or guest CPU directly.

| Interface | Contract |
|---|---|
| start_valid/ready | one descriptor per rising edge in IDLE; 16-bit FCS-free length, station MAC in wire-octet order MSB first, AB and monitor snapshot |
| byte_valid/ready, byte_last, byte_data | exactly one byte per handshake, LAST exactly at declared last octet, bubbles allowed |
| abort_frame | cancels an active receive before any simultaneous byte; gives malformed result; producer stops offering that frame |
| result_valid/ready | immutable result until consumed: 0 malformed/aborted, 1 filtered, 2 accepted |
| frame_len, receive_status, fcs | valid on accepted result only, zero on rejection; status 0x01 station or 0x21 broadcast; CRC32 numeric, appended least-significant octet first |
| read_req/read_ready/read_index | indexed synchronous read while accepted result held; no read when result_ready releases buffer |
| read_valid/read_error/read_byte | one registered response pulse per accepted read; inactive/invalid data zero, full 16-bit index checked before truncation |

A descriptor outside 60..1514 produces immediate malformed result
with no byte acceptance. Early LAST or missing LAST on the declared
last byte produces malformed result and terminates the stream. An
explicit abort permits recovery if a source cannot supply more bytes;
a trusted scheduler must impose its own bounded timeout on a stalled
source. No auto-resynchronization or acceptance of surplus bytes:
the producer must discard the rest of a malformed frame before issuing
another descriptor. Synchronous reset discards partial/staged result,
cancels the read pulse, hides old bytes, and never clears the RAM array.

The destination test compares only the first six octets to PAR,
rejecting non-broadcast group addresses even if PAR matches; broadcast
requires AB, monitor always drops. Snapshotting the parameters at
descriptor acceptance makes staging immune to later input changes;
integration must either hold filter configuration stable through commit
or revalidate against its chosen publication policy. The reflected
bitwise CRC uses polynomial 0xedb88320, initial all ones and final
complement (IEEE CRC-32). Each accepted byte updates the accumulator
once, independent of stalls. This constructs rather than verifies FCS:
the transport has already removed it. A future wire/driver error
indication must be handled separately.

Result acceptance does not mean a ring packet was delivered. The
next helper consumes the staged block only after acquiring the
exclusive packet-SRAM lease and rechecking the current ring/layout.
Only complete successful writes may publish CURR, RSR and ISR;
abort/reset must not expose partial packets. No NIC allocation,
physical Ethernet, HPS endpoint, IRQ or CPU map changed.

`Tools/test_ne2000_rx_stage.py`: 432 offline frame cases / 521,385
checks with zlib CRC32 oracle, independent destination decisions,
min/max length and wrap-related lengths, per-byte stalls, stable
held result, snapshot filter changes, all accepted bytes read back,
invalid read index/alias, early/missing LAST, explicit abort,
midstream/result reset. CRC polynomial and LAST validation mutants
both fail the actual comparison. `Tools/test_ne2000_memory_shape.py
--rx-stage` confirms one 1514x8 clocked read/write memory and
uninitialized contents in generic Yosys; no Quartus mapping or
CRC critical-path timing claim.

## M6n1c3b — receive ring byte writer and commit boundary

`Hardware/atlas_ne2000_rx_writer.sv` connects the staging read
protocol, existing private probe SRAM lease and combinational RX
planner. It writes one byte at a time; all peers share reset. The
commit consumer is **not yet the CPU-visible register file**.
The standalone test connects the real staging, planner and probe
SRAM/CPU port but uses a trusted fixture for ring/filter and commit.
No receive delivery, ISR bit or CURR register update is claimed.

| Interface | Contract |
|---|---|
| stage_valid/result/len/status/fcs | stable staged result until consumed; accepted frame is held through write and commit |
| stage_read_req/ready/index, read_valid/error/byte | one synchronous indexed read outstanding, ordered payload bytes only |
| frame_begin_valid/ready | exclusive lease before reading geometry; cancel_pending suppresses claim and returns cancellation |
| pstart/pstop/bnry/curr | sampled with planner after successful claim; must come from the leased register-owning peer |
| filter_unchanged | trusted comparison of the staged filter snapshot to current configuration, evaluated only after claim |
| frame_req_valid/ready, frame_addr/wdata | stable one-byte write until accepted; no subsequent request until response drains |
| frame_rsp_valid/ready/error | drain each response first; error terminates without commit |
| commit_valid/ready, next_page/status/count | one immutable publication descriptor, only while lease owned and after all successful responses; consumer atomically updates guest metadata on handshake |
| frame_end_valid/ready | release after successful commit or drained error, never with byte in flight |
| done_valid/ready/result | held completion after lease release and stage consumption; result codes below |

Done codes: 0 malformed, 1 filtered, 2 invalid geometry,
3 overflow, 4 stale filter, 5 canceled before claim, 6 I/O
error, 7 commit completed. Rejected staging results (malformed
or filtered) never claim SRAM. Other rejected descriptors
or stale filter release the lease without a write. In particular,
this helper does not implement the complete reference model's
stopped/busy/invalid-ring precedence for filtered frames or their
guest error flags; the future scheduler/commit consumer handles
admission, status and IRQ policy explicitly.

Accepted layout is latched once inside the lease, including
the wrap address. Emitted packet is status, next page, count
low/high, frame payload, then FCS low octet through high octet.
A 16-bit address increments once per successful response;
after the first span, if a second span is needed, it switches
to PSTART. A read or write error aborts immediately after any
outstanding operation drains. Partial writes are not rolled
back, but remain in free pages and no commit is emitted.
A shared reset clears writer/lease/staging and suppresses a
pending publication; the physical RAM is retained. The next
valid frame can replace uncommitted free-ring data.

The writer's commit port must be consumed by the trusted local
register bank on a single rising edge, before lease release.
The receiving controller must not report successful publication
until this handshake; the result code 7 is specifically a
completed commit handshake, not an Ethernet acknowledgment.
No timeout is embedded for the trusted RAM/read/commit peers;
the integrated scheduler must prevent unbounded admission wait,
cancel before ownership when necessary, and guarantee finite
completion/drain once owned. Cancel is intentionally ignored
after claim; destructive mid-frame cancellation must instead
use coordinated reset. A healthy non-stalled payload takes
five system edges per byte (select, indexed read, capture,
write, response); header/FCS bytes take three each. For the
maximum 1514-byte frame this is 7594 payload/header/FCS edges,
plus acquisition/planning/commit/release overhead. This is a
logical upper transaction count for the non-stalled fixture,
not guaranteed real throughput, physical timing, or bus fairness.

Verification: `Tools/test_ne2000_rx_writer.py` compares 37
offline frames / 1,054,463 checks to a Python independent
page-walk layout and zlib FCS. Actual probe SRAM and staging
RTL: full 16,384-byte image read via CPU remote DMA after
every frame (606,208 bytes total), correct TX/BNRY protection,
lengths around page boundaries, wrap including 0x7fff end,
broadcast/unicast/filter, malformed and stale filter,
overflow/equal-boundary, canceled claim, request/response
stalls and stable held commit, injected RAM write response
and staging read error, shared reset midwrite/held commit
and restart. No-wrap and early-commit mutants fail actual
assertions. Generic Yosys check reports zero problems, no
latch or extra memory. CPU-visible atomic publication,
filter+ring register ownership and complete status/IRQ
integration remain the next step (M6n1c3c).

## M6n1c3c1 — optional atomic receive register publication

The standalone probe gains `ENABLE_RX_COMMIT=0` by default; the
option is effective only with `ENABLE_FRAME=1`. No external memory
or main CPU address has been allocated. Legacy probe and frame-only
tests assert a commit input without effect when the option is off.
The local CPU port in the enabled variant supplies these actual
registers (relative device byte ports, not Atlas CPU word addresses):

| Page / port | Read | Write / restriction |
|---|---|---|
| 0 / 1,2 | unsupported | PSTART, PSTOP only while stopped |
| 0 / 3 | BNRY | BNRY, including while started and no lease |
| 0 / 7 | ISR | W1C low seven bits, including PRX bit 0 |
| 0 / 12 | RSR | RCR, only broadcast bit 2 and monitor bit 5 supported |
| 0 / 15 | unsupported | IMR low seven bits |
| 1 / 1–6 | PAR station bytes in wire order | writable while CPU owns port |
| 1 / 7 | CURR | CURR only while stopped |

All new register access restrictions apply only when publication is
enabled. Reset clears RSR, PRX and other register fields (ISR.RST
bit 7 is set); SRAM still retained. A read of RSR has no side effect;
clearing ISR.PRX does not clear RSR or unrelated RDC. The mask gates
the existing level interrupt; setting PRX while masked preserves
the pending indication, unmasking exposes it.

The probe exposes rx_pstart/pstop/bnry/curr, rx_station_mac
(48-bit, first octet MSB), rx_allow_broadcast, rx_monitor and
rx_started to a trusted local scheduler; they are not new external
ports of the final board. Configuration is frozen from accepted
exclusive lease to release because no CPU request can enter.
The scheduler must compare the filter snapshot from the staging
descriptor against actual current filter after acquisition. A
changed filter rejects the staged packet; comparing equal values
means the same filter semantics, not an epoch guarantee. Geometry
is read from the exclusive owner after claim, not at staging time.

Publication uses frame_commit_valid/ready and the writer's
next_page/status/count descriptor. The trusted writer guarantees
complete successful writes, response drain and exact page-plan.
The consumer also guards descriptor shape: valid ring limits,
next page inside ring distinct from CURR and BNRY, count 64..1518,
status 0x01 station or 0x21 broadcast with AB allowed, monitor off.
It accepts only while started, leased, byte interface idle, no
simultaneous release or byte request, no prior commit in this lease,
not reset. Release takes priority; simultaneous byte and commit
requests are forbidden by the peer protocol (both blocked).
An invalid descriptor is not acknowledged: this is an internal
contract violation requiring coordinated recovery/reset, not a
guest-accessible command. The guard does not independently prove
the count corresponds to actual byte writes or recompute the
planner; the trusted writer and scheduler enforce those invariants.

On the one commit handshake edge, page1.CURR, RSR and ISR.PRX
are updated together. The same edge latches frame_committed,
which blocks another commit or byte request until end/next lease.
No guest access or ACK can race publication; CPU reads the new
metadata only after the lease is released. The byte data is therefore
never advertised before its last response is accepted. Shared
reset discards ownership/publication state and clears registers,
but not previously written SRAM.

Verification now connects the actual stage, writer, and register/
SRAM probe in `tb_ne2000_rx_publish`. Its trusted test scheduler
programs actual page-0/page-1 configuration through CPU register
requests and snapshots the actual filter; it still controls stalls,
cancellation and error injection. 37 offline frames / 1,058,353
checks, entire 16-KiB CPU remote-DMA observation after each.
In addition, the 85-check guard test covers invalid count/status/
page, masked PRX and RDC independence, byte response backpressure,
duplicate commit, priority of release, reset. Removing CURR,
PRX or the one-commit guard causes assertion failures. Generic
Yosys memory-shape collection still yields two 8192x8 clocked
lanes; no physical Quartus/Fitter or timing claim.

**Scope remaining (M6n1c3c2):** connect this validated interface in
a synthesizable RX front end (not just the test scheduler), define
bounded descriptor admission/cancellation and filter snapshot,
RXE/OVW and precedence for stopped/DMA-busy/invalid geometry/
malformed/filtered, then TX snapshot and transport. Failed writer
results currently leave RSR/ISR unchanged except unrelated
CPU operations; this differs from the reference overflow/malformed
flags, intentionally deferred. No host transport or live Ethernet,
global IRQ routing, CPU MMIO assignment or firmware driver yet.

## M6n1c3c2a — composed bounded RX front end

`Hardware/atlas_ne2000_rx_frontend.sv` composes the actual
staging RAM, ring writer/planner and RX-enabled probe bank in
synthesizable RTL; no test-only gate, injected filter value or
commit fixture lies on this path. All four blocks share one clock
and synchronous reset. The local CPU request/response port is the
same tested probe contract. Still no mapping to the Atlas CPU
MMIO bus, system IRQ, Ethernet wires or HPS endpoint.

| Interface | Contract |
|---|---|
| start_valid/ready + start_len | One FCS-free frame descriptor; accepted only in ingress IDLE, even when descriptor will be rejected |
| byte_valid/ready + byte_data/last | Only accepted while receiving; exactly one byte per handshake, LAST must match declared length |
| abort_frame | During source reception only, wins a same-edge byte; result malformed/aborted; ignored after staging/result |
| done_valid/ready + done_result[3:0] | Held terminal result, no next descriptor until consumed; no replacement on consumption edge |
| req/rsp port, local irq | Actual probe, CPU port priority over initial admission and lease claims |

Admission evaluates actual probe RX-started, frame-begin-ready and
ring geometry in this order on the accepted descriptor edge.
Stopped returns code 8; a CPU request (including coincident CPU
access), active DMA or undrained CPU response returns 9;
invalid ring returns 2. These reject before any byte acceptance,
including when length is malformed. Otherwise snapshot actual
MAC/AB/MON and start staging. The stage and wrapper both
capture filter configuration at the same edge. An accepted
frame rechecks the full snapshot after acquiring the lease;
changed values return stale-filter code 4. Equal values are
the same policy, not an epoch comparison. Filtered/malformed
staging results still bypass lease, so their filter and error
policy are not revalidated at publication in this phase.

Result codes 0..7 retain the ring writer's meanings (malformed,
filtered, invalid geometry, overflow, stale filter, canceled,
I/O error, committed). 8 stopped at descriptor, 9 busy at
descriptor, 10 idle source timeout are added at the wrapper
boundary. Source timeout or explicit abort stops acceptance
of the current stream; the producer must discard any surplus
bytes before posting another descriptor. The wrapper does not
try to resynchronize unframed data. A STOP or reset-port stop
observed before lease is sticky and overrides completion with
5 even if CPU START restores identical configuration before
completion. STOP and explicit source abort take precedence
over source timeout. CPU cannot change the probe while the
lease is owned; an external source abort after staging is
ignored and cannot interrupt packet writes. Synchronous shared
reset discards ingress ownership and held result but retains
already written SRAM. No new descriptor until done handshake,
including if producer holds start_valid while result held.

SOURCE_IDLE_CYCLES and CLAIM_WAIT_CYCLES default to 4096
each (minimum effective 1). In reception the source counter
counts consecutive missing bytes and resets on each accepted
byte; a real byte on the final allowed idle edge wins timeout.
A source that never offers a byte therefore terminates after
the finite idle budget; an uninterrupted stream is bounded by
1514 accepted octets. Maximum source wait grows with the
declared length, not unbounded data. Claim counter counts
blocked cycles while an accepted stage awaits ownership; at
the limit cancel wins, and no bytes are written. A CPU DMA
that finishes before timeout allows the frame to proceed.
These are **logical cycles after descriptor acceptance**;
no promise of availability before a descriptor handshake.
After actual lease claim all peers are deterministic internal
single-cycle/registered-response modules. Healthy maximum
packet needs 7594 byte-work edges plus finite plan/commit/
release/finish overhead; no external completion backpressure
can block lease release. A held done only delays the next ingress.
No 50-MHz hardware timing or host throughput claim.

Offline test `Tools/test_ne2000_rx_frontend.py`: 49 frames,
1,350,147 assertions, all 16 KiB CPU remote-DMA read after each
(802,816 bytes) compared against independently planned packet
with Python zlib CRC, plus partial-write retention on reset.
Production RTL path tested at source/claim bounds 64/16:
page/wrap and min/max lengths, malformed length/LAST, initial
stopped/busy/invalid geometry precedence, actual CPU request
priority, source timeout incl valid byte on final idle edge,
DMA claim cancellation/recovery, actual filter mutation and
BNRY update, stop/restart cancellation, explicit abort, abort
after lease ignored, reset midwrite/held completion, masked PRX
then W1C, consecutive unicast/broadcast in the same ring without reset. Four mutants (source timeout, claim timeout, filter
comparison, stop latch) rejected by actual assertions.
Generic Yosys check/shape passes three writable payload memories
(2×8192×8 and 1514×8; each one clocked read/write) and no latch;
small probe register arrays/PROM unchanged. No mapped FPGA
resource/timing proof.

**Remaining c2b:** failed receptions still leave RSR and ISR
unchanged (besides legitimate concurrent CPU operations).
The independent model requires RXE on malformed length and
OVW on overflow, with the precise admission/filter precedence.
Add an internal drained-lease error handshake, not an
unserialized status write from a wrapper after lease release.
Revisit rejected-stage paths that bypass claim so geometry and
error status are validated with ownership. Keep default
writer/probe behavior and previous regression intact.
TX and external integration remain subsequent milestones.

## M6n1c3c2b1: drained-lease receive fault publication

The optional RX-enabled probe now has a distinct private trusted
`frame_fault_valid / frame_fault_ready / frame_fault_kind[1:0]`
interface. Kind 1 is malformed receive (RXE), kind 2 overflow (OVW);
0/3 are never acknowledged. Both kinds require actual valid ring
geometry, started state, exclusive packet-SRAM lease, idle/drained
byte interface, no previous publication and no reset/release.
Overflow is additionally forbidden while monitor mode is enabled
(the filter rejects such valid frames before checking free space).
Malformed length can precede the filter, so RXE is allowed in
monitor mode. A simultaneous fault and success offer blocks both;
so does a simultaneous fault and byte request. Release wins.
Fault and success share the same one-publication-per-lease latch,
which also blocks all subsequent byte requests until release.

| Accepted kind | RSR on handshake | ISR sticky bit | CURR / SRAM |
|---|---|---|---|
| 1 RXE | 0 | 2 | unchanged |
| 2 OVW | unchanged | 4 | unchanged |

No CPU transaction or W1C can race this publication. The existing
IMR gates the level IRQ and W1C clears each bit independently;
PRX/RDC and other pending bits are not otherwise modified. Reset
clears register/publication state and retains SRAM as before.
The guard checks geometry and ownership, not that the trusted
producer correctly identified a malformed frame or insufficient
space. No guest fault-write command is exposed.

The existing front end and prior writer tests tie the new fault
port inactive when RX is enabled; default/frame-only modes assert
it without effect. Therefore **production ingress has not yet
begun publishing rejection reasons**: c2b2 must wire the writer
and frontend, serialize rejected-stage acquisition, honor actual
ring/filter precedence and distinguish explicit abort/timeout
from malformed input. No external connection, TX, MMIO or global
IRQ mapping changed.

## M6n1c3c2b2a: opt-in leased fault scheduling in writer

The writer adds optional ENABLE_FAULT=0. Existing writer instantiations
stay disabled. The enabled writer consumes all staging outcomes
except explicitly suppressed malformed/aborted stage results by
acquiring the exclusive SRAM lease before deciding. Suppression is
a trusted scheduler input stable with the stage result; it applies
only to stage_result=0, not to an accepted packet. The scheduler
must assert it only for intentional source abort/timeout, not a
malformed descriptor or LAST mismatch.

Decision order for the enabled writer:
- Suppressed stage_result=0: finish result 0, no claim/event.
- Cancel pending before claim: finish result 5, no event.
- Claim then validate actual geometry; invalid ring result 2.
- Malformed stage_result=0: result 0 with leased RXE.
- Changed filter snapshot: result 4 with no event, including an
  already-filtered source (never resurrect a discarded payload).
- Filtered stage_result=1: result 1 without byte operations/event.
- Accepted stage_result=2: validate stage status and length;
  trusted-peer inconsistency returns internal I/O error (6).
  Then plan; overflow (3) publishes leased OVW. Valid layout
  follows unchanged byte writer / success publication (7).
- Internal staging/SRAM response errors return 6, not RXE;
  uncommitted free-ring data remains invisible.

A separate FAULT state holds valid/kind stable until the
trusted guard acknowledges. No staging read, packet SRAM write,
success publication, stage release or done can occur during
fault offer. After the handshake, release the exclusive lease,
consume the staging result, then report completion. The
scheduler provides bounded claim cancellation (for all outcomes,
including filtered and malformed); synchronous shared reset
aborts even a held fault. Enabled writer's previous known
legacy behavior remains default when ENABLE_FAULT=0.

The actual stage/writer/probe integration fixture now exercises
this opt-in, with held fault handshakes and actual ring/filter
updates while the claim is blocked. Production frontend still
uses default-disabled writer and ties the probe fault port
inactive. Next c2b2b wires both sides and extends the bounded
claim timer and source-abort/timeout discriminator to the real
frontend. No external, CPU-address/IRQ allocation or physical
network change.

## M6n1c3c2b2b: production RX fault path composed

The single-clock production frontend now selects ENABLE_FAULT=1
and connects writer fault-valid/ready/kind to the actual NIC
probe. The complete receive operation is inside the local
stage/writer/probe composition. No HPS endpoint, real Ethernet,
Atlas MMIO or global IRQ assigned.

At descriptor acceptance the real NIC checks stopped, actual
lease-ready (CPU request, active DMA or held CPU response wins),
then current ring validity. These initial rejections consume
no data and generate no receive events. If admitted, the
frontend captures the actual filter and receives/decides the
frame. The explicit source-aborted latch is set only while
receiving active and the abort input is asserted. The existing
source idle-timeout latch is separate. Both suppress malformed
status if that is why the stage ended; STOP/reset-port stop
takes precedence and remains sticky until source completion.
An abort coincident with an initial descriptor but before the
source is active does not abort the new descriptor. An abort
after staging / exclusive acquisition cannot retract a packet.

For all nonsuppressed stage outcomes, count consecutive
blocked lease-admission edges up to CLAIM_WAIT_CYCLES (default
4096, minimum 1). The bound now includes malformed/filtered
stage results, not only accepted ones. When the bound expires,
cancel before ownership without publishing an event; if a
lease becomes ready within the bound, continue. Intentional
abort and source timeout bypass claim, even with active DMA.
A malformed stage must still revalidate actual ring geometry
inside the lease before setting RXE. Filter changes reject
both previously filtered and previously accepted packets;
overflow is evaluated only after valid frame and filter.
No external backpressure on the drained in-lease fault/commit
path; the frontend holds final completion until source
ready and cannot accept a replacement on that same edge.

| Source terminal result | Guest event / RSR |
|---|---|
| 0 malformed descriptor/length/LAST | RXE / 0, valid leased ring required |
| 0 explicit source abort | none / unchanged |
| 1 filtered | none / unchanged |
| 2 invalid geometry at either decision | none / unchanged |
| 3 overflow | OVW / unchanged |
| 4 stale filter | none / unchanged |
| 5 cancelled / claim timeout | none / unchanged |
| 6 internal I/O error | none / unchanged |
| 7 committed | PRX / 0x01 or 0x21, advances CURR |
| 8 stopped at descriptor | none / unchanged |
| 9 busy at descriptor | none / unchanged |
| 10 source idle timeout | none / unchanged |

ISR is sticky across successive packets; mask only gates
IRQ, W1C independently clears each bit. A wire receive
fault never mutates SRAM or CURR; I/O error may leave
uncommitted free-ring data as documented before. Shared
reset clears controller state and held completion, not SRAM.
This is a local offline receive path, not physical network
validation. TX snapshot/completion, host frame transport
and Atlas CPU address/global IRQ integration are next.

## M6n1c4a: TX partition planner and isolated snapshot helper

`atlas_ne2000_tx_plan` validates the complete current ring geometry
and TPSR/TBCR descriptor. TX starts at TPSR * 256, with TPSR in
[0x40,PSTART), FCS-free length 60..1514. The 17-bit exclusive
end must be <= PSTART * 256 (exact equality is permitted).
No wrap in TX; no truncation/alias on invalid descriptor. Return
valid plus the exact 16-bit address/length, both zero on invalid.
Pure combinational helper, no control, state, RAM or register effects.

`atlas_ne2000_tx_snapshot` is a private single-clock helper, not yet
a TX command consumer. At start handshake it saves TPSR/TBCR.
Once exclusive packet-SRAM ownership has been acknowledged it
validates this descriptor against the current frozen geometry.
It reads only one byte at a time through the actual frame lease
interface, copies each error-free response to a private 1514x8
clocked-write/read memory and requests no writes to the NIC.
The packet is held in the private stage, not exposed to the
consumer until the final response drains and the lease is released.

| Result | Meaning |
|---|---|
| 0 | invalid geometry / descriptor |
| 1 | complete immutable snapshot; length and indexed bytes valid |
| 2 | canceled before claim (no packet read) |
| 3 | internal ownership/read response error (partial private data inaccessible) |

cancel_pending is a preclaim guard. The trusted scheduler must
bound a blocked claim and provide bounded in-lease response
service. Once acquired, the helper completes the copy/drain or
reports an internal read error; a late cancel input cannot
interrupt an outstanding SRAM read. Shared synchronous reset
discards even partial or held complete snapshots and in-flight
responses, retaining NIC SRAM and private storage bits (not their
validity). A later layer cancels a held completed snapshot by
consuming/discarding the result. Result valid remains stable
until ready; no replacement descriptor on that same edge.
Only successful result permits synchronous indexed read pulses.
Full 16-bit index < length; out-of-range returns zero/error,
no truncated alias. Result release wins over read. Source and
consumer lifetimes do not hold the packet SRAM lease.

The actual probe fixture validates byte order, address, response
drain and immutable private bytes after rewriting original TX
packet SRAM through CPU remote-DMA after lease release; 42
offline frames / 1,350,088 checks, all 16 KiB guest-read after
each. Tests vary saved descriptor, actual geometry, preclaim
cancel, late cancel, backpressure, invalid range, injected read
error, reset midcopy/held response/held complete result, and
restart. The independent pure planner compares 512,126
descriptors across every TX page code, partition/length boundaries,
all 65,536 length values and mixed geometries.

**Remaining atomicity gate:** Immutable copy is proved only once
the helper receives exclusive SRAM ownership. The Python TX
reference snapshots at accepted CPU TXP command. Actual future
CR=0x26 acceptance must immediately reserve packet SRAM before any
subsequent CPU access can mutate the packet, while still allowing
the command response to drain. It must exclude RX lease acquisition
and route the snapshot helper as sole authorized owner until copy
release. This reservation must not depend on host consumer
readiness. Implement TXP/TSR and matching completion with a
nonrepeating bounded ticket in separate verified steps, preserving
legacy RX and DMA. No CR.TXP acceptance, TSR/ISR.PTX/TXE effects,
external endpoint or Atlas MMIO/global IRQ mapping in this helper.

## M6n1c4b1: optional actual TXP reservation and exclusive read lease

The probe now has ENABLE_TX (default 0, effective only with
ENABLE_FRAME and ENABLE_RX_COMMIT). It remains disabled in the
production RX-only frontend. In this opt-in probe, exact byte
CR=0x26 is accepted only while started, with no active remote DMA,
no previous pending TX, and a valid plan from actual TPSR/TBCR
and current ring registers. No other TX command shapes are
accepted. Invalid commands return the usual guest-port error
without a reservation, pending bit or SRAM effect.

The accepted edge freezes TPSR/TBCR, sets tx_pending and
tx_reserved, and enters the normal CPU response state. Request
ready and RX claim ready are now low, including between the
response handshake and the TX lease claim. Neither CPU request
valid nor RX claim valid may starve the reserved TX claim. A
trusted local owner observes tx_reserved and the frozen fields;
tx_begin_valid/ready grants separate tx_owned only after the
CPU response drains. RX never observes TX as frame_owned.

The TX byte interface has no write signal. It shares the existing
single-clock byte-lane RAM address mux, response FSM and read
registers, but ready/valid/response consumption are exclusive to
the selected owner. Every address must be within the frozen
half-open TPSR*256 .. TPSR*256+TBCR interval, including full 16-bit
address guard. Invalid reads return zero/error without RAM access.
A stalled response remains stable even if the RX ready input is
asserted. End handshake is permitted only with no in-flight read
or held response and wins against a new request. On release both
the reservation and saved fields clear; the CPU and RX can again
access SRAM (including the original TX buffer).

CR readback retains TXP while tx_pending; other legal non-STOP
commands and RX activity preserve it. Copy release is NOT send
completion, does not set ISR.PTX/TXE, and does not change TSR.
A subsequent TXP is rejected while pending. STOP or guest reset
port clears pending once CPU access resumes; synchronous shared
reset also clears reservation, ownership and any held response,
retaining SRAM. No actual completion handshake exists in this
substep. The optional trusted owner must eventually claim and
release; no untrusted host or real guest can enable this
incomplete internal feature. Next wire the actual snapshot helper
to this dedicated read lease, then consume bounded matching
tickets and publish actual TSR/ISR status. Do not expose
ENABLE_TX in the production frontend until those gates pass.

## M6n1c4b2: actual guest TX snapshot composition

`atlas_ne2000_tx_frontend` instantiates one TX-enabled probe and
the real private snapshot stage; raw RX lease ports are retained
for a future local receive writer. The production RX-only
frontend still uses the TX-disabled probe. The new trusted
tx_admit_ready is the snapshot stage's IDLE readiness.
Accepted CR=0x26 requires it. After acceptance, tx_reserved is
held until the copy drains; the stage accepts the frozen
descriptor once upon leaving IDLE and claims the dedicated
read-only lease after the CPU response drains. The copy may
take up to three edges per byte plus constant launch/plan/release
edges once the guest acknowledges the command. No host
consumer controls a per-byte handshake or holds packet SRAM.
No preclaim timeout is used: a stalled guest response must
drain before claiming, and coordinated reset is the only
abort during this reserved interval.

After final response and SRAM release, the stage's result and
indexed byte port are visible only while the guest TXP is
pending. The trusted consumer can hold the private result while
guest remote DMA rewrites the original payload or RX owns its
own lease. Result release wins a concurrent indexed read, but
does not complete the pending transmit; STOP/reset still clears
TXP in this partial implementation. There is no host send
completion, TSR or PTX/TXE publication.

The actual probe exposes tx_pending and tx_cancel_now. The
latter is combinational for the accepted legal STOP or reset-port
read (same width, shape, active-DMA and descriptor checks as
CPU mutation); a rejected command must not cancel. This gates
result_valid, indexed read readiness and any already produced
read pulse/data before that edge; stage result is discarded
independently of consumer readiness. Shared synchronous reset
also discards any partial or held copy. No new TXP can be
accepted while the prior stage is not idle. Old data bits
in private RAM are inaccessible absent a complete new copy.
Completion tickets and actual status publication are the next
separate gate; until then this offline composition cannot be
exposed as a working Ethernet sender.

## M6n1c4c1: actual probe TX tickets and send status

The optional TX-enabled probe now allocates a nonzero monotonic
sequence on accepted CR=0x26 only. The counter width is 64 bits
by default (local test parameter TX_TICKET_BITS, 1..64);
the exposed ticket and report/completion interfaces are always
64 bits. Allocation starts at 1, stops at all-ones saturation,
and refuses further TXP rather than recycling an identity.
STOP and guest reset-port reads invalidate pending/armed state
without resetting the sequence. Coordinated hardware reset
resets sequence, pending and all local peers together; a future
external endpoint additionally requires a non-repeating session
identity across power cycles. The pending ticket output is
zero when no pending TX or hardware reset is asserted.

New trusted local snapshot-report and completion channels each
have valid/ready and accepted. A valid/ready edge consumes an
offer; accepted indicates an actual mutation for a matching
pending ticket. Zero, wrong, high-bit alias, stale, duplicate,
and early offers are ignored (consumed when the status port can
service them). Both channels are blocked during TX reservation
or RX/TX ownership and on a guest request-accept edge. They
can operate while a registered guest response is held or a
RAM read is returning: that response is frozen, and no new
CPU register mutation occurs. This avoids starvation during
continuous polling without racing guest W1C/STOP/reset. A
simultaneous RX claim is harmless; no RX register publication
occurs on that acquisition edge.

A matching snapshot success report after copy release arms
completion, with no status/IRQ event. A matching snapshot
failure report before arming instead clears pending and sets
TSR.ABT/ISR.TXE (local copy failure, not a reported host send).
The trusted snapshot producer must prove complete bytes; this
probe boundary verifies ticket, ownership/release, and phase,
not the bytes themselves. Completion can first be accepted
on a later edge with pending and armed set. Success clears
pending/armed and sets TSR=0x01 and ISR bit1; failure sets
TSR=0x08 and ISR bit3. TSR at page0 relative offset 4 is
read-only in the TX-enabled probe (same offset written as TPSR).
Submission clears TSR (not sticky ISR); STOP freezes last TSR,
guest reset clears it. W1C and IRQ mask remain independent
of both TSR and other ISR bits. RX-only/default probe still
rejects TSR read. No unconditional success on copy release.

The direct test peer claims/releases the real SRAM lease and
supplies trusted reports, then exercises the actual guest
register bank. The composed TX snapshot frontend currently
ties off these new report/completion ports; no live endpoint,
host transmit, or global MMIO/IRQ allocation. Next wire the
actual stage success/failure to report, publish ticket with
successful immutable data, accept matching consumer completion,
and invalidate old exposed data on cancellation/completion.

## M6n1c4c2: actual local TX lifecycle through immutable snapshot

The TX frontend now connects the actual snapshot-stage result
to the probe report channel for its still-pending ticket. A
complete stage with result 1 reports success; any other stage
result reports local failure. The report is offered only while
pending, unarmed and not canceled. A guest request accepted at
the first free SRAM edge (especially STOP/reset) wins; a held
CPU response does not prevent the report. An early matching host
completion on the report edge is consumed but not accepted.

Only after the probe arms the pending ticket does the successful
private snapshot become externally visible (result_valid,
result=1, length, result_ticket, indexed read port). The public
ticket is zero outside a valid result. Consumer ready while the
raw result waits for its report must not discard that result.
A successful copy is not send completion. Consumer can release
private bytes, save its 64-bit ticket and complete later. Or a
matching accepted completion can discard an already held
snapshot. Wrong/stale/early completion offers are consumed
without state mutation on a free status edge; no host result
becomes a guest event until valid armed match.

Accepted completion and actual legal STOP/reset take priority
over result consumption and read acceptance/pulses on that edge.
The stage discards any held result independent of consumer
readiness. Response-error copy failure is reported internally
as ABT/TXE, never exposed as a payload or ticket. Shared reset
invalidates both producer and consumer session, resets the
sequence, and never authorizes reuse of a stale external
completion from a previous hardware session. A future endpoint
must carry a distinct session identity, or be provably reset and
drained together. Local completion source must hold valid and
ticket independently of result_valid (no combinational loop);
it must actually consume/copy frame bytes before reporting
success. No PHY, host networking, CPU MMIO or global IRQ route.

This closes the local supported standalone TX lifecycle. The
raw RX lease on this TX frontend remains a trusted internal
interface; the production RX-only frontend still uses a
TX-disabled probe. Composition of actual RX stage and writer
with this TX frontend is next.

## M6n1d: combined offline receive/transmit frontend

The existing RX scheduler optionally instantiates the actual TX
frontend instead of the bare receive-only probe via ENABLE_TX=1.
Default ENABLE_TX=0 preserves the original RX implementation and
ties all TX outputs to zero. Use named parameters. One NIC register
bank and the same two 8192-byte SRAM lanes serve CPU, RX and TX;
each direction has its own private 1514-byte staging RAM. No
second register/SRAM instance or raw external lease is exposed.

The receive descriptor admission gate still rejects stopped (8)
or busy (9) NICs before payload. A descriptor already admitted
before TXP can receive bytes in the separate RX stage during TX
reservation. The CPU wins an idle-edge arbitration against the
RX claim; a TX reservation excludes both CPU and RX until copy
release. The default combined claim bound TX_CLAIM_WAIT_CYCLES is 8192 clocks
(original CLAIM_WAIT_CYCLES=4096 without TX): a 1514-byte copy takes more than 4096 clocks.
This is a wait budget, not a promise of service under continuously
backpressured CPU responses or guest requests. Claim timeout
returns 5 with no RX error interrupt. A held TX result cannot block
RX or CPU access after the actual copy lease drains. TX status
completion waits for a drained RX lease; matching completion then
publishes PTX/TXE while preserving unrelated RX events. Shared
reset cancels both stages and retains packet SRAM. This remains a
single-clock trusted local interface, not a live network endpoint.
An external endpoint still needs coordinated session identity,
bounded buffering, validated descriptors and completion provenance.

Acceptance:
- `python3 Tools/test_ne2000_full_frontend.py`: actual
  CPU port, independent packet FCS oracle, concurrent RX/TX,
  maximum TX copy, claim timeout, status ordering and SRAM rereads.
- `python3 Tools/test_ne2000_rx_frontend.py` and the same command
  with `--enable-tx`: identical 72-frame receive suite.
- `python3 Tools/test_ne2000_memory_shape.py --full-frontend`:
  generic memory collection, two 8192x8 lanes and two 1514x8
  private memories; one clocked read/write per memory, no latches.
  Not a Cyclone V mapping or timing sign-off.

## M6n2a: offline host-link reference

The [local host-link contract](atlas_ne2000_host_link_v1.md)
and [executable reference](../Tools/atlas_ne2000_host_endpoint.py)
define strict direction-specific session/sequence and session/ticket
identity, bounded one-frame slots, ordered bytes, result retention
and phase-specific timeout. The trusted sink can accept exactly
once per definitive outcome, or backpressure without side effects;
ambiguous sink failure quarantines TX until a new coordinated
session. Link loss invalidates old envelopes without inventing NIC
status; no raw host address is exposed. Reference uses the independent
untimed NIC model, not actual RTL or real networking. Wire encoding,
synthesizable bridge, persistent session provisioning, actual HPS
transport, IRQ and hardware timing remain open.
