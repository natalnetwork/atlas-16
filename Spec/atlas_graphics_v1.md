# Atlas Graphics Library M7a — bounded 8bpp fill contract

## Scope

Atlas Desktop will use a 512 × 256 indexed RGB332 framebuffer on
Hack+. Existing monochrome console remains in external words
0..8191 and the Classic profile remains unchanged. This first
reference contract reserves two **candidate software-owned** surfaces
in an opt-in graphics profile, base word addresses 0x10000 and
0x20000, each exactly 65536 words / 128 KiB. No new hardware MMIO
or physical DDR access is introduced. Later native drawing code
must own the back surface before drawing and must only present
it after all drawing transfers complete and a frame-boundary
commit acknowledges. Do not mix arbitrary user memory with GUI
surfaces. The independent Python planner is not the final GUI or a
timing model.

## Primitive

Rectangle coordinates x, y are signed 16-bit integers. Width and
height are unsigned nonnegative 0..32767. The rectangle is
half-open [x,x+width) × [y,y+height). Clip to the display and an
optional second half-open clipping rectangle (same range). Empty
results are successful no-ops; invalid dimensions/coordinates,
foreign surfaces or color >255 fail before generating any writes.
Compute endpoints in a widened domain, never wrapped 16-bit.
The guest can implement this by saturating to screen boundaries
before adding. Color values are bytes, not RGB888 triples.

## Packed words and hardware plan

Each external word has high byte = even/left pixel, low byte =
odd/right pixel; 256 words per row. RGB332 red = bits 7:5, green
4:2, blue 1:0, no alpha. A color is a raw RGB332 byte. A pixel at
(x,y) resolves to base+y*256+x//2, bank=word>>12,
window=0x7000+(word&0xfff).

Existing hardware blitter FILL accepts even starting x (word
alignment), width 1..512, height 1..256, odd trailing pixel
preserves the right neighbor. For odd x, explicitly plan a
single left-edge low-byte CPU read/modify/write per row, retaining
high byte, then one FILL for the remaining even-start rectangle
(if nonempty). Right-edge odd-width protection is supplied by
the actual blitter. CPU edge and DMA phases are serialized;
no unknown overlapping writers. Both stages are confined to the
clipped target surface, untouched neighbors and monochrome
buffer preserved. No claim of atomic rollback if backend fails.

## Native integration stages

M7a1: independent geometry/packing planner and differential
pixel oracle; exact addresses, bank crossing, high/low edge,
empty and invalid input tests. M7a2: native guest bounded
graphics primitives against real RTL, preserving bank state
and honoring MMIO busy/error/timeout; no graphics MMIO in
Classic mode. M7a3: draw to nonactive surface then present via
frame-boundary commit; verify exact pixels under simulated bus
load before physical release. M7b: window drawing, dirty regions
and event handling; M7c: widgets, focus, access by guest programs
through explicit safe operations rather than direct MMIO.

## M7a-NATIVE854 geometry and surface ownership

The old geometry remains available in legacy/WIDE profiles. The native
720p profile is now a distinct 854×480 *logical* RGB332 pixel surface
with 427 words per row, 204,960 words (409,920 bytes) per surface.
The candidate double-buffer allocation is exclusive to the future
native desktop software profile, separate from both legacy allocations
and the reset scanout:

| Owner | Inclusive logical word range | Size |
|---|---|---:|
| Reset scanout/scratch | 0x00000..0x3209f | 204,960 words |
| Native surface A | 0x40000..0x7209f | 204,960 words |
| Native surface B | 0x80000..0xb209f | 204,960 words |

The gaps are not automatically allocatable; sprite tile experiments
have used 0x100000 and later. All bases are 4096-word aligned, so
the first bank window of each lies exactly at 0x7000. Neither native
surface overlaps the reset scanout, which continues to fetch even
when text is selected. This is **logical guest allocation only**; it
does not establish any physical HPS memory reservation.

The reference planner now implements and independently compares
NATIVE_854, preserving both older profiles. Final pixel (853,479)
is the low byte of base+204959; row 9, x=505 is the low byte of
base+4095 (last word of bank), x=506 is the high byte of base+4096
(next bank, aperture 0x7000). The odd-left CPU edge and DMA FILL
must each step 427 words per row. For 16-bit code, clip first in a
widened or saturating calculation, then advance row pointer using
a carry into the high word. The blitter handles odd final width
without corrupting the next pixel; the odd first x requires the
serialized CPU read/modify/write of the low byte.

Next hardware-backed driver contract is described separately in
[AtlasOS native graphics API draft](atlas_os_graphics_api_draft.md).
No new guest API service is implemented by this planner.

### M7a2a — bounded native guest clip/address helper

[graphics_native_clip.asm](../Software/os/graphics_native_clip.asm)
implements the first *pure* trusted graphics helper as real Hack
assembly, not a Python-only planner. It has not yet been linked into
the public AtlasOS boot ROM or exposed through SYS.

| RAM word | Meaning |
|---:|---|
| 13700..13704 | x, y (signed 16-bit), w, h (0..32767), RGB332 (0..255), read only |
| 13705 | trusted caller return PC |
| 13706 | status: 0 visible, 1 clipped empty, 2 invalid |
| 13707..13710 | clipped x, y, width, height |
| 13711 | relative 4096-word bank (add surface A=64 or B=128) |
| 13712 | relative word within bank 0..4095 |
| 13713 | low-byte flag (x odd) |
| 13714 | reserved scratch |

Nonempty rectangles compute offset = y×427 + floor(x/2). Invalid
and empty rectangles zero all outputs before return. Positive x/y
are clipped using available space = limit − origin before comparing
extent (no overflowing addition); negative origin + positive extent
fits signed 16 bits, so calculate visible extent then clamp. Nine
fixed y bit tests add constant contributions 427×2^k in split
bank/in-bank form, carrying at 4096; nine x-bit tests form floor(x/2)
without an instruction-set extension. A final carry handles the
bank boundary. No read/write outside private scratch, no allocator,
no graphics MMIO and no direct memory authority.

The earlier repeated-add implementation took up to 13,103 retired
instructions on the independent cases and failed a 500-instruction
budget. The current unrolled shift-add path is acyclic and, including
the test wrapper, occupies 445 ROM words; 279 independent signed/
unsigned, boundary and random cases took at most 333 instructions
in the Hack reference and actual single-cycle CPU RTL. 7,112 RTL
assertions passed including complete input preservation, output tuple
and write bounds. This is not a measured full-system GPU throughput.
Next step use the helper to implement bank-safe RMW/FILL and guarded
frame ownership in an opt-in trusted test ROM.
