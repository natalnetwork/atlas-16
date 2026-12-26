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
