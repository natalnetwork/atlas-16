# AtlasOS native desktop demonstration 0.1

Goal: first real native desktop **display** using the 854x480 RGB332
back framebuffer, scaled by the actual 720p raster. It is an explicitly
isolated trusted guest ROM, not yet the interactive OS desktop. No
new device interface, application SYS, pointer or window manager.

The scene uses original period-appropriate desktop chrome, top menu,
left icons and a system window with CPU/RAM/video/language information.
The menu and buttons are display-only in this milestone. Keep graphics
proportional font separate from the fixed native text-mode font.
FreeSans Regular, locally installed 14 logical px, is the preferred
visual font; the public reproducible test can use the existing
licensed Liberation Mono Bold if no local FreeSans is supplied. Do not
redistribute converted FreeSans software data in the MIT source tree.
The generator accepts a user/local font file, validates its cmap, metrics
and 16x16 masks. Bearings/advance are honored.

Trusted draw ABI 14048 return PC, 14050 status, 14049 boot test completion
(0 running, 1 presented, 0xffff failure). Call GFX_NATIVE_INIT before
drawing, choose A only after reset/scratch ownership, complete a full
CLEAR and then bounded rect/glyph calls. Abort on any returned error;
publish ready only after complete successful scene. GFX_NATIVE_PRESENT
then confirms frame and GRAPHICS mode. No interactive input or MMIO
other than existing trusted drivers. User can test a private local
build later after physical native AV fit.

Acceptance: independent scene pixel map from typed rectangles/glyphs,
real guest assembly host oracle final every packed word and failure
discard; actual core native guard test compares every 204960 back word
and the displayed full 1280x720 pixel raster; old reset reader retired,
protected revoke. Preview PNG uses exact hardware scaling floor
x*427/640 and y*2/3 and RGB332 bit replication, explicitly a reference
until actual RTL verifies it. No physical display/build claim.

## Candidate shell entry/return profile

A separate explicit build option --desktop-font PATH adds a trusted
DESKTOP shell command (graphics API already required). It is never
enabled in the existing validated 11,881-word graphics ROM by default.
The generated display is the same scene plus a visible Esc-to-text
hint. The chosen back surface is A unless A is current front, then B;
preserve exact timer-only IRQ contract and ownership preflight. No
filesystem or application pointer is exposed. Complete draw then
PRESENT before response; outcome 47 DESKTOP OK, 48 DESKTOP ERROR - ESC.
While desktop displayed, ignore all other keyboard events; Esc
(Hack key 140) starts existing MODE TEXT transaction. Only acknowledged
TEXT clears the desktop input guard. On uncertain failed present
keep input guarded until text readback. This is a navigable display
entry/exit, not an interactive GUI application launcher yet.

RAM14051 is the desktop input guard, reset by the opt-in boot. Public
tests compile with existing licensed font, compare baseline hashes
and exact A/B words, exercise entry/failure/foreign IRQ, ignore
other keys, Esc acknowledgement and repeated drawing.

Host assembled draw verified both fonts: local FreeSans 208 ops,
15,420 draw ROM words, all 204,960 final words compared; 1,620,520
instructions and injected draw failure discarded. Standalone full
ROM 15,833 words. FreeSans desktop-shell candidate 27,864 words,
fallback 27,690; both exact A/B reference frames, guarded input and
Esc state, failures, and baseline hash passed. The actual full
standalone DDR+720p raster and shell keyboard fixtures are independent
pending acceptance gates. No physical bitstream furnished here.
