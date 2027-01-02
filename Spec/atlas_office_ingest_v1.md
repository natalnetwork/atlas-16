# OfficeIngest1: private bounded executable witness and typed projection

Status: **host-reference/ARM-emulation experiment**. Not a deployed HPS
service, guest ABI, native SAVE command, storage authorization or hardware
acceptance.

OfficeStateN1 demonstrated exact native executable identity and a fixed
read-only projection while the app is quiescent. Its standalone exact
proof occupies 8,162 / 8,268 / 8,322 ROM words for Sheet01, DB01 and DB02,
respectively, so it cannot simply be added to the existing ROM overlays.
The alternative is to send a fixed private witness to a trusted provider
and perform exact hash/semantic validation in software on the HPS.

## Fixed profiles and stream
| Profile | Code bytes | State bytes | Total bytes |
| --- | ---: | ---: | ---: |
| Sheet01 | 4088 | 260 | 4348 |
| DB01 | 4088 | 286 | 4374 |
| DB02 | 4096 | 298 | 4394 |

The trusted provider chooses the profile, not the guest. An existing
owner/boot/lease and generation receipt is required at open and checked
on every operation. The receiver requires exact ascending offsets, chunks
of 1–512 bytes, and full code then state, with no caller-supplied RAM
addresses. No raw witness bytes can be read through this interface.
Partial seal is refused without advancing state. A final invalid witness
revokes the capture; stale scope is sticky. The raw buffer is cleansed
on seal or revoke/close. A successful seal returns only the existing
canonical typed ASH1/ADB1 snapshot ticket, length and digest; repeated
seal is idempotent. Release revokes the handle. The existing file-write
grant/transaction protocol remains separate.

## Trust boundary / next gate
The receiver assumes independently authenticated immutable code and a
coherent, exclusive state projection from the provider. Copying bytes
from an arbitrary guest buffer does not establish that identity.
A production native sender must prove fixed profile/address mapping,
owner/version/window-bank stability and exclusive capture across the
complete stream, avoid raw export, and atomically invalidate partial
streams on loss of authority. No live FPGA/MMIO or external media
operations have been performed.

## Evidence
Three actual native RTL code/state fixture streams, 42 irregular ordered
chunks, rejected corruption of code/state, stale scope, incorrect offsets
and replay. Cross-compiled Cortex-A9 executable under QEMU returned exact
canonical typed outputs matching x86 and Python. The actual RTL streams
were also passed into the C durable file fixture; x86/ARM wire output
was byte-identical for 33 frames. Six compiling weakenings of ingress
checks were rejected. The test fixture exercises regular-file images only.

## OfficeSliceN1 isolated ROM size experiment
A compile-time fixed profile and fixture-authorized logical word offset
select at most 256 words from the actual native loader's split image
and a supplied frozen projection. The first 70 logical state words
are generated as zero, even when the supplied staging contains poison;
the final short chunk clears all unused words. No arbitrary address
input. Busy staging is untouched and withdrawn loader-valid prevents
reading. The test CPU observes sequential bounded source reads and
rejects unrelated reads/writes.

| Profile | Slice cases | Bounded reads | Isolated routine words |
| --- | ---: | ---: | ---: |
| Sheet01 | 21 | 3114 | 128 |
| DB01 | 21 | 3179 | 128 |
| DB02 | 20 | 3134 | 128 |

Actual synchronous CPU RTL performs the real split loader before the
slice tests. State staging uses actual frozen projection fixture bytes
from OfficeStateN1, with discarded/scratch words poisoned. Busy and
loader-revoked cases are additional per-profile tests. This is a
copy-primitive size experiment, **not** equivalent to the exact identity
proof by itself; safe integration still requires the full freeze,
ACK/session gate and whole witness HPS validation. The primitive is
not linked into the production ROM.

## OfficeSenderN1 isolated sequential sender

The trusted fixture provides a coherent exclusive snapshot with a
positive monotonic freeze epoch (1..32767) and positive monotonic
session ID (1..32767). No implicit wrap is accepted. Session and
epoch cannot be reused even following completion or revocation.
A fixture-authorized BEGIN latches owner, version, mode, state bank
and current epoch; NEXT derives offset internally (no caller-supplied
source address); ACK requires exact session, current offset and ready
length. Outstanding chunks are retained on busy or bad acknowledgments.
ACK clears staging and increments the cursor only on an exact match.
Completion and revocation scrub staging; stale scope is sticky.
A separate ready marker is published only after a post-copy context
check. The fixture tests a deliberate freeze withdrawal mid-copy.
Status and control fields are fixture-only, not an OS ABI.

