# GFX1c — generic acknowledged-front reuse in a four-page ROM candidate

**Status:** offline integration experiment, not a release or public
system ABI. No physical accesses, timing claims or new SDK. Exact
SDK32/0.39 source (native DIR masks) plus DOS1d3b fixture gate is the
baseline. GFX1b remains the reference for the older unpatched profile.

## Contract and placement

The same one-shot receipt is consumed before a real key/action event,
then again before considering reuse. Retain the acknowledged visible
front only after a successful opposite descriptor-bank commit, exact
bounded used-header/records/payload equality, unchanged front/font/mode,
and clean status before and after comparison. The normal input/cursor
rearm still executes. No new present, blit, surface mutation or ready
token on this path. A difference or unknown context draws normally.

This candidate is deliberately restricted: native Editor identity
`9905=1`, Writer `9905=2`, nonzero syntax mode `9909`, or any
TEXTVIEW flag (header word 2 nonzero) are excluded. The current
TEXTVIEW renderer consults lexer/profile and Writer-specific stride;
equality of the descriptor alone cannot establish equality of pixels.
The compare rejects all nonzero view flags even for generic apps.

RAM 3580..3587 = comparator scratch (old 3500..3507 moved by 80).
3588 = comparator guard return; 3589 = outcome; 3590 = one-shot state.
3591..3595 = descriptor bank, front, font bank, ascent, row height;
3596 = private context continuation. 3597..3599 = saved overlay
selector, busy, fixed dispatch kind. The literal payload bound 3504
must remain 3504. Static literal collision checks cover the actual
linked baseline and both existing DOS sections; this is not a global
allocation or proof against arbitrary untrusted memory writes.
The cold path clears all 20 words. Setup/font loading, reset, alternate
graphics producers, app begin/leave/quarantine and FAIL revoke state.

## Overlay and IRQ

Each of the three common shell hooks calls a fixed common gate. It
checks no gate active, DOS gate and bank not busy, and selector 0..3.
If IRQ status indicates an active context or enabled IRQs are not
restricted to mask 4/vector2=common TIMER_ISR, it revokes the receipt
and bypasses the overlay without a selector write. The same IRQ
configuration check is made again in the page routine. TIMER_ISR
touches only timer words 21/22 and timer/IRQ registers, and the
precise CPU return restores the interrupted A, D and next PC.

The existing checked linker gate selects page 3. Page body confirms
busy and selector, dispatches BEGIN/TRY/ARM by fixed kind, uses the
only fixed common return. Common return verifies page 3, validates
saved selector 0..3, writes and reads it back before selecting the
fixed matching shell continuation. No request-supplied jump address.
Bad selector restoration or stale gate ownership fail-stops with
receipt and outcome cleared, rather than running a shell with unknown
instruction fetch. Bank window compare uses protected selectors
0x40D2/0x40D3 and checked data selector restoration as before.

Final linked image: common 24555/24576 (21 free); pages 0/1/2/3
5591/6621/2886/6822 of 8192 words each. No additional physical memory
or new public MMIO. Source and all four pages fit the candidate
loader's immutable image. Do not increase common code indiscriminately.

## Reproduction and evidence

Use the pinned SDK32 ZIP and FreeSans font with
`Tools/package_atlas_gui_reuse_candidate.py`. Its HTML is a test
artifact only, with original disk unchanged, exact preceding ROM
reproduced, and the current checked overlay adapter accepting only
the two explicit common selector-restore sites. Then run
`Tools/test_atlas_gui_reuse_banked.py`,
`Tools/test_atlas_gui_reuse_banked_rtl.py`,
`Software/simulator/test_gfx1c_banked_reuse.cjs` and
`Software/simulator/test_gfx1c_banked_browser.py`.
The RTL fixture loads/verifies all 57344 words through the real store,
runs the real CPU, delayed protected bank and common timer ISR:
37 cases, 220607 checks, 21551 retires, 469 protected reads, 37 IRQs.
Exact memory traces, same/different headers, excluded view/Editor,
unsafe IRQ bypass, stale gate, VGA error during reads, bus-error
fail-stop and selectors 0..3 are checked. All protected reads
are bounded; only fixture scratch/gate scratch or timer state are
written. Whole 854x480 actual front is checked by Python independent
raster and by unchanged pixels in the real offline browser. Existing
DOS1d3b tests run against the same linked image using
`Tools/test_atlas_gui_reuse_banked_dos.py`.

Functional simulator: Counter no-effect key event including event
cost, 32570–32587 cycles versus 168941 when expiring the receipt
to force the same frame (about 80.7% fewer simulated instructions).
Not FPGA throughput, not a Writer throughput claim. Changed frame,
native mouse action, mode toggles, Editor/Writer/TEXTVIEW fallback
and prior filesystem/BASIC/desktop behavior are exercised.

Remaining: integrate trusted production scheduler/owner and real
bank/DDR arbitration, independently prove resident Editor/Writer
rendering dependencies, free common ROM, window/widget and dirty
region services, Quartus fit/timing/clock and physical DE10-Nano.
