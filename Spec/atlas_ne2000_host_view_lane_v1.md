# Atlas16 NE2000 bounded output view lane (M6n2d3a)

A synchronous transport-neutral readback slot for local typed
NIC outputs. No physical HPS register address, CDC, external
Ethernet service or guest MMIO allocation. One instance will
observe each of three real sources: held RX terminal result,
TX descriptor, and held TX byte. This step uses the real
session guard and a controlled source. Actual NIC binding is
separate and must verify accepted-edge cancellation/ownership.

## Proposed typed payloads

Source supplies a valid bit, full 64-bit current source session
and a complete immutable payload while that source identity
is live. Entire payload includes the actual key, not just
a short index. Proposed little-word-order layout (word 0
contains bits 31:0, unused high final bits read zero):

| View | Bits | Field |
|---|---:|---|
| RX result (70 bits) | 63:0 | actual sequence |
| RX result | 67:64 | actual terminal code |
| RX result | 69:68 | transport reason |
| TX descriptor (80 bits) | 63:0 | actual ticket |
| TX descriptor | 79:64 | length |
| TX byte (88 bits) | 63:0 | actual ticket |
| TX byte | 79:64 | full index |
| TX byte | 87:80 | data |

A separate nonzero 64-bit view token is provided by the
trusted host for each ACQUIRE; it is not the NIC sequence,
ticket or command-assembly token. Each view lane has its own
strictly increasing token namespace within one session.
Real accepted administrative open installs the epoch, and
only a fresh accepted acquisition advances token history.
No wrap/reuse after release, discard or invalidation.
Across resets, trusted fresh session provisioning and proof
of external drain remain required.

## Local word request/response

All inputs and outputs synchronous to the same clock, not CDC.
Each request carries full session, full view token, opcode
and 16-bit word index, and is held stable until handshake.
There is one registered response slot, holding exact request
session/token/opcode, accepted flag and 32-bit read data until
rsp_ready. New requests are blocked while a response is held.
A request edge consumes the word operation even if rejected.
Return data is zero except for accepted READ.

| Opcode | Action | Valid conditions |
|---:|---|---|
| 0 | ACQUIRE | idle, exact current session, fresh nonzero token, source valid in current session |
| 1 | READ | exact current view, still-live source, in-range word index |
| 2 | RELEASE | exact current view, still-live source, every word read |
| 3 | DISCARD | exact view in HELD or STALE, regardless of read mask |
| 4–7 | reserved | reject |

ACQUIRE atomically captures the complete source payload.
READ can visit words in any order and repeat a word; accepted
read marks its bit. Because there is one response slot and
new requests wait until response consumption, RELEASE cannot
overtake any accepted read response. At RELEASE, consume only
if CONSUME_ON_RELEASE=1 for the TX byte view. RX result and
TX descriptor views have CONSUME_ON_RELEASE=0: their view
release never performs RX ACK, TX snapshot RELEASE or TX
completion; those are separate actual packed command messages.
DISCARD never issues source consume. A failed operation does
not mutate an outstanding view or another source. An explicitly
rejected acquisition may be retried if the host knows no
acquisition occurred; a lost verdict is not a known rejection.

## Source withdrawal, reset and revocation

A held view is current only while source_valid remains true,
source_session exactly equals the installed epoch, and the
entire current source payload equals the frozen captured
payload. A withdrawal or any observed change in payload or
session immediately prevents new READ/RELEASE acceptance,
and latches STALE on the next edge. Even if the source later
returns identical bits, a stale view is not resurrected.
Only exact DISCARD frees it; a new view needs a fresh token.
Source identity non-reuse and truthful validity across every
clock must be guaranteed by the actual NIC producer. A source
changing away and back entirely between two sampled clock
edges is outside the synchronous contract.

Already registered READ responses are historical observations
of the snapshot and remain immutable while held, even if the
source subsequently invalidates. They cannot be treated as
permission to consume: RELEASE still checks the current
source and the stale latch again. A transport must validate
the release verdict; source expiry after some reads can make
the transfer unusable. Same-edge guest STOP/cancellation
must mask actual source valid before an offered RELEASE can
generate consume. No source transfer on ACQUIRE, READ,
DISCARD, incomplete release, wrong key, invalidated source,
reset or revoke. The consume pulse is only the accepted
RELEASE edge with exact current source; it assumes the
actual source is a held ready/valid byte whose valid does not
combinationally depend on consume. This is a separate
binding gate, not inferred from controlled-peer tests.

The accepted opening edge occurs before session active.
Only that authorized event installs an epoch. When session
inactive/mismatched or reset, all request/response/view and
consume outputs mask immediately, local state/response
discard at edge. A lost response after a previously accepted
consume is ambiguous, never permission to replay. Drain is
true only when no view and no outstanding response; on revoke
drains after the clock edge, not early. It does not prove the
actual NIC or other transport lanes are drained. The external
supervisor must include them all along with peer proof and
persistent session freshness. No autonomous timeout or
physical transfer rate is established by this module.

## M6n2d3b: verified composition with actual NIC

`Hardware/atlas_ne2000_host_word_frontend.sv` now has an opt-in
`ENABLE_VIEWS=1` profile. Its three view request/response lanes use
flat little-lane-order vectors, independent of the two word-command
lanes. Each 64-bit session/token pair remains full-width. Each view
has exactly three 32-bit words; unused high bits are zero.

| Lane | Source payload concatenation (MSB first) | Release |
|---:|---|---|
| 0 | transport reason, terminal code, RX sequence | passive |
| 1 | TX length, TX ticket | passive |
| 2 | byte, full index, TX ticket | consume exactly one held byte |

Only lane 2's accepted consume can drive the actual NIC byte-ready in
view mode. The legacy direct byte-ready input is ignored in that mode;
the typed outputs remain observable for local diagnostics. The
default parameter zero ties off every view output, keeps direct
byte-ready behavior, and contributes no output view owner.
An actual RX terminal ACK, TX snapshot release and TX completion
remain separate accepted word-command messages. Each of the five
transport lanes and both NIC directions contributes to the aggregate
session drain; no shortcut from an idle NIC substitutes for a
stale or held view. The independent session guard remains the
single authority for opening a new local epoch.

Actual shared RX/TX frontend verification:
191,464 checks, 12,591 word operations, 387 RX / 1,643 TX peer
handshakes, three complete 16-KiB SRAM scans and 13,171 view
operations (1,634 byte consumes). Actual packet and FCS contents,
guest IRQ, passive release, wrong high token/indices, immutable
TX bytes, stale views held across actual ACK/completion, individual
drain ownership, guest STOP on the same edge as a fully read release,
concurrent view responses, reset and revoke/reopen are exercised.
11 deliberately broken bindings fail. Default direct word-command
profile retains 143,759 checks and rejects all 12 known wiring
mutations. Generic flattened synthesis reports no combinational SCC,
no latch, exactly two 8192x8 and two 1514x8 memories with synchronous
read/write ports in both profiles. Neither timing nor physical
implementation is established.

Run separately from the project root (Icarus 12.0, Yosys 0.23):

```sh
python3 Tools/test_ne2000_host_word_frontend.py --views --mutations --yosys yosys
python3 Tools/test_ne2000_host_word_frontend.py --mutations --yosys yosys
```

Next gate: define a bounded transport envelope for these five
synchronous request/response lanes, retain explicit session and
response ownership across reset, and verify it locally against
this actual NIC. Only then design reviewed address allocation,
CDC and HPS service binding; no physical network access, socket,
TAP or permission to change ETH0 is provided here.
