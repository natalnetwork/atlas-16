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
