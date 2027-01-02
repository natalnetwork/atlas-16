# OfficeWire2 and OfficeRoute2: private fixed-frame transport

Status: opt-in source reference, **no physical register mapping,
native caller, public OS file command or actual media access**.
Uses existing AFSB 564/124-byte whole-frame transport and existing
durable supervisor. Distinct version of private ADC1/ADR1; existing
Writer v1 parser rejects v2 and the Office v2 parser rejects v1.
No new public AFW opcode or generic guest address.

## Request (564 little-endian bytes)

| Offset | Bytes | Field |
|---:|---:|---|
|0|4|ADC1 magic|
|4|1|version 2|
|5|1|1 chunk; 2 scrubbed release|
|6|2|mode + 4 × committed state bank|
|8|8|durable boot echo|
|16|4|transport epoch echo|
|20|2|trusted owner echo|
|22|2|fixed total 4348/4374/4394 bytes|
|24|4|native version|
|28|4|sequential byte offset|
|32|2|native session, 1..32767|
|34|2|native freeze epoch, 1..32767|
|36|1|pinned profile ordinal 1/2/3|
|37|11|reserved zero|
|48|512|private witness chunk, final unused bytes zero|
|560|4|IEEE CRC32 of bytes 0..559|

Only 9 fixed chunks, offsets 0,512,...4096 and exact short last
chunk. RELEASE uses total as offset and zero payload. No arbitrary
offset or profile selection. First chunk only opens the receiver if
all independently observed metadata matches; every chunk requires
matching source-ready offset/count, protected freeze/exclusive
ownership and current ROM/grant/receipt both before and after copy.
Version, session and freeze epoch have non-reusable increasing
high-water values under the same object. Any malformed, replayed,
misordered or stale frame revokes, scrubs and leaves the response
buffer untouched. CRC is integrity only, not authority.

## Reply (124 LE bytes)

| Offset | Bytes | Field |
|---:|---:|---|
|0|4|ADR1 magic|
|4|1|version 2|
|5|1|operation echo|
|6|2|zero on valid reply|
|8|8|boot|
|16|4|transport epoch|
|20|2|owner|
|22|1|phase (1 receive, 2 sealed, 3 release reply)|
|23|1|mode/bank flags|
|24|4|version|
|28|4|received bytes|
|32|4|fixed total bytes|
|36|8|current receipt generation|
|44|4|sector count|
|48|32|canonical typed file SHA256, zero before seal|
|80|2|native session|
|82|2|freeze epoch|
|84|1|profile|
|85|1|typed kind after seal (0 before)|
|86|1|typed bytes after seal (0 before)|
|87|33|reserved zero|
|120|4|IEEE CRC32 of bytes 0..119|

The protected source provider must independently establish exact
verified ROM, native role, current ingress and generation, pinned
profile, version/session and freeze/source status. After the final
chunk the code hash and typed model are validated by OfficeIngest1.
Source must then scrub and release before release reply; no typed
result is exposed until an independently verified exact native
delivered observation twice, with actual AFSB reply consumed and
idle in the outer supervisor. Draining is incomplete, not success.

## Trusted job and durable file
One office route attaches to the existing supervisor document slot
without modifying its ADC1 routing or transport. The route is job
only; its trusted host config fixes one profile, exact ROM and
provider for this session. Before capture a trusted selected
destination must supply exact current grant, receipt, epoch,
version/session/freeze, monotonically increasing job ID, valid
uppercase .ASH/.ADB name and explicit replace policy. The
guest cannot select filename or write arbitrary AFW1 during this
route. The supervisor checks actual AFSB idle and calls the
pinned consume callback, which retrieves exactly the typed bytes
and independently recomputes their digest before passing to the
existing journaled durable FWR. Job result remains terminal and
immutable; UNKNOWN stays UNKNOWN during recovery and is never
automatically retried. Clear only after exact explicit result ACK
and independent supervisor/outer drain. No automatic mount or
format, no raw guest reads.

