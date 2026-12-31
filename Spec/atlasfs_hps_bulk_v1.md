# DOS2o – Autonomous AFSB whole-frame transfer and retired guest integration

The DOS2n AFSM one-word bridge is retained. A separately identified
AFSB candidate composes the actual file transport, autonomous fixed
frame mover, two phase-exclusive dual-clock RAMs, coherent command
CDC and reusable C bulk adapter. The linked native fixture now
uses the actual retired guest frontend and exact existing DOS2l ROM
through this new hardware path. **Source-only model, not an
allocated physical register address, Qsys component, production
HPS service, public SYS or FPGA release.** Real independent owner
admission and storage-media deployment remain separate.

## CPU-side mover and independent host control

`Hardware/atlas_file_bulk_mover.sv` replaces 344 individual CDC
word commands for a single transaction with an autonomous sequence:
CLAIM, 282 checked synchronous reads, complete immutable captured
frame, then RESPONSE_BEGIN, 31 synchronous packed response memory
reads, 62 ordered writes and PUBLISH. It checks all counts, exact
ID/witness, accepted port state and read-valid; wrong start ID,
owner loss, stop or malformed response memory index causes a
fault and independent revoke. Fixed size, no arbitrary pointer,
length, guest-supplied authority or re-execution. In the actual
CPU-domain test capture takes 566 clocks, response publication
128 clocks (about 11.32 and 2.56 us respectively at an assumed
50 MHz, not end-to-end physical time).

The device captures the PUBLISH status at the actual accepted
edge, before a guest read can change the count. The older
per-word mode and its accepted-edge snapshots remain supported.
`atlas_file_guest_frontend`, extracted without changing the existing
guest-port logic, is reused by legacy `atlas_file_guest_mmio` and
the linked `atlas_file_hps_bulk_mmio` wrapper. Actual CPU reset,
independent CPU-domain owner and STOP dominate all guest/mover
access. The linked test separately establishes the native owner
proof and independently supplied HPS witness; not a new proof of
production owner provisioning.

```mermaid
flowchart TD
 A["Retired Hack+ guest file command"] --> B["282-word transport"]
 B --> C["Autonomous capture: 141 packed words"]
 C --> D["HPS copies complete immutable frame"]
 D --> E["Native C supervisor and durable store"]
 E --> F["HPS writes all 31 packed reply words"]
 F --> G["Autonomous publish into guest transport"]
 G --> H["Native CRC/receipt check; guest ACK"]
 I["STOP and independent owner"] --> B
 I --> C
 I --> G
```

## Explicit ownership and register map

AFSB capability 0x41465342; no silent fallback to AFSM. Control
register offsets 0–27 carry the same staged complete command,
nonzero sequence, GO, ACK, STOP, CLR and coherent status as
AFSM. Only SNAP, ARM, REVOKE, CLAIM and PUBLISH actions are
allowed in AFSB. CLAIM now reports the actual final coherent
CLAIMED/282-word state; PUBLISH reports actual READY/62-word
state before guest read. Unsupported action cannot execute.

| Relative word offset | Operation |
|---:|---|
| 0–27 | control and coherent snapshot, as DOS2n |
| 28 | exact host capture read count (0..141) |
| 29 | exact host response write count (0..31) |
| 32–172 | sequential pure full-word capture reads |
| 32–62 | sequential pure full-word response writes after complete capture |

Two RAMs make ownership explicit: capture 141×32, writer CPU
and reader HPS, response 31×32, writer HPS and reader CPU.
The HPS can read only after the actual complete capture result
and exact sequence ACK; synchronous prefetch/waitrequest holds
the indexed result until the accepted bus read. No random,
repeated or out-of-order word access, partial response,
wrong frame token, wrong sequence or early publish. Full
overwrite before visibility, gated nonvisibility when stopped
or faulted, independent STOP and both-domain drain plus CPU
quiet. A pending bridge command is drained/discarded only;
durable state is independently reconciled by the supervisor.
The CPU-domain capture-complete witness is synchronized before
host reads, host access loss masks immediately; the C supervisor
also independently checks the live witness before and after the
durable exchange. CDC/synchronous RAM logical simulation and
generic inference are not physical CDC margin/MTBF/ALM/Fmax
qualification; routed delay/ordering, actual Qsys and pinning
must be separately verified.

## Private complete-frame C contract

`atlas_sup_create_bulk` is an explicit alternate constructor
with fixed-size capture and publish callbacks. Legacy constructor
and per-word adapter are unchanged in behavior. Capture returns
actual coherent CLAIMED 282/282 status, correct tag/ID and
a complete private 564-byte frame; publish returns actual
READY 0/62 accepted-edge snapshot. The supervisor validates
these and the independent live witness before exchanging with
the durable backend and before/after publishing. Nothing
fabricates per-word device status. AFSB C link configured once,
capability exact, checks count endpoints and stable control
snapshots, refuses unknown or uncertain transfer, never repeats
GO after a bus error. No raw device path or implied target
authorization.

