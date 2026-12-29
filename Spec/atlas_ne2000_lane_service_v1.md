# M6n2d10b — bounded portable word command and view service

The existing packet runner retires one envelope operation. The lane service
serializes the five actual NIC lane namespaces on that runner. It is
initialized once for an independently authorized, freshly opened session
and exclusive continuous owner. Generation/session are supplied on every
step. The provider remains responsible for authorization and per-access
fencing; the service cannot allocate or verify physical lease authority.
No physical MMIO, socket, device or automatic reset exists in this module.

## Token and bounded sequencing

Each lane has a private nonzero monotonic 64-bit token counter. A token is
allocated before the first operation and never reused, even after a known
refusal. At UINT64_MAX the next start fails without I/O. Caller cannot
reinitialize this object in the same live session. All actions proceed on
one shared packet runner. Each outer step advances at most one runner step
(maximum 22 bus transactions). The caller's finite step budget covers
entire command/view, including passive polls; there are no hidden loops.
If authority changes, remaining budget is zero, a packet outcome is
uncertain, or a protocol mismatch occurs, the service faults without
further access or automatic replay/cleanup. Do not recover merely by
zeroing C state; independent supervisor drain/restart is required.

## Command and view paths

- RX command lane 0: exact four words (108 bits; final reserved bits zero).
- TX command lane 1: exact three words (83 bits; final reserved bits zero).
- BEGIN → WRITE each word once → SUBMIT once → QUERY (passive op8) until
  exact result. A known result code 1 (accepted) or 2 (rejected) is ACKed
  once; only after that is the actual command verdict returned. Code 3
  is peer fault and cannot be ACKed. Unaccepted QUERY with zero data/code
  may be repeated within budget; no other operation is blindly retried.
- View lanes 2/3/4: ACQUIRE → READ words 0,1,2 → validate complete payload
  → RELEASE. Known ACQUIRE refusal reports only "no view obtained" and
  does not consume any source; it is not proof no underlying work exists.
  RX result has exact expected sequence, 4-bit result 0..10, 2-bit reason
  0..2; TX descriptor has nonzero ticket, length 60..1514 (optionally
  match a known ticket); TX byte has exact ticket and full expected
  index 0..1513, 8-bit data and all high unused bits zero. A payload
  mismatch faults **before** RELEASE, particularly before lane 4 could
  consume a source byte. A known READ/RELEASE rejection also faults;
  explicit DISCARD/recovery belongs to the independently authorized
  supervisor rather than this ordinary worker. Lane 2/3 release is
  passive; lane 4 release consumes exactly one live byte.

Results can be read only once the operation is DONE. Command code2 is
returned as a definitively rejected **message**, not as a fabricated
Ethernet or NIC terminal result. Released view payload is not permission
for an external action. A known rejection can only initiate a subsequent
new operation using a fresh token. All data are immutable words, not
instructions supplied by an outside host.

## Verification

The exact C bus fixture (`Tools/test_atlas_ne2000_lane_service.c`) exercises
real packet codec/runner and scripted request/response words, independent
response packing; 3,832 checks, including known code2 ACK, code3 fault,
passive poll, uncertain submit/ACK, each namespace, exhaustion, bad padding,
wrong key/index/length/reason, rejected read/release, authority and budget.
ASan/UBSan pass with leak detection disabled due existing sandbox
constraint (no dynamic allocation). The actual three-clock NIC C/RTL
cosimulation additionally drives the real five lanes, RX/FCS and TX bytes.
This is logical protocol verification, not physical access or throughput.