## Evidence
- 963 private ADC1-v2 exchanges with all three actual native
  OfficeRoundTripN1 stream fixtures, exact typed data and CRC
  responses, independently observed scope changes before/after
  append and delivery, wrong magic/version/owner/ROM/receipt/
  profile/sequence/tail, replay, invalid executable, stale/release
  checks. Eight compiling weakening mutations caught.
- Cross-compiled Cortex-A9 QEMU and host C output independently
  matched Python for 30 replies + three typed results, SHA256
  45ca8249398e1652663adf52ebf1e37b6d34aad147facc60d9af6c4ad1a04d89.
- Actual synchronous RTL AFSB whole-frame mailbox and the real C
  supervisor/durable regular-file store: 93 results, three exact
  native-derived Office saves, existing destination/replace,
  persistent sector write error with prior generation retained,
  wrong/no trusted job, blocked ordinary AFW, lost release and
  uncertain write retained through explicit journal recovery.
  Seven compiling route weakenings caught. Physical owner/role
  provider remains a test fixture, not actual board qualification.
No production ROM integration, native frame builder or hardware
witness has been linked. Source-only test is not release permission.

## OfficeNativeWireN1 synchronous CPU proof

An isolated assembler wrapper (`Tools/atlas_native_office_wire.py`)
now binds the existing native freeze/chunk/ack loop to the actual
retired AFSB guest port. It builds each 564-byte ADC1 frame and
checks the 124-byte ADR1 reply, including CRC, exact progress,
phase, identity and final digest/receipt continuity. The protected
source bank is read through the actual bank-window model, not a
synthetic guest file API. A final 768-word zero readback is required
before release; on rejection the wrapper stops and the outer
supervisor must revoke. Nothing is written to real media.

The separate retired witness (`Hardware/atlas_native_office_wire_scope.sv`)
observes pinned ROM entry/exit/transport PCs, retired owner/mode/bank
accesses, marker/freeze/cursor/ready fields, exact mailbox submit/ACK
and the ordered zero readback. It exposes CAPTURE, RELEASE, DRAINING
and DELIVERED; DELIVERED is not inferred from reply publication or
mailbox ACK alone. The live bench exposes these actual witness fields
to the C route provider in the same simulation clock domain. It pins
the exact full fixture ROM and supplies independent simulated owner,
profile, and grant. This is **not** an independent physical trust
root, CDC implementation, board port map, or production ROM link.
All three profiles pass native-to-C durable SAVE (30 actual frames,
10,320 request/reply word checks) with the prior generation retained.
Live reply CRC corruption and witness loss abort before writing. Native
wrong-offset and wrong-release-digest compiling mutants are rejected.
Even removal of native scrub readback leaves the independent witness
blocking the release of a deliberately dirty stage.
The three successful paths take about 6.64–6.67 million modeled clocks;
roughly 148 ms in an ideal 45 MHz clock-only calculation, not a measured
board or file-system latency.

The wrapper occupies 1,996 isolated words; the combined freeze/restore
and wire span is 3,637 words. These numbers are not an allocation.
Several fixture local addresses overlap real OS features. Integrating
requires a single protected GUI ROM layout with nonoverlapping live
state, authoritative IRQ/ownership handling, a coherent HPS witness
crossing, and independent physical qualification. User-facing OPEN
still needs its protected inverse transport. No release/promote or
programming authorization follows from this proof.

## Protected GUI integration inventory (no placement or RAM reservation)

The read-only audit `Tools/audit_atlas_native_office_integration.py`
rebuilds and pins the existing protected GUI image
`d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e`.
There are 830 common words free and 5,239 words free on page 4;
page 5 has only 1,991 words free. A 3,637-word Office span therefore
fits page 4 arithmetically, not yet with verified dispatch gates.
The existing Writer gate (busy 10 / event 22) is the candidate for
exclusive staging; the previous Writer protocol must remain valid.

| Local address range | Direct references | Direct writes |
| --- | ---: | ---: |
| 3732–3851 Office metadata | 581 | 306 |
| 4096–4377 request | 970 | 438 |
| 4380–4441 reply | 531 | 55 |
| 4500–4519 CRC scratch | 479 | 289 |
| 5500–6011 original cold stage | 826 | 424 |
| 6012–6267 old chunk | 66 | 0 |
| 5650–5905 compact chunk | 617 | 269 |

