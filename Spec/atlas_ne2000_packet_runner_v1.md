# M6n2d10a: bounded portable C packet operation runner

The existing protected-relative driver exposes exact register transactions
without retry or ownership inference. The new runner composes one packet
operation for an independently authorized, exclusive, continuously held
and serialized ingress owner. It accepts a nonzero generation, an exact
current session and finite step budget; the caller must independently
establish these identities and enforce the lease at each callback.
The numbers themselves grant no authority. No socket, raw memory,
physical address, board reset, timer, Ethernet frame backend or privilege
provider is part of this candidate.

## State and invariants

| State | Bounded step |
|---|---|
| IDLE | no intent |
| BEGIN | capture; require idle, then make one exact submit attempt |
| WAIT | capture; require matching full request (including data); WAIT continues, exact live REPLY becomes ACK, otherwise fault |
| ACK | perform at most one exact driver ACK attempt, which first re-captures and verifies all reply words; known success becomes DONE, uncertainty becomes ACK_CHECK |
| ACK_CHECK | capture; only IDLE with matching retired complete request/reply history under the same uninterrupted exclusive lease becomes DONE; every other state/history faults |
| DONE | explicit local retired response can be read; next request may be initiated in the same context |
| FAULT | sticky failure; no further bus I/O, automatic retry, implicit ACK or RECOVER |

Each step executes at most one capture plus one staged operation (22
relative full-word bus transactions) and has no unbounded wait loop.
A WAIT step consumes one budget unit. A zero remaining budget or
changed generation/session fails before accessing the bus. A callback
must itself return only after a consumed bus response or definitive
refusal, otherwise report UNCERTAIN. Its timeout and hardware fencing
are outside the runner. A stage failure never repeats a submit;
UNCERTAIN submit is observed once per step without reissuing. Even
identical retired IDLE history cannot prove a new uncertain submission.
Known REFUSED/INVALID fails closed. Uncertain ACK must not be blindly
repeated. Under continuous exclusive ownership, an IDLE capture with
exact retained request and response after the one ACK proves **local
transport retirement** only; a still-live reply, LOST, FAULT, missing
history, wrong echo, or any mismatch remains uncertain. This is not
Ethernet TX completion, packet emission, peer delivery, or recovery.
Coordinated reset, external RECOVER and service replacement must change
the independently provided ownership context; a new runner cannot be
used as a shortcut around those obligations.

## Evidence

- 1,676 exact C bus/state assertions, including partial-stage ambiguity,
  identical retired history, foreign owner, wrong request data, wrong
  response, uncertain ACK retained/lost history, generation/session
  changes and budget exhaustion. ASan/UBSan ran with leak detection
  disabled because LeakSanitizer cannot operate in this execution
  sandbox; this module has no dynamic allocation.
- Existing portable codec/driver 8,770 checks unchanged.
- Complete actual three-clock NIC RTL plus C driver/runner co-simulation:
  203,779 assertions, 69,340 relative reads and 26,546 writes, 12 admin
  commands, exact real RX/FCS frame and 60 TX snapshot bytes.
  Runner 5,253 steps; one real uncertain submit and one uncertain ACK
  (the consumed successful bus reply deliberately withheld from the C
  caller) reconciled without a duplicate stage. Explicit held-response
  STOP/LOST/strictly-newer-session tests remain in the harness.

No physical HPS/MMIO or network traffic. Next: structured frame backend
and trusted ingress supervisor/provider with independently verified
lifetime, bounded callback and exact packet-to-external-effect policy.
