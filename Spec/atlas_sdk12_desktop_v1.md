# SDK 0.12 desktop, shell history, boot configuration (functional preview)

This opt-in partition is a banked instruction-storage **emulator** preview.
The canonical flat SDK0.11 physical payload remains unchanged. No new
physical MMIO address, FPGA fit or SD partition mapping is approved.

## History and UI
Eight native command slots with 24 characters each, foreground shell
state, draft restoration and editing. Nonempty bounded accepted commands
are retained; empty or overflowing input is not. Arrow keys move through
native history and redraw cooperatively via the existing output path.
The host command field reads the native slots rather than maintaining a
different command database. The ring and history draft are reset at boot.

Desktop buttons use the same validated pointer press/release event as the
existing scene. Editor, Writer and Calc dispatch the verified RUNGUI
path after returning to text and ensuring a mounted image and loaded font.
Normal app close restores the desktop origin; error results return safely
to the text console. Files enters DIR; Terminal switches to text.

## Boot and fonts
The explicit emulator boot adapter supplies an opt-in marker (RAM14463,
0x5A5A), consumed once after the guest is ready, when the storage status
indicates a prepared image. The guest uses normal MOUNT and FONT ATLAS.FNT
commands and validation. No mount bypass or guest filesystem writes.
ATLAS.CONF supports DEFAULT_PARTITION=APPS12.IMG and AUTO_MOUNT=1/0.
An alternative local image must be explicitly selected in the browser;
no host path resolving, automatic file access, physical SD, or DDR
partition write is implied. Config changes are blocked while an app or
desktop is active. The packaged image is built from checked SDK0.11
resources, a revised Writer, and two additional verified AFN1 files.

Writer identity=2 alone may use FONT menu actions 3–5; stable input busy
state protects the paired document and frame while the identical font
loader validates resources. Sans=ATLAS.FNT, Mono=MONO.FNT, Serif=SERIF.FNT.
AFN1 size 4006 bytes, 14-pixel GNU FreeFont masks; selected font is a
session-wide GUI resource, not embedded rich-text formatting. On failure
the original font is retained, no automatic retry. WRITER.CONF is deferred.

## Rendering and capacity
Consecutive equal nonzero masks are combined vertically into a rectangular
blitter fill; zero masks skipped, clipping unchanged. Guest model:
52 samples, 53,434,279 vs 38,189,985 retired instructions (28.5% fewer;
1.40x). Repeated full glyph: 16 to 1 blit, 12,616 to 1,653 instructions.
Host model raster expands each logical row once; independent pixel check
of 4 x 921,600 pixels passed, observational 46.3 to 23.4 ms. This is not
physical timing. Graphics render uses a logical 854x480 scene scaled to
1280x720; text mode remains 106x34.

Partition: 24,495 common words (81 free), 5,589 + 3,847 overlay words
(6,948 free), 32 gates, 54 redirected sites. The declared two-page image
is validated with the original flat ROM reproduction. Do not boot this
image on the board: physical loader/top integration is still open.

## Verification
- Native functional CPU: eight history entries, wrap, editable recall,
  preserved draft, empty exclusion, actual desktop clicks and app return.
- Default boot + actual AFN1 payload verification for three font choices;
  preserved source, caret, paired state and immutable disk.
- 22,313,112 native BASIC/ATX3 checks by retired model instructions,
  18,957,880 editor cycles, 17,848,883 sample app cycles; all passed.
- Real Chromium: default mount and font, AUTO_MOUNT=0, native and host
  history, actual click launch, font switching, download PDF and no
  external request or JavaScript errors.
- 115-member SDK archive verified byte-by-byte against inputs.
