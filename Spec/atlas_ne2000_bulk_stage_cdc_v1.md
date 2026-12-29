# M6n2d14a — protected local pre-effect RX stage crossing

Use the existing coordinated-reset, one-outstanding bundled-data
mailbox. The request crosses atomically with three full authority
tags, frame, op, length, word index, data and mask. Reply echoes
frame/op/index and all tags, plus status and data. A host source
checks trusted local identity before accepting; receiver checks its
own coherent trusted authority at actual stage acceptance. Never
cross unbundled authority; the two local authority sources must be
provided by the existing trusted supervisor in a later integration.
This is pre-effect RX staging only, no wire/NIC launch or physical
HPS address. The destination bridge exposes exclusive ordinary
stage request/response ports, suitable for the existing stage or
actual combined frontend. Status 0/1 is actual successful/error
response, 2 means no actual accept, 3 accepted stage operation
but destination authority lost before reply handoff; data zero.
The accepted stage is private pre-effect and must be fenced on
destination authority loss. Never retry automatically.

Host tracks accepted request identity, checks complete echoed
metadata, and separately checks reader identity. Wrong reader
cannot see or consume a held reply. A host authority loss during
an outstanding transaction is sticky, even if the same triple
returns; the old raw reply is consumed privately to drain transport,
and the exact old grant is quarantined until a different trusted
grant and drain. Status 3 also quarantines the old grant. Mismatched
reply metadata is a sticky protocol fault, not a result; require
coordinated recovery. A normal stop blocks admission but retains
already accepted reply; two local drains are separate observations,
not proof of physical session re-opening. Remote revoke is not
instantaneously visible across clocks. A genuine returned status
0/1 reports historical accepted stage result, never current remote
permission. A later actual request checks current remote authority
again. Common reset is coordinated for this isolated transport and
private stage only; no reset of an accepted NIC owner.

## Local transport protocol and generic evidence

The 315-bit request is {op[3], lifetime[64], lease[64], session[64],
frame[64], length[11], word_index[9], data[32], byte_enable[4]}.
The 302-bit response is {op, lifetime, lease, session, frame,
word_index, status[2], data[32]}. Absence of visible response is
not an accepted result. Local destination denial before acceptance
is 2, actual stage error 1, accepted but revoked before response
launch 3; latter requires fresh grant before next operation at source.
Once response was launched its value is historical, not remote
current permission. A malformed echo is a sticky local protocol
fault distinct from authority loss, not automatically recovered.
A normal stop differs from a fence: only new admission is blocked.

Six independent half-clock ratios 5:7, 7:5, 3:19, 17:3, 5:5,
11:13: 19,265 assertions, 4,764 source accepts, 4,746 visible
source replies, 4,734 actual stage accepts and 4,728 actual stage
replies. Each ratio exercises complete 379-word upload/read of
1514-byte immutable snapshot, exact final mask, status/error,
all independent high identity tags at both source and destination,
wrong reader, stop including already drained admission, stopped
source/destination clocks, temporary source revocation and delayed
reply under revived same grant, destination before/after actual
accept and after actual reply before launch, coordinated isolated
reset/reprovision. Different counters deliberately reflect
discarded/denied/ambiguous results instead of automatic replay.
Corrupted real echo binding: 18 checks, no leaked response and
sticky fault even with fresh grant. 21 functional mutants rejected.

Generic flattened Yosys check, 1,833 FF bits, exact 315/302 launch
and receiving capture widths, four two-flop control and four
async-assert/sync-release reset chains, no other cross-domain
FF/control/output dependency, RAM/latch/SCC. Three deliberate
raw crossing mutants rejected structurally. Original mailbox
40,770 checks / 1,554 transactions, twelve functional and three
structural mutants passed/rejected as expected. Actual NIC
launch/terminal and protected cross-clock TX are separate next
steps. Physical bundled-data constraints, routed delay/skew,
recovery/removal, MTBF and Quartus fit not established.
