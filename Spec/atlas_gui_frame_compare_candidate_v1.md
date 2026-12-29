# GFX1a — exact frame comparison, isolated candidate

Goal: make repeated no-op events cheaper in ROM-resident application
graphics. This is a **read-only predicate**, not a skip-render decision,
API, shipped ROM change, or FPGA benchmark. The renderer currently
validates, draws the *entire* inactive 854×480 RGB332 surface, and presents
only with an accepted token. The two pixel surfaces are not the two
ATX3 descriptor banks: the inactive pixel surface may contain frame N-2.

## Exact bounds and contract

Existing banked ATX3 descriptors use banks 210 and 211. Only the
write-protected selector values 0x40D2 and 0x40D3 are used for reads.
The caller must serialize the comparison against descriptor writers and
other bank-selector users. No new allocation or protection mechanism
is implied. The isolated fixture uses RAM 3500–3507; these addresses
are **not** accepted as free in the combined ROM.

| Span | Word offset | Count |
|---|---:|---:|
| Header | 0 | 4 |
| Used widget records | 4 | 8 × header[0] |
| Used payload | 260 | header[1] |

Only after matching all four header words, check record count 0–32,
payload count 0–3504, view flag 0/1 and mode 2. Use exact bounded
word comparison of all records and payload, including action IDs,
coordinates, order, caret, text offsets and lengths. Unused stale
slots cannot influence this predicate. A different field terminates
comparison immediately. No hashes, lossy CRC, arbitrary pointer or
pixel data read. **Equal malformed descriptors can return 1 if their
headers are in bounds**: normal structural validation is a separate
required operation. Never interpret this result as frame validity.

Entry ATX3_FRAME_COMPARE, RAM3500 return PC. Result RAM3501:

- 0: different bytes or invalid header;
- 1: exact used words, bounded matching headers;
- 2: selector readback mismatch, saved selector restored;
- 3: saved selector restoration uncertain; fail-stop/quarantine in future caller.

No framebuffer writes, blitter requests or presentation operations.
Every bank switch is read back before data access. Save/restore the
original selector and verify it; a bridge transport fault can stop the
CPU before it returns (actual RTL observed this with delayed error
responses). The result is initialized to zero before any bank operation.

## Why equality is not sufficient

The verified predicate knows nothing about the visible front or its
pixels. A subsequent integration must retain a single-use trusted
presentation provenance record, identifying the exact last *acknowledged*
visible frame and owning application/transition, not just a bank number.
Before a new event overwrites the previous descriptor, prove the prior
bank still describes visible pixels. Compare the new committed bank to
that exact old bank. A successful match could keep the current **front**
unchanged; never publish an inactive stale surface. If mode changed,
front identity unknown, event or render failed, publication pending,
ownership lost, or another writer ran, fall back to full validation
and full redraw. Require the same rendering dependencies: font
identity/version (including reload of either bank), palette, geometry,
application presentation and syntax/color or Writer state (the SDK32
renderer is patched by the respective resident services). Invalidate
on warm/cold reset, possible external graphics writes, app transitions
and font/profile changes. Pointer overlay/input lifecycle needs its
normal handling even if pixels do not change. A byte match never
creates the existing 13744 render token. A failed selection must not
fall back to arbitrary bank traffic.

A test explicitly renders the same descriptor with a different font and
gets different pixels even though the comparison still reports match.
No optimization may ship until all dependencies and error/IRQ paths have
been accounted for, including native actual scheduler and page-bank
integration; no guest SYS service is added.

## Evidence

Actual native compiled editor and BASIC counter generate separate
committed descriptors for successful no-op keys (editor Left at start,
counter X). Both surfaces are rendered and their entire 204,960 packed
words match the independent raster reference. An ordinary subsequent
edit or increment changes the raster and is rejected by the predicate.
Native instruction counts for the isolated, unpatched renderer:

| Case | Exact comparison | Full redraw | Protected descriptor reads | Blitter starts for redraw |
|---|---:|---:|---:|---:|
| AtlasEdit no-op | 5,957 | 704,215 | 284 | 613 |
| Counter no-op | 2,555 | 186,542 | 122 | 178 |

This is predicate cost versus redraw cost, **not** measured integrated
speedup, total event cost, cycle count including DDR waits or hardware
throughput. Actual synchronous CPU and bank-window verification uses a
delayed behavioral backing store; no real DDR/HDMI timing proof.

Commands (pinned FreeSans 2012):
```sh
python Tools/test_atlas_gui_frame_compare.py --font /path/to/FreeSans.ttf
python Tools/test_atlas_gui_frame_compare_rtl.py
```

154 candidate ROM words excluding fixture return. 120 native directed
and randomized predicate/selector tests; 79 actual synchronous CPU
RTL cases (including three backend errors) with 63,687 exact protected
read requests checked and 1,337,200 retired instructions, 3,723,758
bench clocks. No production ROM or released SDK changes. Common ROM
candidate already has only 266 words free; plan page-banked service
placement and scratch ownership before linking.

Next GFX1b: explicit single-use publication provenance guard and
invalidations; demonstrate with real old/new frame commits, font/profile
changes, cursor, failure/retry and mode transition. Then page-bank
budget and actual full-ROM/SDK/IRQ regressions before delivering a user
testable build. Longer-term rectangle damage planning and bounded glyph
cache can follow, but full fallback remains mandatory.