Actual CPU RTL: 107 native sender operations for each of Sheet01,
DB01 and DB02, 12,492 sequential bounded source reads in total,
617 ROM words for the isolated sender including slice primitive.
Four compiling weakenings of epoch, bound owner, post-copy check
and acknowledgment offset fail. The first complete native transfer
for each profile is recorded from actual CPU-written staging:
27 chunks total, 9 each, exactly the independently expected bytes.
These actual streams feed the C receiver with native 512-byte
boundaries (including code-to-state crossing), then the existing
x86 and ARM-emulated durable file fixture; 33 byte-identical
wire frames and same final image.

**Not a production transport or freeze proof.** The testbench is
the provider of the frozen state and monotonic epoch. A real
scheduler/loader must enforce immutability and exclusive state
ownership; session equality alone is not a freeze. Code/data
cannot become exposed via an ordinary guest or generic memory read.
Target boot identity, HPS lease/receipt, device access and physical
qualification remain separate gates. Actual native SAVE/OPEN UI
remains unimplemented.

## OfficeFreezeN1 isolated linked loader/event exclusion
The test-only linked ROM now obtains the state projection from
the actual committed bank using the real delayed bank bridge/window,
not a supplied state array. An exclusive native fixture lock blocks
both actual split loader and event entry before they modify state.
The ordinary event paths each cost exactly four extra instruction
retirements; this is reported rather than called unchanged.

Freeze admission checks positive monotonic epoch, loader-valid,
the exact supported image instruction count and heap size, no
preexisting marker/active session, current owner, version and mode.
The native cold projection retains existing write-protected
committed-bank reads and selector restore, clears discarded scratch
and never reads other banks. Native BEGIN validates its projected
length/owner/version/mode/bank metadata, rather than a fixture
clearing the marker. Sender uses the native sequence/ACK gate above.
Thaw requires no active sender/ready chunk and scrubs projection
before releasing lock; actual normal event processing then resumes.
Fault on first protected state read stops the CPU before publication.

Actual isolated CPU/bridge/window: 35 ordinary events
(7 Sheet, 14 DB01, 14 DB02), each exact prior retirement count +4,
six successful cold projections (3,072 checked staging words),
54 exact staged chunks and six blocked-loader plus six blocked-event
attempts; six active-thaw denials. Three real delayed backend read
faults fail closed. Stale marker, active phase, invalid shape and
stale projection metadata denied. Six compiling mutations caught.
The final three streams feed the existing C durable ARM/x86 test
service: 33 byte-identical responses, same image bytes. This fixture
routine is 1,243 words per fixed profile (not all profiles linked).

Important: loader and event lock tests qualify only these two
native entry points in this isolated linked candidate. They do
not prove the real integrated dispatcher, IRQ/other writers,
HPS DMA/boot authority or physical memory isolation. The addresses
covered here reuse fixture RAM and overlap other integrated OS
features; no production RAM region has been reserved.

A fresh source build of the exact previously pinned protected GUI
image (SHA256 d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e)
measured common 23,746/24,576 words, pages 0..7 respectively
7,269 / 7,276 / 3,523 / 7,846 / 2,953 / 6,201 / 7,551 / 6,950
of 8,192 words each. Page 7 has 1,242 free and cannot hold this
1,243-word routine alone, before a gate/relocation. Page 2, 4
or 5 arithmetic headroom is greater; this is not a linked
placement proof. A single shared, shape-bounded routine is
preferable to triplicating 1,243 words, with actual RAM-lifetime
and overlay gate integration still required.

## OfficeSharedN1 and typed file import
A single shared candidate selects one of the three bounded shapes
through a profile ordinal recorded at the actual successful split
loader. Unknown shapes receive no office profile. At freeze, the
current header must match that stored ordinal and one exact literal
length pair; the current header cannot reselect a different shape.
The shape is rechecked before every slice operation and after copy;
a change revokes the session even if subsequently restored.

One byte-identical linked fixture ROM across all three apps:
SHA256 7d2bd4cff1492c4e2ff561860d910ec790922d615d32d4982abd60c0dbbaa0ce
of the unpadded little-endian words. Shared freeze/sender 1,381
words plus 60 additional loader classification words, versus three
1,243-word fixed routines. All three real CPU/bridge tests passed
35 ordinary events with exact +4 freeze guard retirements, six
successful full streams, six active-session shape-drift revocations
and fresh frozen restart, six blocked loader/event pairs, and three
injected delayed read fault fail-stops. Two compiling shared
weakening mutations were rejected. The final actual stream of
each profile again produced 33 exact durable x86/ARM response frames.