## Measured host-side comparison

Same full 512-byte CHUNK, exact old durable wire and image
hashes, same modeled independent HPS:CPU half-periods.
Simulation time between SUBMIT and verified PUBLISH includes
ideal bus/CDC clocks, not C computation, Linux scheduling
or real media flush wall time.

| Ratio | AFSM accesses | AFSB accesses | reduction | AFSM ns | AFSB ns | modeled speedup |
|---|---:|---:|---:|---:|---:|---:|
| 3:5 | 16,531 | 1,482 | 91.0% | 99,186 | 9,736 | 10.19× |
| 7:2 | 13,224 | 499 | 96.2% | 185,131 | 8,943 | 20.70× |
| 2:9 | 23,490 | 3,499 | 85.1% | 93,961 | 14,557 | 6.45× |

Previously worst modeled bridge cost about 46,283 CPU clocks;
now about 2,236 in the same slow-HPS direct port ratio.
No physical throughput claim. Generic ABC LUT6 proxy incl.
transport and CDC 2,958 LUT and 2,419 FF versus AFSM
2,164/1,965 (+794/+454), 5,504 additional RAM bits. Yosys
reports separate clocked read/write ports: CPU→HPS 141×32,
HPS→CPU 31×32, older CPU-only 282×16. No SCC or check problem.
Physical Cyclone V fit and timing remain open.

## Actual linked native CPU

With the exact unchanged DOS2l ROM (SHA-256
`c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad`),
three linked profiles use the real synchronous Hack CPU,
native owner gate, hardware reflected CRC, retired guest
frontend, two-clock AFSB RTL, reusable native C supervisor
and actual C durable regular-image store. Paused reference and
live normal/slower HPS (relative tests, not deployed clocks)
all yield the same six request/reply pairs as DOS2m and DOS2n,
wire SHA-256
`2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e`,
canonical image SHA-256
`0583b7d1b0dc388249e5870e51d03492ee59f3e23db85866170fc14464752aac`.
Actual native owner publication 14,418 instructions, real timer
IRQ preserved and independent native CRC checks.

| Profile | full-block native retires | modeled bridge CPU clocks | retires while bridge runs |
|---|---:|---:|---:|
| paused baseline | 37,470 | 1,485 | 0 |
| live normal HPS | 38,190 | 1,485 | 742 |
| live slower HPS | 38,790 | 2,748 | 1,374 |

In the live model the actual CPU executes its waiting loop
during real simulated HPS bus/CDC activity. This is measured
native retirement, not an extrapolation from direct port
ratios. Actual C persistence wall time still does not advance
simulation. At an explicitly inserted 65,000 CPU-clock
modeled delay after a real C COMMIT and before publication,
the **actual existing native loop expires and retires CANCEL**,
scrubs the reply, returns failure, and the independently
observed committed generation is recovered. A second native
fault flips one actual response memory word after C COMMIT;
native CRC refuses and fences the response, independent
recovery confirms the committed image. No automatic replay.
This demonstrates the need for a bounded asynchronous
native pending/resume path before production media: do not
increase the busy loop and do not treat timeout as no save.

## Verification

Three raw bridge/CDC groups, 49,507 fixture operations; 30
C/RTL/store groups, 221,328 operations, 72 verified ordinary
frames plus three CRC-invalid request error replies; five
linked CPU groups, 22 verified ordinary frames and two
explicit failed-transport recovery tests. Same independent
wire/receipt hashes and retained old generation. Actual
raw bus exercises incomplete capture/staging, early publish,
wrong frame, stale phase, mixed clocks, CPU guest cancel,
owner/access loss, reset, invalid index, sequence/ACK. Actual
persistent faults include lost PUBLISH GO, lost HPS read/write,
access loss, inconsistent returned status/sequence, corrupted
capture CRC, bad exact counts, native reply CRC and delayed
successful C commit/recovery. Six compiling bridge, four C
link and five mover mutants rejected; 30 bulk-link groups
under UBSan. Legacy AFSM C/RTL and native supervisor profiles
also passed after change, and legacy guest frontend and
11 RTL +14 JS guest mutations retained. Run:

```sh
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bulk_bridge.py --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bulk_link.py --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bulk_native.py --iverilog-root "$IV" --font "$FONT"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bulk_mutations.py --iverilog-root "$IV"
python Tools/test_atlas_file_bulk_mover_mutations.py --iverilog-root "$IV"
```

See `Spec/atlasfs_hps_bulk_tests_v1.json`. Next: bounded native
asynchronous timer/pending/resume with protected owner, bank
and buffer lifetime, eventual actual public caller and trusted
HPS boot/mount, file remount/CRUD and physical USB/FAT32.
No actual board or memory media was changed.
