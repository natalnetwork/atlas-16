# Native graphical glyph primitive (M7c candidate)

A glyph is a rectangular 1-bit transparent mask over the existing RGB332
back framebuffer. Variable width 1..16 and height 1..16 allow narrow
and wide glyphs; the caller applies signed font bearing and independent
advance, so the 720p text-mode fixed-cell font is unchanged. A later
font importer can supply FreeSans Regular. No new hardware MMIO or
application SYS is assigned here. Do not include a new font without
verified license/source and bounds.

Trusted private RAM ABI, separate from exposed ATX queue:
- 14000 x, 14001 y: signed origin; 14002 width, 14003 height;
  14004 foreground RGB332; 14005 trusted caller return.
- 14006 result follows FILL: 0 complete/empty, 1 invalid mask/dims/color,
  2 unsupported/candidate/front/quarantine, 3 busy, 4 error, 5 timeout.
- 14007..14023 private mask/scan/run/return scratch.
- 14032..14047 up to sixteen mask rows, low bit is leftmost pixel.
  Bits beyond width in active rows must be zero; rows beyond height
  unused. All inputs and mask rows preserved. No arbitrary pointers.

Before issuing any span, validate color, geometry and all active rows.
Offscreen or empty glyph can complete without touching MMIO. On-screen
glyph requires verified native capability, non-front owned target and
no quarantine; reject busy before any writes. Coordinates cannot wrap:
reject wholly offscreen first; visible origins satisfy x>=-15,
y>=-15 and x<=853, y<=479. For each row, identify contiguous 1-bits
and call verified native FILL on each horizontal one-row run; FILL
clips spans, handles bank boundary and packed bytes, restores BANK_CTRL.
Transparent pixels remain unchanged; no front change or ready token
publication. Returned error aborts remaining spans; any partially painted
back must be discarded and never presented. CPU bank fault remains
fail-stop and requires host recovery.

Verification: independent pixel-to-word oracle for real assembled
guest instructions, variable width, bit15, all-zero/full masks,
negative/right/bottom clip, bank edge, packed-byte neighbors, validation
of all rows before drawing, reject front/Classic/quarantine/busy,
DMA fault/timeout, random masks. Actual full-native RTL with guarded
DDR and video reading a different front will follow. No physical
performance claim; span implementation favors clarity over optimal
text rendering (future masked blitter primitive if benchmarks demand it).

Actual host and native-core test evidence: 97 assembled instruction
cases with 1,758 exact words; real guarded RTL 14 cases + Classic,
153,314 checks, 104 writes, 23,535 video words. Optional locally
sourced FreeSans Regular: 17 + Classic, 253,165 checks, 178 writes,
42,975 video words. All exit zero; no physical timing claim.
[Importer](../Tools/atlas_graphics_font.py) validates actual font cmap,
bounds, metrics and 16 rows; local font source is not bundled.
