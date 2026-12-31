# DOS2bf — typed document capture on existing fixed file mailbox frames

A capture must not expose raw CPU-local RAM to the HPS. The current
AFSB transport already transfers a complete 564-byte native request and
124-byte host reply with authenticated owner/lease and request ID. This
explicit opt-in private capture wire uses those exact sizes, but **a
separate ADC1/ADR1 domain**. It is not an AFW opcode and cannot itself
mutate a file or journal. The actual native frame producer and independently
authenticated physical capture-scope witness are next; the transport test
uses actual linked Writer model data and an actual RTL file mailbox with
real C supervisor/durable store. No current R4/AFSM or board map change.

## Request (little endian, offsets in bytes)

| Offset | Size | Meaning |
|--:|--:|---|
| 0 | 4 | ADC1 |
| 4 | 1 | Protocol version 1 |
| 5 | 1 | 1 = fixed block, 2 = verified native scrub/release |
| 6 | 2 | Mode 1/2 plus 4×bank 0/1; no other flag |
| 8 | 8 | Independently admitted boot, exact echo |
| 16 | 4 | Independently admitted file epoch, exact echo |
| 20 | 2 | Independently admitted owner, exact echo |
| 22 | 2 | Full canonical document length 0..1024 |
| 24 | 4 | Native nonzero nonreused version (not FWR transaction ID) |
| 28 | 4 | Block offsets 0,512, then release offset 1024 |
| 32 | 16 | Zero reserved (not a filename) |
| 48 | 512 | Fixed block bytes (entire zero padding); release all zero |
| 560 | 4 | Reflected IEEE CRC32 of bytes 0..559 |

Exactly two full 512-byte blocks, even for an empty document. Valid
ASCII LF/32..126 and exact zero padding including odd-byte tail. Independent
trusted observer must establish actual authenticated code identity, boot,
lease, owner, receipt, native version, mode/bank, valid/frozen/exclusive
slot and capture role; before and after each block. CRC checks transfer
integrity, not authorization. No addresses from guest. Version high-water
within wire session enforced; actual native lifetime/owner/boot proof
must prevent reuse across host sessions. Duplicate, reorder, stale,
malformed frames, witness loss and bad padding revoke and clear capture;
no retry or partial reply.

## Reply (124 bytes)

| Offset | Size | Meaning |
|--:|--:|---|
| 0 | 4 | ADR1 |
| 4–7 | 4 | Version 1, exact op, status 0 |
| 8–21 | 14 | Boot/epoch/owner echoes |
| 22 | 1 | Stage1 first block; 2 sealed; 3 release reply |
| 23 | 1 | Exact mode/bank flags |
| 24–35 | 12 | Version, accepted bytes (512/1024), actual length |
| 36–47 | 12 | Exact admitted generation and sectors |
| 48–79 | 32 | Zero first block; SHA-256 after seal/release |
| 80–119 | 40 | Zero reserved |
| 120–123 | 4 | Reflected IEEE CRC32 of bytes 0..119 |

After second block host hashes immutable captured bytes, but exposes
no capture handle. Native then scrubs and reads back source, sends release
while its exclusive gate remains active. Independently witnessed scope
RELEASE requires cleared marker/freeze/metadata and verified scrub,
version/owner/mode/bank exact, still exclusive. RELEASE reply alone is
not delivery. Host take requires actual mailbox idle with exact consumed
request ID, and independently witnessed native DELIVERED scope after
verifying the reply, restoring gate/selector (exclusive now off). Lost
release publication, uncertain readback, grant loss, reset or malformed
frame revokes, not a successful source or file operation. Caller cannot
force a native scrub/ACK or mint its witness; callback actual physical
implementation remains required.

## Optional durable supervisor integration

The existing host-only `atlas_sup` now accepts an explicit capture-only
callback route. No route means previous AFW behavior and builds remain
unchanged. ADC1 is dispatched only under that route and **only when FWR
has no active staging/terminal transaction and the durable journal is
clear**. Conversely AFW is fenced while a capture session owns state;
only after sealed data is detached and host release delivery verified
may ordinary AFW proceed. It can never enter a generic callback for AFW1;
AFW still runs through the actual existing durable RPC/journal/store.
Route is pinned to independently admitted ingress and exact original
receipt at bind, revoked on fence/finish/destroy. Actual mailbox idle
and a second live check are required before detached capture; READY
prior to native ACK returns incomplete, ambiguous status fences. No
extra new hardware register in this C layer.

