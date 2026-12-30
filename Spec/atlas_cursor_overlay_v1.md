# GFX1d — cold cursor initialization in page 2

Source-only four-page candidate composed from SDK32/0.39, DOS1d3b
and GFX1c. No release ROM, new MMIO or physical board changes. The
actual previous linked ROM is pinned to SHA256
`8119c9d47e278d946a2830e211193c55fd813ddc36abbc83f902508b27c8c7b8`.
New linked candidate SHA256
`9922449649ecec54c180559df3ba4226296d9c1efa248027bfac258a5c5e999f`.

Only the cold sprite cursor upload, its internal run loops, constants
and internal 14093 return addresses move to page 2 (monitor page).
The capability preflight stays in common and returns without changing
selector for unsupported hardware. Hot move/hide/update and the
existing return at RAM14087 stay in common. Both real call sites
(`DESKTOP_CURSOR_ENTRY_READY` and `APP_CURSOR_READY`) are common;
the guarded caller and returned continuation must exactly match one
of those two known labels. Reject any other external interior label
reference at generation time. The previous partition profiles do not
use the additional monitor code option.

```mermaid
flowchart TD
 A["Common cursor-init entry"] --> B["Check ownership and caller"]
 B --> C{"Sprite capability?"}
 C -->|Absent| R["Common return; no bank switch"]
 C -->|Present| D["Check IRQ context and save selector"]
 D --> E["Page 2: disabled cursor, upload + readback"]
 E --> F["Common exit; preserve D; restore exact bank"]
 F --> R
 R --> H["Common hot move / hide"]
```

Candidate RAM3600..3602 is private saved instruction selector, busy
flag and saved D; raw direct references are checked against the
co-resident generated source before insertion. The cold reset clears
these words. Existing DOS/GFX busy and data-bank busy words cannot
overlap this call. Timer IRQ may run only in the known common
timer-only context, otherwise supported preflight traps before any
tile writes. The linker gate checks the page selection, the page entry
checks ownership and exact selected page, and the common exit verifies
saved selector, restores it and checks readback before resuming.
Failure does not resume a guest. An uncertain restore traps. No
banked routine is allowed to switch banks on its own. Original
data-bank return, tile verification and failure flags are unchanged.
The optional test HTML only adds the audited common selector-restore
PC to the existing functional adapter's restore-site allowlist.

| Region | Before | After | Change |
|---|---:|---:|---:|
| Common | 24,555 | 24,080 | −475 |
| Common free | 21 | 496 | +475 |
| Monitor page 2 | 2,886 | 3,523 | +637 |
| Page 0 / page 1 / page 3 | 5,591 / 6,621 / 6,822 | same | 0 |

## Actual clock profiles (specified logical RTL fixture)

[Machine-readable 80-pair ledger](atlas_cursor_overlay_cycles_v1.json)
contains input, result D, clock, instruction, read/write intent, DDR,
stall, selector and interrupt counters. CPU is actual synchronous
Hack+, actual overlay store and actual protected window/bridge,
fixed external response delay; neither a routed fit nor board timing.
The following rows use selector 0 and desktop return, exact same
input and output. All four initial selectors and both real
continuations are tested.

| Input | CPU clocks old/new | Retires old/new | Bank stall clocks | DDR R/W |
|---|---:|---:|---:|---:|
| Cold upload, no IRQ | 8743 / 9003 | 3150 / 3280 | 2443 / 2443 | 128 / 128 |
| Cold upload, one timer IRQ | 8767 / 9051 | 3162 / 3304 | 2443 / 2443 | 128 / 128 |
| First readback wrong | 186 / 446 | 78 / 208 | 30 / 30 | 1 / 1 |
| Capability absent | 32 / 92 | 16 / 46 | 0 / 0 | 0 / 0 |
| Hot move | 86 / 86 | 43 / 43 | 0 / 0 | 0 / 0 |
| Hot unchanged | 54 / 54 | 27 / 27 | 0 / 0 | 0 / 0 |
| Hot hide | 54 / 54 | 27 / 27 | 0 / 0 | 0 / 0 |

Complete upload costs 260 extra clocks (about 2.97% in the fixture)
for 475 available common words. It is not a speedup. It prepares the
common ROM for the shared service library while avoiding any extra
work on hot pointer events. Full hot-path memory intent counters are
also identical (move 8 reads/7 writes, unchanged 8/0, hide 5/3);
none uses Blitter. No claim about Writer changed-frame speed.

## Verification

- 1,048 actual linked native comparisons: both real caller returns,
  four initial selector values, unsupported capabilities, successful
  128-word tile, and each individual readback failure. Exact tile
  writes/commit/flags/data selector/D; five injected fail-stop cases
  (unsafe IRQ, busy, wrong enter/restore and invalid caller).
- Actual paired RTL: 56 cold plus 24 hot cases for each image, three
  additional rejected contexts in new image; 361,713 baseline and
  456,591 candidate checks. Hot paths match every measured counter.
  Exact timer return, bounded bus writes/reads, exact DDR tile data,
  readback order and permitted state. Existing nonfatal Icarus
  constant-select warning.
- Linked GFX1c GUI no-op/native and 37 actual RTL cases (220,607 checks,
  21,551 retires, 469 protected reads and 37 IRQs) pass. Exact original
  SDK32 disk and old ROM source reproduced. Actual Node and Chromium
  keyboard/mouse/text/GUI/native Editor, Writer and TEXTVIEW fallback;
  Counter unchanged front key 32,570–32,587 simulated cycles versus
  169,292 forced same-frame redraw; **functional runtime, not board**.
- Linked AtlasDOS native/RTL regressions, prior shell/desktop/native
  language/native Writer profiles pass.

```sh
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_cursor_overlay.py /path/FreeSans.ttf
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_cursor_overlay_rtl.py /path/FreeSans.ttf --iverilog-root /path/iverilog/usr --report /tmp/cycles.json
```

See [performance contract](atlas_rom_performance_v1.md). Next prove
Writer render dependency identity and reclaim additional common space
if needed; actual partial redraw/glyph-cache services remain open.
Physical timing, trusted AtlasDOS write/owner service and SDK release
are separate, no hardware programming.
