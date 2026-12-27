# AtlasOS fallback: 854 × 480 logical RGB332 on 720p60 HDMI

## Decision and geometry

At 854×480 the aspect ratio is 1.77917:1 (within 0.079% of 16:9).
It is the owner's chosen fallback if native 1280×720 @ 60 Hz leaves
too little bandwidth. Native 720p60 remains a possible later expansion.
Use an actual 854×480 backing framebuffer; output standard 1280×720
@ 60 Hz with a simple nearest-neighbor mapper, rather than assuming
all modern monitors accept a nonstandard 854×480 link timing.
The scaler and all new geometry remain unimplemented in M3p2.

- RGB332, high byte is even source x, low byte odd x.
- 854×480 = 409,920 bytes, 400.3125 KiB, 204,960 words.
- 427 consecutive words/row (odd number of words, no row padding).
- 60 Hz raw scanout 24.5952 MB/s, 44.48% of native 720p60.
- 26-bit word aperture maximum base 0x3fcdf60 (0x4000000 minus 204,960).
- Double framebuffer 800.625 KiB. 3 logical source-line slots =
  1281 words / 2,562 bytes data storage, plus tags and handshakes.
- Existing legacy and issued 720×480 fit profile untouched; new
  physical 74.25 MHz pixel clock still requires separate PLL and
  timing/CDC/ADV7513 review and actual hardware load testing.

A standard 720p60 output maps source pixel sx=floor(x*427/640),
sy=floor(y*2/3). Horizontal 1280→854 is a deterministic integer
accumulator: increment source x when adding 427 crosses 640;
initialize at active start and reset each row. Output x=1279 maps
to 853; y=719 maps to 479. Every source pixel and source row is
represented. The vertical 3:2 repetition makes logical source
line consumption nonuniform. Row r starts on physical output
line ceil(3*r/2); alternate source rows occupy two/one output
scanlines. This is why a two-line buffer proved insufficient at
moderate synthetic latencies even if overall throughput suffices.
Three slots are a reasonable candidate, not an implemented
physical guarantee. Scale the composited logical raster, so
sprite coordinates, clipping and mouse/OS geometry use source
pixels; maintain separate Classic compatibility.

## M3p2 workload experiment (no scaler or physical video yet)

`PROFILE=54` in the same `tb_ddr_video_line_budget` model adds
exact source row deadlines from ceil(3*r/2) in the standard
720p60 raster and an explicitly selectable logical line-store
depth (`--slots 2` default or `--slots 3`). It is a load/admission
test, not an actual scaler, renderer, line RAM or hardware validation.
The guard, blitter DMA, four PCM voices and CPU/sprite load fixture
are identical to M3p1. Base aligned, 427-word pitch cycles through
all 16 native residues. An aligned Q32 first request and carefully
bounded tails require 6,720 logical commands / 204,960 words /
13,260 native 256-bit reads per complete frame. Both RTL scoreboard
and independent Python classifier enforce these totals on PASS.
No word outside its row is streamed. Reproduction:

    python3 Tools/test_ddr_video_line_budget.py NEW_LOG_DIR --prefetch --slots 3 --case 54:4:2:2 --case 54:8:2:2 --case 54:11:2:2 --case 54:14:2:2

The optional `--prefetch` selects isolated two-native-line FIFO
controller; leaving it out tests the existing serialized controller.
Do not confuse native 256-bit FIFO depth two with logical video
row-store depth two or three.

| Backend | Source row slots | D | On time / complete / target | Worst slack (50 MHz clocks) | Blit words | PCM checks | Result |
|---|---:|---:|---|---:|---:|---:|---|
| Two native lines | 2 | 4 | 480 / 480 / 480 | 94 | 23128 | 3200 | LINE_PASS |
| Two native lines | 2 | 8 | 382 / 480 / 480 | -45 | 16850 | 3200 | LINE_DEADLINE |
| Two native lines | 2 | 11 | 241 / 480 / 480 | -194 | 14161 | 3200 | LINE_DEADLINE |
| Two native lines | 2 | 14 | 241 / 480 / 480 | -331 | 11098 | 3200 | LINE_DEADLINE |
| Two native lines | 3 | 4 | 480 / 480 / 480 | 2312 | 23118 | 3200 | LINE_PASS |
| Two native lines | 3 | 8 | 480 / 480 / 480 | 2176 | 16846 | 3200 | LINE_PASS |
| Two native lines | 3 | 11 | 480 / 480 / 480 | 1824 | 14160 | 3200 | LINE_PASS |
| Two native lines | 3 | 14 | 480 / 480 / 480 | 1554 | 11095 | 3200 | LINE_PASS |
| Existing serialized | 3 | 4 | 480 / 480 / 480 | 2064 | 18804 | 3200 | LINE_PASS |
| Existing serialized | 3 | 11 | 480 / 480 / 480 | 1396 | 10426 | 3200 | LINE_PASS |
| Existing serialized | 3 | 14 | 480 / 480 / 480 | 1191 | 8411 | 3200 | LINE_PASS |