## Tested boundary

`Tools/test_atlas_native_doc_wire.py --font PATH/FreeSans.ttf`:
132 typed results, actual linked DOS2be model two document versions,
27 faults (canonical header/CRC, padding, ASCII, order, owner/grant,
identity, witness changes, release-before-scrub); exact synthetic FWR
volume. `Tools/test_atlas_native_doc_route.py --font ... --iverilog-root ...`:
real existing synchronous RTL file mailbox, actual C supervisor, journal,
store, actual linked model document and native scrub, 6 cases/26 typed
results including premature take before real ACK, FWR stage blocking,
capture blocking AFW, no-route rejection, lost release publication and
uncertain idle readback; exact durable synthetic image. Prior ordinary
FWR 15 tests pass and supervisor exact_write_rebind wire SHA remains
`2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e`.
Nine independently compiled wire/route defects rejected. Physical HPS
provider, actual native wire sender and grant/PC witness still open.

## DOS2bg — native frame producer and reply verifier (opt-in)

The actual linked cold Writer gate now produces all 282 request words,
including software CRC32, directly from its protected committed document.
The fixed independent echo is read twice; the native boot, epoch and owner
must match. Native block 0 and block 1 are transferred through the existing
guest file mailbox offsets. Each complete 62-word ADR1 response is CRC
checked and checked for exact domain, op, status, boot, epoch, owner, phase,
flags, version, byte count, total length, admitted receipt consistency,
reserved zeros and the host digest continuity. Only after block 1's
verified ACK does the real native scrub execute, with full 512-word readback.
Then the native release frame (zero payload) goes through the same mailbox.
The gate returns only after verifying and ACKing the final reply; failures
cancel and scrub or fail-stop without a successful return. There is no
guest-callable SAVE entry or raw memory/filename in this profile.

The separate explicit candidate requires the exact DOS2be predecessor ROM
and noncolliding private words 3773–3806. Linked SHA256:
`e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7`;
common 24451/24576 words, page 5 6201/8192, page 6 7551/8192.
This leaves the R4 hardware and pinned default ROM unchanged.

`Tools/test_atlas_native_document_sender.py --font ... --iverilog-root ...`
uses actual linked Hack+ instruction-reference execution, actual native
Writer edits, independently constructed byte-for-byte reference frames,
an actual synchronous RTL transport mailbox and real C supervisor/route.
Native MMIO frontend, HPS scope observer and AFGE echo are fixtures;
not the actual board/MMIO frontend. Five captures (two successive versions
on the same authenticated grant plus empty, odd and 513-byte cross-block)
and four fault cases pass; 22 actual native frames, 19 ACKs. Six ordinary
key/render event pairs preserve the exact previous retirements and bank
state. Six executed source mutations rejected (flag encoding, missing
reply CRC, ignored response version, duplicate ACK, missing release,
wrong second source block). Successful cold captures cost roughly
964–993k retired instructions in the no-wait instruction model; this is
**not** a measured physical elapsed time or a performance claim. The actual
retired-PC scope, cancel authority, stable delivery observation, CDC,
physical grant and HPS provider remain deliberately separate work.

## DOS2bh — independent retired-PC witness and drain transition

`atlas_native_doc_wire_scope.sv` is a **source-only** CPU-clock monitor
for exactly the DOS2bg ROM hash above. It is not instantiated in the
current board profile and assigns no physical address. It mirrors
retired writes to a small fixed set of kernel metadata. Exact page 6
identity result at PC 31786, current independently proven owner,
trusted ROM and CPU-local executable/metadata protection are mandatory.
A guest flag, wrong bank, wrong page or incorrect PC cannot establish
the proof. The actual CPU guest MMIO scope is restricted to page 5
echo or transport ranges, plus the exact native failure cancel range;
IRQ context never authorizes CPU guest MMIO. The host role is latched
only when actual authenticated transport accepts a complete 282-word
SUBMIT; it latches the new actual request ID on the next CPU edge and stays tied to the pending mailbox and immutable native
metadata even across a timer IRQ.

