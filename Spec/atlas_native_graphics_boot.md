# Native graphics ownership bootstrap (candidate)

An explicit native graphics ROM must never infer framebuffer ownership
from zeroed CPU RAM. VGA configuration and source selector live across
CPU-only reset. GFX_NATIVE_INIT starts quarantined (13722=3, 13747=1,
13744=0), with global IRQ disabled and no ISR in service. Check native
capability and use bounded presentation polling:

1. Wait for prior source request idle; request TEXT and validate coherent
   acknowledged status (capability, not busy, not reject, applied text).
2. Wait for old blitter operation idle and old VGA commit idle. A prior
   completed failed operation is harmless; future full CLEAR removes
   stale back contents. No external framebuffer writes during init.
3. Set VGA mode RGB332, base zero (fixed reset/scratch surface), commit
   after idle, verify terminal status with no reject or invalid.
4. Clear VBlank pending and observe two distinct subsequent VBlank
   events, separated by W1C. Verify source selector still idle/text.
   Only then publish front=2 and quarantine=0.

The routine shares trusted return 13745 and result 13746 with PRESENT:
0 success, 2 unsupported/IRQ, 4 rejection, 5 timeout. A failure never
establishes ownership: graphics batches must fail closed. Do not call
with enabled interrupts or from an ISR. No clock, PLL or external RAM
access. A hardware reset is not substituted for a CPU-only reload.

## Verification plan
- Independent MMIO oracle executes assembled code: old A/B/reset,
  graphics/text, stalled old mode/VGA/blitter, serial ordering/readback,
  no surface writes, two separately acknowledged VBlank events; unsupported,
  IRQ/ISR, rejection, timeout and final text readback fail closed.
- Actual RTL warm reload fixture: present A, halt/reload/restart CPU
  without board reset; then init, assert text, base zero, no old A reads
  after the second event. Verify no writes to A/B by init.
- Future opt-in shell ROM only after isolated and complete native executor
  checks pass: call at boot before global IRQ setup, service successful
  graphics batch before RUN console publication; preserve API 1.0/Classic.

## Experimental shell linkage (host oracle first)

New build flag graphics_api=True / --graphics-api implies display720,
text854, API, shell RUN, but is never a default boot selection. Invoke
INIT before banner and ready publication (both Hack+ and Classic; latter
does no graphics MMIO). ABI version 0x0101 describes interpreter syntax;
CAP_GRAPHICS and dimensions report available only with verified native
ownership. If unavailable, dimensions are zero, drawing faults seven
and queue/console/return metadata are cleared. RUN status 46 / ATX GFX
is distinct from malformed executable (20).

Execute owned batch after successful interpreter return and before the
ordinary RUN stream/return path. The existing kernel installs only
Timer ISR at IRQ vector 2, touching private RAM21/22 and timer MMIO.
Instead of blocking all IRQs for multiple frames, permit PRESENT with
global enabled only if the mask is exactly 4 and vector 2 exactly the
trusted TIMER_ISR label. If global disabled, ordinary strict path.
Reject an active ISR or foreign mask/vector before any drawing.
Because VBlank is masked, the timer ISR cannot consume VBlank, and
its ACK bit4 is independent of VBlank bit8. The actual precise IRQ
entry/return must be verified end-to-end under native graphics load;
host instruction oracle alone does not prove concurrent IRQ timing.
