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
