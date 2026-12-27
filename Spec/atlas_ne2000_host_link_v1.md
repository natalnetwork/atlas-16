# Atlas16 NE2000 local host-link contract (M6n2a)

## Scope and trust boundary

The combined local NIC (M6n1d) is already a tested single-clock
RTL block. This document describes the **next, offline functional
contract** for connecting its framed interfaces to the HPS, rather
than wiring a physical ISA NIC. It is not a wire encoding, a
published MMIO layout, a Linux driver, an authentication protocol,
a clock-domain crossing design, or a hardware/timing release.

The executable reference is
[`Tools/atlas_ne2000_host_endpoint.py`](../Tools/atlas_ne2000_host_endpoint.py).
`OfflineNicPort` calls the untimed independent
[NE2000FrameModel](../Tools/atlas_ne2000_frames.py) for guest-visible
receive and send effects. It deliberately does not execute actual
RTL, map memory, use sockets/TAP or touch a host network interface.
The actual RTL still has its existing exclusive SRAM leases and
cycle-level arbitration; this reference stages a whole RX frame
before its atomic receive call. The future bridge must map that
contract onto the actual RX stream and cancellation semantics,
including accepted guest STOP/reset and claim ownership. It cannot
infer cycle-level correctness from this model.

Only the trusted local link supervisor may establish a session,
signal link loss or coordinated reset, or decide a timeout. The
host endpoint owns its private RX/TX buffers; the sink is a trusted,
bounded, non-reentrant consumer. An Ethernet payload is data, never
a descriptor, reset request, MMIO operation or completion command.
There is no raw NIC SRAM or bus-master address in an envelope.
Matching session/ticket proves identity, **not authentication** of
a malicious privileged HPS process. Privilege isolation and mapping
must be established separately. No live ETH0/TAP access is in scope.

## Identities and lifetime

All numeric envelope fields have exact integer types and bounds,
never coercion, wraparound or implicit interpretation of Boolean
values as integers. There are two direction-specific 128-bit keys:

| Field | Width | Meaning |
|---|---:|---|
| session | 64 | Nonzero session established by trusted supervisor |
| RX sequence | 64 | Nonzero producer sequence, strictly increasing within session |
| TX ticket | 64 | Nonzero actual NIC ticket, unique in its local reset session |

The key is the pair, not merely the low 32 bits or the local
ticket. RX and TX keys have distinct types even when numerically
equal. Sequence exhaustion rejects new source submissions; no wrap.
Guest STOP/reset-port cancels the real pending TX but does not
recycle its ticket. A coordinated shared hardware reset may restart
NIC ticket numbering at 1; therefore a **fresh session** is
mandatory. The fake port only accepts a higher session than its
last accepted one, rejects zero/out-of-range/reused IDs, discards
both stages and resets the NIC while retaining packet SRAM.
An independent power loss destroys volatile counters. The real
supervisor must guarantee non-reuse across restarts wherever old
messages might remain (or demonstrate complete coordinated drain);
the transient Python sequence alone is not that guarantee.

A trusted link-loss event disables the current session, discards
transport state without touching NIC registers or SRAM, and prevents
further RX descriptors, TX capture or completion. Reconnection
requires a coordinated reset with a fresh session. The caller must
not assume an in-flight packet was sent or received just because
the link was lost. Pending guest TX is not fabricated as PTX/TXE.
The fake host synchronizes to the new session before each local
step, discarding old buffers/decisions rather than replaying them.
One HostEndpoint instance owns each direction for a coordinated
session; replacing a process mid-session is not a recovery protocol.
Start a new coordinated session instead.
A mismatched reset request is rejected without changing the model;
a disconnected link remains disconnected if no fresh ID is available.

## RX: one frame from host to guest

Logical envelope (not binary serialization):

| Message | Fields | Meaning |
|---|---|---|
| RxDescriptor | RxKey, length:u16 60..1514 | FCS-free Ethernet bytes, one slot |
| RxByte | RxKey, index:u16, value:u8, last:bool | Exactly ordered byte, last iff index=length-1 |
| RX abort | RxKey | Discard current unpublished stage |
| RX commit | RxKey | Only after exact entire frame; atomically call fake NIC |
| RxResult | RxKey, status | Retained until exact matching acknowledgement |

