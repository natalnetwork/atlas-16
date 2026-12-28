# M5-APP3d — opt-in ROM-resident GUI app presentation

This candidate adds shared trusted GUI drawing and a dual-mode shell
lifecycle. It does not change Hack+ RTL, the default ROM profile,
the physical board, or the ATX3 application bytecode contract.
A complete 31,468-word compact ROM links with desktop, cursor, monitor
and sound-test routines. Only 1,300 ROM words remain; compiler/IDE
expansion needs an explicit ROM/RAM budget.

## AFN1 local font resource

Generate `ATLAS.FNT` using `Tools/atlas_atx3_gui_font.py` from a
licensed local font supported by the 14-pixel mask importer. No
binary font is fetched or committed by this source change. Tests use
FreeSans Regular and Liberation Mono Bold. All widgets, hit testing,
caret layout and event dispatch remain ROM code; glyph masks are data.

Exactly 4,006 bytes, little-endian 16-bit words:

| Word | Meaning |
|---|---|
| 0–1 | ASCII AFN1, words 0x4641 and 0x314e |
| 2 | version 1 |
| 3 | first codepoint 32 |
| 4 | 95 glyph records |
| 5 | 21 words per glyph |
| 6 | ascent 1..16 |
| 7 | line height ascent..32 |
| 8 onward | records for ASCII 32..126 in ascending order |

Record words 0/1 are width/height 1..16; 2/3 are signed left/top
bearing -16..16; 4 is advance 1..32; 5..20 are sixteen mask rows
(bit 0 left). Bits beyond width and rows beyond height must be zero.
A complete file fits the 4,096-byte verified AtlasFS read area.
Validate all fields before bank access. Copy and read back 2,003
words into inactive font bank 213/214, restore original bank selector,
then commit active selector and metrics. Corrupt file or failed copy
leaves prior active font unchanged. Unverified restoration is status 3
and quarantines the shell. No active-bank writes.

| Local word | Usage |
|---|---|
| 3000/3001 | ready marker 1 / bank selector A=0 B=1 |
| 3002/3003 | loader return PC / status (1 loaded,2 failure,3 uncertain) |
| 3004..3018 | loader private scratch |
| 3020..3026 | glyph return/status, ASCII, pen X, baseline Y, RGB332, advance |
| 3027..3033 | glyph private scratch, mode metrics-only or draw |
| 3034/3035 | committed ascent / line height |
| 3040/3041 | GUI draw return PC / status (0 complete,1 busy,2 fault,3 unavailable) |
| 3042..3095 | serialized GUI record/layout scratch |
| 3100..3102 | GUI mode wait purpose/limit and hit-test fault |

External word banks 213/214 at 0xD5000..0xD6FFF are reserved font
A/B in this candidate; banks 208..212 remain app/state/frame/backup.
No arbitrary bank pointers from applications. Font data reads are
protected, native glyph driver gets a copied record, original bank
selector is checked before invoking existing FILL/GLYPH.

## GUI layout and transactional drawing

Validate committed mode, record count / used payload and view flag,
all geometry and contiguous payload, printable ASCII, caret bounds,
and unique button actions. No drawing before complete validation.
An active frame is read WP. Draw paper background on a non-front
surface A or B via existing native FILL and GLYPH, then set the
existing ready token only after success and bank restore. The caller
uses GFX_NATIVE_PRESENT, with trusted timer IRQ preflight and frame
acknowledgment. Old front remains unchanged on draw failure.

Native widget layout: RGB332 854x480 logical screen, paper 0xDB,
edges 0x24, chrome 0xB6, ink 0x00, highlights 0xFF, caret 0x16.
Labels use proportional glyph advances and screen clipping; buttons
use shared filled rectangle/highlights and centered text; the renderer
omits any glyph not wholly inside the button interior (rather than
allowing ink outside). The text viewport overlays labels/buttons,
uses fixed cells 16 x max(17,font line height), wraps before the next
character, scrolls to the caret, and clips whole glyphs to its interior.
This is the deterministic native candidate visual, not an assertion
that browser Canvas host-font layout is pixel-identical. All frame
logic uses checked coordinates, no user-controlled address or raw MMIO.

## Shell commands and input

- MOUNT then FONT ATLAS.FNT: checked AtlasFS lookup/read and AFN1
  native validation/copy. FONT LOADED or FONT ERROR; old font remains
  on failure. No resource write to disk.
- RUN EDIT.ATX launches TEXT; RUNGUI EDIT.ATX launches GUI.
  RUNGUI requires a loaded font and a GUI-capable ATX3 executable.
  RUN retains legacy ATX1/2 behavior. GUI-only apps cannot start TEXT.
- F1 switches when executable has BOTH and font loaded, via ordinary
  MODE event. State/frame selector changes only on successful native
  event. Single-mode apps ignore F1.
- GUI pointer uses the coherent HPS mouse helper and per-frame
  rearm. Dynamic hit-test uses WP committed frame: half-open bounds,
  last matching button wins, view overlays buttons; held reconnect,
  drag or sequence gap cancels. Application receives ACTION only
  after release on the same target. Shared sprite-zero cursor.
- ESC closes. GUI-to-TEXT uses acknowledged source change first,
  then restores original saved shell transcript and response. Busy
  renderer retries; unknown bank ownership or transition timeout
  quarantines instead of allowing input into an unseen shell.

## Evidence and limits

Independent actual Hack tests verify both fonts, each glyph and
metrics; malformed records, copy/select failures, bank preservation.
Native GUI raster test takes real native interpreter copied frames
and compares all 204,960 RGB332 words against independent layout,
with bounds, overlap, caret, malformed records/duplicate IDs, busy
or failed draw. Integrated shell test executes linked guest ROM,
both frontends, cursor, real pointer state machine, F1, ESC, font
failure and exact buffers. Offline browser runs this same linked ROM
over functional hardware devices, with real MOUNT/FONT sector reads,
clicks, arrow/delete, F1 and legacy RUN; not a Canvas-only app demo.

No physical FPGA acceptance; combined APP TEXT full top RTL is a
separate test. The browser has no DDR timing, audio waveform,
Ethernet, or writeable filesystem. GUI full-screen repaints are a
first functional candidate: incremental/damage redraw, latency
measurement on board, native IDE syntax/indent and file writeback,
on-target BASIC interpreter/compiler remain separate work.
