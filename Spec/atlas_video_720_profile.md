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

## M3w2 — separate Cyclone V fit-only profile

The experimental board selection is now explicit:
`Hardware/hps_ddr_board/atlas_hps_wide_fit.qpf/.qsf/.sdc`.
The original 25 MHz project files are byte-for-byte unchanged.
The new QSF selects WIDE_720=1, both physical audio profiles off,
same 52 FPGA pin and 304 HPS electrical assignments, existing protected
Qsys system plus **real** separately generated `pll/atlas_pixel_pll.qip`.
See [fit-only instructions](../Hardware/hps_ddr_board/START-WIDE-FIT.txt).
There is deliberately no generated vendor PLL in the source repository.
The only PLL simulation fixture stays under Hardware/sim and out of
every physical package.

The board clock receives 50 MHz reference, requests one 27.000 MHz
output (0 degree, 50% duty) and uses its true LOCKED output. A four-edge
qualification chain captures even a brief loss of lock (subject to
physical minimum pulse width), followed by two ordinary system-clock
synchronizer stages. This prevents asynchronous changes to host
admission. After a fault, the HPS control revokes the capability,
keeps the owner/reservation through both actual guard and client-bridge
drain, clears staged authorization, and holds the guest even after
relock. An accepted write may complete; no rollback or release of Linux
memory is implied. Fresh stage/ARM/START needed after recovery. Legacy
diagnostic and legacy full profile use a constant ready=1. LED3 now also
flags unqualified pixel clock in the wide profile.

The video-only ADV7513 init explicitly disables audio/NCTS first,
sets RGB 4:3 AVI information (0x56=0x18), chooses 4:3 input (0x17=0x00)
and automatic VIC/pixel repetition (0x3B=0x00); desired detected VIC=2.
The HDMI output uses the existing inverted forwarding phase. 720×480
samples are not square pixels if displayed 4:3. No 27 MHz physical
VIC/PLL/EDID/readback, HDMI-audio N/CTS or receiver acceptance is claimed.
The wide AV profile is not supported by this fit project.

The SDC derives actual PLL clocks with `derive_pll_clocks`,
requires a unique wide-pixel PLL clock and target, tests period
37.037 ns, waveform 0 degrees/50%, and derives the inverted forwarded
clock from that actual target. It checks all 27 HDMI data/control pins,
uses the existing provisional 3.8/-3.3 ns I/O envelope, and adds
clock uncertainty. No broad timing exceptions. If Quartus cannot
resolve the exact fitted PLL node, report clocks and fix the binding;
do not ignore the constraint or create an unrelated ideal 27 MHz
clock. Full cross-domain paths, placement and recovery/removal need
separate post-fit review. 50 and 27 MHz have very close relative edges,
so blindly applying the old 10 ns half-cycle budget is invalid.

Primary sources (parameter conventions and HDMI register meanings):
- [Altera PLL IP user guide: output clocks](https://docs.altera.com/r/docs/683359/17.0/altera-phase-locked-loop-altera-pll-ip-core-user-guide/output-clocks)
- [Altera PLL IP ports](https://docs.altera.com/r/docs/683359/17.0/altera-phase-locked-loop-altera-pll-ip-core-user-guide/ports)
- [Quartus Standard timing analyzer: deriving PLL clocks](https://docs.altera.com/r/docs/683068/18.1/quartus-prime-standard-edition-user-guide-timing-analyzer/deriving-pll-clocks)
- [ADV7513 Programming Guide Rev B](https://www.analog.com/media/en/technical-documentation/user-guides/adv7513_programming_guide.pdf), §§4.3.3–4.3.4, 4.3.8.1 and main register map.

Reproduction: `Tools/test_hps_ddr_board.py ACTUAL_QSYS_V` checks
the exact previous generated 99-port interface and all three board
elaborations, new qualification and revoke (actual guard/backend/client
bridge, 48 checks, three ARM pulses, one native write through lock loss).
`Tools/test_video_diag.py` tests video-only legacy/wide and old AV I2C
transactions; `Tools/test_wide_board_project.py` checks 9 Tcl selection
cases, not TimeQuest itself; `Tools/test_hps_wide_fit_audit.py` tests
nine synthetic report archives. `Tools/audit_hps_ddr_fit.py --wide ZIP`
can review actual reported 27 MHz clock rates, pins and timing margins.
It does not authorize programming or DDR access.

Build the private portable source package with
`Tools/package_hps_full_board.py VERIFIED_QSYS_DIR NEW_PACKAGE.zip --wide`.
Vendor PLL generation, true Quartus fitting, PVT report review and
physical testing are outstanding. Original R3 timing report remains
a separate gate.
