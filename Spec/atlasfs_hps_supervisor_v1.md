# DOS2m – trusted host file-service supervisor

**Source-only reference controller, not an installed daemon, public
SYS entry, assigned MMIO, CDC, physical HPS or FAT32/USB qualification.**
The controller in `Software/tools/atlas_file_supervisor.{c,h}` now
owns the complete bounded request/reply orchestration through the
previous native C durable journal and regular-image backend. It
provides the host-side control logic that a target driver must call.
The direct-port test adapter drives the actual synchronous RTL;
Python is not a storage provider or serialization authority.

## Independent admission and session lifetime

An externally opened, exclusively locked journal owns a durable boot
epoch. The trusted owner/mount control plane supplies the complete
boot, opaque nonzero monotonic lease, owner and exact prior image
receipt. The supervisor never extracts these from an AFW1 packet.
The live adapter must independently verify that association. The C
backend admits only the independently observed exact regular-image
receipt/catalog. The durable binder consumes the lease, including
an unsuccessful admission; a fresh lease is needed after a denied
or ambiguous arm. No guest mount path, physical sector or removable
media is accepted here.

The first operation after controller creation is the trusted
`atlas_sup_finish`: revoke and obtain a separate coherent drain
readback, even if the journal is clear. A pending or resolved
journal at startup requires explicit read-only recovery before
finishing; only the real prior/proposed receipt qualifies, OTHER
remains fenced. Binding does not arm hardware until this startup
barrier, independent liveness, independent storage admission and
exact current epoch are satisfied.

```mermaid
flowchart TD
 A["Durable boot; unarmed transport"] --> B["REVOKE + independent drain proof"]
 B --> C{"Retained intent/result?"}
 C -->|yes| D["Read-only prior/proposed observation"]
 D -->|matched| E["Finish and release ledger"]
 D -->|other| F["Keep fenced; no replay"]
 C -->|no| E
 E --> G["Trusted owner + exact mount witness"]
 G --> H["Durable BIND; fresh lease"]
 H --> I["ARM and verify exact accepted response"]
 I --> J["Wait for queued fixed-size request"]
```

The supervisor does not share the internal journal or transport
lock with callers. All public supervisor calls and callbacks must
be serialized by the trusted service thread; callbacks may not
reenter. The actual C durable service internally retains its own
locking. Destroy withdraws best-effort but never releases the
journal. A new process opens the same journal with a new durable
boot epoch. The candidate uses a trusted monotonic milliseconds
argument, rejects backward time, and withdraws at over 10 seconds
since the last full transfer in the test. This is a bounded idle
policy, not a physical wall-clock limit for a synchronous POSIX
system call: the eventual service must use a monotonic clock and
bounded hardware waits, and must not kill/retry a possibly committed
write simply because a timeout elapsed.

## Exact transfer, status last

The transport adapter's contract is a bounded, coherent per-command
accepted-edge status, not separately polled unrelated register
fields. A future HPS/FPGA CDC bridge must retain that exact status
until the receiving side acknowledges it. The status includes the
independently bound boot/lease/owner, nonzero increasing transport
request ID, state, armed/request/valid/rejected flags, CPU and HPS
word counters and the read word. A drain proof must incorporate
any in-flight bridge command; a guest ACK or a hardware reset alone
cannot provide it.

| Trusted command | Required observed result |
|---|---|
| SNAPSHOT | coherent current state, no side effects |
| ARM | exact boot/lease/owner, ID zero, IDLE, counters zero |
| CLAIM | exact queued request ID, CLAIMED, HPS count zero |
| READ (282 times) | same identity and CLAIMED, distinct sequential count, valid synchronous word |
| RESPONSE_BEGIN | same identity, RESPONSE, response count zero |
| WRITE (62 times) | same identity and RESPONSE, distinct sequential count |
| PUBLISH | same identity, READY, exactly 62 words, guest count zero |
| REVOKE + SNAPSHOT | independently observed unarmed IDLE/FENCED, both counts zero, bridge quiescence |

Every captured little-endian word is copied into a private
564-byte bounded buffer; only after all 282 exact words and a new
live proof does the native C durable exchange run once. It checks
CRC, identity and typed operation independently of the guest.
After storage returns, a fresh live check precedes response
staging. All 62 exact words of the 124-byte native reply must be
accepted before publication, and live is checked immediately
before and after publication. Both local buffers are cleansed.
Duplicate or out-of-order transport IDs are never accepted as new
work. The guest may separately repeat an already completed
transaction's COMMIT with a new transport ID; the C RPC returns
its retained terminal result without doing another save.

