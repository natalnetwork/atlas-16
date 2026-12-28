# M6n2d6a – trusted NIC-clock administrative command endpoint

The ordinary five-lane data transport is not privileged. Adding an
administrative opcode there would let a stale ordinary packet open,
revoke or abort a session and would couple loss recovery to the very
mailbox that may be broken. Instead use an independent, single-slot,
NIC-clock administrative endpoint. A future trusted adapter must
transport its commands and returns independently of ordinary reset.

All signals here are NIC-clock synchronous. Coordinated full-system
reset alone resets administrative identity. An independently detected
loss (level, sampled for >=1 NIC clock edge) always has priority over
commands. Its rising edge invalidates the prior administrative epoch;
the level immediately forces stop and transport reset and prevents
command acceptance. No timer proves peer reset or drain. No HPS address,
physical reset detection, CDC transport or live network is specified here.

Commands: ready/valid, 64-bit epoch, 64-bit strictly increasing command
ID (never zero), 3-bit operation, 64-bit argument. Epoch starts at one,
advances once for each assertion of loss and each successful RESET or
REVOKE. Saturation at all ones followed by another invalidation locks
out the endpoint until coordinated full reset. ID high-water is retained
across epoch changes. A fresh request consumes its ID even when refused.
An ID or epoch mismatch causes no action and returns STALE. A low valid
edge arms a new offer, including after loss. Bad parameters cause REFUSED.
OK is 0, REFUSED is 1, STALE is 2 (3 reserved).
The reply is a held, immutable keyed verdict (epoch, ID, op and argument)
and a status snapshot of the **acceptance edge**, not a continuing
guarantee; it carries the resulting epoch. No new offer while a reply
is held, even if loss occurs. Independent loss/epoch indication is live.

| Op | Args | Condition/action on accepted edge |
|---|---|---|
| 0 STATUS | 0 | Snapshot; no external side effect |
| 1 STOP | 0 | Assert stop; **not** proof of drain |
| 2 REVOKE | 0 | Stop held, aggregate drained, active; schedule one-clock quiesce, invalidate epoch |
| 3 RESET | 0 | Force stop and schedule one-clock transport reset; invalidate epoch, not NIC system reset |
| 4 ABORT | exact nonzero retained ticket | Stop held, transport stopped, inactive, fresh peer proof; pulse abort only if actual pending/ticket/ready match; success only actual accepted |
| 5 OPEN | nonzero session ID | Stop held, aggregate drained, inactive, fresh peer proof; success only actual accepted from NIC, which enforces greater session |
| 6 RUN | 0 | Stop held, transport stopped, active; release stop (may resume unfinished logical work) |
| 7 | any | Refused |

REVOKE/RESET schedule a registered one-clock pulse beginning immediately
after the command acceptance edge; the downstream synchronous revoke
executes at the following edge. The registration avoids a combinational
loop through the downstream active/drained predicates. No new command
is accepted during these pulses. A response OK means the action was
admitted, not that all downstream recovery has completed. A concurrent
guest may create a retained ticket, so check fresh drain and pending
status again before OPEN. External loss is a separate immediate fence.

Fresh proof: clear arm on full reset, loss, successful RESET/REVOKE
and throughout their registered pulses.
After loss released observe external peer_reset_confirmed low on a clock
edge, then high; no substitute based on local mailbox emptiness. Forward
only qualified level to the underlying NIC-clock frontend. The underlying
frontend independently qualifies its own open readiness. ABORT never
assumes that the external send did not occur; it retires a retained
ticket only with independently confirmed peer reset, and does not retry
it. External service must establish real reset/quiescence and invalidate
any outstanding work before giving that proof. A lying proof signal is
outside this block's trust boundary. On normal stop a retained response
or halted host clock can prevent completion indefinitely.

Snapshot bits MSB to LSB: exhausted, loss, proof, stop, stopped, drained,
active, pending. Snapshot is pre-command state (e.g. successful STOP may
report stop=0); resulting epoch is post-command. Read fresh STATUS for
postcondition and wait for actual stopped/drained. Active session and
pending ticket returned in the same immutable snapshot.

The first implementation tests against a synchronous controlled endpoint
model, including held requests/responses and refusal. Integration with
actual dual-clock frontend and separate admin CDC transport are subsequent
steps; no actual NIC/board acceptance is claimed by this isolated test.


## Offline acceptance

`python Tools/test_ne2000_supervisor.py --mutations --yosys yosys`
(Icarus 12.0, Yosys 0.23) passed 344 explicit checks, three modeled
accepted opens, one exact modeled ticket abort and one normal revoke.
Fourteen deliberate functional defects were rejected: missing epoch
and ID freshness, truncated ID, lost loss priority, repeated loss
epoch, stale proof and proof sampled during reset, missing drain
checks, false OPEN verdict, wrong abort forwarding, held command
rearm, occupied response bypass and epoch overflow. Generic
synthesis: no undriven nets, combinational SCCs or latches.
Epoch saturation was reached by a testbench-only forced boundary.
This is a command-contract test with a controlled synchronous
endpoint, not the actual NIC acceptance. The actual CDC frontend
remains unmodified. Next bind this endpoint to it and exercise
real packet, stop and recovery transactions before translating
the separate administrative transport to a physical adapter.
