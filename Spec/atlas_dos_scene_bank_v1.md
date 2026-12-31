# DOS2t: protected cold scene staging in IR2 bank 7

## Contract and alternatives

DOS2s occupied 24,574 of 24,576 common ROM words. Its typed application
file envelope cannot comfortably fit. Keep the existing renderer common
(the hot path and return-PC semantics remain identical); move only the
previously audited 2,744-token static scene staging sequence (2,726
literal instructions plus fixed clear/pointer code) to unused bank 7.
Changing the hardware ROM footprint or compressing the live framebuffer
would require separate design and performance work. This opt-in profile
does neither. No public ABI or physical image is authorized.

The pinned source contains exactly one audited caller, the common
GFX_DESKTOP_DREW continuation. The scene overwrites RAM4096–5435,
overlapping earlier file buffers including the private application
payload at RAM4992–5247. A fixed caller check, idle scope (including every
stage metadata word, DOS native request/pending state, live owner, file
ticket/state and bank ownership), and blitter/IRQ guards precede
acquisition. Existing command-parser writes 4708–4714 for DESKTOP
occur before the scene; these are not scene writes. The scene entry
performs no writes to protected data or selector on denial. Its error
returns solely to the known continuation rather than trusting a pointer.

Only BUSY8/EVENT15 may enter bank7. Store the old selector and its
bitwise complement, call linker gate, verify actual bank, role, range,
complement, fixed caller, scope and timer-only IRQ again before the
first stage write. Repeat full checks on return, restore and read back
the old selector, scrub the four exclusive words, then jump to the
unchanged common GFX_RUN_NEXT. Faults after acquisition trap rather
than claiming a completed scene. No new RAM words or MMIO address.
The IRQ handler uses no scene or gate words. Nothing here changes the
DOS2s application capture or the DOS2q file dispatcher.

## Measurement

Candidate SHA-256 f6cf6e5292ce90b328426c89f4916c349d39995762e134c67443504c92005402.
Common 22,174 words: 2,400 recovered, 2,402 remaining. Bank7 2,900/8,192
initialized words; all other banks unchanged in size. 43 actual
synchronous CPU/IR2 runs (16 valid, 27 fault paths), 1,119,685 checks.
Every valid run contains the exact ordered 2,483 prior staging writes;
all eight initial selectors with and without a precise timer interrupt.
The previous instruction model executes 14,794 retires; new synchronous
model without timer 15,248, timer-enabled with one precise ISR 15,298.
Instruction-model timer-enabled staging 15,284 (+490).
The full actual native shell command paired in an independent
instruction/MMIO model: exact A/B framebuffer, 204,960 words per frame,
cursor tile and committed cursor registers, same final selector; first
1,301,743 vs 1,302,233 retires (+0.03764%). The second full frame also
adds exactly 490. Existing DESKTOP dispatch selects its ordinary page
before the scene; the paired final state is identical, not forcibly
kept on an arbitrary initial page.

Entry denial, page fault, return fault and bad readback are isolated;
injected ready stage marker and pending file at initial entry protect
the live payload. Errors in the real shell cannot publish a frame.
Actual FPGA timing, reset recovery, combined public SDK/browser scene
profile and full AtlasDOS trusted app/HPS file operation remain open.

Nine independently compiling omissions were rejected: stage ownership,
fixed caller, saved-selector complement, role, page scope, return scope,
return IRQ, restore readback and scratch cleanup. All 16 DOS2s application
capture cases and counters repeat exactly; all 1,690 DOS2r loader rows
(240 accepted, seven START events, 568 IRQs) repeat exactly; six normal
DOS2q dispatch frames and clock/retirement counters repeat exactly.
The machine report is atlas_dos_scene_bank_tests_v1.json.
