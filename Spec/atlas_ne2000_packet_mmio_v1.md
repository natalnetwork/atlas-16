# M6n2d8b — ordinary packet relative MMIO, protected result ownership

The ordinary NIC envelope carries a complete 183-bit request and
186-bit reply over a coherent h_clk mailbox. This isolated adapter
adds a bounded 32-bit relative register interface without assigning
a physical HPS address or changing the NIC packet/session rules.
The retained administrative interface remains independent. No live
network, external reset proof or hardware qualification is implied.

## Trust and admission

A future trusted exclusive ingress provider supplies synchronous
`service_authorized`, nonzero `lease_token`, `authorized_session`
and `ingress_fence` in h_clk. Session is the actual accepted
admin session, not a software-staged field or unsynchronized
NIC-domain bus. A service replacement must be fenced over an h_clk
edge and use a new lease token; stale writers must be excluded by
the protected fabric. Lease is an ownership label, not authentication.
No relative bus offset writes these signals. A change of lease or
session immediately masks bus ready/valid and data, destroys partial
staging/captured view on the next source edge, and requires a low
valid edge to rearm. Authorization loss does not consume, erase,
or auto-replay an already accepted underlying envelope.

One bus request and one immutable response, full byte enable only,
low valid after each accepted request. Unauthorized transactions
are not accepted; the upstream protected fabric must handle denial.
A complete SUBMIT is offered only on a simultaneous actual
`h_req_ready` edge (ready is registered-mailbox-derived, independent
of valid); a not-ready refusal means no underlying request was
accepted. It consumes stage even on refusal. No held valid is
withdrawn before a ready edge because the pulse only occurs with
ready. No automatic replay.

## Register map (relative word offsets)

| Offset | Access | Meaning |
|---|---|---|
| 0 | R | identity 0x4e4f3031 (NO01) |
| 0 | W | 1 BEGIN request, 2 SUBMIT, 3 CAPTURE view, 4 BEGIN ACK, 5 ACK, 6 ABORT stage, 7 RECOVER lost |
| 1 | R | bit 0 capture valid, 2:1 stage kind, 8:3 six staged bits, 14:9 response read-mask, 17:15 state |
| 0x10..0x15 | W | six 32-bit words, each exactly once |
| 0x20 | R | captured state bits 2:0, response valid bit 3, request history valid bit 4 |
| 0x21..0x26 | R | 183-bit request, zero pad high bits |
| 0x27..0x2c | R | 186-bit reply, zero pad high bits |

Both BEGIN kinds stage the exact request vector, little-endian word
order, word 5 high 9 bits zero. Request bit layout: data 31:0,
index 47:32, op 51:48, token 115:52, session 179:116, lane 182:180.
SUBMIT requires idle state, completed unambiguous stage, matching
nonzero trusted session and actual h_req_ready. Invalid lane/op or
token is still subject to the actual NIC envelope verdict. Duplicate,
partial, invalid write, missing word or reserved bits on acceptance
discard partial stage. Reads do not mutate a stage. Invalid reads
return zero and error.

Response wire: result 1:0, data 33:2, accepted 34, index 50:35,
op 54:51, token 118:55, session 182:119, lane 185:183. Every echoed
identity field must equal the accepted request. Response is captured
**without consuming the underlying mailbox**. CAPTURE freezes state,
request and historical response, resets read mask. All six reply
words must have been read and their bus responses consumed before ACK;
ACK also requires a complete exact request key stage, matching
snapshot and live response, current protected ingress, and response
state. Only this edge drives actual h_rsp_ready. Local ACK is not
NIC TX completion, RX ACK, or external send success.

## Ownership across stop and loss

| State | Meaning |
|---|---|
| 0 IDLE | no underlying envelope owner; retired history may remain |
| 1 WAIT | accepted envelope waiting for real reply |
| 2 REPLY | exact immutable reply captured, underlying reply still held |
| 3 FAULT | incorrect or changed echoed response; do not consume |
| 4 LOST | accepted envelope disappeared without exact ACK; uncertain effect |