All results W=2, load2: genuine existing 720×480 blitter fill,
four PCM channels, saturated CPU-style reads and simulated
sprite tile bursts. At D14/W2 with three source rows even the
existing serialized backend passes all 480 source rows, 1,191
clocks worst deadline slack (23.82 µs), 8,411 blitter words,
8,411 CPU read responses, all 2,048 sprite words and 3,200 PCM
checks. With the optional native FIFO, same profile passes
with 1,554 clocks slack (31.08 µs) and 11,095 blitter words
and CPU reads. This is margin in the tested two independent
scheduler/transport fixtures, not a physical DDR guarantee.

## Next RTL implementation

1. Test independent mapper and per-output-pixel source coordinate
   sequences across the whole 1280×720 raster, exact standard
   sync/DE timing and 3:2 vertical repeat. No change to existing
   geometry paths. Verify 854 source x width, 480 source y,
   logical word addressing, high/low byte, max base and clipping.
2. Three tagged dual-clock source row slots, owner epochs and
   explicit release only after final repeated output line. Full
   bounds/cancel/drain/clock-domain tests; ensure actual row
   fill requests match test fixture and not confuse two distinct
   types of buffering. Preserve held command and stale handling.
3. Extend blitter source/destination stride 427, sprite
   coordinates, Classic centering and AtlasOS dimensions.
4. Full raster pixel/PCM/sprite/CPU/blitter load checks with
   actual DDR backend, examine Cyclone V memory inference, then
   new separate physical 74.25 MHz PLL/TimeQuest/HDMI profile.
   Existing R3 and previous 720×480 fit packages remain separate.

## M3p3: actual logical raster mapper and tagged source row pool

