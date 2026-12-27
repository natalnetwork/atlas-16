# M4c3 — Atlas-16 sector transport via HPS

The DE10-Nano microSD socket is attached to the HPS (Terasic manual
2023-08-09 §3.7.5); no FPGA SDIO pins are invented. The intended OS
will use an Atlas-owned fixed-size disk image on HPS storage. HPS is
an I/O service, not the Hack+ kernel or filesystem owner. A raw HPS
boot/host block device must NEVER be opened for writes by this service.
Generic FPGA SPI for other peripherals is a separate task.

## Logical single-sector transport (M4c3a)

Purpose: one 512-byte block (256 16-bit words, first sector byte in
low 8 bits of each word). CPU commands are explicit, no auto replay.
CPU-side preparation writes all 256 addresses before WRITE can start;
duplicates do not increase fullness. READ data becomes visible only
on successful complete host transfer. A synchronous read response
makes FPGA RAM inference possible; physical packing later verified.
No CPU/HPS concurrent buffer ownership. Both sides use one core clock
in the logical transport; actual HPS MMIO strobes/bridge follow later.

States: idle → staged write or queued read → HPS claimed → terminal
completed/error. CPU consumes data after completed READ and ACKs before
starting next command. Immutable direction/LBA/tag after submit. The
service explicitly arms with a new nonzero 32-bit session ID on every
board/mode/reset/reconnect and must not reuse it. Request ID combines
session and monotonic 32-bit transaction ID; reject wrapping rather
than reuse. Host claim, each data access and completion provide ID;
stale IDs cannot alter buffer/state. Host must transfer every distinct
word before reporting success; early success is a protocol error.
Physical/cold reset clears ownership/session and invalidates buffer;
software must use a fresh session before new work. Logical single HPS
service, one operation in flight, cooperative host bound to this ABI.

CPU REJECT while active indicates attempted overlapping/invalid command
without destroying current transaction. CPU CANCEL while queued is
safe, claimed READ discards partial data, claimed WRITE returns
OUTCOME_UNCERTAIN (write may have reached image; no automatic retry).
Host daemon drains previous work before claiming next operation;
late completion with old session/ID is ignored. Error completion must
never expose partial read data or assert success. No physical SD access
at this milestone: all tests use simulated data.

## Planned MMIO integration (M4c3b)

CPU free range 0x6480..0x6FFF before bank window: reserve small block
0x6480..0x648F, use LBA low/high, CMD, STATUS, INDEX, DATA, ERROR and
explicit read-valid/accept, staged ownership. No existing register reuse.
HPS lightweight bridge offsets 0x10 onward available; stage session/ID,
claim/complete and indexed DATA. All CPU side effects gated by actual
retirement; HPS read/write transactions verified separately. Poll/ACK
first; IRQ7 currently MIDI and must not be silently repurposed. Host
service may use regular file image with explicit bounds and robust
short I/O handling, no device-file access; independent host test before
any physical connection. Exact MMIO encodings only adopted once tested.

Implemented M4c3a `atlas_sector_transport.sv` with commands ACK=0,
PREP=1, READ=2, WRITE=3, CANCEL=4. Error codes: 1 not armed, 2 incomplete
CPU write stage, 3 host error (separate host error byte), 4 incomplete
host transfer, 5 cancel, 6 claimed write outcome uncertain, 7 ID exhausted.
Host actions CLAIM=0, SUCCESS=1, ERROR=2 (all exact session and ID).
All data transfers explicit valid/ready and index, synchronous 1-cycle
read response; one access per cycle by ownership. No RAM reset, validity
cleared on ACK/reset/failed read. Invalid data reads return zero and
valid low. `cpu_rejected` is a one-cycle pulse, future MMIO adapter must
latch if needed; busy command cannot alter request/LBA or block host
progress. HPS actions must be in separate cycle from final data word.
Independent `tb_atlas_sector_transport`: 2383 checks, exact all 256
words in both directions, duplicates/missing words, early completion,
backend error, wrong token, cancellation, reset/rearm, stale token.
Mutation removing token compare rejected. No media or physical SD write.

### M4c3b concrete indexed MMIO ABI

