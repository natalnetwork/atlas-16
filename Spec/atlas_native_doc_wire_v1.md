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
