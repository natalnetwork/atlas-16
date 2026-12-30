# GFX1e — acknowledged plain Writer frame reuse

This is an isolated source-level candidate composed on exact GFX1d
(SDK32/0.39 + DOS1d3b + GFX1c + cursor overlay), not a release ROM,
new public SYS service or physical FPGA timing result.

## Renderer dependency proof

The generic no-view rule of GFX1c still applies to renderer identity
0 and header view flag 0. The previously excluded Writer case has
a narrowly defined plain-text semantic identity:

- The actual shell sets selector RAM9905=2 for Writer, clears that
  identity on another launch or exit. This is a **renderer mode**,
  not a claim that the filename authenticates arbitrary bytecode.
  The actual native frame validator must already have accepted the
  committed frame, and the previous front must have completed PRESENT.
- Actual `EDITOR_LEX_VIEW` clears RAM9909 and immediately returns
  unless RAM9905=1 (the programming Editor). Writer does not consume
  editor syntax class/profile data. Its view stride is the constant
  14 rather than the standard 16; the renderer applies positioning
  from that stride, equal viewport geometry, payload, caret, font and
  derived wrapping/scroll top. `AG_VIEW_POSITION` consults RAM9909;
  for Writer zero means the normal foreground color, no syntax table.
- The renderer selects overlay page0 for the lexer short-circuit and
  returns common while page0 stays selected. For the new Writer
  candidate, only previously saved logical instruction selector 0
  is permitted, so reusing the front does not change this postcondition.
  The existing GFX gate still uses page3 and restores the original
  instruction selector. Font/Blitter/presentation and capability
  dependencies are unchanged from GFX1c.
- Frame header, used record spans and payload must be bit-identical
  across both protected banks. View flag 1 is allowed *only* for the
  exact saved/current Writer renderer mode; the comparator rejects
  generic TEXTVIEW, Writer flag 0, and any unrecognized flag. The
  previously acknowledged frame, not arbitrary supplied data, is the
  authority for already-validated geometry and font metrics.
- Store the renderer mode in new private RAM3603 on ARM, require
  exact equality at BEGIN, TRY and post-compare recheck, and require
  RAM9909=0 plus no in-flight native Writer font menu (RAM14460=0).
  Invalidation, one-use receipt, committed frame pair, front, font
  bank/ascent/line height, checked data selector restoration, mode,
  IRQ and device state checks from GFX1c stay mandatory. Font load
  invalidates the receipt; even a missing/corrupt resource takes the
  full redraw path (no matching in-flight event) before rearming.
  No physical DDR mutation by an untrusted external writer is allowed
  by this source-only fixture contract.
- Actual linked font/renderer, VM, timer, lifecycle, identity, lexer,
  font-menu and shared graphics sections are pinned by ten exact
  source-range SHA256s in
  [atlas_writer_reuse.py](../Tools/atlas_writer_reuse.py). Changes
  must be reviewed rather than silently inheriting the proof.
  Scratch3603 absence checked on all linked source parts and cleared
  at cold reset, disjoint from cursor scratch3600..3602.

Editor and generic TEXTVIEW still redraw; this does not add a dirty
rectangle renderer or glyph cache. Actual changed document/caret
pixels always take the full draw/present path. Hot cursor routines
from GFX1d are unmodified. Link size: common 24,082/24,576, **494
words free**; page0 5,591, page1 6,621, page2 3,523, page3 6,864.
Exact candidate SHA256
`86b653c9e521ce57d7b8749a3d9ae10d5b425094eba364ca586390394e31fb3e`.

```mermaid
flowchart TD
 A["Writer event"] --> B["Previous acknowledged front?"]
 B -->|Yes| C["Same plain mode, font, page0, device context?"]
 B -->|No| R["Full draw and present"]
 C -->|No| R
 C -->|Yes| D["Compare header, records and payload"]
 D -->|Changed or unsafe| R
 D -->|Identical and checked restore| E["Keep front; no Blitter or present"]
 E --> F["Arm single-use receipt"]
 R --> F
```

## Verified system-cycle measurements

This deliberately separates two measurement domains (see
[performance contract](atlas_rom_performance_v1.md)).

1. Complete end-to-end **functional guest** event trace on both
   exact extracted HTML images, same original SDK32 APPS32 disk.
   Real native ATX3 app state (all 2112 used state words), complete
   frame and all 204,960 visible framebuffer words, font resource,
   document/caret and instruction selector matched. Actual emulator
   counters, not physical clocks. The complete
   [functional paired ledger](atlas_writer_reuse_functional_v1.json)
   records every measured input and two actual native Writer frames.