CPU (word base 0x6480, offsets below): 0 CMD (0 ACK,1 PREP,2 READ,
3 WRITE,4 CANCEL,5 clear local reject), 1 STATUS (bits 0 armed,1 busy,
2 done,3 error,4 read buffer valid,5 staged all words,6 sticky reject,
7 indexed read-valid), 2/3 LBA_LO/HI (RW shadow), 4 INDEX (RW 0..255),
5 DATA (RW; write stage/read previously prefetched word), 6 ERROR
(low error, high host error). CPU DATA reads are non-destructive; INDEX
write after completed read triggers synchronous fetch and read-valid
must be polled. Writes against busy/invalid range rejected, request
snapshot cannot change. CPU mutations only on retired write.

HPS absolute word offsets 0x10..0x1A (byte offsets word×4): 0x10 STATE
(bits 0 req_valid,1 req_write,2 busy,3 done,4 error,5 armed,6 buffer_valid,
7 staged), 0x11/12/13 read-only request session/ID/LBA,
0x14/15 host session/ID shadow, 0x16 ACTION (0 arm,1 claim,2 success,
3 error with [15:8] host code,4 clear local reject), 0x17 INDEX,
0x18 DATA, 0x19 HOST_STATUS (bit0 read-valid, bit1 sticky reject),
0x1A ERROR. Host INDEX write for claimed WRITE command prefetches
read data; validate read-valid before reading DATA. In claimed READ
command writes DATA to explicit index; no automatic increment. Read
responses invalidated when index/action/token changes. Host action
requires exact token except arm/clear reject. Existing HPS registers
0x00–0x0D unchanged; 0x0E/0x0F remain reserved. HPS bus uses its existing
actual per-cycle strobes, CPU block expands only Hack+ reserved region.

M4c3b integration: the Hack+ region 0x6480..0x6486 is canonical
(190 registers/147 symbols total). The host aperture splits bit 4
before legacy mailbox, with 0x10..0x1F isolated in Classic. CPU reset,
halt, ROM load and board/mode reset disarm storage; the Linux service
must drain host work before a new nonzero session is armed.
The direct MMIO bench checks 1320 operations with full 256-word
transfers in both directions. The HPS-loaded actual CPU top bench
checks Classic isolation, unchanged legacy mailbox, exact request
session/ID/LBA, all 256 HPS data writes, first/last indexed CPU
reads, completion and stale token rejection after CPU reset (12
explicit assertions). No Linux service or physical SD media used.

### M4c3c1 — fail-closed regular-image media layer (Linux only)

`Software/tools/atlas_disk_image.{h,c}` exposes a 512-byte sector
API using an explicitly initialized handle (`ATLAS_DISK_IMAGE_INIT`).
It opens no media by default: caller supplies the path and explicit
writable flag. Linux O_PATH pins and inspects the final object before
reopening the same inode through /proc/self/fd; symlinks, directories,
FIFOs and devices are rejected before read/write opening. Requires an
existing nonempty file, size exactly divisible by 512, at most 2^32
sectors. Never creates, truncates or opens a raw disk. Advisory flock
shared for read-only, exclusive for write, nonblocking; all other
accessors must cooperate. Check size before/after each operation;
noncooperating concurrent writes/truncations are unsupported.

64-bit offsets (including max 32-bit LBA) on 32/64-bit Linux, checked
bounds before any I/O. Reads stage locally and publish only a complete
512-byte sector, zero output on failure. Short syscall transfers and
EINTR are handled; zero-length I/O fails. Writes report success only
after complete transfer and fdatasync. Any post-attempt failure
(including partial write, zero write or sync failure) is
`ATLAS_IMAGE_WRITE_UNCERTAIN`, poisons handle; no further media I/O
until explicit close/reopen following operational review. No retry
of uncertain write. This is not a transactional filesystem or
protection against unrelated software editing the image.

Host fixture: 77 explicit checks (regular-only, no create, size,
lock, read-only, LBA range incl UINT32_MAX sparse last sector,
EINTR/short transfers, zero/partial errors, no partial read exposure,
uncertain-write latch, reopen contents, size change). Mutation removing
LBA bounds fails. Compiled strict C11 with -Wall -Wextra -Werror.
No device files, hardware bridge, or real user disk image exercised.
Next M4c3c2: separate testable host MMIO service state machine, exact
session/token checks, explicit claim, 256 words, little-endian byte
order, success only after media result, cancellation/stale handling;
then physical HPS bridge wrapper/acceptance.

