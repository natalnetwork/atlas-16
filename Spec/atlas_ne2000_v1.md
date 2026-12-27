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