The release scope requires a witnessed exact 512 zero stores and
512 ordered zero readbacks at the pinned scrub loop PCs, then zero
source metadata at the scrubbed PC. It does not expose snapshot
addresses or payload. No successful receipt can arise from a skipped
word or an unaccepted mailbox ACK. Exact 62-word release ACK, trusted
scope and real mailbox IDLE under the same request ID are necessary
but insufficient for delivery.

A real host can observe mailbox IDLE while the native return gate is
still restoring its selector and clearing temporaries. The new private
`DOC_WIRE_DRAINING` scope carries the same pinned owner, version, mode,
bank, zero metadata and scrub proof, but is **never** a success or a
capture handle. The C route returns INCOMPLETE (including the brief
transition after gate clear), and only the exact retired fixed common
return PC may establish DELIVERED. A retained delivered witness
remains visible across a later asynchronous sampling window. Any
new gate, loss of grant/trust, changed owner/version/mode/bank, code
write, bad scrub, or changed mailbox identity invalidates the witness.
The CPU-clock output includes current exact request ID separately
from the delivered request ID. The future HPS provider must sample
all fields coherently with independently authenticated boot/lease,
receipt, exact code pin and mailbox state; not direct RAM reads.

Verification:
- `Tools/test_atlas_native_doc_scope.py --font ... --iverilog-root ...`
  exercises 50 directed independent RTL checks, ten executable RTL
  mutations, and replays 17,796 actual linked CPU instruction-model retirement/RTL-mailbox events with 7,267 witness checks, including retired
  writes/reads and real RTL-mailbox observations for two native
  versions and four fault cases. It is not complete RTL CPU,
  timing/CDC or FPGA-board acceptance.
- The C wire test now has 141 typed results; malformed draining
  evidence revokes instead of waiting. The real RTL mailbox/C route
  test has 31 results in seven cases, including real IDLE preceding
  native return with no premature handle. No normal FWR semantics
  or physical R4 configuration changes. The existing 15 FWR tests pass, and the exact_write_rebind wire SHA remains unchanged.

## DOS2bi — coherent source-only HPS witness observation

This stage does **not** map a new board address or change the R4 candidate,
the linked ROM or the native event cycle budget. An independent witness
query contains expected boot (64), lease (64), owner (16), actual mailbox
request ID (32), and nonzero monotonically increasing nonce (32). HPS
and CPU each check their own current authenticated association, with
separate nonce high-water counters reset only by coordinated reset.
The host admission bit is necessary but never sufficient. Matching
the query cannot create a grant or assert a role. A mismatch yields a
denied response with no metadata.

`atlas_native_doc_witness_cdc.sv` uses the existing single-outstanding
bundled-data CDC mailbox. The CPU samples the actual DOS2bh witness and
actual transport state at the response launch edge; the response launch
bank remains immutable until host capture. Capture, release, delivered
and draining roles each have a separate canonical state/marker/lock/
scrub/metadata check. Delivered requires actual IDLE, scrub, no
exclusive gate and exact delivered request ID. Drain is never delivery.
No data payload or RAM address can be queried.

The 346 actual sample bits, from least significant to most significant,
are state(3), delivered ID(32), length(16), snapshot bank(16), snapshot
mode(16), snapshot owner(16), scrubbed/exclusive/frozen/marker(1 each),
active bank(16), active mode(16), scope(3), native version(32), actual
request ID(32), owner(16), lease(64), boot(64). The private CDC return
contains admission(1), exact echoed nonce(32), and this sample. Denial
has all sample bits zero. There is deliberately no assigned physical
register location. A future host adapter may encode the 346 sample
bits in eleven little-endian 32-bit words with the six unused high bits
zero; it must verify the exact nonce and actual tags and independently
establish ROM trust, mount receipt, current AFSB state and live authority.

Host-side grant or tag withdrawal immediately masks a cached result and
is latched across stalls; a CPU-clock observed withdrawal is sticky for
the outstanding query and passed through a control synchronizer. The
host may only consume on its handshake and must treat the sample as
historical at its CPU launch instant, **not** a durable authorization.
Physical grant revocation and the independently fresh before/after
observations still dominate C file effects; there is no claim of
zero-latency asynchronous revocation. Common coordinated reset masks
both directions immediately and each domain releases with its own
clock; a held pre-reset request is not accepted until host strobe idle.
Source-only simulation cannot establish metastability MTBF, bundled
data placement/timing or a physical CDC constraint result.