### M4c3c2 — session-aware host service (synthetic ordered bus)

`Software/tools/atlas_sector_service.{h,c}` exposes an ordered bus
callback (word offsets 0x10..0x1A), with explicit fresh nonzero
session arm and no takeover of an already armed session. One poll
serves at most one queued sector. Reads the immutable request tuple,
validates session and strictly increasing nonzero IDs, writes the
host shadows and claims, checks live ownership before and throughout
transfer, verifies sticky reject and bounded read-valid (64 polls).
Little-endian word packing is independent of host native endianness.
WRITE collects all 256 words before any image mutation; READ obtains
a full image sector before the 256 indexed host writes. Host success
only after successful complete media transfer, including fdatasync
for WRITE. Media errors send terminal error byte (atlas_image_status
values 1..9); code 0x80 protocol error. Cancellation before media
write leaves image unchanged. Cancellation/reset/link failure after
a possibly committed WRITE produces local WRITE_UNCERTAIN, stops
service; no replay. FPGA separately guards each action by session/ID,
and returns claimed-write uncertainty on cancellation. A synchronous
ordered bus callback contract is required and not yet a physical
HPS implementation.

Mock-bus plus scratch-file tests: 7104 checks, exact all 256 words
in both directions, read-valid delay/timeout, stale/repeated ID,
read-only/bounds errors, cancellation pre/post media, link loss
before/after media write, no automatic replay. Removed monotonic
ID guard mutation FAIL. Strict host C11 build. Next: actual RTL
co-simulation or bridge integration, 32-bit HPS cross build and
separate physical storage test.

### M4c3c3 — production host service co-simulation with actual RTL

`Tools/test_sector_service_cosim.py` connects compiled C service and
real regular scratch image to clocked `atlas_sector_mmio` and
`atlas_sector_transport` using ordered text-pipe transactions.
Guest-side MMIO strobes (not CPU core) exercise full staged write,
readback, all 256 words, exact byte order, bounds error, CPU cancel
immediately before SUCCESS after a durable WRITE (uncertainty),
no replay, reset disarm and fresh session arm. 15,325 checks,
11,664 ordered HPS reads and 1,050 writes PASS. No physical HPS
bridge or real media access; next target wrapper and ARM cross build.

### M4c3d1 — extended ordered Avalon-MM agent and source map

