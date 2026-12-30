# GFX1b — one-shot acknowledged-front reuse (flat linked candidate)

Builds on GFX1a's exact used descriptor comparison. The purpose of this
candidate is to exercise **real native shell, event interpreter, renderer,
present driver and input lifecycle** before allocating space in the
current page-banked SDK. It is not that SDK. The source is linked against
the earlier unpatched flat GUI profile (including pointer/cursor).
It deliberately rejects resident editor/Writer/other scratch collisions.
No guest ABI, hardware change, or new release package.

## Receipt state and trusted call sites

The test-only RAM3500–3516 allocation overlaps later DOS1d3b's proposed
slot range; never combine these allocations as-is. GFX1a occupies 3500–3507.
3508 is trusted return PC, 3509 decision (0 full draw, 1 retain current
front, 2 error with restored selector, 3 uncertain selector/quarantine).
3510 is receipt state, 3511 descriptor bank, 3512 displayed pixel surface,
3513 AFN font bank, 3514 ascent, 3515 line height, 3516 internal continuation.

| State | Meaning | Next |
|---|---|---|
| 0 | No authority | actual acknowledged full present may arm |
| 1 | Last acknowledged front and committed descriptor bound | consume before KEY/ACTION |
| 2 | Single event pending verification | consume before any compare or fallback |

Normal app entry, font loader entry (even rejected loads), mode/text
selection, close/error/restore/quarantine, graphics initialization,
other graphics execute and desktop draw invalidate. These are inserted at
exact labels in the test-only source. The source has no resident
syntax/Writer/profile services. The fixed graphics mode and palette,
single serialized native GUI owner, and font resource stay unchanged
between receipt and event; the candidate does not authenticate external
HPS/DDR writers or support arbitrary multitasking.

SHELL_APP_GUI_PRESENTED with actual present result 0 reaches GUI_OK:
arm only if load/GUI state valid, current front and bank in range,
font ready, measured font bank/ascent/line height, coherent graphics
source, no ready token/quarantine, VGA and blitter idle and error-free.
The IRQ-disabled subset is intentional; IRQ enabled or controller
active takes full redraw. No synthetic present acknowledgment.

At actual SHELL_APP_EVENT start, the receipt is cleared before testing
state1, key-wait state14, old bank, same context, GUI KEY/ACTION and
requested GUI mode. If valid, pending2. Native ATX3 processes the event,
and only after a successful commit in the opposite descriptor bank
(state13, mode2) does the render hook consume pending2 and compare the
actual two protected frame banks. A failed event, same-bank replay,
mode change, changed context or expired receipt cannot request reuse.

If GFX1a matches, recheck context and bank relation **again** after
the potentially delayed bank reads. The skip path branches directly to
GUI_OK with the currently visible front unchanged, never to PRESENT.
The ordinary input-rearm/cursor path runs and the receipt is rebound to
the new descriptor bank. No 13744 render-ready token is manufactured.
If mismatch or uncertain context, do the normal full validation/redraw
and present (even when the descriptor happens to match); a retry cannot
reuse consumed authority. Selector mismatch restored exits the app;
uncertain restore quarantines; transport error stops actual CPU.
The full renderer remains authoritative and runs for the first frame.

## Verification

Actual native linked old-profile size 30,393 words vs 29,893 base
(+500 including guard, comparator and hooks), not a fit result for
the current page-banked SDK. No production ROM altered.

- Actual Counter and plain Editor, 18 displayed frames; real key
  no-ops, real pointer Home ACTION, repeated bank flips, editing and
  increments. Every displayed surface compared word-for-word to
  independent raster (204,960 packed words each). Front, pixel
  storage, blitter starts, presentation events and mode requests
  unchanged on reuse, input state rearmed.
- Expired receipt, saved font mismatch and asynchronous injected
  VGA status error during comparison fall back to redraw. F1 TEXT
  transition, return to GUI, close and app reload revoke. Injected
  selector readback failure exits; restore failure quarantines,
  without presentation or blit.
- 965 actual synchronous CPU and protected bank window fixture cases
  checked all relevant fields, both old bank identities, status
  transitions and exact read traces. 164,640 retired instructions,
  2,006 protected reads, 365,549 bench clocks; three injected DDR
  errors fail-stop before result; asynchronous VGA mutation in the
  comparison checked. Behavioral MMIO/DDR fixture, not physical hardware.

| Same no-op | Full redraw poll (receipt intentionally revoked) | Actual skip poll | Event instructions before skip poll |
|---|---:|---:|---:|
| Counter X | 183,580 | 3,197 | 29,856 |
| Editor Left at start | 704,802 | 6,599 | 92,756 |

Measured actual Hack instruction counts in the flat linked model, not
physical transfer/latency measurements. Standard event processing
still costs instructions; do not claim 57×/107× end-to-end speedup.
Full lifecycle test executed 5,359,190 Hack instructions and 1,834
comparison bank reads.

```sh
python Tools/test_atlas_gui_reuse_candidate.py --font /path/to/FreeSans.ttf
python Tools/test_atlas_gui_reuse_guard_rtl.py
```

## Remaining integration

Current SDK32/0.39 includes resident editor syntax/Writer layout/font
handling and the DOS1d3b candidate has 266 common ROM words free,
~1,878 in page3. Allocate nonoverlapping candidate RAM (3580–3596
is an inventory candidate, not a reservation) and place routine
body in an overlay with verified fixed common entries and dynamic
**same-bank return** or explicit page restore; hooks in common must
fit. Start only generic app identity with no editor/Writer/syntax
render context; verify actual patched renderer with generic profiles
and invalidations for setup/font and all alternate writers. Extend
to editor/Writer only once rendering dependency identity can be
proven; a filename is not authority. Actual scheduler/IRQ timer
normal path remains fallback until proven. Test current extracted
runtime, normal apps and state transitions including IRQ and genuine
bank faults before releasing a user-testable package.