Verification: six simulated clock ratios (including faster/slower HPS
and equal clocks) with 618 independent checks each, total 3,708.
Thirteen executable RTL mutations rejected. The actual linked CPU
instruction-model and real RTL-mailbox trace suite (17,796 events)
replays into the true DOS2bh monitor with 42 explicit coherent CDC
queries across two real native versions and four fault paths; 7,435
witness checks including the new queries. Normal keyboard event
retirements and bank state are identical. HPS-side C provider, complete
CPU RTL/frontend integration and physical privileged board binding
are separate next steps.

## DOS2bj — ADW1 relative HPS witness window and trusted C client

The source-only relative full-width word interface is HPS-private.
It has no absolute physical address and is not guest-mapped.

| Word | Read / write | Meaning |
|---:|---|---|
| 0 | R | capability ASCII ADW1 (0x31574441) |
| 1 | R | ready bit0, busy bit1, valid bit2, ok bit3, fault bit4, independently live bit5; other bits zero |
| 2 | W | nonzero monotonic nonce GO, only from ready |
| 3 | R | exact echoed query nonce, only with valid response |
| 4–14 | R | eleven words of the 346-bit actual sample, low bits first, six high unused bits zero; all zero unless OK |
| 15 | W | exact response nonce ACK |

The host cannot stage a boot, lease, owner, mailbox ID, address or
payload through this window. These tags are latched from the actual
independent HPS authority on GO and independently checked against the
CPU context. The CDC response remains unconsumed while HPS reads the
eleven words, so observed CPU revoke still masks it. Host revoke or
tag change makes a held result permanently unusable. Wrong ACK, busy
GO, partial or simultaneous read/write, and zero nonce fault and drain
without issuing a second query. Privilege withdrawal masks access and
drains a pending response if possible; a stopped clock needs coordinated
reset. No physical RAM access or write authority is created.

The C provider `atlas_native_doc_witness_client` accepts only a pinned
ingress/receipt, privileged relative ordered register access, actual
independent AFSB transport snapshot/live callbacks and independent exact
ROM/Writer code proof. It performs two actual AFSB snapshots bracketing
one new query, accepting only fully captured CLAIMED 282/282 or exact
nonzero-ID IDLE and identical tags/state/counts before/after. It rereads
all eleven words, exact nonce and status, rejects reserved bits,
inconsistent role/state/metadata, zero version and wrong identity. It
requires exact consumed ACK plus post-query live mount and ROM proof.
If any result or I/O is ambiguous the client is permanently poisoned,
never retries GO or storage, and leaves output untouched. The supervisor
must independently fence/drain; coordinated witness reset is required
before a new client after uncertainty. DRAINING is never delivery.

Verification:
- Six clock ratios, 3,838 relative window checks; eight executable RTL
  mutations rejected. 54 typed C checks across 24 fault classes, eleven
  executable C mutations rejected.
- The actual linked native sender, real AFSB RTL mailbox, C
  supervisor/durable file store, actual ADW1 window+CDC and C witness
  client are composed in the instruction-model fixture (not physical
  HPS or complete CPU RTL). 69 coherent queries; five successful
  captures including two real versions of one grant, empty, odd and
  cross-block, six fault paths including ADW1 read loss before sealing
  and drain observation loss despite native return. A real mailbox
  ACK while the native gate restores state yields INCOMPLETE. The second
  detached native Writer document is saved and read back through the
  same actual C FWR supervisor and synthetic generation store; no
  Python persistence. All ordinary key/render event and bank state
  comparisons remain exact. No public SAVE entry or physical FAT32
  result is implied. Source role and code proof inputs are still
  instruction-model fixtures in this composed test; the separate actual
  retired monitor/CDC trace suite proves logic independently.

## DOS2bk — actual synchronous CPU/guest frontend proof

The exact DOS2bg linked ROM runs the actual cold native wire code
on synchronous Hack+ CPU RTL, real CPU bank bridge/window, real
retired guest file frontend and mailbox, actual authenticated grant
echo RTL and independent DOS2bh retired-PC witness. The initial committed
Writer state is exported by the genuine linked instruction model;
the test-only trampoline writes mode and bank by actual retirement
and enters the unmodified linked gate. ROM selection and grant/boot
admission are fixtures, not a physical board loader.

