# M6n2d8a — protected relative admin register adapter (candidate)

The retained FPGA owner allocates complete admin command IDs and
survives service replacement. This isolated adapter makes its
coherent offer/retire and read-only view available through a
32-bit *relative* register protocol in the same a_clk domain.
It is not a Qsys address assignment, physical HPS bridge,
authorization mechanism, external peer retirement proof or network
service. No board, live Ethernet or raw HPS access is involved.

A trusted exclusive ingress provider supplies synchronous
`service_authorized`, `lease_lifetime`, `lease_generation`, and
`ingress_fence`. These inputs cannot be written through this
register interface. The future provider must prevent old writers
from accessing the port, fence before stale bus transactions can
arrive, hold fence over an a_clk edge, and use unique boot-lifetime
provisioning. The adapter sends
`owner_fence = ingress_fence || !service_authorized` to the owner.
Lease tags must match the owner's actual current read-only tags;
they are not authentication. The owner remains authoritative.

Only one bus request/reply outstanding; 32-bit data, byte enable
0xf only, 6-bit relative word offset. A fresh request requires a
low-valid sampled edge after reset, fence, access loss or a prior
request. The request fires only on valid/ready. A reply is immutable
until ready; authorization/lease loss or fence immediately hides
ready/response and clears partial staging and captured snapshots
on the source edge. It never resets the retained owner or forgets
an accepted owner command. An unauthorized access is not accepted
by this endpoint; the future protected fabric must return its own
denial response rather than hang a CPU.

## Relative word offsets

| Offset | Access | Meaning |
|---|---|---|
| 0x00 | R | identity 0x4e413031 (NA01) |
| 0x00 | W | control: 1 capture view, 2 begin offer, 3 begin retire, 4 submit, 5 abort staging |
| 0x01 | R | local status: bit 0 snapshot valid, bits 2:1 stage kind (0 none,1 offer,2 retire), bits 9:3 staged word mask |
| 0x10..0x16 | W | seven little-endian 32-bit stage words, each exactly once |
| 0x20..0x3a | R | frozen 27-word owner snapshot, valid only after capture |

An accepted BEGIN clears prior staging and opens the specified
stage. Every full-word write to a stage offset is accepted once.
Duplicate word, missing word on SUBMIT, reserved upper bits,
wrong kind, invalid write, or any partial-byte write discards the
stage. ABORT discards it without changing owner state. Read failure
does not alter staging. CAPTURE snapshots all fields of the current
owner view from one source-clock edge; reading is non-consuming.
Subsequent owner command/response changes do not change that view
until another CAPTURE. Snapshot and stage are independently retained
only for the current authorized lease.

Offer words (little endian): epoch 0..1, argument 2..3, expected
owner last-ID 4..5, opcode 6 low three bits; reserved bits 31..3
zero. Retire stage contains the exact 195-bit owner key in words
0..6 (word 6 low three bits, reserved zeros).
A SUBMIT consumes its stage whether accepted or refused. Its
request pulse is generated only for a complete well-formed stage.
The adapter emits no ID, fabricated command completion or peer proof.
The bus success means the actual owner offer/retire handshake
occurred, not NIC completion. On refusal error is returned; obtain
fresh captured/retained view, do not blindly retry. Lost bus reply
after accepted offer is reconciled through the retained view.

Snapshot words:

| Relative offset | Fields |
|---|---|
| 0x20..0x21 | lifetime |
| 0x22..0x23 | generation |
| 0x24..0x25 | last allocated ID |
| 0x26 | bits 2:0 owner state, bit 3 response valid, bit 4 ingress locked; all others zero |
| 0x27..0x2d | exact 195-bit retained key, zero padding |
| 0x2e..0x3a | exact 397-bit retained response, zero padding |

All multiword values are little-endian word order. A captured
response remains a historical view even after retirement. Read
snapshot has no consume, abort or session-open side effect.
When the owner is locked, authenticated read-only observation is
still possible while offers/retirements fail. Access tags are
checked over all 64 bits before any stage/request/response.

## Acceptance

Actual retained owner and controlled wire endpoint. Cover startup,
stale lease and held valid, incomplete/duplicate/partial/reserved
staging, reversed stage word order, owner refusal, immutable response
with stalled bus, fence before/after accepted command and partial
stage, loss of bus acknowledgment, replacement capture and exact
retirement, snapshot coherence across downstream transitions,
retired history and stale replay, incorrect full-width keys,
owner fault and read-only view. Random high-entropy round trips and
deliberate fault variants. Generic synthesis is separate when
available. No claims of physical bridge authorization or STA.

2026-12-28: isolated owner fixture passed 17,089 comparisons,
3,540 bus requests / 3,538 replies (two deliberate losses),
67 allocations / 66 retirements and 67 actual controlled wire
takes/replies; 18 deliberate defects rejected. Actual retained
three-clock NIC binding passed 132,079 comparisons, 24,921 ordinary
operations, 14 admin operations, 1,468 bus accesses, 42 coherent
views, 1,514 TX bytes, one RX/FCS, full 16 KiB NIC SRAM and 424,620
wire-level correspondence checks; eight binding defects rejected.
Both generic synthesis checks passed (Yosys 0.23).

## Portable host driver (candidate, 2026-12-29)

The common C11 host driver uses the same explicit relative exchange
contract as the packet driver. Offer accepts the expected prior ID;
only the FPGA owner allocates a new ID. Capture consumes all 27
bus replies and validates shape, key echo, zero padding and allowed
state. Retire takes a complete REPLY view, re-captures and requires
the same boot lifetime, generation, key, result, status, next epoch,
session and ticket. This is a conservative host check; the RTL can
retire the exact retained key without a captured snapshot, and the
trusted ingress provider remains responsible for exclusion and lease
continuity. Uncertain offer/retire is reconciled by an explicit new
capture; the helper neither retries nor provisions a new lease.
No external peer proof is created.

Offline tests: 8,770 independent-codec and mock sequencing checks;
production C against the actual packet adapter: 633 checks, 157
relative reads and 71 writes. Production C against actual admin
adapter and retained owner: 839 checks, 271 reads and 73 writes.
Controlled wire peer, exact bus strobes and consumed replies;
accepted final bus result can be deliberately hidden from C. Tests
cover successor capture, stale view, wrong session/key, malformed
echo, drain and greater session, retirement loss and no replay.
This is isolated co-simulation, not direct C-to-full NIC or
physical HPS/ETH0 acceptance.
