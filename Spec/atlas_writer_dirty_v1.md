# GFX2a — plain Writer two-surface dirty-caret proof

This isolated source experiment builds on exact DOS1f0/GFX1e four-page
candidate, not on a new release. No change to existing linked ROM,
SDK, FPGA RTL, hardware allocation or public guest API. The protected
driver has **not** been equipped with live per-surface receipts yet.

## Why the current front cannot certify the back

The native renderer uses 854×480 RGB332 (427 words per row). A and B
contain 204,960 words each. A full redraw writes the inactive surface,
then the real native PRESENT commits and observes display ACK and two
distinct VBlanks. Only then is the retired front reusable. After
alternation, the newly inactive buffer is normally two drawings old.
The current front receipt proves nothing about those pixels.

Three options were considered: full redraw (the safe fallback); copy
the active front to the back (an entire surface transfer and additional
scanout/bus contention); retain a separate bounded receipt for each
surface and repair only the caret. The third is worth investigating
because it does not read or write the front and needs no copy of a
whole frame. It is not enabled until the actual driver owns and
invalidates both receipts and proves the correct inactive surface.

The reference planner [atlas_writer_dirty.py](../Tools/atlas_writer_dirty.py)
requires independent surface identities and generations, a shared
nonzero epoch, distinct acknowledged front and drained target,
exact static frame bytes (only the one TEXTVIEW caret word may
differ), exact active font and metrics, same scroll top, Writer stride
14 and plain renderer identity 2. Generic/editor rendering, menu,
quarantine, unrecognised geometry, inconsistent derived caret or
wrong receipt yields full fallback. The capture input is already
validated native renderer state, **not** a new source of authority.
No generation may wrap; reset, producer/font/geometry/ownership
change or uncertain completion must invalidate affected receipts.
Fixture receipts are immutable, caller-owned objects; the planner
does not invent a lease or verify live hardware.

## Save underlying pixels rather than blanking the caret

A rendered caret covers two pixels by 17–32 rows and may cover a
black glyph, not just white paper. Save only its underlying bits before
drawing it. At a later exact static-scene match, use the *target's*
saved data to restore the previous caret, capture the new caret's
underlay from that same erased target, and paint the new caret
(0x16). Even x affects one word per row; odd x affects the low
byte of one word and high byte of its neighbor. Do not write either
outside pixel. Maximum 128 masked word operations, plus staged
underlay capture. If the inactive buffer contains the exact requested
caret already, no pixel operation is needed, but normal PRESENT still
must complete. A staged receipt becomes valid only after the actual
PRESENT; on failure or uncertainty invalidate, do not claim rollback.

The offline reference replay derives the next receipt from the
repaired back, not an oracle copy of the active surface or of the
desired frame. A chain of alternating partial presentations reproduces
the actual complete render and full prior-back pixels.

```mermaid
flowchart TD
 A["Event: new caret"] --> B["Both surface receipts valid?"]
 B -->|No| F["Full redraw"]
 B -->|Yes| C["Same scene, drained back?"]
 C -->|No| F
 C -->|Yes| D["Restore back caret; save and paint new caret"]
 D --> E["PRESENT + ACK + two VBlanks"]
 F --> E
 E --> G["Publish target receipt only on success"]
```

## Actual native proof versus isolated execution costs

The capture script runs the actual pinned DOS1f0 HTML and its native
ROM, not a surrogate rendering algorithm. SHA-256 pins: HTML
`fa985cd60d4951a5b8f5ef803aa1879cf515f45af72d07c902d06e447fff360c`,
label map `d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608`,
disk `3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51`.
It instruments the actual AG_FILL call specifically returning to
AG_CARET_DRAWN, captures the paper/glyph underlay before drawing,
and captures both complete surfaces after acknowledged ready. Fourteen
actual native draws (empty, typing, cursor moves, multiline) yield
twelve candidate pairs: six fallback, four repair, two present-only.
All six candidate target surfaces match every one of 204,960 words,
including both neighbors; the alternating replay carries the new
receipt without reading oracle paper. Actual old underlays contain
both white paper and black glyph ink. A prior target with different
frame contents is rejected even when the visible front would qualify.
The [functional ledger](atlas_writer_dirty_functional_v1.json)
fixes per-event retirements, Blitter starts and full-surface hashes.

