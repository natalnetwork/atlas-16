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
