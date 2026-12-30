# GFX2c — native capture-only Writer underlay and checked presentation

This distinct test-only IR2 candidate derives from the exact DOS1f0
baseline, **not** from DOS1f4b1 or a production SDK. It deliberately
keeps the complete original renderer, including caret painting and
PRESENT. No repair, front access or new public authority is enabled.
The aim is to establish a safe receipt and measure its capture cost
before attempting to skip a full redraw.

## Phase-local allocation and actual lifecycle

The GFX2b test ABI 12000–12095 overlapped the text shadow and is not
linked. The new read-only subset is relocated to 3616–3839, a bounded
224-word phase-local workspace. The exact predecessor image hash and
all direct numeric references to that range are checked by the builder;
only six immediate constants exist in the old source (one monitor key
and five BASIC bounds), not direct RAM accesses. Actual Writer event
runs additionally witness all stores in that region. This is not a
proof of arbitrary indirect writes or a permanently reserved region.

| RAM words | Candidate purpose |
|---|---|
| 3616–3647 | relocated strip inputs and scratch |
| 3648–3711 | surface A, 64 masked underlay words |
| 3712–3775 | surface B, 64 masked underlay words |
| 3776–3791 / 3792–3807 | A/B metadata (valid, owner, descriptor bank, font bank/metrics, x/y/h, count, top, cols, rows, stride, serial, reserved) |
| 3808 | 0 none; 1/2 capture pending A/B; 3/4 prepared publication A/B |
| 3809–3812 | serial, saved instruction page, gate busy, operation |
| 3813–3839 | unused in this candidate |

At actual full-render `AG_CLEAR`, invalidate pending and only the
chosen target's old receipt **before** its clear. At the existing
caret fill boundary, only plain Writer (identity2, syntax/menu off),
live exact app owner/HIGH and GUI state13 with known other front,
idle MMIO and timer-only IRQ context may capture. The first frame's
unknown previous front is deliberately skipped. The common checked
bank gate saves the previous instruction selector. In bank4 the
capture-only version of GFX2b uses the same bounded width-two, height
1..32 geometry, existing clip helper and fixed target buffer. It
omits the original restore/paint instructions completely; data bank
is selected **write protected**, every read is bounded and the full
old selector is restored/read back. It records geometry and live
metadata and sets pending1/2. Full original caret fill still runs;
original color is restored at the checked common return.

```mermaid
flowchart TD
 A["Full draw: target invalid"] --> B["Bank4: capture protected underlay"]
 B --> C["Original caret paint + PRESENT"]
 C --> D["ACK, two VBlanks, mode ACK"]
 D --> E["Bank4: verify pending metadata"]
 E --> F["Common: restore selector, valid last"]
```

Only the actual successful `SHELL_APP_GUI_PRESENTED` path may enter
commit. Native PRESENT still waits for VGA config ACK, **two distinct
post-ACK VBlank pending events**, and mode ACK; reusing the entire
unchanged frame jumps directly to GUI_OK, never commit. Bank4 checks
owner, mode, confirmed front == target, pending index, descriptor and
font state, geometry/count/metrics and serial. It changes pending1/2
into prepared3/4, but not validity. Common code restores and reads
back the saved instruction selector and clears pending, then stores
the actual slot valid=1 last. A failed data or instruction selector
return quarantines and invalidates both. Busy, incorrect context or
metadata, mode/font change, alternate producers, mount, app close,
error, reset and BASIC entry withdraw receipts. Serial does not wrap
or reset except at cold boot/new app; exhaustion denies capture for
that app. Actual backend fault stops CPU before a receipt can appear.
No protected buffer is read by a repair consumer; the stored descriptor
bank index is **not** a frozen frame identity. Future repair needs exact
whole-scene proof (including full text and font) and trusted inactive
ownership, plus a no-overlap lifetime fix below.

## Discovered pre-existing foreground collision