A 199-word isolated native Hack assembly reference primitive
[graphics_dirty_word.asm](../Software/os/graphics_dirty_word.asm)
uses the actual synchronous Hack CPU, existing CPU bank bridge and
bank window under Verilator with delayed deterministic memory.
It preflights target, relative bank 0..50, final bank offset <160,
in-bank offset, allowed mask and masked value, lease marker,
native graphics mode, no pending presentation/quarantine, IRQ
control and idle Blitter/VGA before any write, checks selector
readback, and restores full previous selector including WP. A full
mask does not read. A partial mask preserves the adjacent byte.
Unknown selector restore or bus fail-stop is not a successful repair.
The isolated fixture uses a **test-only** local 12000..12015 ABI;
these addresses are not reserved in the system ROM. The primitive
does not allocate a new address range or grant a native lease.

381 RTL cases/16,928 checks (272 actual captured masked operations,
84 synthetic boundaries/random, 25 denied inputs), four compiling
native mutants rejected. Exact accepted logical address, packed data,
read/write count, restored selector, no writes on refusal and bounded
return checked. Actual RTL per-call max 377 clocks, 171 retires,
39 stalls; fixed upper limits 400/180/40. Classic refusal verified.
A pending/error/interrupt driver integration still needs qualification.

| Candidate event | Baseline full functional retires | Full Blitter starts | Isolated word repair operations | Isolated RTL clocks | Isolated RTL retires |
|---|---:|---:|---:|---:|---:|
| Left again | 620042 | 482 | 68 | 23834 | 10846 |
| Right | 622072 | 482 | 0 | 0 | 0 |
| Home | 620540 | 482 | 68 | 23834 | 10846 |
| End | 622601 | 482 | 68 | 24582 | 10982 |
| Previous line | 630779 | 493 | 68 | 24582 | 10982 |
| Next line | 630273 | 493 | 0 | 0 | 0 |

The measurements above are deliberately **not a speedup ratio**. The
isolated repair primitive does not include receipt validation, native
geometry, new underlay capture, final PRESENT or actual system DDR
arbitration. No candidate can yet be flashed or used as an SDK. The
[fixed RTL ledger](atlas_writer_dirty_word_rtl_v1.json) records clocks,
retirements, stalls, reads, writes and selector writes separately.
Repeated per-word preflight and selector changes are deliberately
the conservative first baseline. In a later trusted strip routine
those costs should be amortized without weakening ownership checks.

## Reproduction and follow-up

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/gfx2a-base --dos-cleanup
node Software/simulator/capture_gfx2a_writer.cjs /tmp/gfx2a-base/candidate.html /tmp/gfx2a-base/labels.json /tmp/gfx2a-base/APPS32.IMG /tmp/gfx2a-capture
python Tools/test_atlas_writer_dirty.py /tmp/gfx2a-capture
python Tools/test_atlas_writer_dirty_word_rtl.py /tmp/gfx2a-capture --verilator /path/verilator
```

Pinned existing Writer dependencies and seven existing mutations,
geometry, actual guest graphics executor, 19 native PRESENT cases
also pass. Next: allocate bounded native receipt/underlay scratch,
prove every producer invalidates it, implement capture/restore on
the actual bank path (including failure and stale ACK), integrate
native per-surface receipts and measure full real event-to-PRESENT
with identical surfaces, native state and RTL system counters.
Existing 340 free common words and four-page layout must be respected;
the isolated 199 words are **not** a linked ROM size claim.
