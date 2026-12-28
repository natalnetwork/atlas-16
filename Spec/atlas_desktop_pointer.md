# Desktop pointer input and window hit-testing (reference slice)

The existing Hack+ guest input ports are MOUSE_X 0x6440, MOUSE_Y
0x6441 and MOUSE_BTN 0x6442. Existing standalone input_daemon is
512×256 legacy geometry and accesses a separately selected bridge.
Do not reuse its raw MMIO or assume it has permission to access an
active protected HPS full-profile session. The new desktop uses logical
854×480, not HDMI physical 1280×720; map relative motion into that
rectangle with saturating arithmetic and preserve legacy profile.

Desktop regions are half-open coordinates shared with the drawn
window, icon and menu geometry. Pointer reference receives only logical
sample x,y,buttons (left bit0, right1, middle2, touch3, connected15).
Unknown bits, out-of-range or disconnected sample invalidates a pending
click; reconnect with button down must not click until release/repress.
A changing but still-capable/valid atomic sequence is transient, not
a disconnect. Retry without mutating click state; an unseen sequence
gap greater than one (mod 16384) cancels and rearms to avoid hidden
drag/disconnect. Snapshot transport is not an event FIFO.
Trigger a semantic region ID only on left press followed by release in
the same region; cancel on drag out, no autorepeat. No actual menu
action or process launch in this reference.

Future native integration: extend the protected single-owner
AtlasOS/HPS exchange, verify explicit input geometry and coherent
mouse samples across the three existing independently updated words.
Do not claim atomic coherence from separate reads/writes; define an
ordered publication protocol or explicit snapshot before enabling
clicks. Reject stale/revoked/foreign epochs, no direct /dev/mem writes.
Use the frame-tagged 16×16 sprite compositor for cursor rather than
drawing into the front. Sprite 0 is highest priority in current RTL;
allocate/validate tile memory separately before enabling it. Native
cursor updates must preserve display/other sprite and IRQ ownership,
disable cursor on disconnect, and be verified with real RTL video
read competition. This is a reference interaction contract, not an
implemented physical mouse driver.

## Opt-in coherent hardware/host candidate

A separate NATIVE_POINTER_MMIO parameter (default 0, requires native
720p profile) plus the matching Avalon agent NATIVE_POINTER parameter
(default 0) enables the additive mailbox ABI 1.1 (word30=0x00010001).
The full host and loader recognize 1.0 and 1.1, the pointer service
requires 1.1 before touching word14. Legacy reserved addresses still
return DECERR at the Avalon agent. Legacy and existing
native fit artifacts unchanged until deliberately rebuilt.

HPS word 0x0E (byte 0x38) is one atomic full 32-bit mouse publication:
bits31:24 = 0xA6 signature; bit23 connected; bits22:19 four button bits;
bits18:10 logical y (0..479), bits9:0 logical x (0..853). A disconnected
packet must have no buttons. Reads return last accepted packed packet,
initial marker A6000000. Legacy raw words 6/7/8 retain their behavior.
CPU 0x6440..0x6442 still read x/y/buttons; new read-only MOUSE_META
0x6443 bit15 capability, bit14 valid, bits13:0 sequence (mod16384).
One accepted atomic write updates all three input words and sequence
on the same system edge. An invalid packed write or legacy separate
write invalidates the verified sample and advances sequence; no invalid
packed coordinates are copied. HALT/RESET/RUN invalidate so a new ROM
never inherits verified input. Native pointer publication while halted
is rejected/invalidated. Classic and legacy profile return zero for
MOUSE_META; legacy raw mailbox word14 reads zero, but the legacy
Avalon agent rejects that address.

Guest reads meta-before, x, y, buttons, meta-after; accepts only
capable+valid equal metadata. At most a few retired instructions
separate the reads, far fewer than 16384 possible hardware writes;
retry a changing valid sequence, reject invalid capability/validity,
bounds and unknown button bits instead of dispatching a click. Single-owner protected host exchange checks
current epoch, active verified guest, service state, signature,
range and exact packed readback, with no physical mapping added.

Verification PASS: 32,800 native/legacy mailbox checks, 1,274/1,286
Avalon checks, 88,631 C/native RTL and 80,269 legacy RTL checks;
immutable snapshot and protected revoke verified. Actual mailbox native
and legacy RTL, invalid bounds/
signature/disconnect, raw-write invalidation, HALT/RUN stale sample,
sequence wrap, coherent CPU aperture and bounded host transport under
real native guard. Physical fit and actual cursor still separate.

## Executable semantic click helper

Trusted return RAM 14070, event 14071 (0 none, 1..10 in shared
HIT_REGIONS order), connected 14072, down 14073, armed 14074, pressed
region 14075, cursor x/y 14076/77, visible 14078, internal hit/left/
return 14079..81. GFX_DESKTOP_INPUT_INIT centers and invalidates;
GFX_DESKTOP_INPUT_POLL consumes the coherent sample and emits only
a semantic event. No writable MMIO. Generated hit-test assembly uses
the exact half-open region boundaries from atlas_desktop_layout.py.
Actual assembled independent oracle PASS, 3,173 samples/496,876
instructions including changing-valid retry, invalid second metadata,
sequence gap and wrap. An explicit --desktop-pointer build now polls even
when no keyboard event arrives, arms after a successful Desktop
presentation, and routes the close event to acknowledged MODE TEXT.
Other regions are semantic events only (last ID 14082, sequence
14083, desktop interactive gate 14084); ESC retains priority.
Host oracle real assembled shell PASS, full actual shell RTL pending.

