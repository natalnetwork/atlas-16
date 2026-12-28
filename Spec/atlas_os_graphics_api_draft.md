# AtlasOS native graphics services — draft M7a2/M7a3

Status: design for implementation. Neither the service IDs below nor a
desktop application are yet released. Existing API 1.0, ATX1/ATX2 and
the default ROM stay unchanged. Initial target: Hack+, fixed 720p
physical raster / 854×480 RGB332 logical source; Classic remains isolated.

## Why separate the driver and guest API?

The OS is the only owner of the video configuration, bank register and
blitter. Atlas BASIC, AtlasPython, Atlas C and Jack should all request
the same typed, clipped drawing operations, without knowing hardware
addresses or native host pointers. A Python host compiler is a compiler,
not the guest service implementation.

First exercise the trusted kernel driver with a real guest assembly
ROM and DDR model. Then add an interpreter staging queue and bindings.
Do not expose writable arbitrary framebuffer addresses to an ATX app.

## Kernel driver (first milestone)

Use the tested native geometry planner and surface A/B allocation
documented in [graphics geometry](atlas_graphics_v1.md). Initial front
is reset/scratch base 0. First desktop paint is complete into A while
B is unowned/invalid; after successful presentation, B is available for
the next complete frame. The same OS owns the draw and commit pipeline.

- Probe the experimental native profile and expected mode capability;
  the separately built native graphics-ROM is the only eligible
  profile. Never probe unsupported MMIO by writing it in Classic.
- Save/restore the complete BANK_CTRL selector, including write-protect.
  Bound each word address to the selected back surface. Odd-left pixels
  use CPU bank read/modify/write, retaining the high byte; 427-word
  pitch. Use a known-writable bank configuration only while owning it.
- Validate every argument before performing a copy or FILL. Handle signed
  x/y, unsigned width/height 0..32767 and raw RGB332 byte. Clip half-open
  intervals; detect overflow in widened calculations. A zero-area
  result is a successful no-op.
- Serialize all blitter commands: check idle, configure destination
  address low/high, width, height, color and FILL op, issue START, then
  require terminal busy=0/error=0. Never change the blitter registers
  during its operation. Timeout is a failure, not a successful transfer.
- Preserve the currently visible frame until the entire back frame
  is complete. Then write RGB332 layout plus back surface base and
  request VGA_COMMIT. Wait for bounded acknowledgement with
  busy/reject/invalid all zero. Only then may the OS record the new
  front. Do not recycle the old front until the existing frame-tag
  protocol proves old displayed rows fully retired; absent a hardware
  idle indication, use a conservative additional frame-boundary wait
  and verify it with the real prefetch model. Do not infer retirement
  from the commit ACK alone. MODE source selection
  is a separate acknowledgement; when showing a desktop for the first
  time, commit the completed surface before selecting GRAPHICS.
- VGA_STATUS reports configuration acknowledgement, not framebuffer
  correctness or a physical scanout deadline. A timed-out commit may
  still apply later. On uncertain ownership, suspend all surface
  writes/present and require a controlled recovery or reset; never
  re-use a potentially visible surface. Transfer errors invalidate
  the partially drawn back surface without publishing it.
- Before switching back to TEXT, finish all current display ownership
  operations and acknowledge MODE TEXT; the text bank remains intact.
  No change to the two existing text banks or ROM filesystem ABI.

Driver acceptance: actual Hack+ machine instructions operating on
real native core MMIO, actual bank/arbiter/guard/blitter and independent
word-address/byte neighbor oracle. Verify clipped empty, odd-left
CPU RMW, odd-right protection, last row, bank boundary, rejected geometry,
full-screen fill, both surfaces, failed or delayed commit, preserved
selector, no external write outside the allocated back and Classic
isolation. Test while actual video reads the old surface and other
masters use the shared bus. Timing measurements are model-dependent.

## Proposed application calls (after driver acceptance)

Candidate additive API 1.1, capability bit 1 (0x0002) for graphics.
An API build with these services will accept existing programs. Older
ROMs validate all reachable and unreachable opcodes/SYS operands; a
file containing an unknown new service fails to load on those ROMs.
Therefore capability queries alone cannot make new executables loadable
on API 1.0; the SDK should build separate compatible profiles.

| Proposed SYS operand | Name | Stack | Intended behavior |
|---:|---|---|---|
| 5 | GFX_WIDTH | → word | 854 in native graphics build |
| 6 | GFX_HEIGHT | → word | 480 in native graphics build |
| 7 | GFX_CLEAR | color → | start a complete back-frame command batch |
| 8 | GFX_FILL_RECT | x y w h color → | append clipped rectangle request |
| 9 | GFX_PRESENT | → | finish batch, mark deferred frame presentation |

These IDs are **proposed, not currently assigned in the executable
format**. A new opt-in ROM/SDK must explicitly enable and test them.
Initial staged queue has a fixed capacity (proposed 32 commands).
Require exactly one CLEAR first for a complete deterministic frame,
at most one PRESENT at the end, no further graphics commands
after PRESENT. The interpreter never launches drawing while decoding
or stepping ATX. All commands are bounded typed payloads with no
pointer, direct MMIO, system register, file or network side effects.
A bad argument or exhausted queue traps as a defined graphics error
in the new profile; do not alter existing print/return behavior.