Two cases (successful document and second-reply CRC fault) emit five
complete independent reference ADC1 frames. The testbench provides
byte-accurate independent ADR1 reply vectors, not a live C host
callback in this stage. Actual accepted host claims and sequential
word transfers are checked, as are exact scope and native scrub,
retired release ACK, final delivery PC, and fail-stop on bad reply.
No out-of-range or unrelated CPU local RAM writes, no external bank
writes; every source, request, reply and private wire scratch word is
zeroed after return/fail-stop. 3,247,264 simulated clocks,
1,623,470 retired instructions, 30 external bank reads and 3,230
word/explicit checks. Simulated cycles are not physical elapsed time.
The next step links this actual CPU/frontend path to the live ADW1
C provider and AFSB service; independent physical trust and timing
remain explicit. No R5/default ROM change.

## DOS2bl — live CPU/ADW1/C composition

The synchronous CPU test now uses the real retired guest frontend,
real AFSB service, grant echo, independent ADW1 CDC window and real C
witness client/supervisor together, with an independent HPS clock.
Three cases passed: successful native capture and detached delivery,
second-reply CRC corruption, and live witness read loss. Successful
capture remains incomplete at the retired draining point; the exact
native return permits detached delivery. CRC corruption is detected
before delivery. An ambiguous ADW1 access poisons the client, fences
the service, and native cleanup scrubs before fail-stop; its subsequent
CANCEL cannot pass the revoked guest grant. No storage mutation is
performed in this suite. 4,453,993 simulated clocks, 5,099 explicit
checks and 16 coherent query observations across the three cases.
The initial launch, independent mount/ROM proof and authority are
fixtures, not physical board evidence. No default ROM or R5 profile
change; no guest SAVE or FAT32 write acceptance is claimed.

## DOS2bm — trusted host SAVE coordinator

The host-only entry `atlas_native_doc_route_save` supplies a destination
name, explicit replace flag and monotonic sample to the attached route.
The supervisor, not that caller, first observes the exact prior AFSB
IDLE/ACK and then invokes the pinned route's consume callback. Native
DRAINING or release before actual ACK is incomplete; contradictory
native return, lost independent liveness or uncertain transport is
fenced. The callback obtains the sole detached capture using the
independent native witness, revalidates the seal and reads at most
1024 bytes in bounded 512-byte chunks. There is no public caller-provided
data buffer or guest writable save request. Capture is consumed after
delivery even when the subsequent filename or filesystem operation fails.

The private coordinator uses the existing durable C FWR authority,
with canonical AFW1 BEGIN/CHUNK/COMMIT/RELEASE frames constructed
internally under the actual admitted boot/owner/epoch and original mount
witness; it never sends these host frames to guest MMIO. Before and after
every exchange it independently checks live mount/owner, exact armed
AFSB IDLE with matching last request ID and empty route. No stage is
admitted with an outstanding journal or another FWR transaction.
Responses must match the one expected operation, CRC, epoch, owner,
transaction, byte counts and destination. The existing FWR verifies
content SHA256 before durable storage. The coordinator additionally
matches the resolved durable journal's origin, lease, owner, prior,
filename, replace, length, digest and actual independently observed
receipt. Known unchanged errors retain the old generation, with
diagnostics (LBA, affected file, attempts and phase). A COMMITTED reply
publishes only the verified journal receipt, not a guessed image name.
RELEASE clears the volatile FWR terminal but cannot release the journal:
only independently verified supervisor drain and finish can clear it.
An uncertain result, snapshot loss or guest interference fences and
never reinstates the capture or retries COMMIT. Before commit the
coordinator returns NONE outcome; after a possibly attempted commit
it conservatively returns UNKNOWN until read-only recovery.

This is a trusted host-side save coordinator over the synthetic regular
image backend, not a public AtlasOS SAVE/Save As command, GUI destination
picker, guest reply, ARM/HPS physical daemon, FAT32 implementation or
physical power-loss assertion. The next step is a separate trusted
destination selection/result channel and qualified host binding, then
native guest integration. No default ROM, memory map or 50 MHz profile
change; normal guest instruction stream unchanged.

## DOS2bn — one-shot trusted destination job and retained result

