# ADPH1 ordinary native dialog admission (source-only design)
The existing F6/F7 marker retirement is the only intended entry into the
new GUI dialog flow. An explicit opt-in ROM profile keeps all existing
profiles immutable. Text-mode and nonzero prior selector keep their
previous no-dialog behavior; printable key cycles must stay unchanged.
The existing common marker observer still recognizes the six exact
common ROM markers. A new page5 gateway waits for a separately
authenticated catalog stage. Without a ready stage it returns to the
app with a bounded wait, no page writes and no file permission.
A partial metadata/capture failure quarantines the exclusive state.

A candidate relative CPU window 0x66e4..0x66e8, fixture only, exposes
STATUS (ready=1, refused/error=2, admitted=4), expected SERIAL_LO,
SERIAL_HI, FIRST, PROFILE. Those words come from an independently
matched retired notice and a trusted published stage context, not
from the 104-word page bytes. The native CPU stores expected metadata
3720..3723, then independently observed exact event32/token16 claims
are required before the existing ADPC entry can accept its scope.
The stage context includes exact boot/generation/owner/profile/mode/
bank/action/serial/ticket/first/rows/key sequence. The guest may not
invent a ticket, grant file access, publish a stage, or acknowledge the
retired notice. All exact metadata and claim retirement events must be
separately witnessed before handoff; context drift, IRQ, invalid
ordering or changed authority fails closed. Actual normal GUI display
and all old modal invariants remain subject to tests; no physical MMIO
or FPGA image, no actual file dispatch.

## Implemented source-only profile
ROM SHA-256 `8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02`.
Common 24,576/24,576 words, page0 8,191/8,192, page5 6,442/8,192.
No further common words are free; future code needs relocation or
compaction. The six old common intent marker concepts are retained;
only the unsupported-high-key branch is compacted. Normal printable
instruction counts are unchanged in tested profiles. Text mode and
a pre-existing nonzero selector return to the scheduler without a
GUI dialog. This is a single cold test lifecycle; it is not a reusable
production dialog supervisor yet.

The CPU wait is bounded by 64 × 32,767 iterations, 33,553,920 loop
retirements plus short entry/exit overhead, approximately 1.49 seconds
at an ideal two-cycle 45 MHz core. The ordinary timeout test accelerates
to the final real decrement/branch; full elapsed hardware timing has
not been measured. Explicit host refusal returns without page,
metadata or gate mutation. After partial metadata/native copy failure,
the exclusive guest state stops; staging RAM is independently scrubbed
and the local prefix is quarantined, not exposed to the app.
The current refusal fallback is silent (no production error dialog);
meaningful user-visible diagnostics are still required.

## Evidence
- Six actual functional scheduler cases (normal OPEN, SAVE, empty,
  explicit refusal, last timeout iteration, corrupted expected metadata).
  Three good cases copy all 104 words from a stage fixture without
  preseeded native page, render the actual native GUI, prove held key
  suppression, selection/cancel and pixel-identical app restore.
- 48 text/selector/compact guard cases and identical ordinary printable
  retirement counts. 158 observed real input/metadata events into
  joined intent and hot scopes (116 checks); another 107 scope unit
  checks including downstream failure and late refusal.
- Actual CPU + full 90,112-word verified overlay + C AOI1 query +
  C ADP1 producer + asynchronous MMIO windows + independent hot and
  capture scopes: ten cases across three clock ratios, 1,073,771 RTL
  checks. Five successful transfers through the real native GUI parser
  at DRAW, explicit refusal, failed native readbacks, ambiguously lost
  ACKs; exact stage scrub even after faults. No actual video in this RTL
  co-sim. Initial app is a functional-model RAM fixture at ordinary
  KEY_POLL, never a forced modal entry.
- Three separate actual native GUI retirement traces from the hot
  functional runs (2,511 events / 1,485 joint admission/choice checks);
  exact provenance after native scrub and result ACK.
- Host and Cortex-A9 QEMU C clients with exact new opt-in pins give
  identical 4,250 callbacks for full ordinary capture (108,261 RTL
  checks each), 187 callbacks for lost ACK. Portable C unchanged except
  explicit profile selection; no physical timing claim.
- Existing independent original AOI1 70 and ADP1 59 C/window regression
  checks pass; old pins remain available.

## Remaining
Production boot/generation and mount identity, verified physical MMIO,
coordinated repeat/rearm after actual cleanup and exact intent ACK,
non-destructive user-visible timeout/refusal, selected-file authority
and actual file dispatch, synthesized resource/timing and board
qualification. Neither the stage, metadata witness, nor the visible
selection alone grants storage access. This is a source-only test
profile, not a physical release candidate.

Three exact hot GUI result vectors also pass the real guarded C catalog
binder: OPEN selects B.ASH, ordinary SAVE on B.ADB returns EXISTS
without overwrite, empty-list cancel returns ABORTED. The binder checks
the SHA-256 of the independently reissued page, actual key sequence and
ticket 1; a second resolution is rejected. Synthetic filesystem
generations are byte-identical before/after. 65 total binder checks
including prior regressions; this is a proposal/denial, not actual file
dispatch or permission to touch real storage.