| Same affected event | Old functional cycles | New functional cycles | Old/new Blitter starts |
|---|---:|---:|---:|
| Empty Writer Left | 587,026 | 104,171 | 450 / 0 |
| Empty Backspace | 587,777 | 103,548 | 450 / 0 |
| Empty Delete | 589,826 | 106,931 | 450 / 0 |
| Right at end after text | 618,490 | 105,442 | 482 / 0 |
| Home after Mono font load | 498,688 | 105,729 | 281 / 0 |
| Seeded document, Left at home | 783,869 | 106,914 | 661 / 0 |
| **11 no-effect events, total** | **7,007,503** | **1,166,013** | **5,447 / 0** |
| **7 changed events, total** | **4,483,579** | **4,496,866** | full redraw |

For these eleven unchanged events the functional cycle count falls
83.36%, range 78.80–86.36%. Seven changed events cost about 0.30%
more in aggregate; no changed-frame speedup claim. All three native
font switches execute real publication and subsequent unchanged
events reuse the exact new front. TEXT mode turns receipt off.
Actual missing and corrupt font resources return native statuses 9
and 71, maintain old verified font and committed document, perform
full draw before rearming, then no-op retains that front.

2. Actual synchronous logical RTL guard only (CPU, actual overlay
   loader, protected bank bridge, deterministic delayed DDR reads).
   The [RTL ledger](atlas_writer_reuse_guard_rtl_v1.json) records
   gate clocks, retired instructions, CPU read/write intent, stalls,
   protected DDR reads, selector writes, IRQ returns and outcome.
   The full renderer's system cycles are **not** contained in this
   gate-only measurement. Two actual native frame vectors captured by
   functional trace are fed to the real protected guard with timer
   IRQs; exact read trace and no display writes verified.

| Actual Writer frame | Guard clocks | Retires | Bank stalls | Protected DDR reads | Result |
|---|---:|---:|---:|---:|---|
| Empty, unchanged | 19,298 | 7,107 | 5,084 | 310 | reuse |
| Seeded, unchanged | 23,510 | 8,619 | 6,272 | 382 | reuse |
| Empty / seeded caret differs | 8,792 | 3,278 | 2,236 | 137 | full draw |

This is not a measured physical frame-time claim or a comparison
against an actual complete RTL drawing path. To prove changed-frame
improvement, next design and test a shared clipped dirty-region
renderer, including exact front/back coherence, partial scroll,
glyph cache and real Writer event-to-present metrics.

## Regression and failure evidence

- Ten deliberate pinned-source drift probes and one scratch conflict
  rejected. Seven targeted native mutations demonstrate rejection
  of wrong receipt identity, page selector, pending font, syntax,
  font bank, generic view and changed identity during compare.
- Real overlay/CPU/bridge: 57 cases, 304,602 checks, 53,255 retires,
  1,625 protected reads, 67 actual timer entry/returns, 304,786
  fixture clocks. Wrong font metric/selector/identity, editor,
  pending font, syntax, unsafe IRQ, malformed view, changed payload,
  identity withdrawal during bank stalls all refuse reuse.
- Whole paired Node trace and real offline Chromium key/mouse/font
  menu/mode/close; full pixel surface equality and immutable disk;
  other TEXTVIEW/Editor redraw. Previous Counter unchanged keys still
  32,596–32,613 functional cycles versus 169,222 forced redraw;
  Native GUI old checks, native language/Writer/desktop/history,
  three font choices and corrupt/missing font, startup examples pass.
- DOS1d3b integrated on exactly this source candidate: 33 native
  cases/42 sectors/4,216,035 instructions, 24 actual RTL cases,
  134 calls, 28 sectors, 2,353,581 retires, 4,773,430 checks,
  247 IRQs, 1 bus fail-stop; 7 mutants rejected on same profile.
- Icarus existing nonfatal constant-select warning; no actual HPS
  provider, Quartus fit, FPGA timing, SDK release or board flash.

```sh
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_writer_reuse.py /path/FreeSans.ttf
# Produce old/new test HTML from the same pinned SDK32 zip and font,
# using Tools/package_atlas_gui_reuse_candidate.py --cursor-overlay
# and --writer-reuse respectively.
node Software/simulator/test_gfx1e_writer_reuse.cjs old.html new.html APPS32.IMG /tmp/functional.json
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_gui_reuse_banked_rtl.py /path/FreeSans.ttf --iverilog-root /path/iverilog/usr --writer-reuse --writer-fixture /tmp/functional.json --report /tmp/guard-rtl.json
```
