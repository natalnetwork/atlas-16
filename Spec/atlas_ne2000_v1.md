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