At descriptor acceptance the receiver advances a high-water mark;
duplicates/replays, including an aborted sequence, can never create
a second transaction. A greater sequence may skip numbers. A new
valid descriptor is busy while bytes or a previous result occupy
the single slot. The descriptor is rejected before receiving payload
if malformed. Invalid/mismatched key cannot mutate another stage.
Matching malformed index, byte, or LAST (including duplicate,
missing or extra byte) discards the current stage with transport-error,
without calling the NIC. Each accepted byte advances exactly once.
Backpressure does not advance either side. The host retains only
one immutable source frame, the fake receiver at most one 1514-byte
partial frame, and one result. A result is held until acknowledgement
with its exact RX key. There is no implicit resubmission.

The fake port uses distinct control outcomes: **ok** (operation
accepted), **busy** (unchanged, retry valid offer), **stale**
(wrong/retired identity), **invalid** (malformed; matching malformed
byte terminates only its own stage). Data read returns a byte or
None (no accepted beat), never implicit zero. Receive terminal
outcomes are descriptive strings in the reference, not wire codes:

| Terminal status | Meaning / actual local RTL relation |
|---|---|
| accepted | NIC reference accepted; local RX result 7 / PRX |
| filtered | NIC reference filtered; RTL result 1 |
| invalid-ring | NIC reference invalid geometry; RTL result 2 |
| overflow | NIC reference ring full; RTL result 3 / OVW |
| stopped | NIC reference stopped at atomic receive; RTL result 8 at admission |
| busy | NIC reference DMA busy at atomic receive; RTL result 9 at admission |
| invalid | NIC reference malformed packet; normally unreachable after strict validation; actual RTL genuine malformed result 0 / RXE |
| aborted | Transport intentional cancel, no NIC call; RTL intentional preclaim abort result 0 without RXE |
| source-timeout | Trusted timeout during incomplete frame, no NIC call; RTL 10 |
| claim-timeout | Trusted timeout after exact capture before commit, no NIC call; RTL 5 |
| transport-error | Transport framing fault; no NIC call, distinct from NIC RXE |
| stale / invalid (local producer result) | Envelope rejected before admission, no NIC call |

The actual RTL also produces stale-filter (4), cancellation (5)
and local I/O error (6); there is no corresponding timed reference
event here. In the future real transport, propagate the actual
terminal result, do not infer PRX from transport acknowledgement.
A real abort after writer lease has been acquired cannot undo
published NIC bytes; the synchronous fake commit has no interval
between admission to the atomic NIC call and its result.

The real bridge can avoid a third complete frame RAM by withholding
the final validated byte and LAST from the NIC until the explicit
RX commit is accepted. Earlier accepted bytes reside only in the
existing NIC private stage. This is a proposed optimization, not a
verified implementation. Before that final beat, malformed data or
transport cancellation must drive intentional abort rather than
genuine malformed RX. The actual NIC can reject an admission or
time out while waiting for the host; these actual terminal results
must take precedence over an optimistic transport state. After
the final beat and actual writer ownership, a host abort cannot
roll back the NIC. Alternatively, buffer the full host frame before
forwarding if timing/ownership make this simpler. Both approaches
must be tested against real RTL, not inferred from the fake port.

## TX: one immutable frame from guest to host

| Message | Fields | Meaning |
|---|---|---|
| TxDescriptor | TxKey, length:u16 60..1514 | Advertised only for valid private snapshot |
| TX indexed read | TxKey, index:u16 | Host contract consumes in increasing order |
| TX release | TxKey | Only after all bytes consumed; not completion |
| TxCompletion | TxKey, success:bool | Trusted local sink definitive outcome |

The fake port obtains a descriptor from the NIC reference's immutable
pending frame. Each read validates current session, ticket, full index,
range, ordering and readiness. Any premature release/completion is
busy and does not change NIC status; stale or malformed completions
do not modify guest state. Guest may rewrite its source packet SRAM
after snapshot release while the captured bytes remain immutable.
The host validates descriptor, gathers at most 1514 bytes in order,
then releases the private snapshot; only now may it call its sink.
This models a trusted consumer of the existing actual TX result
interface, which supports arbitrary indexed reads. The host-link
contract intentionally uses a simpler ordered subset.