Separate `Hardware/hps_extended/atlas_hps_avalon_agent.sv` adapts
a single non-burst 32-bit Avalon-MM command to the existing raw
HPS mailbox strobes. Capture address and data on accepted command,
assert waitrequest while executing/responding, one raw strobe, one
registered read or write response. All nonzero partial writes
rejected with SLVERR, all-zero byteenable write no-op; reads have no
side effect. Reserved word locations DECERR; invalid simultaneous
read/write rejected. Read-only ABI identity word 0x1F = 0x41543136
("AT16"), ABI word 0x1E = 0x00010000. Reset aborts outstanding
unexecuted command, no post-reset replay. One clock and associated
reset, one outstanding response. See [Avalon interface signal
roles](https://docs.altera.com/r/docs/683091/22.3/avalon-interface-specifications/avalon-memory-mapped-interface-signal-roles)
and [interface properties](https://docs.altera.com/r/docs/683091/22.3/avalon-interface-specifications/interface-properties).

`Spec/hps_extended_aperture.json` proposes a 128-byte extended
aperture at LW bridge byte offset 0x9000 (candidate 0xFF209000).
Checked existing Stage A generated metadata: mm_bridge_0 span
0x40000, this range free, old ROM loader 0x8000 retained only in
unchanged Stage A. `Tools/prepare_extended_hps.py` derives a separate
source Qsys with the extended endpoint in place of Stage A loader;
unchanged HPS/DDR/clock/MM bridge parameters, exact clock/reset
connections, raw mailbox conduit. No Platform Designer generation
performed; physical address and derivative generated metadata need
verification. Do not use the proposed address against an existing
bitstream or guess Linux /dev/mem mapping. Future Linux wrapper must
verify generated map and identity before writes.

`Tools/test_hps_extended.py`: 1274 agent checks (all word offsets,
byteenable masks, reserved/identity, exact strobes, held next command,
response/reset), 15,329 actual C+Avalon+sector RTL co-simulation
checks including identity and all media/cancellation flows; earlier
raw co-sim 15,325 checks still PASS. Source derivation and component
properties checked. Actual generated IP and complete wrapper
assembly, ARM binary and HPS bridge hardware test remain pending.

### M4c3d2 — held ROM loading and ordered C loader

Legacy raw mailbox HALT previously lasted only until the next idle
cycle; command LOAD_ROM could also remain asserted across unrelated
adjacent writes, exposing changing staging registers. Now command
writes produce exactly one registered ROM-write/reset strobe with
the address/data captured at the command edge. HALT (4) holds the
loader/CPU reset state persistently; RUN (6) releases it; RESET (1)
is one pulse but never releases the hold. MB_STATUS bit0 remains
legacy acknowledgement, bit1 reports hold. This is a loader reset
hold, not a debugger instruction-level freeze. Board reset clears
hold and pulses. Existing ROM-write command (2), RTC updates (3/5)
and input offsets preserved.

`Software/tools/atlas_hps_loader.{h,c}` takes the ordered bridge
callback, checks read-only AT16/ABI identity before any write, asserts
and checks hold, stages each bounded ROM word with staging readback
(not a physical ROM verify), sends LOAD_ROM, checks hold throughout,
and only sends RUN after complete transfer if explicitly requested.
A failed transfer never releases a partially loaded CPU; uncertain
RUN delivery is reported, not replayed. No device file or physical
address mapping in this API.

Host fixture fills full 32768 words (98374 checks). Actual C plus
Avalon agent and full Atlas CPU/ROM co-simulation executes an initial
program to store RAM[123]=42, injects a partial program-transfer
failure (CPU held and original value unchanged), then successfully
loads/runs a new program yielding RAM[123]=99 (131 checks).
Raw mailbox failure-before-fix reproduced loss of persistent HALT;
corrected direct bench 11 checks and exact adjacent ROM staging.
Real storage/CPU top loads 36 words under hold, 50 assertions.

### M4c3d3 — generated HPS metadata review gate

`Tools/verify_extended_hps.py <generated.sopcinfo> <generated.v>`
requires the actual derived `atlas_extended_hps` metadata and agent,
rejects old Stage A loader, checks exact 128-byte extended endpoint
in each relative/absolute HPS/bridge address space (both ARM cores),
sibling ranges and bridge containment, plus generated conduit names,
directions and widths. Emits source hashes and candidate aperture
but `physical_access_allowed=false`; real wrapper/fitter/board/ABI
validation remain required. Independent synthetic Stage A-schema
fixture 10 checks PASS for good tuple and wrong width/direction,
span/address, old endpoint, collision and absent physical mapping.
No manufactured report or actual generated system is claimed.

### M5-EXCHANGE1 — protected guest media attachment

The full-profile software session records a live guest only after an
acknowledged ROM load and RUN release, with a new run epoch. An invalid
profile, link, or stopped guest invalidates permission. A ROM reload
or revoke clears it before any operation, even if uncertain. This is a
cooperative single-owner software session, not a hardware authorization token.

The atlas_ddr_exchange wrapper binds an existing regular image opened
read-only to one successful run epoch. It claims the slot once, uses
the existing sector service over the same ordered bus, and checks
full-profile state before and after each sector access. Read offsets
0x10..0x1A, write offsets 0x14..0x18 only; no direct DDR or general
MMIO. Keyboard word 5 accepts 0, printable ASCII, Enter and Backspace
with readback and active-run checks. Reset/reload/revoke or uncertain
link means no stale callback or automatic retry/rearm. Close is local;
the caller must explicitly revoke/drain the guest before teardown.

The existing physical MMIO CLI whitelist is unchanged. This layer is
verified against simulated full RTL only. Actual full fit, boot,
reservation and read-only mailbox checks remain prerequisite; regular
FAT32 folder snapshot lifecycle, authenticated network sharing and
transactional guest writeback remain independent steps.