Only successful HALT with exactly one return word and one complete
graphics batch authorizes the trusted OS to execute it. If the app
faults, discard the command queue, output and value, leaving the prior
display unchanged. If the backend fails before commit, invalidate
back without publishing it. On uncertain post-request acknowledgement,
freeze writes and report an error, since the selected front may have
changed. Do not promise physical scanout atomicity beyond the already
verified frame-commit boundary.

Candidate language mapping (not implemented yet):

| Operation | AtlasPython | Atlas BASIC | Atlas C | Jack |
|---|---|---|---|---|
| graphics width | atlasos.gfx_width() | GFXWIDTH() | atlasos_gfx_width() | AtlasOS.gfxWidth() |
| clear | atlasos.gfx_clear(c) | GFXCLEAR c | atlasos_gfx_clear(c) | AtlasOS.gfxClear(c) |
| rectangle | atlasos.fill_rect(x,y,w,h,c) | FILLRECT x,y,w,h,c | atlasos_fill_rect(x,y,w,h,c) | AtlasOS.fillRect(x,y,w,h,c) |
| deferred present | atlasos.present() | PRESENT | atlasos_present() | AtlasOS.present() |

Initially SDK and ROM operate on an OS-managed full-screen demo,
not arbitrary app windows. Later compositor should assign per-window
clipping and opaque handles, handle input/focus and publish dirty
regions; APIs must remain local and not route through host UI calls.

## Implemented test/reference slices (not a released OS graphics ROM)

The FILL driver is now actual guest assembly with independently checked
native DDR word effects, including full 854×480 fill and Classic isolation.
A CPU bank bus failure is fail-stop before retirement: software cannot
return an error or restore the selector after such a fault. Host recovery
must preserve the reservation and reset/drain in order. A blitter error
or timeout is a returned failure; do not present the partially painted
back surface. The present candidate has a tested instruction-level
preflight, VBlank acknowledgement and quarantine contract (full-core
retirement test remains separate until its result passes).

The explicit host reference API implements the proposed SYS 5..9
operand set only with api=True, graphics=True; API 1.0 remains byte-
compatible. Its immutable Result.graphics tuple is produced only
after a valid HALT with a sealed batch. The PC AtlasPython/Atlas BASIC
compilers expose the experimental --graphics-reference switch and
generate byte-identical programs, but the normal boot ROM rejects
these operands. C header/Jack mappings are target contracts.

The actual guest ATX stage is independently assembled by the test
harness, not selected by a released boot option. Its private RAM
13800..13959 contains up to 32 five-word records; 13960 count,
13961 sealed, 13962 next pointer, 13963 committed, 13964..13969
temporary arguments. 231 independent guest and CPU RTL cases pass.
Faults clear metadata and expose no queue/result. No MMIO is mapped
by this staging step. The trusted executor candidate consumes the
batch only if the interpreter succeeded, validates full first CLEAR,
chooses the non-front surface, invokes actual FILL and PRESENT,
and clears result/queue on returned driver error. It is verified in
the instruction model; full-core executor test and production
boot/loader integration still gates. Scratch 13762 trusted return,
13970..13973 executor loop/address temporaries.

Before exposing --graphics-api in a native boot ROM, implement a
trusted cold/reload initialization that restores known reset scanout
base zero and TEXT with frame acknowledgements and reader retirement.
A CPU-only ROM reload is not a board reset; never just assume A/B
front state is empty. Alternatively restrict initial boot to a verified
fresh HPS capability/board-reset sequence until the recovery routine
is complete. The OS caller must withhold console/result publication
until executor success; native test wrapper does this explicitly.

## Candidate native shell linkage (explicit opt-in only)

See [ownership bootstrap](atlas_native_graphics_boot.md). The isolated
native PRESENT core test passed (8,624,952 checks, 106,084 native reads,
1,639,680 video words, 8 VBlanks). The new candidate --graphics-api
build is deliberately not the normal boot ROM: init quarantines until
TEXT, prior blitter/commit idle, scratch base zero ACK and two post-ACK
VBlanks. Runtime capability reflects ownership; unavailability returns
zero dimensions and graphics error for drawing/present. The shell
uses error outcome 46 (ATX GFX), postpones print/return until the
executor completes, and allows the exact trusted timer ISR without
disabling global interrupts. MODE GRAPHICS rejects quarantine.

17 actual assembled init instruction-model cases and the opt-in
11,881-word ROM model (four unchanged baseline hashes, boot hooks,
A/B and error paths, query compatibility, MODE gating, timer
preflight) passed. Complete native AtlasFS/C/RTL/IRQ validation and
physical graphics timing are separate gates; the existence of an
explicit build option is not a hardware release.

The isolated actual language executor now passed full native RTL
(12,103,504 checks, exact 204,960+16 writes and actual modeled
pixels). Atlas C 0.1 crosscompiler now implements the target
intrinsics in its explicit reference profile; C, BASIC and Python
GFXDEMO emit exactly the same 35-instruction file. Jack binding,
actual boot/shell/IRQ and physical board still separate gates.