The sink receives exactly one immutable Python bytes frame and its
full key. Its return **None means no acceptance and no side effect**;
it may be offered again. A Boolean True/False is the definitive
accepted outcome, success/failure, respectively. Host retains only
the matching completion decision through downstream backpressure;
it never re-submits a frame after either Boolean result. The fake
port accepts completion only after a fully read/released live
ticket, then calls the NIC model's actual completion method
(PTX/TXE, TSR). A wrong or stale ticket is not a new send.
An exception or non-Boolean/non-None sink return is ambiguous:
the host discards its pending local bytes and quarantines TX until
a trusted new session, with no fabricated success or blind retry.
A new guest TX command or STOP alone does not clear this quarantine.
Already accepted external effects cannot be undone by subsequent
guest STOP/reset or transport loss. The future asynchronous HPS
transport must preserve this distinction rather than promise
exactly-once delivery across crashes. There is no async socket,
network submission or external retry logic in this model.

Both direction buffers can coexist, and each host step performs
at most a descriptor offer, one byte, one release/commit, one
sink invocation, or one completion/ack. A sink invocation itself
must be bounded; no unbounded queue or sleep is hidden in the
reference. Backpressure and explicit phase-specific timeout inputs
are tested; physical wait budgets and CDC are future work.

## Acceptance and next steps

Run `python3 Tools/test_ne2000_host_endpoint.py` and
`python3 Tools/test_ne2000_host_endpoint_mutations.py`. The functional
tests exercise real NIC reference register/DMA effects and full
SRAM comparisons, session change with reused local ticket, release/
completion ordering, malformed/wrong-direction fields, replays,
backpressure, exact LAST, source and claim timeouts, TX quarantine,
guest STOP, coordinated reset, link loss, max-length frames and
simultaneous independent directions.

M6n2b: implement a standalone synthesizable session/descriptor fence
for the actual `atlas_ne2000_rx_frontend` with TX enabled. Define
accepted-edge semantics for session activation/quiesce and trusted
fresh-ID provisioning, RX sequence/index/length, stream abort and
terminal acknowledgement; verify actual RTL SRAM and guest status
under malformed/replayed messages and held response. Split TX
ordered capture/release/completion integration into subsequent
bounded tested steps. Wire real host transport, CDC, canonical
MMIO/global IRQ and actual ETH0 only after corresponding gates;
no port/address allocation or physical timing claim here.

## M6n2b1: synthesizable local session fence

The first actual RTL building block is
[`atlas_ne2000_session_guard.sv`](../Hardware/atlas_ne2000_session_guard.sv).
It is a standalone synchronous guard, not yet connected to the NIC's
data or completion ports. The supervisor must provide the opening
proofs; the guard does not independently observe the writer's drained
state, manage reset distribution, allocate a persistent session ID or
authenticate the HPS.

| Port | Direction | Meaning |
|---|---|---|
| clk | in | Single local clock |
| rst | in | Coordinated synchronous hardware reset; masks all session outputs immediately |
| quiesce | in | Trusted revoke/link loss; masks outputs on the same offered edge, clears active on edge |
| local_drained | in | Trusted evidence that local old transactions/leases are drained before opening |
| peer_reset_confirmed | in | Trusted evidence of corresponding peer reset/drain for this opening |
| open_valid | in | Administrative offer; hold ID stable until handshake or withdraw on revoke/reset |
| open_session[63:0] | in | Proposed fresh nonzero ID |
| open_ready | out | Closed, armed, both proofs present, not reset/revoking |
| open_accepted | out | Combinational accepted-edge pulse: valid/ready and proposed ID > high-water |
| open_rejected | out | Combinational rejected-edge pulse: valid/ready and ID <= high-water |
| active | out | Current session valid; inhibited while reset/quiesce asserted |
| active_session[63:0] | out | Current session when active, otherwise all zero |
| rx_session[63:0] / rx_match | in / out | Exact current-session predicate for receive offers |
| tx_session[63:0] / tx_match | in / out | Exact current-session predicate for transmit capture/release |
| completion_session[63:0] / completion_match | in / out | Exact current-session predicate for trusted completion |

Opening is intentionally a one-shot administrative handshake, not
a pipelined stream. After reset or quiesce, a closed edge with
open_valid=0 must be observed before an offer can be consumed.
A valid offer held from a previous session therefore cannot
reopen automatically. Missing proofs backpressure without changing
state; if the supervisor withdraws or asserts quiesce/reset the
old offer is canceled. When valid&&ready, either acceptance or
rejection is reported on that edge. Both consume the offer and
disarm until another low valid edge. The new session does not match
data until after the rising edge that accepted it. Rejection never
changes the 64-bit high-water; zero and reused/lower IDs are rejected,
maximum ID can be accepted at most once per coordinated reset
lifetime. No increment or wrap in hardware. Offers while active
cannot replace the current session. Quiesce takes priority over an
activation and all three matches on the same edge. Quiesce retains
high-water; only coordinated hardware reset clears it.