The audit deliberately counts direct numeric references, including
constants, and undercounts indirect memory accesses. A zero count
is not evidence of a free region. Existing BASIC, graphics, modal,
loader, and Writer paths must all be phase-excluded before adopting
an Office gate. The current witness has one-shot fixture lifetime;
production requires an independently verified revoke/drain and fresh
session transition, coherent HPS observation, actual owner/ROM/IRQ
protection, and the inverse protected OPEN transport. No physical
placement or ROM image is approved by this audit.

### Compact staging variant

The optional `--compact` path keeps the projection at 5500–5648,
leaves word 5649 as a guard, and places the 256-word chunk at
5650–5905. The remainder to word 6011 is zero. Complete final scrub
and independent readback cover all 512 words (formerly 768).
All three live CPU/AFSB/C route SAVE tests preserve exact request,
reply and durable result; a deliberately dirty stage stops before
release. This saves 256 RAM words (512 bytes) and 5,632 modeled
clocks per successful save with no wire format changes. Current
fixture SHA256: 5fb6c4fbfd7a3291db91acc3c37dcb0bde728e511c68776c118210feac46c68a.
No extra RAM allocation is implied: it shares the existing cold
stage and requires the lifetime proof described above.

## OfficeLinkN1: cold entry in the complete protected GUI ROM

The optional source-only `atlas_native_office_link.build()` now links
an isolated Office SAVE entry into the **actual** protected GUI ROM
without changing any existing caller or app path. The 90,112-word
image hash is `abb0e864761b57bd3c5ab82f65b7416ada54a15fe7b7846153810e1a31f206e3`.
Common uses 23,996/24,576 words (580 free); page 4 uses 7,522/8,192
(670 free), including cross-page gates. Old Writer and remaining pages
are retained. This is a distinct, cold trusted gate, not a released
menu command or physical boot artifact.

The gate uses busy=11/event=23, distinct from Writer's busy=10/event=22.
It checks the existing foreground/owner/mode/mount/file/IRQ constraints,
rejects active modal/scene guards, and restores the original overlay
and data-bank selectors. Office metadata is relocated to 88 temporary
words in 3732–3829 excluding the real Writer's persistent
3764–3766; modal 3830–3839 and FS 3840 onwards are untouched. The
old Writer transient words must be idle before entering. The gate
uses the existing real owner-version counter; the positive 15-bit
Office freeze/session ID must not wrap. The exact code is streamed
under the exclusive lock and independently verified by the typed C
receiver; the native shape selector alone is not an identity proof.
On return the 88 words and 512-word stage are scrubbed, and no normal
app event can retire during the exclusive operation. Native release
ACK is explicitly not delivery: the C file service must observe
actual common gate return and restored selectors before committing.

The tests execute the full exact protected ROM in an instruction model,
including real ATX3 app launch and input, real GUI `RUNGUI` and native
read-only sector access and rendering, then real synchronous AFSB RTL
and C journal/durable regular-file store. All three Office profiles in
both text and GUI save exactly; the display and committed banks are
unchanged by the gate. Ordinary events have exact predecessor retirement
counts. Repeated same-owner version 1/2 and real owner revoke/relaunch
owner 9 version 1 succeed; a corrupt reply fences, leaves prior bytes,
and cannot return. Sixteen guard/exhaustion failures and unsupported
Writer shape preserve stage; two compiling context/gate-busy weakenings
fail before acquisition. The HPS provider in these tests observes the
instruction model only; it is **not** a physical hardware witness.

## OfficeLinkRTL / AOW2 independent coherent observation

