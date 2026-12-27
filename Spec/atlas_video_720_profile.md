# Atlas16 experimental 720×480 RGB332 profile

**Logical RTL test profile, not a physical Quartus release.**
The default compile-time profile WIDE_720=0 preserves the prior
512×256 picture centered in the 640×480 scanout, Q16 fetch,
25 MHz divider and 256-word blitter stride. The board wrapper
still selects this default; the earlier Timing-R3 hardware
test package is not superseded by an unverified bitstream.

## Geometry, timing and data layout

WIDE_720=1 requires an external qualified nominal 27 MHz
pixel clock CLOCK_27 and CLOCK_27_LOCKED on atlas16_top.
Loss of lock holds shared system reset and pixel reset.
There is no generated PLL or verified new board SDC yet.
The board must generate, constrain and verify that clock and
the corresponding inverted HDMI forwarded clock before use.

| Parameter | Legacy | Wide |
|---|---:|---:|
| Pixel clock | 25 MHz | nominal 27 MHz |
| Active raster | 640×480 | 720×480 |
| Total line/frame | 800×525 | 858×525 |
| Horizontal front/sync/back | 16 / 96 / 48 | 16 / 62 / 60 |
| Vertical front/sync/back | 10 / 2 / 33 | 9 / 6 / 30 |
| RGB332 picture | 512×256 | 720×480 |
| RGB332 row | 256 words | 360 words |
| RGB332 frame | 65,536 words | 172,800 words |
| RGB332 frame bytes | 131,072 | 345,600 (337.5 KiB) |
| Fetch command quantum | 16 words | 32 words, line tail shortened |
| Sprite coordinates | 9-bit x / 8-bit y | 10-bit x / 9-bit y |

Wide color displays at x=0..719, y=0..479. Both Hack
Classic internal 1bpp and Hack+ external 1bpp retain
512×256, 32 words/row, LSB at left, centered with x=104
and y=112 in the wide active raster. No guest Hack
instruction or legacy framebuffer address change.

Wide color word address = base + y*360 + floor(x/2).
High byte = left pixel, low byte = right. The full range
must be checked against physical word address 0x3ffffff
before DMA; highest valid wide base is 0x3fd5d00.
32-word fetch commands must not cross row boundaries:
11×32 + 8 words per row. On 16-word quantum there are
22×16 + 8. Each 360-word buffer has a 9-bit row tag and
read/write index. Renderer uses a registered row base,
incrementing by 360 words at line end instead of a
per-pixel multiply. The system prefetcher and pixel
descriptor validate the row offset using shift/add.
Sprite tile geometry remains 16×16; clipping uses full
720×480 color coordinates, including right/bottom edges.

Wide frame commit occurs at h=0,v=480 (entry to vertical
blank), not at first visible pixel. The next 45 blank
lines allow actual frame descriptor, first scanlines
and sprite cache to arrive before x=0,y=0. Read lookahead
at h=857 of the prior raster line serves x=0 of the
next active row. The 1bpp image remains centered.
No display stall; missing background is black; correctly
tagged sprites may still overlay that pixel and the miss
diagnostic remains asserted.

Wide blitter bounds are 1..720 pixels, 1..480 rows,
360-word stride; COPY/FILL/transparent STAMP and last odd
word preservation unchanged. No per-operation stride
register added. Candidate software surfaces 0x10000 and
0x40000 (each 172,800 words) are mutually disjoint; wide
and legacy surface allocations are alternative profiles,
not simultaneous ownership. The reference graphics planner
takes explicit WIDE_720 geometry, defaults to LEGACY.

## Evidence and limitations

Run python3 Tools/test_atlas_ddr_load.py --wide. Actual
frame descriptor/line pool/scanout, 16-sprite compositor and
tile loader, 4 PCM voices, common burst arbiter and guarded
HPS DDR data plane against an independent native-line
latency model. Two saturated independent memory masters,
50 MHz system, ~27 MHz pixel. Four full frames: stressed
mono, idle-contender wide color at maximum valid address,
stressed wide color, stressed mono recovery. Test checks
every raster position, every logical image pixel, RGB,
HS/VS/DE, sprite tags/bytes/clipping, PCM sample and interval,
actual request/response word counts and both competitors.
Q16 explicit comparison under load is expected to fail
the miss-free requirement at this wider geometry; Q32 is
the selected candidate. The synthetic native read latency
of 4 + variable 0..6 cycles and periodic waitrequest are
not a measured physical HPS service bound.

Additional executable tests:
- Tools/test_wide_blitter.py, full 172,800-word fill at
  maximum valid DDR window, invalid one-past/oversize,
  odd-pixel preservation and 360-word copy pitch.
- Tools/test_atlas_ddr_top.py, actual core/guard wide and
  legacy CPU/bank/blitter transactions and drain.
- Tools/test_hack_rtl.py, actual wide top CPU video register
  commit/overflow/explicit absent backend, lock-loss reset,
  original Classic/legacy fixtures.
- Tools/test_atlas_graphics.py, both geometries and clipping.

Next hardware gates: actual Quartus 27 MHz PLL and lock,
board wrapper profile selection, updated HDMI ADV7513 timing
information and audio clock recovery/VIC checks, exact
pin/clock and CDC constraints, full PVT setup/hold audit,
then integrated physical DDR/HDMI/PCM stress. The existing
board QSF/SDC is only for the 25 MHz divider profile.
Do not program a wide FPGA image until those gates pass.
