# Atlas-16 HPS DDR3 backend (M3h1)

## Decision and scope

Retain the external XSD v2.5 controller as an optional backend, while
adding a backend for the DE10-Nano's fitted 1 GiB HPS DDR3 (32-bit
physical data bus). The external module is not a requirement for this
profile. Do not attach a suspect external module during the HPS test.
The Classic/Hack+ instruction set, 128 MiB banked word map, video,
sprite, audio, blitter, CPU and shared burst-arbiter contract are unchanged.
The actual DDR3 latency and contention must be characterized separately.

## Existing evidence

The DE10-Nano User Manual, section 3.7.4 (DDR3 Memory), specifies
1 GB, two x16 DDR3 devices. The repository's checked-in Stage A
`hack_hps_sys.qsys` already configures an HPS 256-bit Avalon-MM
bidirectional `f2h_sdram0_data` at 50 MHz, connected to a debug master.
The accompanying `.sopcinfo` declares 27-bit WORD address, 256-bit
read/write data, 32 byte enables, 8-bit burstcount, waitrequest and
readdatavalid. Use this dedicated fabric-to-SDRAM route, not a Linux
per-word RPC or the indirect FPGA-to-HPS bridge. See Altera AN 796,
[FPGA-to-HPS SDRAM access](https://docs.altera.com/r/docs/683360/18.0/an-796-cyclone-v-and-arria-v-soc-device-design-guidelines/fpga-to-hps-sdram-access).
The Stage A generated metadata is evidence of interface settings, not
physical access in a new Atlas bitstream.

## Data transport

A 128 MiB Atlas address window has 2^26 16-bit words. Its native DDR
line is 32 bytes / 16 Atlas words. The source-only
`atlas_hps_ddr_backend.sv` requests one 256-bit native line at a time,
returns up to 32 ordered 16-bit words across one to three aligned lines,
and writes only the selected 16-bit lane using its paired byte enables.
It accepts at most one outstanding command, holds Avalon commands while
waitrequest is asserted, captures delayed or same-edge readdatavalid and
holds Atlas response data under backpressure. Zero, overlong,
cross-window, disabled, or multiword write requests return a terminal
error without issuing an Avalon command. Write acknowledgement means
acceptance by this ordered interface, not persistence on external media.
No cross-request cache is assumed. The 50 MHz Atlas word interface
caps the ideal steady data rate at 100 MB/s; actual throughput is not
measured and must include contention, DDR/bridge latency and arbitration.

## Mandatory physical gates

1. An HPS boot image with a **reserved, exclusive 128 MiB region**;
   actual physical base not guessed or hardcoded. Confirm device tree and
   Linux reservation, no aliases/overlap with kernel, CMA, firmware, or
   peripherals; do not map arbitrary physical addresses. Define ownership
   and coherency explicitly. Gate bridge enable on HPS calibration,
   verified reserved region and actual generated metadata. An ordinary
   debug master with arbitrary DDR access must not be a release feature.
2. Separate derived Platform Designer system and verified generated
   address units/widths, same-clock ports and reset relationship. No
   HPS access before review. Source `window_enable` and `window_base_line`
   only from verified board/HPS provisioning, never from Hack+ guest.
   Capability changes are allowed only after quiesce; reset must drain or
   reset the corresponding HPS port, not discard unreturned reads while
   reusing it. The standalone adapter assumes its Avalon peer shares reset.
3. Board build with external XSD removed and GPIO pins unused/safe,
   exact pins, all timing corners, HPS memory calibration and bridge
   availability. Standalone bounded diagnostic restricted to reserved
   scratch region, including all lanes, boundaries, and DDR/HPS workload.
4. Full 128 MiB exhaustive scan limited to the reserved region, then
   video deadline test with CPU, blitter, audio and sprite contention and
   realistic Linux traffic; compare latency/throughput and sustained
   frame integrity. Keep XSD path unchanged and separate.

The logical adapter is not yet attached to the full top and is not a
hardware-ready SOF. The memory-reservation/enable and board reset contract
is a required next step, not an optional convenience.

### M3h2a — device-tree metadata review (not provisioning)

The future HPS-specific DT reserves one static 128 MiB region with an
empty `no-map` marker and a unique project-specific compatible
`natalnetwork,atlas16-ddr-window`. A sole explicit owner with compatible
`natalnetwork,atlas16-ddr-owner` references that reservation through a
unique `memory-region` phandle. These are proposed project bindings,
not existing stock Linux drivers. The base must be selected from a
reviewed actual board boot layout, not copied from test fixtures.

`python3 Tools/verify_hps_ddr_reservation.py DT_PROPERTY_DIRECTORY`
reviews a provided unpacked device tree (big-endian property files,
e.g. an exported booted DT), supporting 1/2-cell address and size.
Requires root/child identity-addressing, exact span and alignment,
physical DDR bounds and declared memory containment, non-overlap with
all static enabled reservation siblings, no reusable/CMA/dynamic
reservation, and exactly one explicit owner. A dynamic sibling is
rejected pending independent boot-time reservation evidence. Emits a
candidate byte base and line base but `physical_access_allowed=false`.
It neither modifies the boot tree nor reads physical memory; the real
kernel must still confirm reservation success and ownership, including
firmware use, boot/memblock exclusions, CMA and HPS bridge readiness.
See the [Devicetree Specification, reserved-memory](https://devicetree-specification.readthedocs.io/en/latest/chapter3-devicenodes.html).

### M3h2b — capability, quiescence and reset boundary

`atlas_hps_ddr_guard.sv` wraps the actual backend, starts disabled and
will latch a valid base only on explicit trusted `enable_request` with
`cfg_verified` and `hps_ready`. Guests cannot configure it. Reprogramming
while enabled or pending is rejected. Before releasing/reprogramming the
reserved region or resetting an Atlas client, assert `quiesce_request`
continuously and wait for `quiescent`, while the client continues consuming
responses. No new request is accepted during quiesce; accepted native
commands obey waitrequest and drain at the original latched base, including
multi-line reads and held terminal responses. Loss of readiness blocks
new work and requires explicit fresh enabling after draining. If the HPS
port cannot finish, the reservation must remain owned until the corresponding
HPS Avalon **peer** reset; no local timeout is allowed to free it prematurely.
`port_rst` may be asserted only with this matching peer reset. A board reset
controller has to prevent KEY/mode/guest reset from discarding accepted
responses before quiescence. This contract is not yet attached to the top.

### M3h2c — distinct protected Platform Designer source

`python3 Tools/prepare_hps_ddr.py NEW_EMPTY_OUTPUT_DIRECTORY` derives
`atlas_ddr_hps.qsys` plus local `ip/` from the existing checked-in Stage A
source and extended mailbox derivative. The three debug Avalon masters
are removed, including the direct raw F2SDRAM and indirect HPS masters.
HPS/DDR/clock configuration remains unchanged. The sole source connection
to `hps_0.f2h_sdram0_data` is `ddr_guard.ddr_master` at byte-map base zero;
the component implements its bounded 27-bit line addressing and not an
unrestricted JTAG conduit. `ddr_ctrl` exposes only the Atlas request/reply
and trusted configuration/quiescence signals. Guard's reset sink uses
`hps_0.h2f_reset`, **not** KEY or guest reset; both memory master and HPS
data port share `clk_0.clk`. The unconnected indirect F2H slave may need
separate explicit disable/tie-off during actual Qsys validation; confirm
no generated connection or external export. Qsys 25.1 generation is still
required: inspect real `.sopcinfo`, generated Verilog ports, addressing
and reset adapter, and verify no unguarded memory path. No hardware pins
or Qsys-generated files are claimed by this source-only derivation.

### M3h2d — generated interface review gate

`python3 Tools/verify_hps_ddr_generated.py ACTUAL.sopcinfo ACTUAL.v`
checks the generated distinct system name, inherited extended mailbox
map and identity conduit, guard master port roles/address units/widths,
HPS bridge expanded native interface and one direct guarded connection,
zero base, shared clock and HPS peer reset. Its top-level HDL review
requires the exact protected conduit widths/directions and rejects raw
DDR/indirect Avalon exports or generated JTAG Avalon masters. The native
4 GiB port address span remains distinct from the physically fitted 1 GiB
and exclusive 128 MiB capability. This is metadata review only and must
not be used as evidence of actual memory ownership, board fit or physical
access permission. Synthetic fixtures adapt the real Stage A schema;
actual generated system must be separately reviewed.

### M3h2c-R2 — actual Platform Designer read/validation findings

First real generation reached system validation but reported three
source issues: extra `connection` elements after `interconnectRequirement`,
custom component types not found in the IP catalog, and HPS reset
exported while connected. R2 inserts connections before requirements,
sets actual local QPF/QSF project and separate `ip/<component>/` discovery
paths, and uses the installed Qsys package rather than pinning discovery
to an exact package version. Remove independent HPS reset export; expose
`ddr_ctrl_port_reset_active` as the actual guard's peer-reset state to
its board client. R2 source/RTL/metadata fixtures pass. Actual generation
must be repeated to confirm the IP discovery correction and any further
Quartus validation requirements; no hardware error is inferred.

### M3h3a — actual Atlas top, client reset isolation

`atlas16_top` has a distinct opt-in `USE_HPS_DDR` profile, mutually
exclusive with XSD. It keeps default and XSD paths and CPU/MMIO unchanged.
The top connects its existing five-master burst bus to the **bounded**
Atlas-side guard conduit through `atlas_ddr_client_bridge`. A local
KEY/mode reset cancels any nonaccepted request, discards old client
responses while continuing to drain accepted guard transactions, then
allows the new client generation. Only matching HPS peer reset resets
the bridge tracker and forces Atlas reset; neither KEY nor guest reset
resets native DDR. Guard remains enabled across local reset, and Classic
mode cannot initiate DDR reads/writes. For releasing the physical window,
assert guard quiesce, reset/quiesce the Atlas client, wait for both guard
quiescent and client drained, then revoke the old capability; keep the
reservation until that boundary. Start a fresh Atlas/client session
before changing aperture. Real HPS-side provisioning remains required.

A full Atlas CPU program under an independent sparse native-line model
checks two widely separated banks, blitter fill/readback, video bursts,
accepted native command stalled across KEY reset, old-command drain,
Classic isolation and fresh Hack+ session. All test addresses/capability
values are synthetic, not a physical reservation or target hardware.

R2 actual Qsys run found both custom IP types and no longer reported the
XML/reset export errors. Component elaboration stopped specifically on
`ANALYZE_HDL`, unsupported after Qsys 13.1. Removed that legacy property
from both explicit-port component files; the remaining missing-port
messages are downstream of the aborted Tcl evaluation. No interface
logic changed. Repeat actual generation to identify any remaining issues.

## M3h4a — standalone HPS DDR board diagnostic

The first board artifact is a **fit-only** diagnostic project, not the
full Hack+ CPU. Reuses the verified independent HDMI status/raster and
four-pass full-address scanner. The actual generated `atlas_ddr_hps`
interface is connected through 99 named ports; the 64 dedicated HPS
memory/I/O bindings come from the original Stage A board wrapper. The
38 FPGA pin locations come from the earlier physically tested HDMI/LED
diagnostic (no external XSD GPIO); 304 HPS electrical assignments retain
the original Stage A configuration. The SDC uses the proven diagnostic
pixel phase and provisional HDMI budget; actual HPS generated timing and
Quartus fitter reports must be reviewed. No XSD module should be attached.
FPGA HDMI initialization is an option; avoid simultaneous independent
HPS control of the same HDMI I2C bus on the actual boot configuration.

### Trusted host diagnostic ABI (not physical access authorization)

The already generated 128-byte extended HPS mailbox at candidate
0xFF209000 is used without changing its Avalon agent. Standalone
diagnostic identity is DDR1 (`0x44445231` at word 0); legacy AT16/ABI
identity at words 31/30 remains the generated mailbox's contract.
This diagnostic has no Hack CPU or guest-writable capability bus.
The privileged HPS host must prove the booted kernel/firmware's exclusive
128 MiB no-map reservation, DDR calibration, bridge readiness and actual
bitstream before touching the physical MMIO aperture. None of those
conditions are inferred from the source-fit package.

Mapped raw word writes: stage verified physical **byte** base at word 3,
exact 32-bit ARM command `0xa716dd11` at word 0. Hardware range/alignment
checks and latches capability into the guard; client stays locked. Read
word 11 (accepted native 32-byte line base), word 1 status and check the
exact base before sending separate START (`0xa716dd13` at word 0). Only
then may scanner overwrite the reserved region, four 128 MiB write/read
patterns. REVOKE `0xa716dd12` requests client reset and guard drain; do
not release reservation until guard-quiescent and client-drained status
both asserted, enable/verified low. Neither a timeout nor local KEY
reset can release ownership while peer transaction remains accepted.
Matching HPS peer reset clears authority; no automatic re-enable.

Read word 1 high byte = 0xd3, status bits 23:16 respectively staged,
transitioning, hold, rejected, verified, client-drained, guard-quiescent,
active-enabled. Low diagnostic state carries state_code, DONE, errors,
guard-enabled. Words 2..10: position, written, verified, errors, first
word address, first expected/actual, last word, last expected/actual,
packed pattern phases; word 11 accepted base in native lines. This is
for standalone diagnostic, not classic loader semantics. Hardware can
check aperture bounds, not whether Linux actually reserved it: that
proof is a mandatory software and boot gate.

`Tools/package_hps_ddr_diag.py` builds a **private** portable ZIP from
owner-provided verified generated Qsys and our board/diagnostic sources.
It checks exact generated ports, three copied project RTL files,
portable relative QIP paths and independent simulation; no vendor
files or private generated archive are committed to the public branch.
User compiles `hps_ddr_diag` only, submits Fitter/Timing Analyzer reports;
no .sof loading before review, and no data access before boot validation.

### M3h4b — abstract ordered host diagnostic service

`Software/tools/atlas_ddr_diag_host.{c,h}` orchestrates the diagnostic
through the existing callback-only ordered HPS word bus. It requires a
trusted platform layer's explicit verified window facts (exclusive
kernel reservation, no-map, firmware clearance, bridge calibrated/ready,
matching bitstream). Rejects wrong size/range/alignment and identity;
checks diagnostic DDR1 and generated AT16/ABI, idle hold/quiescence. It
stages and arms, verifies actual latched line base and protected hold,
then offers separately invoked START. No automatic replay of ambiguous
ARM/START; reservation remains required after uncertain operations.
Poll returns full PASS only for stable DONE, exact 268,435,456 written
and verified words, consistent status and zero errors; partial/small scan
must never be reported as full PASS. Revoke confirms both drain flags
and absence of active/verified/transition; an uncertain revoke cannot
release the physical region. The API opens no devices, maps no addresses
and does not establish proof itself; actual platform/readiness driver
remains a physical validation gate.

Host mock 80 checks and actual C→Avalon agent→diagnostic→guard→native
line model 52 assertions pass; 31 reads/4 writes, no accesses before
START, complete synthetic 64-word scan correctly rejected as full-size
PASS, explicit safe revoke. No live HPS register transaction.

### M3h4c — read-only HPS boot evidence

`sh Tools/collect_hps_boot_evidence.sh NEW_OUTPUT_DIR` on an actual
DE10-Nano ARM HPS collects only relevant DT memory/reservation/owner
properties, related boot memory log and resource-map ranges, memory
command-line options, FPGA manager/bridge state and board identity.
No device-file/MMIO, boot config change, FPGA programming or bridge write.
It refuses non-ARM/wrong-board identity and existing output. Unrelated
DT MAC/serial properties and unrelated command-line text are omitted;
missing/unreadable logs are noted, never treated as proof. Results are
read-only evidence for selecting and reviewing an exclusive memory
reservation. The explicit `--fixture` option is a synthetic-test mode
and marks its output as such, never proof of live boot. Real boot and
reservation evidence still needed before the host service can arm DDR.

### M3h4d — actual compilation, critical pin/timing review

Quartus Lite full compile succeeds; the generator's HPS DDR P0 report
shows positive margins. Its critical warnings say 72 pins have no exact
location and RZQ has no exact location. Altera [AN796 §3.2.2](https://docs.altera.com/r/docs/683360/18.0/an-796-cyclone-v-and-arria-v-soc-device-design-guidelines/hps-i/o-settings-constraints-and-drive-strengths)
states HPS locations are managed by Platform Designer, and the generated
HPS memory pin-assignment script sets I/O/termination. The original Stage
A fitted HPS DDR positions match the DE10-Nano User Manual table 3-18
(all 72 physical signals) exactly. Do not ignore the current warning:
compare actual `.pin` to those locations including RZQ and check all HPS
and FPGA I/O standards, applicable ignored assignments, TimeQuest clock
coverage and all corners. This evidence is necessary in addition to
actual boot/reservation readiness. `Tools/audit_hps_ddr_fit.py ARCHIVE.zip`
accepts optional `--hps-margin CSV` if Quartus saves HPS P0 margin in a
separate directory. It reviews numeric margins and physical pin report,
not SOF electrical proof; inspect detailed warnings separately.

### M3h5a — full board source integration and host-controlled boot

The source-only `Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv`
connects the tested Atlas core to the same protected, generated HPS system
as the isolated diagnostic. It exposes no XSD pins or direct raw DDR
master. The capability controller holds the client in reset until an
explicit ARM/readback/START sequence. Revocation holds the client again;
the separate DDR transaction tracker drains accepted replies before
ownership can be released. The full profile identifies itself as ATD1
while held; word 11 reads the accepted native line base during that hold.
Legacy mailbox semantics resume after START. An opt-in power-on CPU
halt prevents instruction execution from uninitialized ROM after release;
the trusted host must load the ROM and explicitly issue RUN. Default
Classic and existing test profiles retain their original boot behavior.

Tests: 70 legacy/core RTL regression cases; actual top DDR path 1917
checks; reset-safe bridge 27 checks; optional initial CPU halt 11 checks.
Both wrappers elaborate against the exact 99 generated HPS port
declarations, with 64 reused physical HPS bindings; this is interface
elaboration, not a Quartus fit or board test. The full board wrapper has
no physical QSF yet: standalone DDR pin/electrical review, firmware/Linux
boot reservation, physical DDR diagnostic, HDMI and external GPIO
validation remain prerequisites. No full-board SOF is supplied.

### M3h4e — completed diagnostic fit report

The actual complete Quartus 25.1 Lite report now verifies all 158 pins
(120 HPS and 38 FPGA) against the reference, including DDR3 RZQ at D25
with SSTL-15 Class I. No location/direction/I/O standard mismatch.
Fitter reports 2,158 ALMs (5%), 2,672 registers; ignored assignments
are eight generated hard-DDR-PHY Fast Output Enable Register entries.
The read-only gate verifies 92 fabric/clock timing rows (all zero TNS),
32 hard-memory PVT rows, 50 MHz system clock and 25 MHz scanout/forwarded
HDMI clock. Minimum FPGA setup/hold slack is 5.047/0.107 ns, minimum
hard-DDR setup/hold margin 0.165/0.076 ns. Hard-memory margins come
directly from the named same-build STA summary, not an earlier CSV
or raw pre-common-clock-pessimism-removal timing. The optional CSV
must agree if both sources exist. Tests include negative, duplicate,
incomplete, wrong-instance and conflicting native summary fixtures.

The report still lists three unconstrained hard-HPS peripheral clocks
(USB and two I2C ports), peripheral I/O, JTAG terminals, six LEDs,
two synchronized open-drain HDMI-I2C pads and partially constrained
KEY reset. HDMI pixel outputs and DDR PHY timing are constrained and
positive, but the diagnostic is not full HPS peripheral/board signoff.
No hardware programming has been authorized by this report. Actual
HPS boot, initialized DDR, exclusive 128 MiB no-map reservation,
trusted bridge readiness and controlled physical scan remain gates.

### M3h4f — boot evidence archive review

`Tools/review_hps_boot_evidence.py BOARD-EVIDENCE.tar.gz` reviews the
read-only collector's archive in a disposable directory. Bounded
regular-file-only reading rejects path traversal, links, duplicate
members and oversized input. It cross-checks the ARM/DE10 identity,
reports the captured Linux memory arguments, resource-map System RAM
ranges when visible, and the explicit device-tree ownership review.
A candidate is independently noted as outside Linux System RAM only
if the DT reservation is valid and actual resource addresses are
visible, not zero-redacted. Existing MiSTer boot is not an Atlas memory
ownership claim: Linux-excluded memory may still belong to firmware,
video/scaler or another process/core. No missing datum is assumed,
no candidate is invented, and physical access remains prohibited by
the review result. Eight synthetic archive/identity/range/security
fixtures and existing 20 DT ownership cases pass. Actual boot evidence
must still be obtained; no physical action permitted.

### M3h4g — separate Atlas boot-card image builder

Actual read-only MiSTer 5.15.1 ARM boot report confirms stock Linux
uses lower 511 MiB, the three FPGA bridges are enabled, but no Atlas
DT reservation exists. The original card is not modified. The new
file-only builder uses the official pinned MiSTer 2025-04-02 release
(three verified original file SHA-256 values). Its actual U-Boot
environment expects FAT partition 1, raw A2 bootloader and
`linux/zImage_dtb` with appended DTB at zImage-declared offset. On a
separate boot profile the cold-boot default `menu.rbf` is the Atlas
diagnostic, not MiSTer. The FPGA DDR guard defaults disabled.

The modified DT declares exactly 128 MiB at 0x30000000, with no-map and
a single named Atlas owner; this candidate lies within the board's
declared 1 GiB and outside the stock Linux 511 MiB limit. Actual
bootloader/kernel exclusion remains to be verified on the live board.
The copied DT disables MiSTer framebuffer and SPI-audio nodes. The
copied ext4 rootfs removes MiSTer launch and user-startup and unused
FTP/Samba/Bluetooth services, retains Ethernet DHCP and SSH, and has
a unique generated root password and SSH host keys (private, never
committed). Actual original and modified ext4 images pass e2fsck;
changed DT identity, reservation and no-map values and disabled
peripherals verified, untouched zImage bytes preserved. MBR format
tests and full file-only FAT/MBR/bootloader assembly with an explicitly
non-bootable synthetic bitstream passed. Real RBF must be generated
from the reviewed diagnostic SOF; no board boot proof yet. The builder
never accesses block devices, never enables DDR, and cannot authorize
physical memory use.

### M3h4h — read-only physical mailbox probe prepared

The R1 boot image contains the independently reviewed diagnostic RBF
and the reserved-memory DT/root profile; the image was assembled and
verified offline with exact bootloader/FAT file readback. Actual boot
is still awaited.

For the next stage the read-only HPS collector includes the dedicated
profile markers, the count only of MiSTer processes (not other
process names), and the diagnostic menu RBF checksum. The archive
reviewer reports these as optional evidence. No automatic ownership
determination or data access.

The optional native read-only ARMv7 mailbox program accesses exactly
the generated 0xFF209000 register aperture via O_RDONLY/O_SYNC and
PROT_READ, with aligned 32-bit device reads and ARM memory barriers.
Before even opening the character device, it requires the dedicated
root+DT profile, DE10 model, fixed 128 MiB no-map DT window and owner,
disabled MiSTer framebuffer/audio, stock lower-511-MiB command line
and resource map, and enabled bridge/FPGA manager states. It reads
only the identity/status/base words. The abstract probe accepts
only stable DDR1 + AT16 ABI, disabled/held/quiescent/drained guard,
zero staged/base/rejection and no active client. The callback has
no write method; it cannot arm, start or revoke, and it maps no DDR
data memory. The x86 build refuses even opening MMIO.

11 probe mock cases, existing 80 host diagnostic control cases,
actual C→Avalon→guard/DDR model co-simulation 59 checks (37 reads,
4 writes, the writes belong only to the original simulated test),
9 boot archive cases, and collector regression passed. The native
program cross-compiles statically for ARMv7 hard-float, no interpreter;
actual HPS invocation is gated on review of the real R1 boot report.

### M3h4i — bounded abstract diagnostic execution

The host API can perform an entire scan using the existing ordered
callback bus. It requires the complete trusted boot/window proof and
a stable disabled probe, then arms/readbacks, starts once, polls only
for a caller-bounded number of observations, and returns terminal
counter status, timeout or cancellation. Neither success, cancellation,
timeout nor ambiguous delivery automatically releases the exclusive
reservation. The caller must explicitly revoke and verify dual drain;
this lets the actual HDMI result remain visible for inspection before
revocation resets the diagnostic. No physical transport or write
permission is added by this abstract function. Tests: 195 host mock
checks including success/error, missing proof, timeout, cancellation
and uncertain START; 120 real C/Avalon/RTL co-simulation checks,
88 reads/8 writes over two synthetic runs, both appropriately reject
a short scan as full-size proof. Actual R1 boot remains awaited.

### M3h4j — separately compiled, R1-pinned diagnostic invocation

The default ARM mailbox program remains read-only. An explicitly
separate build option adds a bounded diagnostic runner; without a
compile-time known RBF SHA-256 it cannot enter the write path. This
runner requires the *reviewed current boot ID*, expected pinned RBF
hash and explicit erase acknowledgment, and rechecks the R1 DT/root
markers, resource map, bridge/manager state, the actual on-card RBF
hash, absence of MiSTer and other open MMIO mappings, and a process
lock. It first opens only a read-only mapping and proves identity and
stable disabled state. After rechecking the boot and owner, its only
writable location is the 128-byte mailbox aperture; writes are
allowlisted to the fixed 0x30000000 staging value and exact three
capability commands. It never maps a DDR data address. The runner
polls the full-scan counters at one-second intervals, prints terminal
data and holds a completed image for inspection for up to 60 seconds,
then explicitly revokes and verifies drain. Ctrl-C/stop, timeout or
uncertain operations cannot silently release the reservation. An
uncertain revoke reports a failure and requires keeping reservation
and hardware unchanged. R1 boot evidence now carries the boot ID
(private operational correlation, no credentials).

Both builds cross-compile statically for ARMv7, and both reject
wrong invocation/non-ARM platform. The 195 mock / 11 probe /
120 C/Avalon/RTL co-simulation checks and 9 archive fixtures pass.
The read-only build contains no controlled-erase mode. The write
build is NOT delivered for use until the actual R1 boot, kernel
reservation, firmware ownership and read-only mailbox probe have
been verified. No physical test is claimed.

### M3h5b — stable full-profile identity and protected ROM lifecycle

The full board (not the DDR1 diagnostic) now keeps the read-only
ATD marker in the high 24 bits of command word 0 across capability
START. Held clients report ATD1 and expose accepted line base in
word 11; released clients preserve the legacy command low byte and
all other mailbox words. This lets a host distinguish full ATD from
diagnostic DDR1 even after release. Full-board source still has no
physical QSF or Quartus fit.

The separate `atlas_ddr_full_host` abstract service validates ATD
identity, complete window proof, closed guard and base readback,
then START waits for the actual boot-held CPU to acknowledge its
loader-ready state. It gates every existing ROM loader transaction
on active protected profile status and preserves ownership until
explicit revoke/dual drain. The loader never issues RUN after a
detected failed transfer or lost guard. Uncertain actions are not
automatically retried; Classic ABI unchanged outside full profile.
These are the existing word bus callbacks, not a physical driver.

Tests: 66 mux/identity assertions; 50 host lifecycle and failure
checks; C→real Avalon agent→capability controller→real Atlas CPU
and protected DDR synthetic native line co-simulation 433 checks,
380 reads and 36 writes. Verified no instruction retirement before
explicit ROM/RUN, Hack+ bank word 42 round-trip to internal RAM,
then successful revoke. Icarus reports the existing timer unique
case X warnings at initial simulation time 0 and 10 ns; these are
reported, not ignored as real hardware faults. Both board sources
elaborate against all 99 actual generated HPS port declarations,
no full board physical fit or HPS DDR validation claimed.
The complete previous 70-case RTL regression passed unchanged, as did
the targeted 1917-check actual DDR top and 11-check boot-hold tests.

### M3h5c — optional core PCM to HDMI AV transport

The real Atlas core now exports its signed PCM mix, muting it in
Classic mode and reset. An opt-in synchronous HDMI transport fault
event contributes to existing Hack+ audio-fault IRQ source zero;
legacy profiles ignore the input. The full-board wrapper has an
optional AV profile (default video-only) using the existing qualified
I2S CDC/serializer and a single AV I2C owner. It accepts actual core
PCM (not diagnostic tone data), gates samples until successful
configuration and PLL readiness, and latches/mutes on fault with
one IRQ event; the default profile still has its original video-only
I2C setup and idle audio outputs. A real generated audio PLL is a
physical prerequisite, not fabricated by RTL.

Tests: isolated AV owner 2,485 assertions, 147 I2S slots, two
one-shot failure events; real core register exercise 324 assertions
for signed PCM output, Classic isolation and source-zero IRQ. Full
board default and AV variants elaborate against the exact actual
generated HPS 99-port declaration stub. The AV variant uses only
the explicitly simulation-only PLL fixture; no real PLL or fit,
no physical audio sink, no GPIO pin use claimed. The 433-check
full protected CPU/ROM/DDR co-simulation and prior diagnostic tests
still pass. Full-board physical pin/clock/CDC/PLL constraints remain
separate future gate behind the standalone real DDR test.
A review-only 52-pin full-board FPGA manifest is in
`Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv`: all 52
signals, directions and 3.3-V assignments match DE10-Nano User Manual
tables 3-5 through 3-13 and do not collide with the 120 reference
hard HPS pins. It includes GPIO0 legacy audio and GPIO1 UART/MIDI;
this is not a QSF or permission to drive external wiring. The first
full board profile must leave GPIO0 high-impedance by default (XSD
may otherwise conflict) and require explicit opt-in for legacy audio;
HDMI audio/PLL timing and GPIO electrical interfaces must be validated.
The source wrapper now implements that conservative default: legacy
GPIO0 audio is high-impedance unless ENABLE_LEGACY_GPIO_AUDIO is
explicitly set; UART/MIDI remain 3.3-V logical interfaces (external
level conversion/isolation required as appropriate). Video-only HDMI
configuration failure joins the full-board diagnostic fault LED.
All 70 previous core/legacy RTL cases passed again after PCM/IRQ
integration. The actual generated-interface elaboration and pin
audit were rerun after the GPIO high-impedance default.

### M3h5d — full-board video-first fit project

The full board opts into the tested falling-edge divide-by-two pixel
clock, matching the diagnostic's 10 ns phase and inverted HDMI
forwarded clock. Core default remains the original rising-edge phase.
The actual CPU/guard/native-line fixture passes both configurations
(2,496 rising and 2,494 falling checks with identical bank/blitter/video
transactions). The previous complete 70-case RTL regression passes.

`Tools/generate_hps_full_board_project.py` generates a review-only
Quartus 25.1 Lite video-first project with 52 exact board-reference FPGA
pins and 304 reused generated HPS electrical constraints. It keeps
unused pins tri-stated, explicitly disables the audio PLL profile and
legacy GPIO0 drive, and uses the phase-specific 25 MHz generated clock
and provisional datasheet-based HDMI external delays from the reviewed
diagnostic. No blanket false paths. UART/MIDI inputs are weakly pulled
up for idle-high with no external cable. Physical clock coverage,
CDC, reset/external timing and ignored assignments still need review.

`Tools/package_hps_full_board.py` uses only owner-provided actual Qsys
metadata/source and matching guard/backend/agent. Portable source ZIP
was built privately, every file read back by hash, and the exact
packaged RTL source set elaborated against actual 99 HPS interface
declarations. This is fit-only: no real full-board Quartus fit,
no actual audio PLL or physical HPS DDR acceptance.
`Tools/audit_hps_ddr_fit.py --full` checks the separate full revision,
172 expected pins and numerical PVT timing; six synthetic full cases,
19 diagnostic fixtures and the actual previous diagnostic report pass.

## Compressed FPP x32 boot and dedicated runner revision

The standard DE10-Nano MSEL[4:0]=01010 selects FPP x32 with
compression enabled (Altera Cyclone V HPS TRM table 27, Terasic
Getting Started Guide section 2). Cyclone V SE A6's uncompressed
configuration file is 56,057,632 bits (Altera device datasheet
table 65). A plain SOF conversion may therefore produce exactly
7,007,204 bytes even if a generic option file was accepted.
Use the SoC configuration compression option:

    quartus_cpf -c -o bitstream_compression=on input.sof output.rbf

Verify the source SOF identity, output hash, distinct compressed file
size, cold boot, actual configuration state and live reservation; a
successful file conversion is not an FPGA load pass. Do not change
MSEL merely to accommodate a failed conversion.
References:
- https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/fpga-configuration
- https://docs.altera.com/r/docs/683801/current/cyclone-v-device-datasheet/configuration-files
- https://www.terasic.com.tw/attachment/archive/1046/Getting_Started_Guide.pdf
- https://developer.analog.com/docs/hdl/user_guide/build_intel_boot_image/

A separately compiled image-specific controlled diagnostic runner
can select its own `ATLAS_RUN_OPTION` (e.g. --run-confirmed-r2)
in addition to the required compile-time ATLAS_EXPECTED_RBF_SHA256.
The original default R1 spelling is preserved. The dedicated
boot-profile check now requires the exact reviewed kernel release
5.15.1-MiSTer. After the read-only mailbox probe, recheck the boot
profile, boot UUID, RBF digest, and other DDR owner before opening
the writable mailbox. New image means new live evidence; no
privileged DDR test until the same-boot evidence and read-only
identity gate pass. No arbitrary register or DDR mapping is provided.

## Atlas16 appliance branding

The next image uses Atlas16 on the console login banner, atlas16
as the actual network hostname and local hosts alias, and Atlas16
HPS in OS display metadata. Buildroot version and base identity
remain identified, and the actual kernel release is unchanged.
The pinned MiSTer-derived kernel binary, source provenance and
license notices must not be renamed or falsified. Offline rootfs
patching changes only expected text metadata, not authenticated
boot markers, SSH keys, credentials, or device configuration.

## M3h4l — physical dedicated DDR3 diagnostic PASS

The compressed FPP x32 standalone diagnostic configured the
physical DE10-Nano, showed live HDMI WAIT FOR HPS START and passed
fresh Linux boot/reservation/bridge identity and read-only mailbox
checks. The guarded full physical 128 MiB scan finished all four
address/complement patterns: 268,435,456 words written and the
same count verified, zero errors; explicit revoke succeeded and
the exclusive Linux reservation remained retained. No raw SD card
or Linux RAM access was required. This is physical proof of the
dedicated HPS DDR diagnostic/backend path, **not** of full-system
timing, color under load, CPU boot or audio. A new complete FPGA
image must pass its own fit, operating/identity and reservation
gates.

## M3h5e — native fixed-ROM full-board tool (not yet released)

`Software/tools/atlas_ddr_full_mmio.c` provides distinct
`--inspect-full-mailbox BOOT-ID EXPECTED-RBF-SHA256` and an
optional compiled `--boot-confirmed-full BOOT-ID SHA --start-guest`
mode. Both require exact reviewed kernel, owner, no-map reservation,
bridges operating, pin-matched bitstream digest and actual boot
UUID, no other memory users, and exclusive lock. First read-only
stable closed ATD1 identity must pass; the DDR1 diagnostic is
rejected. Only the full executable includes writable command
and ROM transfer paths, restricted to the exact 128 MiB base,
fixed embedded ROM addresses/data and the known ARM/START/LOAD/
RUN/REVOKE commands. Nothing maps DDR data. An unpinned test build
cannot pass the live digest check. Generate the reviewed native
ROM header via `python3 Tools/build_full_boot_rom_header.py out.h`.
The actual shell-run ROM is 11512 words; no arbitrary host file
execution. First boot observes the guest screen for up to 600s
or Enter, then revokes. Keyboard/sector service for interactive
physical use remains a separate next gate. The source does not
authorize physical testing before full fit and same-boot evidence.

The sound module's inline genvar declarations have been split into
equivalent module-scope declarations for Quartus Standard grammar
compatibility; the sound RTL regression remains pass. Real Quartus
compilation still needs confirmation.