The new opt-in host-only route (`atlas_native_doc_route_enable_jobs`
before attach) is separate from the prior legacy capture fixture. It
admits only an explicitly selected job under a bound supervisor grant;
no ordinary guest AFW1 frames, detached capture handles or legacy
caller-selected SAVE can bypass the job. The trusted control layer
must supply boot/lease/owner, exact prior receipt (including name and
SHA256), epoch, expected nonzero native version, strict Atlas filename,
explicit replace bit, and a nonzero monotonically increasing request
ID. No external path is accepted. Fields are copied into private storage
before any ADC1 capture. Selection is possible only with EMPTY live
route state; the supervisor subsequently independently verifies liveness.
Neither an ADC1 frame nor a guest-provided filename grants authority.
The captured frame version must match the pinned job before exchange,
and the independently validated returned capture version must match
again before committing. Other ADC1/AFW1 traffic is fenced. Job mode
preserves the previous default legacy behavior when not enabled.

`job_run(id, now)` cannot change the destination, replace bit or native
version. INCOMPLETE means no write was attempted: the exact native
return and transport ACK are still required. A terminal result blocks
all re-execution, including UNKNOWN. The result includes exact request
identity, ingress, prior, epoch, native version, name, replace and typed
FWR outcome with diagnostics. Read-only retrieval by exact ID is
repeatable so a lost notification cannot provoke another write. A revoke
before execution creates a retained stale-grant result, not a success.
`job_ack(id)` is the only supported completion path: it calls the actual
supervisor finish/drain, and only SUP_OK clears the result. If the journal
is pending or a postcommit observation was ambiguous, read-only recovery
is separately required; the original UNKNOWN result is never rewritten
into a guessed success. Acknowledge only after copying the original
result and the independent recovery evidence as appropriate. Rebind
cannot discard an unacknowledged job; IDs cannot be reused during the
route lifetime, even across grant changes. No persistent request ID
ledger is alleged; across process restart the existing durable journal
remains authoritative, and nonreplay identity must be persisted by a
future trusted control issuer.

The job mode is a serialized trusted C API, not an untrusted guest wire
format or user-facing SAVE command; the actual filename selection UI,
privileged production HPS authority and authenticated user intent source
are not implemented here. The exact native CPU ROM and FPGA profile are
unchanged. Existing durable regular-image backing is synthetic POSIX,
not actual FAT32 or power-loss evidence for a USB/SD device.

## DOS2bp — managed ADW1 nonce/reset lifetime (source-only)

The ADW1 hardware stores a nonce high-water on each side of its CDC
crossing until coordinated reset. A new per-grant C client that starts
again at one would therefore fail on the second grant, and attempting
an unverified reset would be unsafe. `atlas_doc_witness_client_create_managed`
uses an independently supplied, pinned read-only reset/lifetime witness:
a stable nonzero reset generation (never reused), actual host and CPU
drain, actual withdrawn grant and proof of fresh coordinated nonce-zero
reset. Merely receiving an ACK, seeing an idle guest or reading the
same guest-provided values is not proof. R8 does not contain a mapped
physical provider for these fields.

Following successful setup, every real ADW1 query rechecks the exact
reset generation and active authority before issuing any GO and after
ACK/readback; reset token or witness loss denies the sample and poisons
the old client. Rebinding within the same durable boot requires a
strictly larger lease, valid new receipt, the same reset generation,
independently observed withdrawn grant and both drains with matching
successive observations. Neither old nor new transport may currently
report live. If no query has been issued, a failed first activation can
still consume a lease without consuming a nonce. The old nonce is
retained across successful rebinds, and an ambiguous GO cannot be
retried/rebound. No reset writes, public guest fields or new nonce
issuer are provided; a new physical session after a lost proof requires
independently qualified coordinated reset and new durable boot context.

Tests on actual ADW1/CDC window model with independent context and
reset identity fixtures: three successive leases without hardware reset
use GO/ACK 1, 2, 3. Initial proof faults, active/old-lease/other-boot
rebind, incomplete drain, changed reset identity, ambiguous GO and
reset change after ACK all deny or poison appropriately; first denied
activation may rebind at exact unchanged nonce. Six executable C
mutants rejected. This is the lifecycle prerequisite for attaching the
real ADW1 provider to DOS2bo managed service; the actual lifetime
witness/drain and executable identity/mapping are still external
trusted fixture inputs, not deployed on the DE10-Nano.
