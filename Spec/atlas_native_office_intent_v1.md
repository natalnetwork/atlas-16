# Office user intent v1 (experimental ROM profile)

Normal AtlasEdit/Office application UI will eventually submit requests to
the protected native file service, rather than directing file access
itself. This first source-only step supports three currently admitted
Office projections (sheet, DB1, DB2).

F6 (key code 146) requests OPEN and F7 (147) requests SAVE. These are
already in the existing typed HID domain. Ordinary printable keys keep
their original path/cycle count. Ctrl+O/Ctrl+S are not yet mapped by the
typed HID bridge. No new application opcode or writable MMIO, no RAM
allocation, no new authority. Only an exact admitted app context reaches
one of six distinct retired common-ROM marker PCs. A held key does not
repeat until the keyboard reports a release.

The independent scope observes the real keyboard sample, key store,
sequence increment, app-key entry, consumed sequence, marker and the
independently supplied live app/code profile, owner, bank and mode.
All context must remain bound through the sequence; IRQ, owner/mode/bank
drift or lost authority discards a partial event. An exact notice
acknowledgment consumes only that notice. Later key/event, app exit or
lost authority invalidates the notice. A monotonic 32-bit serial persists
through CPU reset or loss of code/ROM trust, is never reused within the
coordinated reset generation, and fails closed on exhaustion.

New exact experimental ROM SHA-256:
5d4f43533571063baef3b45b6866a1e6665c46300f7a21be6f9314ae8ad6a09b.
Common ROM uses 24,546/24,576 words. Previous AOW3 code identity remains
pinned to its old ROM and must reject this new image. Do not substitute
a digest without complete integration/regression and independent trust.

Actual synchronous 90,112-word protected overlay load/readback; keyboard
scheduler and independent retired-source scope; three GUI app fixtures
(sheet, DB1, DB2), each 106,797 checks, 279,874/279,958/280,042 clocks.
Exact app RAM/bank and no file access; ordinary disconnected pointer
scheduler scratch may change. Admitted app initial state and actual
keyboard input are fixtures; file chooser, host/CPU-clock notice link,
protected grant admission, physical board/HID and normal save/open
dispatch are NOT implemented by this profile. Unit scope: 38 positive
and negative checks (forgery, partial/mismatched input, drift, stale
ack, IRQ, serial wrap and reset). Native model also verifies text and
GUI marker behavior, ten context refusals per profile, unchanged
ordinary cycles/banks and no mode change/fallback.

Next: independent read-only coherent HPS notice transport, then bounded
file-choice and existing grant authority. No opening or saving is
authorized merely by the F6/F7 notice.

## AOI1 read-only HPS observation follow-up

The prior CPU-clock observer now has an experimental dual-clock notice
transport; the same exact ROM digest is unchanged. Both domains have
independently supplied live boot/generation/owner/profile/mode/bank
context. The response is a 210-bit coherent held sample:
boot(64), generation(64), owner(16), profile(8), mode(8), bank(1),
serial(32), sequence(16), save(1), in that most- to least-significant
order. A query supplies a strictly increasing nonce and optionally
an exact expected serial (zero discovers the current notice). A
withdrawn or changed source masks the sample, including on a stalled
reply; the HPS must still independently confirm live authority.
The HPS query does NOT acknowledge the original CPU notice.

Source-only relative word window AOI1 (0x31494f41):
0 capability, 1 status (READY/BUSY/VALID/OK/FAULT/LIVE/ARMED),
2 GO/nonce, 3 expected-serial staging, 4 nonce echo, 5–11 data
(14 reserved zero high bits), 12 transport ACK. Only full-width writes,
in the specified order, are accepted. Lost access or context, malformed
access, wrong nonce or ambiguous I/O invalidates the transaction.
ACK consumes a transport response only, never a CPU event or file.
No physical address or guest mapping assigned.

The C client pins the exact OfficeIntent1 ROM, requires independent
joint reset freshness at creation, independently rechecks the app
context and both drains before/after queries, reads the sample twice,
validates padding/nonce/serial/context, and refuses a lower serial or a
changed repeated serial. A known no-notice answer may be drained, but
ambiguous transport errors poison the client. The callback lifetime/
identity is still a future protected integration requirement. The
result represents a historical user request, never storage authority.

Verification: 540 CDC checks in three asynchronous clock ratios;
70 C/window observations, 22 fault classes and eight invalid bus
sequences; 35 exact portable Python/x86/Cortex-A9 QEMU vectors.
Actual full-ROM keyboard scheduler plus independent retired-source
scope, asynchronous HPS window and real C client exercised all three
GUI profiles. The admitted app context and independent generation
are still fixtures. Real keyboard events drive OPEN and SAVE,
held keys do not repeat, exact stale serial queries deny, later
key revokes held source. No file access or state/descriptor mutation.
The file chooser, selection/admission and actual native dispatch to
the previously separate OPEN/SAVE gates remain pending, as does
physical integration and all target hardware qualification.