The independent experimental pixel controller
`Hardware/experimental/atlas_854_scanout.sv` now emits the complete
1280×720 active raster and positive syncs (H 1390..1429, V 725..729)
within totals 1650×750, at an externally supplied nominal 74.25 MHz.
These timing values follow [VESA DMT rev. 12, page 36 (CEA-861
720p code 4)](https://ez.analog.com/cfs-filesystemfile/__key/communityserver-discussions-components-files/331/0250.vesa_5F00_dmt_5F00_1.12.pdf#page=36).
No PLL, ADV7513 physical settings or board pin timing is asserted.
H and V accumulators implement the exact rational mapping without
division/multiplication in the RTL. A registered row base increases
by 427 only when source y changes. Current word/epoch and a separate
one-clock lookahead word/index/source-row/epoch describe a synchronous
row RAM interface; there is no comb data bypass from current request.
On a frame-start edge (H=0,V=720) snapshot the specified 26-bit
framebuffer base from the 27-bit candidate input and validate
the entire 204,960-word image against the aperture. Invalid
configuration emits normal sync/DE with black pixels and no lookups.
Frame tag and word tag must both match; wrong/missing reads are black
without timing stalls, with per-pixel miss and sticky frame underflow.
Logical-coordinate tagged sprite inputs can cover the black background
using source x/y (actual sprite engine is not yet attached). The
registered RGB888, DE and syncs refer to the same pre-edge coordinate.

`atlas_854_line_slot` and `atlas_854_line_pool` implement actual
three separate 427×16 dual-clock RAMs with the proven toggle/ack
ownership structure. Each entire source row is committed before the
pixel-side descriptor can become available; no writer can reuse
the slot until release acknowledgement. Slots reject invalid range
or source row and partial aborts don't publish. The pixel domain
checks source row, epoch and exact row base (427×row shift/add).
Selection of the first matching slot is locked for the whole
logical source row, including blanking and the second repeated
physical output line. Lower-index duplicate descriptors are
discarded without replacing the selected source. Expired, wrong
base or wrong epoch rows drain. On the final active pixel of the last
physical repetition, emit a source-release pulse and advance the
source-floor watermark during blanking. At every read, only a one-hot
return is valid; otherwise fail black. Shared reset invalidates
ownership/validity, no RAM array reset. Physical bundled-data,
synchronizer placement, and RAM timing still require board review.

The independent scanout bench compares all pixels/blanking in three
full output rasters, including a legal maximum-base frame, an
out-of-range black frame and a third frame with bad/missing tagged
responses and source-coordinate sprites. The one-clock word fixture
only responds to lookahead; the reference uses independent integer
multiply/divide. Exact scaled coverage: all 409,920 source pixels,
2,764,800 visible output pixels across 3 frames, expected four
deliberate misses, ten sprite overlay output pixels, 480 source
release pulses per frame. The row-pool bench physically instantiates
scanout and the three RAM slots, asynchronously clocks the
producer/consumer, streams all 480 source rows at the maximum
framebuffer base, verifies every displayed pixel and slot reuse,
then tests a duplicate arriving across repeated-line blanking,
a duplicate within another output row, stale source/epoch,
wrong base, overflowing span, aborted partial fill and shared
reset. This producer is a deterministic word fixture, not DDR.

Fresh verified results: mapper 54,715,149 assertions, 2,764,800
visible outputs, all 409,920 unique source pixels, 4 injected expected
misses, 10 valid sprite output pixels, 3 complete physical rasters;
pool 3,354,195 assertions, 925,440 scored output pixels (full frame
plus three selected lines), 208,476 source words stored, 488
published rows including deliberate duplicates/stale descriptors,
480 first-frame source releases, slot uses 161/168/161.
Deliberate wrong x step, y step, row stride and early row release
are rejected by the mapper oracle. A duplicate during repeated-row
blanking rejects a mutant that unlocks ownership at horizontal
blank; the missing-lock-on-new-row negative also fails independent
pixel scoreboard. Generic Yosys check/assert and SCC checks pass;
no multiply, divide, modulo or latch cell; exactly three inferred
427×16 synchronous dual-clock RAMs with one write and one read port.
Reproduction:

    python3 Tools/test_atlas_854_video.py --mutants --yosys PATH_TO_YOSYS

Next: actual frame descriptor/row progress/memory prefetch and
integrated load test, then blitter/sprite/OS geometry and physical
PLL/HDMI. Existing physical fits remain unchanged.

## M3p4: complete DDR-fed experimental pixel pipeline

The actual `atlas_854_pipeline` binds the existing coherent frame
mailbox, a coalescing source-floor progress handshake, fixed RGB332
427-word aligned Q32 burst prefetcher and three actual row stores.
The prefetcher owns one slot per line until all 427 words are stored;
an accepted or offered request is not retracted on frame/stale/fault
cancellation. Partial rows are aborted while the old command drains
to Last. New epoch, unsupported mono descriptor, full-aperture range,
row progress, malformed Last/error and reset are independently tested.
The system progress snapshot carries frame epoch and logical source
watermark together, rather than raw separately synchronized counters.
This remains an isolated experimental path, not instantiated in
the issued board projects.

Actual `tb_atlas_854_ddr_pipeline` connects this source pipeline and
scanout to the real five-master burst arbiter, protected HPS guard,
existing 720×480 real blitter fill (separate backbuffer), four real
PCM channels, saturated CPU-style read master and 128 synthetic
sprite tile bursts. The synthetic native DDR fixture uses the same
periodic D/W service schedule as M3p1/M3p2. Pixel clock is approximately
74.25 MHz in simulation, system 50 MHz. Every output coordinate,
pixel colour and sync/DE is compared against an independent oracle;
every logical video command and returned word is checked; native
command/address, data/byte-enabled blit writes, PCM and other
read responses are checked. Actual sprite placement and new
blitter/OS geometry are still pending. Test one full physical raster
per profile, including prefill vertical blank.

| Backend | D / W | Pixels correct / misses | Video commands / words / native lines | Blitter writes | CPU reads | Sprite-load words | PCM checks |
|---|---|---:|---|---:|---:|---:|---:|
| Existing serial | 4 / 2 | 921,600 / 0 | 6,720 / 204,960 / 13,260 | 18,811 | 18,811 | 2,048 | 3,200 |
| Existing serial | 14 / 2 | 921,600 / 0 | 6,720 / 204,960 / 13,260 | 8,409 | 8,409 | 2,048 | 3,200 |
| Optional prefetch | 14 / 2 | 921,600 / 0 | 6,720 / 204,960 / 13,260 | 11,097 | 11,097 | 2,048 | 3,200 |

Every case passes 4,634,104 raster assertions and all 480 source
row releases. At D14/W2 actual serial native latency measured
16..22 clocks; every mapped pixel arrives, not merely every
line deadline. The source row storage is generic Yosys-inferred
exactly three 427×16 synchronous dual-clock RAMs; no multiply,
divide, modulo, latch or combinational SCC. This demonstrates
actual end-to-end logical rendering from the modeled DDR interface
with simultaneous load, *not* physical HPS DDR throughput or 74.25 MHz
fit timing. The old serial backend is sufficient in these cases.
Next step extend guest blitter to 427-word pitch, actual sprite
coordinates and complete top-level/Classic selection, then separate
physical candidate (74.25 MHz PLL, CDC/STA, HDMI) when previous hardware
gates permit. Reproduce:

    python3 Tools/test_atlas_854_prefetch.py --mutants
    python3 Tools/test_atlas_854_ddr_pipeline.py --outdir NEW_DIR --case 4:2:2:0 --case 14:2:2:0 --case 14:2:2:1

No programming instructions or new production board change.
