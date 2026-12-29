# M6n2d15d — typed bulk host service and durable lifetime candidate

Source-only/offline integration of portable C with the **actual**
`atlas_ne2000_authorized_remote_frontend`, not the earlier five-lane
relative packet-MMIO profile. One real NIC and its existing shared
packet SRAM, three ordinary typed lanes (stage, launch, TX word)
and the existing independent trusted grant handoff. No new RTL,
assigned MMIO, physical HPS route, socket, PHY, Ethernet send, Quartus
fit, or real-board authority proof. The testbench supplies privileged
simulation-only source provisioning and two distinct peer proofs.

## Host contract and state machine

`atlas_ne2000_bulk_service.{c,h}` is a serialized portable C service
bound exactly once to a fresh, exclusive externally established
64-bit lifetime/lease/session tuple. It has no authority/peer/reset
operation or raw register access. A trusted provider exposes:

| Callback | Contract |
|---|---|
| observe | coherent current exact tuple, authority and independently proved normal stage STOPPED |
| offer | bounded typed offer; OK only for the actual accepted request edge |
| peek | bounded exact reader access to the actual held response, **no ready/consumption** |
| consume | exact same previously validated held response; OK only for its actual consuming edge |

The provider must tag/check the real accepted edges independently.
The C layer checks the exact identity at bind, before offer, after
offer, after inspecting the response, and after consuming it.
Refused-before-acceptance, lost/uncertain transport, peer rejection
and malformed response are different faults. No automatic replay,
fabricated acknowledgement, external send or rebind after fault.
Malformed payload or wrong identity never receives READY from this
service. If authority was lost, even a historical response still
visible under an old reader is not used by this conservative C
service; trusted supervisor drain/cancel is outside it. The RTL
still supports its previously verified independent old-reader
contract. All provider calls must be bounded and non-reentrant;
the service's step budget bounds its own issued work, not physical
timing, driver latency or an external sink.

```mermaid
flowchart TD
 A["Trusted fresh lease / owner"] --> B["Type-safe C service"]
 B --> S["Stage: BEGIN, packed WORD, SEAL"]
 S --> T["Wait for actual stage STOPPED"]
 T --> C["Control lane: launch exact frame"]
 C --> R["Real RX terminal, exact held reply"]
 B --> Q["TX lane: QUERY and exact WORDs"]
 Q --> L["RELEASE actual snapshot"]
 L --> O["One local handoff"]
 O --> E["Definitive outcome / uncertainty"]
 E -->|Definitive| K["Actual COMPLETE"]
 E -->|Uncertain| F["Sticky fault; no COMPLETE"]
```

- RX copies a 60–1514 byte FCS-free frame and uses a monotonically
  increasing, nonzero 64-bit frame ID. Each little-endian word has
  the correct contiguous low-byte mask; unused upper bytes are zero.
  Only after a real SEAL acknowledgement may the trusted supervisor
  arrange the independently proved normal stage stop. The C service
  merely waits; it neither asserts a raw stop nor generates peer
  proof. The control lane sends one exact frame/length. The actual
  local stage-gate and real NIC RX scheduler independently judge it.
  Return exact terminal local_error/code/transport, not imagined
  PRX or wire acceptance. Status 2 is no real launch; 3 means lost
  observation. Local preflight error can leave sealed staging
  outstanding: record the historical error, block further RX in
  this context, and require separate trusted cleanup. Reserved
  transport code and success with abort/malformed transport reject.
- TX sends descriptor QUERY, with no side effect if none. The real
  descriptor must have a fresh nonzero increasing ticket and
  length 60–1514. Read word indices in exact sequence; check expected
  mask, last flag, zero unused high bytes, all echo and descriptor
  fields. RELEASE only after all words were consumed and one step
  remains reserved for COMPLETE. Copy the immutable local frame
  exactly once to the explicitly requesting owner. No external
  sink is part of this service. The owner may report precisely one
  definite result for its exact ticket or uncertainty. Uncertainty
  is sticky, does not complete or retry; success/failure send the
  actual completion to the existing guard. Local PTX/TXE is not
  Ethernet-wire success.
- Failure/reentry/budget exhaustion clears private frame and
  unpublished results, does not reset high-water, and does not
  silently discard an actual NIC owner. A new service object cannot
  repair a grant: external trusted provisioning, exact revocation,
  actual lane/owner drain and independent fresh peer proofs precede
  a new grant.

## Durable Linux lifetime reservation candidate

The logical allocator preserves lease high-water across a transport
reset, but cold coordinated reset needs a non-reused boot lifetime.
`atlas_ne2000_lifetime.{c,h}` is source-only Linux code for **explicit
trusted one-time provisioning** and durable reservation; it is not
a physical reset controller. The caller provides a directory FD
opened for directory access and sync, pointing to a dedicated
owner-only 0700 directory on a trusted non-rollback durable store,
bound to one board. No arbitrary path scan, disk device, automatic
initialization or privileged installation.