Proof inputs are evaluated at activation, not automatic live link
health signals. After opening, the supervisor must signal a later
loss explicitly through quiesce. All inputs are in one clock domain;
a real HPS transport requires coherent CDC, not a direct asynchronous
64-bit bus or a bare Boolean synchronizer. A downstream transaction
must gate its own valid/ready and commit on the matching predicate,
not latch authorization indefinitely. The guard cannot undo already
accepted NIC effects. On revoke the future bridge must abort or drain
the actual local producer/consumer with correct ownership semantics
before asserting local_drained. A separate supervisor still needs
to establish fresh IDs across hardware resets or demonstrate that
all surviving old messages were discarded. Volatile high-water
does not guarantee uniqueness across physical power cycles.

The [cycle oracle runner](../Tools/test_ne2000_session_guard.py)
generates directed and randomized accepted-edge vectors and tests
the actual SystemVerilog with Icarus. The same runner's --mutations
option rejects fourteen deliberate regressions; --yosys checks
generic storage collection (one 64-bit high-water and two state
bits, no asynchronous FF, latch or RAM). This is not a Cyclone V
placement/timing test. Next, connect RX sequence/descriptor and byte
fencing, explicit commit/abort and terminal results to the real
combined frontend; the session guard alone does not filter packets
or publish any NIC status.

### RX bridge implementation boundary (next milestone)

When binding the guard, use a distinct internal lifecycle from the
host-visible active flag: a revocation must stop new host offers
immediately, yet an already accepted local NIC transaction may
still require its abort/result to drain. Do not mask the internal
NIC acknowledgement on quiesce and then falsely assert local_drained.
The next stage must retain the old internal ownership information
until actual completion/drain; no old result can be exposed through
the new session. In the proposed final-byte hold approach, sequence
high-water advances only upon valid accepted descriptor; matching
malformed byte prior to final forwarding requests intentional abort,
wrong identity does not touch the live stage. NIC admission rejection
or source timeout may arrive before the producer finishes, and the
bridge must give the actual terminal result precedence over a new
byte/commit. A host timeout, duplicate or wrong identity after final
forwarding cannot undo the NIC's already accepted transaction.
Test with actual ready/valid backpressure and both old/current
session/sequence on each accepted edge, including quiesce on a
coincident byte/commit/result edge, result drain while externally
closed, and opening backpressured until internal ownership has drained.

## M6n2b2a: synthesizable RX envelope/ownership fence

[`atlas_ne2000_host_rx_guard.sv`](../Hardware/atlas_ne2000_host_rx_guard.sv)
implements the final-byte hold approach described above. The
testbench connects the **actual session guard** to the new module
and a controlled NIC-like peer, not the actual NIC writer. All
signals are in the same clock domain; this remains a logical
interface, not a physical wire format or allocated register map.

| Host port | Meaning |
|---|---|
| msg_valid, msg_ready | One synchronous envelope offer / accepted edge; valid independent of ready |
| msg_op[2:0] | 0 BEGIN, 1 BYTE, 2 COMMIT, 3 ABORT, 4 ACK; 5–7 invalid |
| msg_session[63:0], msg_sequence[63:0] | Full current session and nonzero RX sequence |
| msg_length[15:0] | BEGIN length, 60–1514 bytes |
| msg_index[15:0], msg_data[7:0], msg_last | BYTE index, value, LAST exactly iff index=length−1 |
| msg_accepted, msg_rejected | Mutually exclusive combinational verdict of consumed message (valid&&ready) |
| result_valid, result_session, result_sequence | Held terminal identity, masked when externally closed |
| result_code[3:0] | Exact terminal code from NIC (0–10 in current actual frontend) |
| result_transport[1:0] | 0 normal, 1 explicit precommit abort, 2 malformed matching byte |

Unused fields are ignored by opcode; no binary envelope encoding or
register address is defined. The controller responds to an offered
valid independent of producer readiness. Here ready is offer-dependent
(not an invitation for the source to wait for ready before asserting
valid). Host keeps valid and the entire envelope stable until a
handshake or session revocation. A fresh valid descriptor in IDLE
requires the actual NIC start handshake on the same edge; only then
does RX sequence high-water advance. Stale/zero sequence, invalid
length, wrong session, or unknown operation are consumed with reject
without altering a different live stage. A valid fresh new BEGIN while
one transaction/result occupies the slot is backpressured. High-water
survives ACK and aborted/rejected-at-NIC transactions and resets only
on the accepted fresh session edge when drained; it cannot wrap.