## Optional reserved atomic sprite zero cursor

A separate NATIVE_CURSOR_MMIO=1 (requires native pointer and native
720p) and --desktop-cursor ROM opt-in preserve the old default.
Only sprite 0 changes from immediate registers to shadow descriptor
writes; write 0xC016 at 0x6106 to commit all six words together.
Read-only 0x6107 gives 0xC016 only for the matching opt-in. All other
sprites retain immediate registers. Halt/reset/Classic clear just the
live cursor and shadow. The loader samples the committed descriptor
at a frame boundary, so no mixed x/y pair is visible.

Logical 128-word cursor tile 0x0c0000..0x0c007f (bank 192, aperture
0x7000..0x707f) does not overlap reset, A or B surfaces. The remaining
gap is not generally allocatable. AtlasOS writes its original 16×16
black/white RGB332 arrow with magenta 0xE3 as the transparent key,
verifies every word and restores full bank selector. It commits
sprite disabled before upload; no writes when hardware capability
is absent. Cursor move updates x/y/enable atomically, unchanged
position causes no re-commit, invalid/disconnect and confirmed
TEXT transition hide it. RAM 14085..92 is private cursor scratch.
Guest cannot infer physical DDR ownership from this logical map.

Verified: atomic descriptor unit (19 checks), real native 854-to-720p
sprite raster (9,280,575 checks, 12,122 overlay pixels, all 16 sprites
with two frames/4,096 tile data words), actual assembled cursor
oracle (128 exact tile writes, unsupported/no writes, readback error,
restored bank), complete assembled shell with optional cursor and
semantic close. FreeSans full opt-in ROM 30,077 words; optional
shared-mask compact variant 24,112 words. Full real CPU/guard/DDR native cursor raster PASS 3,623,804 checks,
128 exact tile writes, 54,775 guarded line reads, 144 tile line
reads, 256 sprite beats, actual black/white/transparent pixels
at original/moved/hidden positions and protected revoke. Actual
full desktop pointer/cursor shell tests in progress; no
physical mouse/cursor fit, USB daemon or app launches claimed.

## Linux evdev frame producer (no device access)

The pure atlas_mouse_input decoder accepts the selected relative
device's records and a caller-supplied callback. It uses saturating
64-bit arithmetic, groups X/Y/buttons in one SYN_REPORT sample and
ignores irrelevant wheel/repeat events. SYN_DROPPED publishes a
disconnect, discards the incomplete batch until the next SYN_REPORT
and requires the caller to reacquire actual button state before
resynchronizing. A device detach releases the connection; a failed
sink is terminal (no hidden retry). The actual C/RTL fixture calls the
protected atlas_ddr_exchange_mouse API as its sink, not a separate
physical mapping. UBSan host fixture and 88,774 full protected
C/native RTL checks PASS, including real guest input, dropped frame,
resync, immutable disk and revoke. Selecting/opening a real evdev device
and draining kernel queues safely in a live service remain separate.

## Separate source-only board fit

The native board source profile now has explicit NATIVE_POINTER and
NATIVE_CURSOR defaults 0. A dedicated Platform Designer component
atlas_hps_avalon_agent_pointer fixes ABI 1.1; only endpoint kind differs
from the protected Qsys derivative, all DDR/HPS links identical.
Generated metadata review requires correct ABI and wrapper instance,
then exact custom HDL files and QIP refs. Source-only package uses
the previously reviewed 99-port declaration shape for elaboration,
not vendor simulation. The owner must generate real Qsys and both PLLs
and return fit/STA evidence; no bitstream or MMIO approval implied.

## Transient updates, compact glyph ROM and interactive host candidate

Full native pointer shell R1 exposed a real race: when a new atomic
sample arrived between the metadata reads, treating it as disconnect
could lose an otherwise legitimate click. Diagnostic real CPU test
reproduced it. The sample helper now returns 2 for transient valid
metadata change; the pointer retains state and retries. Actual
C/native RTL final rerun verified Disk, Close and drag-cancel through real
retired guest code: 126,449 checks, 120,171 reads, 5,287 writes,
immutable snapshot and revoke. Unseen sequence gaps trigger conservative rearm;
wrap is handled modulo 16384. The full shell fixture waits for
the guest-accepted sequence and actual KEY_POLL return. Compact
desktop glyph shape subroutines write all shape values and mask rows
on every call; this saves ROM without changing the scene. Separate
host oracle matched every 204,960 framebuffer word with real FreeSans,
including failure discard. Full compact cursor shell RTL pending.

An explicitly built full interactive HPS tool now has a separate
allowlist for bounded sector/keyboard/native pointer words. It does
not open a real device in tests. It refuses non-ARM, requires fixed
ROM and exact reviewed RBF/boot/reservation/owner, checks ABI 1.1 and
closed guard before writes and enables service only after guest RUN.
Read-only snapshot; terminal keyboard bounded queue and 40-ms
press/release, unsupported escape sequences ignored; relative mouse
requires explicit /dev/input/eventN with relative axes and no keyboard
key capabilities, never scans/grabs. A dropped input closes its queue;
no automatic reopen. 600-second Ctrl-C session, periodic live proof,
restore terminal and no input retries when proof/transport uncertain.
Synthetic tty/pipe/allowlist/UBSan and non-ARM CLI tests passed,
ARM branch syntax checked only. No live device access, ARM binary
or programming authorization yet.
