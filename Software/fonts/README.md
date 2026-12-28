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
FreeSans Regular is an initial preferred proportional GUI typeface,
not an imported or rasterized graphics-mode font at this milestone.
