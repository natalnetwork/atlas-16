# Atlas16 fixed-cell text mode (854×480 source, 720p60 output)

Text mode is a separate character plane, not a restriction on graphical
fonts. User prefers one system monospace font in text mode; graphics and
Writer may use proportional fonts, e.g. FreeSans Regular. Choose a real
Linux bitmap console font (Terminus 8×14, approximately 10.5 pt at 96dpi).
Font import strictly validates fixed cell and glyph advance, complete
Latin-1 coverage, bitmap rows and count; no proportional data allowed.
Original OFL source/license are pinned and shipped (see Software/fonts).

Grid: 106×34 = 3,604 cells. Logical source coordinates x=3..850 and
y=2..477; symmetric 3-pixel horizontal and 2-pixel vertical dark-blue CPC-inspired margins when published (black before publish/reset).
One 16-bit cell has character byte [7:0], foreground palette index
[11:8], background index [15:12]. All byte codes have deterministic
font lookup; control characters are interpreted by the terminal, not
by the renderer. The exact font contains its own row spacing and
retains descenders/accents. The OS may reserve a header line; the
hardware grid itself has no fixed banner. Default theme is yellow (palette 14, RGB332 FC) on dark blue (palette 1, RGB332 02, output RGB 0000AA); this is the nearest RGB332 blue level to the CPC blue, not a byte-identical CPC color reproduction.

Use two independent synchronous character-RAM banks (3,604 × 16 each)
and one 4,096 × 8 synchronous glyph ROM. Firmware supplies a complete
back-bank frame in exact sequential order, then commits. No pixel
read/write collision: publication toggles a bank ownership bit, held
until synchronized acknowledgment at the next frame boundary. The system cannot
write while commit is pending; only the bank not displayed can be
modified. Incomplete commit, out-of-order/extra operation or conflicting
commands are rejected without publishing partial content. A full new
stage can abort safely. Pixel reset and system reset share a board reset
assertion, releases independently synchronized; independent domain reset
without the shared board reset is not a supported operating mode.

Raster uses existing rational 854×480 -> 1,280×720 mapping. Text cell
column is (source_x-3)>>3; row index and within-glyph row are incremented
on a new logical source line (no divider or wide multiplication). Cell
RAM read → glyph ROM read → 16-color RGB332 palette; hsync/vsync/de delayed
with the data. Entire grid resides on FPGA block RAM, no DDR traffic for
text scanout. Two banks total 115,328 bits plus font 32,768 bits =
148,096 bits (18,512 bytes), excluding control. Final Quartus packing,
74.25-MHz clock, CDC/HDMI timing and integration with existing Hack+
profile need physical validation; no previous ROM/bitstream changes.

## Native software driver and candidate aperture

Experimental aperture 0x6080..0x6083 (CPU word addresses). The
full logic top optionally exports it with `TEXT854_MMIO=1`; the
canonical production map and issued board profiles are unchanged.
Default-off and Classic isolate all four addresses:

| Offset | Access | Meaning |
|---|---|---|
| 0 | WO | START=1, COMMIT=2, ABORT=3 |
| 1 | RO | bit0 stage ready, bit1 data ready, bit2 pending, bit3 reject |
| 2 | WO | next sequential 16-bit character/attribute cell |
| 3 | RO | number of accepted cells (0..3604) |

Unknown controls/forbidden writes latch rejection; accepted fresh START
clears it. Native text854.asm reserves shadow RAM10000..13603 and local
scratch 13604..13614. The opt-in console facade uses RAM13619 dirty and
13620..13622 for four-column directory paging; no overlap with ATX
workspace through RAM9667. The native driver handles CR/LF/backspace,
106-column wrap and bottom scroll by copying forward and clearing the
last row. Caller serializes shadow mutations with synchronous staging;
busy returns status1 without MMIO writes. The existing OS console
mailbox remains at RAM142..147, return PC152, only the opt-in text profile
uses this backend. Display publication is coalesced until shell ready.

The full functional ROM profile is selected by --text854 (implies API
and shell-run). Native DIR pages contain up to 112 names, four 26-column
fields, 28 rows; MORE resumes the validated directory cache. The
experimental functional browser device models explicit frame commit,
not real timing. The previous physical ROMs and legacy browser runtimes
are unmodified. The optional full logic top exposes SELECT, WRITE,
RST, OFFSET, WDATA and RDATA. RST is asserted when disabled, in
Classic, during system reset, CPU reset/halt or ROM loading.
The address must exactly match all 16 bits; WRITE is additionally
qualified by the existing non-bank CPU write strobe. The outgoing
offset/data are zero while unselected. The external text device
must share reset assertion and qualify release in its own pixel
domain. The logical full-top C-HPS fixture connects the actual
text MMIO and raster with a separate simulated 74.25 MHz clock,
and observes published text words read-only. This does not route
the new output to physical HDMI or imply board pin/PLL/bitstream
acceptance. Reproduce with `python3 Tools/test_ddr_full_host.py --native-text854`.
A separately named physical 854 Hack+ profile must qualify that
clock and output path.
