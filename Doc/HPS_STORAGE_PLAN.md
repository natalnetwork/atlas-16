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
