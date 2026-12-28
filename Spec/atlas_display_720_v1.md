# Experimental display-source ABI (MODE), fixed 720p timing

## Purpose
AtlasOS needs selectable text and graphics without reprogramming the
FPGA or dropping HDMI sync. This is separate from the classic Hack/Hack+
reset switch, and from the existing 0x6001..0x6007 graphics-layout
configuration. Keep the qualified 854×480-to-720p fallback project
unchanged. Native text uses 106×34 cells of 12×21 physical pixels;
graphics aims at 854×480 RGB332 scaled into the same 1280×720 signal.
No physical new profile is released by this specification.

## Approach
A single clocked raster (1650×750 total, 1280×720 active) is the
timing authority; both native and graphics renderers start from the
same coordinated reset at vertical blank. Native text has two additional
pipeline stages relative to the graphics renderer. Align RGB with two
graphics registers and always use text-plane HS/VS/DE; mask RGB in
blanking. Source is a single-bit level transferred through two
synchronizer stages, frozen until the ack comes back. Apply only at the
start of vertical blank. No PLL reconfiguration or asynchronous clock mux.
The mode change does not erase either source or authorize framebuffer
access. The real 854 DDR pipeline now has an opt-in common display wrapper;
the native top binds that same read-only master to the existing shared
arbiter and protected HPS-DDR interface. All raster/DDR results below
are behavioral RTL simulations, not physical DDR or HDMI timing.
The earlier constant graphics fixture was only a staged diagnostic.

## Experimental CPU word addresses (opt-in Hack+)
These addresses are outside the canonical production map, just after the
existing optional 0x6080..0x6083 text aperture. The default profile and
Classic keep them inert. The independent opt-in decoder uses
`atlas16_top.DISPLAY720_MMIO=1`; when not connected, do not enable it.
The integrated `NATIVE_720P=1` core enables both mode and text
apertures internally, using a separate external qualified
`CLOCK_720P` and `CLOCK_720P_LOCKED`. The old 25/27 MHz profiles
remain default and independently usable.

| Address | Name | Access | Fields / reset |
|---|---|---|---|
| 0x6084 | DISPLAY_MODE | W | 0 native text, 1 graphics; all other 16-bit values rejected; read 0 |
| 0x6085 | DISPLAY_STATUS | R | bit15 capability (1 in this implementation); bit2 acknowledged graphics mode; bit1 sticky rejection; bit0 busy; other bits zero; reset 0x8000 after reset release |

Writes to read-only status are inert. Invalid / while-busy mode commands
set reject without replacing the pending request; a valid idle command
clears reject. A same-mode command is idempotent. Ack means source change
at the frame boundary, not a graphics underflow, electrical or DDR PASS.
Board-domain reset cancels outstanding selection and returns to text.
A CPU-only loader/halt/reset is different: gate guest MMIO, abort only
an unfinished text fill, drain already accepted frame publication and
video requests, and request text at the next safe boundary. Do not
reset the physical raster mid-frame. A future board fit must explicitly constrain and
review the first synchronizer stages and forwarded clock.

## Native shell
Build opt-in: `python3 Tools/build_atlas_os_boot.py out --display720`
(implies --text854, --api and --shell-run). Existing ROM profiles unchanged.

* `MODE` reports current acknowledged mode, or BUSY/UNSUPPORTED.
* `MODE TEXT` and `MODE GRAPHICS` are case-insensitive exact commands.
  They check the capability and pending state before one write, then wait
  cooperatively in shell state 10 for matching readback; return MODE ERROR,
  MODE UNSUPPORTED or MODE TIMEOUT rather than claiming success.
* Unknown names are rejected by the ordinary shell.
* A timeout does not cancel a possibly in-flight hardware transition;
  query MODE again before retrying. Native prompt output continues in
  the hidden text bank during graphics; typing MODE TEXT restores it.
  The future desktop will offer a visible return-to-shell action.
* No API for C, BASIC, AtlasPython or Jack is claimed here yet. Their
  future display service must share the same driver/ABI and not duplicate
  direct register handling.

Private guest RAM 13623 desired source, 13624 bounded foreground poll
counter (32767 max). These are above the text directory scratch
13620..13622 and below 0x4000; no allocation change to ATX or files.
Outcome values 40 TEXT, 41 GRAPHICS, 42 UNSUPPORTED, 43 BUSY,
44 ERROR, 45 TIMEOUT.

## Tests and release gates
1. Real RTL asynchronous-clock mode control, illegal/busy command rejection,
   same-mode no-op, reset, two-cycle RGB alignment and sync invariance.
2. Actual decoder exhaustive Classic/Hack+ and on/off feature tests.
3. Assembled ROM independent instruction oracle for exact parsing,
   acknowledgement and failures; native full-top HPS co-simulation uses
   real CPU/MMIO and native text plane with a real 854 scanout receiving a
   synthetic green framebuffer. Its status and selected pixels are read
   only via test probes; no physical access.
4. Integrate actual shared graphics DDR/bus plus the native text plane at
   common 720p timing; qualify all four PCM voices, blitter, sprites and
   storage under bus load, and Classic isolation. Full board fit, real
   monitor, HDMI audio and physical DDR access checks remain separate.


## Integrated native profile (logical)
The 854 graphics source is RGB332 only, 427 16-bit words per row.
In this opt-in profile the VGA layout register resets to 1; committing
mode 0 or a base past `0x4000000 - 204960` is explicitly invalid
and suppresses graphics DMA. Legacy VGA layout semantics are unchanged.
Classic uses its original screen RAM without DDR and renders 512×256
at exact 2× scale centered within the same native 1280×720 raster
(128×104 margins). Bit 0 is the leftmost pixel; a set bit is white,
matching the old renderer. No Classic ISA, RAM or KBD address changes.

The actual shared bus includes five existing masters: CPU bank, blitter,
video, four-voice PCM service, sprite tile DMA. Blitter pitch must be
427 in native RGB332, not the old 360-word 720×480 pitch. Logical source
coordinates, not physical HDMI coordinates, address sprite tiles. For
repeated scaled pixels, the actual scaler exports the next logical x/y
and-valid; sprite SRAM is synchronous, so cache reads occur one physical
pixel early with exact frame and coordinate tags. The native VBlank IRQ
uses the common physical frame boundary. The source selector does not
gate or restart the graphics read stream.

The wrapper requires a qualified pixel clock and common board reset;
physical PLL generation, new full-board QSF/SDC/CDC, ADV7513 720p/AV
configuration, real monitor and real DDR/combined A/V timing evidence
remain gates, separate from logical verification.

## Full board native AV candidate (fit-only)
atlas_hps_native_fit is independent of legacy full/wide profiles.
The board wrapper selects NATIVE_720P=1, ENABLE_HDMI_AUDIO=1,
ENABLE_LEGACY_GPIO_AUDIO=0 and uses actual two PLL QIPs, an
output-register bank of 27 video signals, and the native ROM font.
Canonical frame timing remains 1650×750 total; actual pixel PLL
frequency must be reported (standalone measured 74.242424 MHz).
MCLK nominal 12.288 MHz, SCLK MCLK/4, LRCLK SCLK/64. One I2C
owner configures 50 exact writes for simultaneous HD video/PCM;
no packet-enable write before the final complete profile.
Raw lock loss asynchronously blanks native output, while system
qualification withdraws DDR admission without resetting its HPS
peer. The existing guard drains accepted operations. Relock does
not re-arm the reservation. Source timing checks and board fixture
are logical only; actual generated clock/CDC/IO/DDR and physical
monitor/audio evidence remain required.
