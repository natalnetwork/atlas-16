# DOS2n – relative AFSM register bridge and native C adapter

The DOS2m host supervisor now controls the real synchronous
`atlas_file_transport` through a concrete, separate-clock relative
32-bit register bridge and reusable C register protocol adapter.
**Source-only candidate.** No physical address allocation, Qsys
component, timing constraints/Quartus fitter acceptance, installed
HPS service, physical register access or public native SYS. The
test bus adapter and external independent owner signals are
fixture inputs. The previous native retired-CPU candidate is not
yet connected to this new bridge; this is the same actual
transport and C supervisor/store with direct guest port strobes.

## Structure and authority

`Hardware/atlas_file_hps_bridge.sv` wraps the already tested
`atlas_ne2000_cdc_mailbox` generic bundled-data handshake
(request 227 bits, response 256 bits), with coordinated reset
and separate two-flop local reset release. HPS staging is complete
before GO, one immutable request outstanding; a monotonically
increasing 32-bit bridge command sequence is independent of the
file transport request ID and durable boot/lease. Sequence zero
is unavailable; a wrapped command counter refuses reuse until
coordinated reset with independent new recovery. A reset is
not itself owner admission or a durable storage result.

The CPU-side endpoint captures the command, executes exactly
one edge against the actual file transport, captures its
**accepted-edge** result at the next CPU edge (before the
next guest state transition), and retains the snapshot through
the response CDC and HPS-side exact sequence ACK. The guest
can read and acknowledge an already published file reply while
the original control snapshot remains stable on the HPS side.
A separate CPU-domain trusted owner witness supplies live,
boot, lease, owner and recovery; mismatched staged identity
is refused. The guest cannot supply those witness signals.
Loss of actual CPU-domain owner revokes immediately. Independent
HPS access loss or a trusted STOP asserts a separate level
crossing through a two-flop synchronizer, dominates further
device activity, and withdraws the transport. In-flight bridge
status is drained/discarded, never interpreted as permission
to replay a storage operation.

```mermaid
flowchart TD
 A["Trusted HPS C supervisor and register adapter"] --> B["Complete staged register command"]
 B --> C["Bundled command CDC"]
 C --> D["CPU-side execute one edge"]
 D --> E["Actual 282-word file mailbox"]
 D --> F["Accepted-edge snapshot"]
 F --> G["Bundled response CDC"]
 G --> H["Stable registers until exact sequence ACK"]
 I["Independent owner and STOP"] --> E
```

The two clocks' bundled-data paths need actual implementation
constraints and CDC review: stable payload on both sides of
control synchronizers, sufficient capture margins, named
synchronizer placement/constraints, coordinated reset and
verified HPS interconnect ordering. Generic simulation and
logical synthesis cannot establish metastability MTBF,
Cyclone V ALM usage or maximum physical frequency.

## Relative word register map

All accesses are aligned, full 32-bit pure reads or writes;
reserved bits/partial writes, incomplete stages, wrong
sequence/ACK and active-stage overwrites are refused. READ
is passive; exact ACK consumes the bridge response only, not
the guest's file reply. CAP = 0x4146534d (AFSM). Addresses are
word offsets, not assigned physical addresses.

| Word offset | Direction | Meaning |
|---:|:---:|---|
| 0 | R | AFSM capability |
| 1 | R | bits 0 access, 1 submit ready, 2 visible reply, 3 bus error, 4 stop requested, 5 CPU stop observed, 6 both CDC sides drained with stop, 7 pending, 8 outstanding |
| 2 | R | next nonzero command sequence |
| 3 | R | stage mask bits 7:0 |
| 8 | W | action bits 2:0, data word bits 31:16, other bits zero |
| 9–12 | W | boot low/high, lease low/high |
| 13 | W | owner low 16, high zero |
| 14–15 | W | file transport ID, command sequence |
| 16 | W | GO = 0x474f2121, complete exact stage |
| 17 | W | exact returned bridge sequence ACK |
| 18 | W | STOP 1 withdraw independently, 0 only after proved stop/drain |
| 19 | W | CLR = 0x434c5221, clear sticky error/staging only stopped and drained |
| 20 | R | accepted command sequence |
| 21–24 | R | actual boot and lease low/high |
| 25 | R | actual file request ID |
| 26 | R | owner low 16, read word high 16 |
| 27 | R | phase[2:0], armed[3], queued[4], read-valid[5], rejected[6], CPU quiet sample[7], CPU count[16:8], host count[25:17] |

