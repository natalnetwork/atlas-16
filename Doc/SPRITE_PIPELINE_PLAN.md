# Hack+ frame-stable sprite DMA plan

The original sprite_engine was a sketch with direct cross-clock raster and
unowned word handshakes; it was not wired to scanout. Preserve the 16
descriptors at 0x6100 + 8*n, 16x16 8bpp tiles (128 words, high byte
first), leftmost top-left image-relative (512×256), flip X/Y, color
key, sprite 0 highest eligible priority. Flags[3] behind background:
a behind sprite is visible only where background color index is zero;
foreground lower-priority sprites may still be visible if a higher
behind sprite is obscured. Classic and monochrome mode do not overlay
sprites (Hack+ 8bpp only). Invalid full tile address range is rejected
without issuing wrapped reads. Off-image clipping instead of coordinate
wrap; stale/missing sprite is transparent, never stale pixel.

Use full frame-stable tile cache, not fragile H-blank single-word DMA.
16 tiles ×128 words = 2048 words per active frame; 16×16 pixels ×16
sprites = 4096 bytes per bank. At frame descriptor, atomically snapshot
all attributes. During top blank fetch selected tiles with bounded Q16
bursts via independent DMA master; publish only completely populated,
tagged frame snapshots to pixel domain. A new frame/reset may cancel
unpublished fill; held bus offers remain stable, accepted burst drains
before reuse. Pixel side accepts only current frame, releases its old
bank at boundary; system cannot modify pixel-owned tile bank before
acknowledgment. No direct multibit raster/descriptor CDC. Read from
pixel-domain cache, compare tag to exact frame/pixel before blending.
Read/cache implementation may need parallel distributed/MLAB RAM or
per-sprite ports: verify actual Cyclone V resources and 25 MHz timing.
Cache full-frame transfer deadline and shared VGA/PCM contention measured
with actual controller command model, not guessed. CPU writes during a
frame affect next frame only. First step independent combinatorial
coordinate/priority compositor, followed by snapshot/fetch/cache/CDC,
then physical implementation after fit/timing.

## M3f2 loader boundary

Independent system-clock `atlas_sprite_tile_loader` snapshots
frame ID, flags, X/Y, transparency and all 27-bit tile bases at
frame handshake with cache stage_ready. It emits stage_start and
stage writes (sprite index, 7-bit tile word index, raw 16-bit word)
into a reserved staging bank; no cache read/CDC yet. Active valid
tiles require whole 128-word range <=0x3FFFFFF; exactly 8 Q16 read
commands and 128 beats per tile. Fully received tiles marked valid;
invalid base/explicit terminal backend error marks tile error and
remains transparent; no partial tile may be valid. When all
processed, stable publish_valid and descriptor/present/error/tag
held until publish_ready (stage_commit). During busy, a different
frame ID offered triggers cancellation of unpublished fill:
unaccepted offered burst stable until accept, accepted responses
drained to real Last, no stale writes, then stage_abort and newest
frame may start. Malformed transport framing fail-stop sticky until
shared reset, drain to terminal framing. No pixel-side bank ownership
is implied until M3f3.

## M3f3 — dual-bank cache and lookahead pipeline

Implemented `atlas_sprite_cache.sv`: system reserves a free bank,
writes only in that reservation; commit snapshots descriptor and
toggles request, abort releases unpublished bank. 2-flop request/
ack sync in opposite domains; immutable metadata until ack; pixel
selects first matching publication, holds its bank to frame boundary
and returns duplicates/stale banks. Shared board/mode reset invalidates
both domains independently. One synchronous 128x16 dual-clock RAM
per sprite per bank (32 inferred M10K target blocks; actual fitting
unknown). Write outside reservation or conflicting stage operations
sticky fail-stop. Pixel read tags include exact next raster coordinate/
frame, rendered only after one pixel lookahead. `atlas_sprite_pipeline`
owns CPU descriptors, frame mailbox, loader, cache and compositor.
Descriptor snapshot changes next frame, not live current. Each color
frame top blank has 112 lines to fetch tiles; cache missing at image
origin flags deadline miss. Tile-error mask sticky in system; no
cross-domain raw error OR used for control. Logical independent
cache ownership/2 full raster tests passed; physical CDC/placement/
RAM packing and actual shared bus deadlines still require test.

## M3f4 — actual top and five-master integration

The Hack+ top now instantiates `atlas_sprite_pipeline` in place of
legacy `sprite_engine`; read-only Q16 sprite DMA is master 4 alongside
CPU bank, blitter, video and PCM. The renderer exports background
opacity from tagged background only, without a feedback path from
the composed sprite. A correctly tagged sprite can overlay a missing
background while the independent underflow remains asserted. Classic
and 1bpp cannot generate sprite overlays. All six write-only descriptor
registers retain addresses and semantics. HPS-loaded real Hack code
configures a sprite and color commit in actual XSD PHY fixture,
reads/publishes 128 words, and checks first visible HDMI RGB against
independent XSD data. Shared mode reset clears sprite cache. Separately,
full 50/25MHz four-frame XSD command fixture with 16 sprite tiles, four
PCM voices and two saturated contenders: 524288 pixel checks, 4112
visible sprite pixels, all 12860 audio samples and zero missed pixels;
fully stressed color frame serves 13765/13764 competitor responses.
Both SDRAM chips refresh, max modeled gap 267 clocks. This is logical
command-level proof, not actual FPGA placement/CDC/board timing.
