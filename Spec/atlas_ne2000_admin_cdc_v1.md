# M6n2d6c1 — independent administrative clock crossing

Trusted administrative service has its own clock `a_clk`.
The NIC clock is `clk`. The ordinary data clock and mailbox
are not involved. Use the validated single-transaction bundled
mailbox with 195 request and 397 reply bits, independently
of ordinary transport loss/reset. Only coordinated full-system
reset may reset the administrative mailbox and supervisor
together; it must span at least one NIC clock edge. Both local
mailbox release chains still require their respective clocks.
Administrative-only reset/restart is **not** provided.

| Request bits | Field |
|---|---|
| 194:131 | epoch |
| 130:67 | ID |
| 66:3 | argument |
| 2:0 | operation |

| Reply bits | Field |
|---|---|
| 396:333 | echoed epoch |
| 332:269 | echoed ID |
| 268:205 | echoed argument |
| 204:141 | resulting epoch |
| 140:138 | operation |
| 137:136 | result |
| 135:128 | status snapshot |
| 127:64 | active session snapshot |
| 63:0 | pending ticket snapshot |

The actual supervisor withdraws its offer arm during loss and
requires a low valid edge afterwards. A queued CDC command
held continuously valid through loss would otherwise strand
the slot. Gate both destination valid and destination ready
symmetrically: while loss is high, and until one NIC edge
with loss low, do not present the command. Leave payload and
the underlying mailbox untouched. The supervisor sees a low
valid edge on the first post-loss clock and the queued request
then receives its actual keyed verdict (STALE if its epoch
was invalidated). Do not create a fake local acknowledgment.
Loss is a trusted NIC-clock synchronous level, not a crossing.
A command already accepted before loss retains its real
response, even if the administrative clock is halted.

No live epoch bus crossing: issue STATUS (op 0), epoch=0,
ID=0, argument=0. This can never execute a state change and
returns STALE with the then-current resulting epoch and keyed
snapshot, without consuming a monotonic ID. It is not a live
epoch guarantee; later state-changing commands still compare
the epoch at execution. Fresh IDs must be strictly increasing
across ordinary loss and retained by the trusted service
during the coordinated lifetime. Query does not disclose the
ID high-water; recovery of an independently crashed admin
service without its retained counter is outside this contract.
No guessing a future epoch or retrying an ambiguous accepted
command. Epoch exhaustion and missing clocks can indefinitely
backpressure; no timeout fabricates a reply or drain.

`a_drained` is a local source-slot observation only, not proof
of actual NIC or ordinary transport drain. The response is
an immutable snapshot, even after ordinary link reset. The
physical trust/access boundary, admin-only reset/reconciliation,
actual external peer-reset signal, target clock, bundled data
constraints and physical MTBF/STA are still open. This isolated
CDC test uses the actual supervisor plus a controlled NIC model;
next connect the transport to actual supervised frontend.

## Offline acceptance

`python Tools/test_ne2000_admin_cdc.py --mutations --yosys yosys`
using Icarus 12.0 / Yosys 0.23 passed 4,238 comparisons and
617 completed administrative transactions (618 accepted at
the supervisor; one accepted STATUS reply explicitly discarded
by coordinated full reset). Three independent clock ratios,
one exact modeled ticket abort, 512 high-entropy stale
transactions, halted source/destination clocks, old reply
retention, loss before offer delivery and after actual command
acceptance, explicit RESET reply, discovery, retained command
ID across loss, and full reset. The no-gap mutant produces an
actual stuck queued request; gating the reply on loss loses an
accepted response. Nine deliberate mutants rejected (loss
gating/reset, request/reply bit/field corruption, reply loss).
Generic synthesis: 592 ordered payload bits in two bank pairs,
four two-stage control synchronizers, no undriven signals,
combinational SCCs or latches. This is offline actual supervisor
with controlled NIC state, not actual integrated packet NIC.