An ambiguous command, tag/count drift, backward clock, expiry or
loss of independent owner invokes immediate out-of-band revoke,
sets a persistent-in-controller fence and denies further work
until trusted cleanup. There is no automatic command replay.
A successful guest RELEASE does not release the supervisor's lease.
An ordinary finish requires observation of the guest's complete
ACK (same ID, IDLE, counts zero). If the result was staged or
published but not ACKed, a trusted shutdown may withdraw it but
any retained result/intent requires explicit read-only recovery;
failure of the revoke/readback cannot release it. A synchronous
storage call may complete despite concurrent loss of ownership:
withhold the reply, revoke, preserve the journal, independently
observe prior/proposed/other. Do not equate transport error with
either success or proof of no write.

```mermaid
flowchart TD
 A["QUEUED: exact identity and 282 words"] --> B["CLAIM and complete ordered capture"]
 B --> C["Independent live check"]
 C --> D["Native C durable exchange once"]
 D --> E["Live check; stage 62 reply words"]
 E --> F["PUBLISH then guest consumes/ACKs"]
 F --> G["Normal IDLE or explicit shutdown"]
 B -->|fault| H["REVOKE; no replay"]
 D -->|loss or ambiguous result| H
 E -->|fault| H
 H --> I["Independent drain and read-only recovery"]
```

## Actual qualification

```sh
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_supervisor.py \
    --iverilog-root "$IV" --font "$FONT" --report dos2m.json
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_supervisor_mutations.py \
    --iverilog-root "$IV"
ATLAS_SUP_CFLAGS="-fsanitize=undefined -fno-sanitize-recover=undefined" \
    UBSAN_OPTIONS=halt_on_error=1 PYTHONPATH=Tools:Software/tools \
    python Tools/test_atlas_file_supervisor.py --iverilog-root "$IV"
```

17 direct synchronous RTL/C groups and one actual linked CPU group,
35,736 fixture operations and 44 complete guest-verified frames.
52 CLAIM attempts, 14,482 protected read strobes, 2,914 response
word writes and 47 publish commands (three withheld/revoked/left
unacknowledged, not counted as guest-verified frames). Native
C store/journal operate on independent newly initialized synthetic
POSIX regular images. Faults include canceled partial COMMIT,
incorrect capture count/lease, live loss after full capture,
during actual pointer replacement and after actual publication,
publication completion lost, shutdown before ACK, durable reboot,
failed arm, unproved drain, time rollback/expiry, wrong wire
identity, injected I/O errors on both sides of pointer replacement
and an independently changed OTHER generation. Independent exact
receipt, original image and canonical image bytes verified. The
OTHER generation stays pending and cannot rebind. All 17 direct
groups pass undefined-behavior sanitizer; 11 compiling supervisor
mutants rejected; 15 RPC, 12 journal, 14 durable, 12 store groups
(108 independent canonical-parser cases) pass.

The actual linked CPU still runs the exact DOS2l serial reflected
CRC ROM (SHA-256
`c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad`).
It executes native owner publication and six actual typed calls:
BEGIN, two CHUNK, repeated COMMIT and RELEASE. The host now uses
the same reusable C supervisor rather than a test-orchestrated
sequence of native C calls. All six request/reply pairs exactly
match the direct-port test, wire SHA-256
`2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e`,
final canonical image SHA-256
`0583b7d1b0dc388249e5870e51d03492ee59f3e23db85866170fc14464752aac`.
Actual native owner publication 14,418 retires; six calls plus
owner 205,045 retires, 682,714 simulated clocks including load
and fixture activity. Full 512-byte block remains **37,470 retired
instructions**, 75,288 simulation clocks (one fewer fixture clock
than DOS2l, not a physical throughput measurement). 1,692 retired
PUTs and 372 FETCH/consumed DATA each. Actual timer ISR returned
during CRC, no software fallback. No ROM or RTL source changed;
no new physical map. Icarus emits the existing constant-select
sensitivity warning in hack_cpu.sv.

## What is not yet qualified

The trusted direct-port callbacks deliberately stand in for the
actual HPS/FPGA transport and owner witness hardware. There is no
physical address, Avalon/CDC mapping, MMIO device-opening code,
installed process configuration, Linux boot/mount orchestration,
ARM-specific supervisor run, deployed public SYS call or actual
fresh AtlasOS remount. The previous ARM-emulated durable C store
does not qualify this new supervisor's physical integration. Next:
concrete bounded command/status register adapter and CDC with
stable accepted-edge snapshots and bridge drain, independently
verified HPS admission and boot, native caller/app staging and
fresh remount, then CRUD and FAT32/USB. No actual removable media
or FPGA hardware changed.