The linked cold-entry proof now uses the actual synchronous 8-page
instruction-overlay RTL and transactionally writes and reads back
all 90,112 words of the exact linked image. No image word is changed;
the test fixture seeds only the already-committed app state and cold
entry PC in the held CPU. The bank window restores its prior data
selector; the instruction selector is restored through the real
ROM overlay gate. Actual precise timer interrupts execute the native
ISR during the save (which is restricted to the trusted timer-only
IRQ vector); no guest or unknown IRQ handler is admitted. The linked
retired monitor observes the distinct 11/23 gate token, saved/restored
page, actual owner-version highwater and the remapped sender phase
at word 3736. No storage submission occurs from the old 10/22 gate.
The 512-word scrub and consumed ACK precede actual common return.

AOW2 is a **relative, HPS-only** fixed-width witness query, not a
physical address allocation. It is deliberately distinct from the
existing ADW1 Writer window. Its async mailbox holds one coherent
378-bit observation, plus echoed 32-bit query nonce and validity.
Independent HPS and CPU grant contexts must agree on boot/lease,
owner, mailbox request ID and installed transport epoch. Full-word
GO is register 2, ACK is register 16; status is 1, nonce echo is 3,
12 little-endian observation words are 4–15. Capability register 0
is `0x32574f41` (AOW2). Six high padding bits must be zero. The
client verifies the exact pinned source-only image and profile via
its independent code callback, actual transport/receipt before/after,
the exact nonce and two identical reads. No retry after ambiguous
access or denied scope. A valid query is an observation, not authority.

| Low bit | Width | Field |
| ---: | ---: | --- |
| 0 | 3 | Actual AFSB state |
| 3 | 32 | Delivered request ID |
| 35 | 4 | Scrubbed, exclusive, frozen, marker |
| 39 | 16 | Valid byte count |
| 55 | 16 | Byte offset |
| 71 | 16 | Exact total by profile |
| 87 | 16 | Freeze epoch |
| 103 | 16 | Native session |
| 119 | 8 | Profile |
| 127 | 8 | Mode + 4 × state bank |
| 135 | 3 | Native scope |
| 138 | 32 | Native version |
| 170 | 32 | Transport epoch |
| 202 | 32 | Mailbox request ID |
| 234 | 16 | Actual owner |
| 250 | 64 | Actual lease |
| 314 | 64 | Actual boot identity |

The C client can also retain its nonce highwater across strictly
newer leases and epochs in one independently witnessed reset
lifetime. Both CDC endpoints and old/new grant withdrawal must be
verified twice before rebind; reset drift or nonfresh creation cannot
establish a client. The linked monitor can clear its completed witness
only when the actual native gate has delivered, the query endpoint
has drained, the mailbox is IDLE/unarmed/unfenced and the grant is
withdrawn. A failed gate retains its fail-stop token and cannot be
revived by a new grant. This still does not qualify a physical reset
identity, bridge mapping, memory master or SD medium.

### Ordinary operating-system entry still to be integrated

The cold gate is not an application syscall. A real SAVE action must
first resolve a target file through AtlasDOS and, when replacing,
obtain explicit user policy. A native request intent can name the
current owner/profile and request a dialog, but may never create a
trusted grant, choose an arbitrary RAM address, or claim persistence.
The protected HPS job supervisor must independently bind the exact
owner, expected next version, canonical target, current receipt, and
transport epoch and then authorize the cold entry at the foreground
boundary. The ordinary app may report success only after the durable
result, not merely after the native release ACK or gate return.
An inverse OPEN is a distinct transport direction: typed canonical
file validation, bounded inactive-bank staging under exclusive
ownership, actual same-mode rendering/commit, and scrub before
rejoining the normal UI. Neither interface has yet been mapped to
physical HPS registers in this candidate.

In the regression suite, the exact source-only image plus three
native app states also exercises the compiled provider through AOW2
and the actual dual-clock window. The 27 valid and 21 malformed
packed observations agree on host C, Cortex-A9 QEMU and independent
Python. This is emulated ARM execution; it is not a target bridge
or filesystem test. The independently trusted profile mismatch
cannot submit even the first actual AFSB request. Identical file
replacement is intentionally a successful no-op in the durable
store: no new generation is created, even though native version and
transport epoch attest a fresh capture. The previous file remains
unchanged rather than needlessly rewriting storage.