In the exact measured protected GUI candidate, page 5 has 1,991
free words; this 1,381-word shared routine has an arithmetic margin
of 610 before gate/relocation costs. Page 2 and page 4 have more
space. No change to any physical ROM or RAM allocation. These
numbers are not a linked production placement or timing result.

The pure C reverse codec now validates exact pinned executable
and canonical ASH1/ADB1 input and constructs a candidate native
typed state with zeroed locals/scratch, checked literal pool and
fresh worksheet formula/cache evaluation. Database parent/child
relations and absent records are checked; no generic file-to-RAM
write, untrusted cache or raw guest memory authority. Errors return
zero output apart from status. Valid import re-encodes exactly
to the input; Python independent materialization and real x86/
Cortex-A9 QEMU matched 2,730 cases, 1,224 accepted, 1,506 denied.
Four compiling import weaknesses rejected; prior export regression
2,391 cases unchanged. This is a validated candidate state, not a
native OPEN transaction. Native atomic event/state/frame commit,
file-owner authority, physical transport and UI integration remain.

## OfficeRestoreN1: isolated native inactive-pair import
The actual byte output of the C typed file decoder is supplied to a
private fixture-only candidate staging region. The native restore
entry checks marker, exact fixed profile shape and length and
zero first 70 words. It copies only the bounded candidate into
the local event work state, selects the inactive pair and reuses
the actual native event VM rendering/commit. Same-mode MODE redraw
is forced only for the explicit internal restore phase; ordinary
START/KEY paths have identical retirements, ordinary MODE has six
additional guard retirements. Native rendering and state publish
are handled by the existing inactive state/frame transaction; no
write to the old active pair, and no read of old published state
during restore.

In synchronous CPU/bridge/window tests for Sheet01/DB01/DB02,
nine events/profile included successful same-mode TEXT and GUI
restores, exact reference state and frame, invalid length and
dirty scratch refused without external state reads/writes, normal
post-restore navigation, and real delayed error during inactive
state write. That fault fails closed, old active state/frame stays
published. All success and refusal returns scrub staging; failure
stops before publication. Three compiling weakenings of length,
scratch check and restore branch rejected. Isolated import entry
172 words/profile (plus six-word MODE dispatch hook). Reference
model confirms canonical imported data unchanged after redraw.

The decoder-to-staging link here is explicitly fixture-supplied.
Production OPEN must additionally authenticate durable read
receipt, freeze competing capture/staging, pin identity and
privileged sender; the isolated local addresses overlap other
integrated features. No production native command/UI/physical
qualification or hardware changes.

## OfficeRoundTripN1 unified isolated native SAVE/OPEN
The shared loader-profile sender and a shared typed restore routine
now coexist in one isolated linked ROM, byte-identical across
all three pinned Office applications. Restore chooses lengths from
the load-time shape (fixed literal branches), not a caller address.
A staged import marker blocks freeze; a live freeze/pending sender
blocks import before any staging write. The shared candidate stage
has a fixed 149-word scrub extent. No simultaneous ownership is
claimed outside the isolated fixture.

Actual C-decoded file candidates are loaded using the real native
inactive state/frame commit, with same-mode TEXT and GUI redraw.
Each successful restore is then immediately frozen and serialized
by the real shared native sender from the committed state bank.
Both directions of overlap are deliberately attempted and denied.
The 54 actual CPU-written chunks (two complete streams per profile)
match the original executable and canonical decoded state exactly.
The three final actual round-trip streams flow back through the C
durable file fixture: 33 exact x86/ARM wire replies and matching
final file image. All earlier invalid restore and actual delayed
inactive-write fault cases still fail closed. Two compiling mutual
exclusion mutants caught. Ordinary START/KEY overhead +4 retired
instructions, ordinary MODE +10 versus original native fixture.

One shared unpadded ROM SHA256
82a77352527d6a0c244c0c458668988bb2eb807c4caacc42bd39e7d50df54709.
Total isolated linked fixture 3,989 words, shared office routine
span 1,641 words (including 256-word import). Exact earlier protected
GUI page 5 arithmetic spare 1,991 words: 350 words margin before
actual overlay gate/relocation (not a linked production placement).
Loader classification and entry hooks are additional existing
page changes. No physical ROM change or new bank allocated.

**Release integration still open:** the fixture provides file state
and committed owner/version. Production UI SAVE/OPEN, authenticated
file receipt and private transport, integrated dispatcher/IRQ/other
writers and an actual conflict-free staging lifetime/reservation
must still be proven. The isolated addresses overlap other OS
features. No actual media, MMIO or FPGA access.