A real 251-line BASIC source (`REM X` ×250 + `EXIT 0`) successfully
executes, but its seven-word line index at 2304–4095 writes **all 224**
proposed capture words while BASIC owns them. This is expected for a
phase-local area and not a live receipt. More importantly the same
index also overwrites **previous DOS/GFX gate scratch**, including
RAM3521=174, RAM3598=185, RAM3614=5, after the successful BASIC run.
The subsequent genuine `RUNGUI COUNTER.ATX` fails closed at the native
`DOS1D_TRAP` in **both** unchanged DOS1f0 and this GFX2c candidate.
In the candidate the actual fatal predecessor reads RAM3277=834 in
`DOS1D_ENTER` (nonzero saved-bank busy), then branches to DOS1D_FATAL.
Normal short BASIC, TEXT/GUI switching, font changes, other app launch,
close/relaunch and Writer capture pass with no unintended region
writes. This long-index collision is a real pre-existing isolated-ROM
blocker, not a physical failure and not a statement about shipped
SDK0.32. Do not merge either candidate into a release until the shared
scratch ownership is corrected and the long fixture passes without
reset. Do not clear busy flags blindly; preserve actual lease/owner
high-water semantics or explicitly revoke with verified fresh state.

## Measured result and evidence

IR2 SHA256 `13e3c7ae31d4c6e9b36811a05436d0883bb08f7061a85c79219bb038eafaa098`,
HTML `fd418dd87a0d45db14ddb3e15c4e1a2ef0ac201e4de65d04025a6a0f520f7ce0`.
Common 24,552 words, 24 spare, 46 gates; page4 1,162 words, prior
SDK/IR1 and DOS recheck profile pins unchanged. Banks5–7 trap.

Fourteen actual paired Writer frames, all 204,960 words of both
surfaces per frame matched independently; thirteen captured pre-caret paper images also matched. Thirteen
valid receipts, 442 additional exact protected reads, all original
6,735 blits and 14 PRESENTs unchanged; 3,892 observed region stores.
Capture/commit costs +3,077 to +3,600 functional guest retirements per
subsequent changed frame. Initial launch alignment -14. Total +46,012
for this workload. Whole Writer regression 42,811,426 → 42,857,755
(+46,329, about 0.108%); ordinary BASIC/Editor regression 25,934,736 →
25,934,749 (+13). This is capture-only overhead, **not** a speedup or
physical FPGA timing. GFX2b isolated repair already reduced selected
logical clocks; future integrated repair must beat the full renderer.

Actual synchronous IR2 instruction store (whole 90,112 words and
missing fifth-page test), CPU, bank adapter/window and original PRESENT
executed in 14 cases/490,992 checks/25,877 native retires, 204 protected
reads, four valid receipts, four actual bank4 timer IRQs, 32 data
selector writes. Fixture supplies trusted finished-paper context and
coherent delayed MMIO, observes both separate post-ACK events and
checks actual instruction word and address, masks, untouched tail,
front buffer, status-last after restored selectors and error stop.
Actual functional full renderer and Chromium separately verify event
provenance and lifecycle (no page errors/external traffic). Eight
functional faults rejected: owner, geometry, wrong pending, serial
exhaustion, VGA reject, data selector, instruction return selector and
ineligible capture context. Three compiling mutants rejected: unprotected
capture, skipped metadata compare and skipped second VBlank wait.

[Fixed functional/RTL ledger](atlas_writer_dirty_receipt_cycles_v1.json).

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/base --dos-cleanup
node Software/simulator/capture_gfx2a_writer.cjs /tmp/base/candidate.html /tmp/base/labels.json /tmp/base/APPS32.IMG /tmp/capture
python Tools/package_atlas_writer_dirty_receipt_candidate.py SDK32.zip FreeSans.ttf /tmp/new
python Tools/test_atlas_writer_dirty_receipt_media.py /tmp/base/APPS32.IMG /tmp/lifetime.img
node Software/simulator/test_gfx2c_receipt.cjs /tmp/new/candidate.html /tmp/new/labels.json /tmp/new/APPS32.IMG /tmp/capture
node Software/simulator/test_gfx2c_lifetime.cjs /tmp/new/candidate.html /tmp/new/labels.json /tmp/lifetime.img /tmp/base/candidate.html /tmp/base/labels.json
python Tools/test_atlas_writer_dirty_receipt_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_writer_dirty_receipt_mutations.py /tmp/new /tmp/base /tmp/capture /tmp/lifetime.img
python Tools/test_atlas_writer_dirty_receipt_regressions.py /tmp/base/candidate.html /tmp/new/candidate.html /tmp/base/APPS32.IMG
python Software/simulator/test_gfx2c_receipt_browser.py /tmp/new/candidate.html --chromium /path/to/chromium
```
