# M6n2d5a – bounded two-clock mailbox

A single request/response toggle mailbox for the complete local envelope
(183 request bits, 186 response bits), not a physical address map.
Host fields are packed by the future binding, the isolated mailbox
treats every bit as opaque. Trusted administration remains separate.
A host admission stop blocks new requests, never cancels accepted
ones. No automatic retry or timeout exists.

* Host accepts exactly one request on valid/ready, captures all bits,
  toggles request identity, holds the register until its complete reply
  is accepted. The NIC domain synchronizes only the control toggle
  through two flops, then on a later local edge captures the stable
  request bus. It holds a local request register until peer ready.
* Thereafter only the corresponding peer response is accepted.
  NIC captures all response bits and changes the response toggle
  to the observed request toggle. NIC holds its response register
  until the next accepted peer response (which cannot occur before
  host accepts the previous reply and issues a new request).
* Host synchronizes the response toggle through two flops, then
  captures the stable response payload on a later edge, presents
  a registered reply until ready. No other request can overtake it.
* The single shared `reset` is a coordinated transport reset:
  assert asynchronously, release synchronously via two flops in
  each clock domain. Local state is cleared on local reset edges;
  port outputs mask immediately at assertion. Each side waits for
  synchronized remote reset-release proof before enabling traffic.
  Stopped clocks may delay readiness indefinitely. Unilateral reset
  of a live transport is not supported. A coordinated reset during a
  transaction discards the transport's outstanding ownership; any
  accepted downstream effect is ambiguous, not undone. External
  supervisor must quiesce and drain or reset actual NIC consistently,
  verify peer reset and provision a fresh session; never replay.
* `h_drained` means host up, remote up and no request/reply owner.
  `d_drained` means NIC mailbox up, remote up and no locally
  observed request/response owner. It can be true before an in-flight
  request is observed; never use it alone to admit a new session.
  For a normal stop, supervisor must inhibit host admission and
  establish synchronized proof of *both* local drain and downstream
  NIC/envelope drain, including the actual accepted output verdict.
  An aborted or reset transport needs explicit loss handling.
  This primitive does not yet implement that separate trusted
  administrative crossing or grant session admission.

Physical implementation requires per-domain reset release synchronizer,
marked two-stage controls, and audited bundled-data path timing
constraints (payload launch registers to receiving capture registers,
max delay/skew bounded before the control can be observed). Do not
independently synchronize payload bits or apply a blanket false path
to the bundle. Simulation cannot prove metastability MTBF, routed
max delay, recovery/removal, or constrained physical clock frequency.

## Controlled-peer RTL evidence

`python3 Tools/test_ne2000_cdc_mailbox.py --mutations --yosys yosys`
(Icarus 12.0 / Yosys 0.23): six independent half-clock ratios
5:7, 7:5, 3:19, 17:3, 5:5 (phase offset), 11:13 passed
40,770 checks and 1,554 complete request/reply transactions.
Full random payloads, stalls on all phases, stopped source and
destination clocks, delayed remote reset-release evidence,
normal admission stop, local-vs-global drain distinction and
coordinated reset with four outstanding phases all tested.
The counters deliberately differ after reset: per ratio 263 host
request handshakes, 261 peer request handshakes, 260 peer response
handshakes, 259 host response handshakes. Lost observations are
not silently retried. Twelve functional faults and three structural
first-stage fanout defects are rejected. Generic flattened RTL
retains 757 FF bits, four exact two-flop control chains and two
async-assert/sync-release reset chains; every receiving payload
bit is directly captured from its matching launch register.
No RAM, latches or combinational SCC. This is digital RTL and
generic shape, not actual NIC CDC binding or physical timing.