The seven major cases (six encoded states) are:

| State / case | Host action | NIC ownership or effect |
|---|---|---|
| IDLE | valid fresh BEGIN | real start handshake, freeze keys/length |
| STREAM | exact nonfinal BYTE | byte handshake follows actual ready |
| STREAM → HELD | valid final BYTE with LAST | save byte locally; do not offer it to NIC |
| HELD → WAIT_DONE | matching COMMIT | forward saved byte with LAST only on real ready edge |
| STREAM/HELD → WAIT_DONE | matching ABORT or matching malformed BYTE | intentional abort pulse; wait actual terminal |
| WAIT_DONE / DRAIN | reject offers or close | after final byte do not undo NIC work; on revoke drain internally |
| RESULT | exact ACK | release held result; no replay of sequence |

Early matching COMMIT in STREAM is backpressured, so an incorrect
host holding such an offer may ultimately encounter a genuine
NIC source timeout; producer should not issue it before all bytes
are accepted. In HELD, any extra matching BYTE is malformed and
requests intentional abort before LAST forwarding. The host can
capture the final byte even if NIC byte_ready is low (single byte
register). COMMIT then maintains immutable data and LAST with
stable host valid until actual readiness. No additional frame RAM.
After final forwarding, a repeated COMMIT/ABORT/BYTE is rejected
without retracting the accepted final beat. Wrong identity always
rejects without aborting another source. Matching transport framing
errors consume a rejected byte, issue an intentional abort, and
record transport reason 2; accepted explicit abort records 1.
The actual terminal code is retained independently, and may for
example be 5 or 10 rather than the expected abort code 0 if
another NIC event takes precedence.

For an owned source, NIC done_valid has priority over simultaneous
host byte/commit/abort: no new host handshake or NIC byte valid
on the terminal edge. NIC done_ready is true in STREAM, HELD,
WAIT_DONE, DRAIN even when external session is closed. Once a NIC
result is consumed, hold exact code and key for matching ACK if
session still live; never synthesize PRX from transport acceptance.
Only RESULT exposes code/cause/identity; all zero when invalid.
Transport does not generate an IRQ or manipulate packet SRAM.

The session guard's active/session/open_accepted and rx_match connect
to this module's session_active/active_session/session_open/session_match.
With revoke or coordinated reset, external activity and result
visibility suppressed on the same edge. Revoke in STREAM/HELD
requests intentional abort if NIC done not already offered;
revoke after accepted final byte must not abort NIC writer.
DRAIN preserves internal done_ready and discards old terminal
results. A result already held in RESULT is simply discarded on
revoke. After DRAIN or RESULT disposal, new session can be
opened only with guard's trusted peer proof and actual drained
evidence. The bridge's drained requires IDLE, no unexpected
NIC done and NIC start_ready; a system with additional TX/other
owners must AND their own drain evidence into the guard too.
Coordinated reset resets both peers; unilateral reset is not
a supported recovery mechanism.

Acceptance: `python3 Tools/test_ne2000_host_rx_guard.py` with
optional `--mutations` and `--yosys` runs the real session/RX
fences and independent controlled NIC peer. 31,258 checks,
36 accepted NIC descriptors, 9177 forwarded bytes, 22 LAST,
8 intentional abort edges, 35 terminal drains and one shared
reset cancellation. Continuous-valid bursts with pseudo-random
peer stalls, exact bytes and LAST across frame boundaries,
all actual terminal codes 0–10 passed through, no final byte
before commit, malformed matching byte and full-width aliases,
revoke before/after final/while result/while unaccepted descriptor,
and terminal winning over simultaneous offer or revoke.
Sixteen deliberately broken RTL variants rejected. Generic
Yosys storage 241 synchronous FF bits (one 8-bit data register,
three 64-bit keys/history plus length/index/state/result), no
inferred latch, packet RAM or asynchronous FF.

**Next M6n2b2b:** bind these exact ports to the actual combined NIC,
use the existing private RX stage and writer, verify complete
packet SRAM/header/FCS, IRQ and CURR/RSR across malformed,
backpressure, early rejection, source timeout, revocation and
guest STOP/reset. The controlled peer's passed handshake tests
are not proof of actual NIC behavior. Physical HPS transport,
persistent session IDs, CDC, canonical MMIO/IRQ allocation,
Ethernet and timing remain open.