Holding h_rsp_ready low until exact ACK naturally keeps actual
mailbox h_drained low during slow/status/readout consumers and
normal STOP. No extra drain proof inserted. At a service withdrawal,
partial stages and bus/snapshot replies disappear; an outstanding
request/reply retains its exact identity. If actual local mailbox
later indicates drained without exact ACK, mark LOST. This is a
local transport observation, **not** proof no external Ethernet
effect occurred or that the NIC ticket retired. FAULT likewise
cannot be acknowledged; actual independent transport revoke/reset
can remove mailbox owner then produce LOST. Do not synthesize a
success or retry. RECOVER is a local bookkeeping operation only:
requires LOST, actual h_drained, no actual response and a *greater
trusted already accepted* session than the original lost request.
The external supervisor has separate obligations for exact ticket
abort, real peer retirement and session non-reuse; this adapter
cannot establish them. A coordinated reset clears history.

## Composed NIC and transport budget

`atlas_ne2000_mmio_frontend` connects this adapter in h_clk
and the administrative register adapter in a_clk to the real retained
NIC. The endpoints have independent authorization and fencing.
A trusted provisioner outside these endpoints must supply a unique
boot lifetime, lease generation and an actual accepted session in
the correct clock domains. No physical absolute address, HPS
bridge decoder, kernel privilege or peer transport is defined here.

Isolated controlled mailbox fixture: 8,905 comparisons,
2,244 bus requests / 2,243 replies, 69 actual mailbox takes and
66 releases (three deliberately unresolved/lost), 22 deliberate
mutants rejected; generic synthesis PASS.

Actual NIC fixture: 228,753 comparisons, 1,636 ordinary operations,
8 admin operations, 56,414 ordinary and 816 admin bus accesses,
1,635 actual packet takes and 1,634 releases (one deliberate loss),
60 TX bytes, one RX/FCS and full NIC SRAM scan. Normal STOP remains
pending for a held ordinary reply even after access withdrawal;
the replacement service captures and exact-ACKs it. Raw transport
loss does not create an ACK; same-session recovery fails, actual
greater session plus trusted authority allows local recovery.
Independent fence invalidates a partial stage without changing NIC.
The sequential fixture uses SOURCE_IDLE_CYCLES=16,384, intentionally
larger than the raw-envelope test. The negative experiment at 2,048
cycles reproduced a final-byte/COMMIT rejection: the last byte is
held in the RX guard until COMMIT, so two multiword exchanges must
fit inside a single source idle budget. This is a functional proof
with explicit test budget, not a Linux throughput guarantee.
Physical service latency must be measured and the watchdog and
packet transport optimized/budgeted before deployment.

Seven deliberate actual dual-binding mutants rejected; generic
flattened Yosys synthesis passed without latches, logic loops or
undriven nets. This is not Cyclone V mapping or timing sign-off.

## Portable host driver (candidate, 2026-12-29)

`Software/tools/atlas_ne2000_host_driver.{c,h}` implements the
relative full-word exchange callback, little-endian bit codecs and
explicit submit/capture/acknowledge/LOST reconciliation. A callback
must return OK only after consuming an actual successful bus reply;
a deterministic endpoint refusal is REFUSED, any unconfirmed outcome
is UNCERTAIN. No helper retries a failed stage or infers whether a
submit/ack actually occurred. Caller captures the retained view after
a failure, using independently established current authority.
ACK re-observes the complete view and checks the caller's exact
request and response before staging; RTL independently requires the
current capture, consumed response-word mask and live equality.
A re-observed historical, WAIT, FAULT or LOST view is not acknowledged.
The explicit LOST recovery helper only requests local bookkeeping
recovery; no remote proof/open/drain is generated by C. Caller owns
serialization, lease continuity, authorization, timeout bounds and
policy. No physical addresses or live networking in this module.

2026-12-29 M6n2d9b: the production C driver now also drives the
complete existing three-clock NIC frontend. Both relative ports
use actual valid/ready requests and consumed RTL replies. The
test sends a deterministic 60-byte RX frame, reads the 68-byte
header/frame/FCS via guest remote DMA, checks interrupt and CRC,
and observes all 60 TX snapshot bytes while guest rewrites live
TX RAM. The independent admin service STOP cannot declare stopped
or drained while the ordinary reply remains retained. Exact ACK
permits drain. A later simulated actual device reset loses an
unacknowledged envelope; same session recovery refused, new
epoch and greater accepted session allow local recovery without
fake ACK. 185,191 C assertions, 52,206 reads, 25,212 writes,
12 real admin commands; one deliberately lost ordinary owner.
Only the external fixture supplies peer proof/lease authority,
and it checks actual accepted session before provisioning.
Neither physical HPS addressing nor live Ethernet is involved.
