# Hack+ frame-stable sprite DMA plan

Existing sprite_engine is a sketch with direct cross-clock raster and
unowned word handshakes; it is not wired to scanout. Preserve the 16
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