Actions correspond exactly to supervisor enum SNAPSHOT=0,
ARM=1, CLAIM=2, READ=3, RESPONSE_BEGIN=4, WRITE=5,
PUBLISH=6, REVOKE=7. SNAPSHOT carries zero staged identity;
the snapshot reports actual device identity. A successful
stop/drain requires the independent CPU quiet sample and
post-ACK separate host confirmation of both CDC sides drained.
Stop/transport withdrawal must not clear the durable file
journal; that remains the supervisor's independent decision.
Access loss hides old status even if access returns before it
arrives; the outstanding command is drained and discarded.

`Software/tools/atlas_file_hps_link.{c,h}` is the C adapter:
bounded polls, exact capability, complete fields, verified
monotonic command sequence, stable double-read response, exact
ACK and post-ACK drain. A register callback failure is ambiguous;
the adapter never repeats GO. Out-of-band STOP, discard/ACK
of the old bridge-only response, independent readback and
explicit supervisor recovery follow. No device file, guest
path or real MMIO mapping: a production driver must supply
ordered read32/write32 with actual device ordering/barriers
and bounded calls, plus the independent live owner proof.

## Qualification

```sh
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bridge.py --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_link.py --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_bridge_mutations.py --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_file_hps_link_mutations.py --iverilog-root "$IV"
```

Actual independent HPS:CPU simulation half-period ratios
3:5, 7:2 and 2:9. Three raw bridge groups, 54,277
fixture operations: exact 564-byte captured and 124-byte
returned vectors; guest consumes entire response before HPS
ACK while accepted-edge status remains unchanged. Partial
staging, wrong identity/sequence/ACK, early read/write/submit,
unproved recovery, access loss, coordinated reset and stopped
drain exercised. 18 native C-supervisor/adapter/real RTL/store
groups, 990,766 fixture operations, 48 guest-verified frames:
normal six frames per ratio and five fault cases per ratio
(two prior complete frames each), actual save with lost
PUBLISH GO result, access loss during publication, loss of a
captured read, inconsistent duplicate status word and wrong
returned sequence. Actual old/proposed image preserved and
recoverable, no repeated save. Normal six pairs in all three
ratios exactly match DOS2m direct/linked result, wire SHA-256
`2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e`,
canonical image SHA-256
`0583b7d1b0dc388249e5870e51d03492ee59f3e23db85866170fc14464752aac`.
6 compiling RTL and 3 C mutants rejected. Generic Yosys check
zero problems/SCC, memory retained as one 282×16-bit memory.
Generic ABC LUT6 proxy including transport and CDC: 2,164 LUT,
1,965 FF versus one-clock transport-only 540 LUT, 234 FF.
Increment 1,624 proxy LUT and 1,731 FF, not Quartus ALM/Fmax.

## Time is the currency: avoid polling the whole file operation

This verified one-word-at-a-time bridge is a correctness
baseline, not a recommended final fast transfer path.
Measured host register accesses and elapsed **simulation**
time between actual SUBMIT and verified PUBLISH for a full
512-byte CHUNK (C execution and physical I/O wall time do not
advance simulation):

| HPS:CPU half-periods | register reads | register writes | modeled CPU clocks |
|---|---:|---:|---:|
| 3:5 | 13,051 | 3,480 | ≈9,919 |
| 7:2 | 9,744 | 3,480 | ≈46,283 |
| 2:9 | 20,010 | 3,480 | ≈5,220 |

The existing private ROM wait loop in
`Tools/atlas_file_guest_probe.asm` initializes 1,024 iterations,
24 instructions in a complete nonterminal iteration; at
two clocks/retirement this is about 49,152 CPU clocks, or
0.983 ms at assumed 50 MHz. Slow-HPS test ratio alone already
uses about 94.2% of this model budget, before any real storage
latency. Real Linux scheduler, filesystem flush and device
waits are not bounded by the fixture clock; a physical save can
outlast this polling budget. No actual CPU-wait experiment
through this new bridge or physical timing claim.

Next: autonomous full-frame capture and response staging
using a bounded dual-clock mailbox/bulk path, preserving one
immutable frame and exact drain; avoid 344 individual
round trips through the register protocol. Separately replace
foreground busy-polling with an explicit bounded asynchronous
native transaction state/continuation and safe wait/expiry,
not a longer unbounded spin or automatic retry.
Then connect this bridge to the actual retired guest frontend,
prove the real native caller transaction/name/receipt and
application buffer lifetime, deploy trusted HPS owner/mount,
fresh remount/CRUD and physical FAT32/USB. No actual hardware
or removable medium was changed.