Three reserved names: permanent zero-length `lifetime.lock`,
authoritative 24-byte `lifetime.state`, interrupted scratch
`lifetime.next`. Both files and scratch must be unique regular
owner-only 0600 files. Pin existing files first with Linux O_PATH,
check metadata and reopen only the verified regular inode by
procfs; no following unsafe symlinks, no opening FIFO/device as
state. Check stable lock inode and use nonblocking exclusive
flock. Busy returns without allocation. Record format is magic ATNL,
version 1 and reserved zero bytes, 64-bit little-endian last
reserved value and bitwise complement. Complement is a corruption
check, not authentication.

```mermaid
flowchart TD
 L["Exclusive stable lock"] --> V["Read exact previous high water"]
 V --> W["Write new value + complement to private scratch"]
 W --> S["fsync scratch"]
 S --> R["Atomic rename to authoritative state"]
 R --> D["fsync directory"]
 D --> C["Reopen and verify exact committed value"]
 C --> P["Only now expose new lifetime"]
```

Return zero on **every** failed allocation; overflow is exhausted,
not wrap. A failed operation before rename cannot expose a candidate;
failure during/after attempted rename is uncertain and also exposes
nothing. Next allocation reopens actual authoritative state, never
reuses a returned ID. A bounded interrupted scratch file can be
removed under the stable lock; malformed/missing authoritative
state is rejected, never reconstructed from scratch or reset to
zero. A failed initial provisioning artifact is not silently
deleted. Even after successful directory sync, the exact new
record is read back before publication.

This gives atomic, crash-aware reservation under the stated
filesystem durability contract. A cloned or restored ledger,
privileged mutation, faulty storage that falsely reports fsync,
or lost board-specific ledger may reuse old values; software on
an ordinary file alone cannot prove anti-rollback. The operator
must provide trustworthy board-bound monotonic storage (or a
separate verified monotonic authority) and withhold the physical
grant/reset release whenever that precondition is not met.
Process-crash and syscall-failure tests do **not** prove power-loss
reliability on the user's actual microSD/HPS.

## Evidence and remaining physical work

Portable C: 35,063 assertions and fifteen injected faults,
including wrong full tag/echo, malformed word mask/last flag,
uncertain offer/read/consume, authority loss at all boundaries,
reentry, reserved transport, no premature external handoff,
blocked local-error stage, exhaustion and no replay. Fourteen
targeted semantic mutants rejected; native ASan/UBSan and GCC
static analyzer pass.

Linux ledger: 225 checks, 24 independent concurrent reservations
by three processes, process termination before rename, after
rename/before directory sync and after directory sync/ before
return, stale scratch, failed file sync, rename and directory
sync, corrupted final readback, bad metadata/link/FIFO/mode,
missing state, failed re-provision, exhaustion. Nine semantic
mutants rejected; native sanitizers and static analyzer pass.

Actual offline C/RTL co-simulation at half-period ratios 5:7,
7:5, 3:19, 17:3, 5:5, 11:13: **1,788,974 RTL checks and
167,268 independent C checks**, 5,190 actual accepted offers,
5,184 held peeks, 5,178 consumptions, 26,244 C observations.
Six allocated nonzero distinct cold lifetimes from a single
temporary durable ledger are fed into both fixture source
domains and the real RTL grant allocator (not hardcoded per run).
Each real grant uses independent true grant-peer and NIC-peer
transitions, actual drain and nonreused lease; fixture tests
wrong high reader and wrong high offer tag, actual accepted
stage offer followed by revoke, held real TX query revoked
before consuming edge, independent actual old TX cancellation
and a fresh lease with no old completion or replay.

Twelve real 60/1514-byte RX frames (9,444 bytes), exact guest
ring header, FCS and wrap, twelve real COMMIT/ACK; thirty real
60/61/62/63/1514-byte TX snapshots (10,560 bytes) including
all partial-word masks, actual RELEASE/COMPLETE, guest PTX/TXE
and no-descriptor queries. Two accepted-but-not-completely-
consumed transfers per ratio intentionally demonstrate retirement
boundaries. Original authorized RTL ratio 5:7 regression and
all thirteen directed functional mutants independently rerun.
The original C service and all original RTL files are untouched.

```sh
python3 Tools/test_atlas_ne2000_bulk_service.py --mutations
python3 Tools/test_atlas_ne2000_bulk_service.py --sanitize
python3 Tools/test_atlas_ne2000_lifetime.py --mutations
python3 Tools/test_atlas_ne2000_lifetime.py --sanitize
python3 Tools/test_atlas_ne2000_bulk_cosim.py
python3 Tools/test_atlas_ne2000_bulk_cosim.py --ratio 5 7 --sanitize
```

Next physical integration: pick a real trustworthy monotonic
store and independent supervisor role (not ordinary driver);
bind the durable allocated tuple to verified source/destination
local CDC inputs while resets are held, verify actual raw peer
withdraw/reassert evidence separately for grant and NIC, then
implement bounded typed HPS endpoint register/privilege mapping
without bypassing exact provider acceptance/reader edges.
RTLs still require physical endpoint/clock mapping, routed
CDC timing, recovery/removal/MTBF and Quartus fit; ARM/HPS
build and physical ETH0 sink/receive policy are not tested here.
