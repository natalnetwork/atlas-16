# Atlas text-mode fonts

Text mode uses **Atlas Text 8x14**, a fixed-cell monochrome bitmap
ROM derived from Terminus Font 4.48, ter-u14n.bdf, regular weight.
The original BDF is included unchanged under its OFL license. The
ROM is a format conversion / subset with a distinct name, not a
new design sold under the reserved Terminus Font name. The OFL
applies to the font and converted glyph data; see Terminus-OFL.txt.

- Source: https://sources.debian.org/src/xfonts-terminus/4.48-3.1/ter-u14n.bdf/
- Original license: https://sources.debian.org/src/xfonts-terminus/4.48-3.1/OFL.TXT/
- Project: https://terminus-font.sourceforge.net/
- BDF SHA256: 49119df3ecdaf39d99e9d05d2aaeaed574bd327c90a61d1981af0685d83bab8f
- Original OFL SHA256 (CRLF): 42645a139f2bfcc14632cf09cc158054f026fee153b94f00c6dc87f9c4f8d9ce
- Repository license (LF normalized only) SHA256: 13b19325e2960f4aa1ccb3b75abccf363990cfeaeb18b822764950dbd12e0726
- Fixed cell: 8×14 pixels, ascent 12, descent 2, normally 10-pixel capital glyphs.
- 14 pixels correspond to 10.5 points at 96 dpi; BDF originally specifies 14 pt at 72 dpi. No arbitrary resampling or cropped descenders.
- 191 printable ISO-8859-1 glyphs (ASCII 32–126, Latin-1 160–255), exact code slots; NUL blank; undefined/control slots use question mark.
- Each glyph is padded to 16 row bytes (rows 14 and 15 zero), MSB-left; ROM is 4096 bytes; packed SHA256 9205f006fcb2657dc5890ab64ecc36eab3ad6cf07cc649403388c4a1c1501c90.

Reproduce the ROM exactly (no external tool dependencies):

    python3 Tools/atlas_text_font.py Software/fonts/terminus-4.48-u14n.bdf Hardware/experimental/atlas_text8x14.hex --check

Only the text-mode system font accepts strict fixed cells. Graphics
mode and Writer can use proportional or monospaced fonts separately;
FreeSans Regular is the preferred proportional GUI typeface.
The native renderer now supports locally generated variable-width
glyph masks; the font bytes are not bundled in the repository.

## Atlas Native Bold 12×21 (direct 720p experimental text)
- User selected native C preview, Liberation Mono Bold style.
- Original unmodified Liberation Mono Bold 2.1.5 font under SIL OFL
  1.1 (embedded copyright Google 2010/Red Hat 2012); included under
  `liberation-mono-2.1.5-bold.ttf` and corresponding
  `Liberation-OFL.txt`. Source project https://github.com/liberationfonts/liberation-fonts.
- Original font SHA256:
  ddce09ee3483b2d5faf61f0baba8592e76e0ac6dd4ab36683e5334c288bf5eef.
- Derived 1-bit font has distinct name **Atlas Native Bold**; original
  origin acknowledged without using a reserved name for the derivative.
  OFL applies to derivative glyph data as well as original font.
- Exact approved C raster: Pillow 13.0.0, FreeType 2.14.3, size 18 px,
  baseline anchor ls at (1,16) inside 12×21 native cell. Threshold
  >=128, MSB-left, no resample, all printable ASCII and Latin-1 glyphs
  checked for bounding-box fit. NUL blank; undefined controls use '?'.
- 256 glyph slots × 32 rows, each 12 bits. Last 11 rows zero; 8,192
  hex rows, SHA256 3745ca54293576992607ff5a4a4f8e80ec516d8c7054e2a0c50af0d77589d4c7.
- Rebuild with `python3 Tools/build_atlas_native_font.py
  Software/fonts/liberation-mono-2.1.5-bold.ttf native.hex` (new path).
  Exact reading/rendering is verified by `Tools/test_atlas_native_font.py`.
  Prior accepted 8×14 Terminus profile unchanged; this is a separate
  native 720p candidate, not an update to a physical FPGA automatically.

## Graphical proportional font import

The separate graphical mask importer accepts a local properly licensed
TTF/OTF, preserves bearings and pen advance, and verifies every glyph
fits a 16×16-or-smaller transparent mask. The text-mode fixed-cell
ROM is unchanged. Verified FreeSans Regular at 14 logical px: 191
printable ASCII/Latin-1 glyphs, 4,277 independently compared foreground
pixels, W advance 13 versus i advance 3; descenders are retained.

- Source: [Debian GNU FreeFont package 20120503-10](https://packages.debian.org/bookworm/fonts-freefont-ttf).
- Original package: [fonts-freefont-ttf download](https://packages.debian.org/bookworm/all/fonts-freefont-ttf/download),
  SHA256 4ca1c21ebc479198a3a5879d236c8317d6f7b2f1c403f7890e24c02eead05615,
  matched the published Debian download checksum.
- Original FreeSans.ttf SHA256 0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb.
- Font copyright GNU FreeFont contributors 2002–2012; the package
  identifies GPL-3-or-later with special font exception. Font software
  and converted masks are not copied into the MIT repository. Generate
  from a locally installed copy under its own license. The desktop
  screenshot is a rendered image, not a distributed font file.
- Generator: `python3 Tools/atlas_graphics_font.py /path/to/FreeSans.ttf atlas-gfx-font.json`.
  The optional desktop builder likewise accepts a local font path;
  neither tool downloads a font. Verified Pillow 13.0.0, FreeType
  2.14.3, fontTools 4.61.1, BASIC layout, threshold 128.
