# M5-APP2e — candidate banked native ATX3 workspace

The isolated ATX3 core cannot coexist with console/font/directory
cache, monitor and native graphics using its current RAM placement.
This opt-in candidate relocates the proven core without replacing
existing hardware or shared widget routines. It is not yet attached to
the combined OS shell, and not a board release.

## Local RAM layout (word addresses, proposed combined profile only)

- 256..2367 work state (64 locals + 2048 application words).
  Existing downstream stack reservation is exclusively owned by the
  ATX3 session; no parallel raw Hack/Jack execution or general stack use.
- 2368..2783 verified executable overflow segment (416 words).
- 2784..2793 loader control; 2800..2849 event controls; 2850..2913
  operand stack; 2914..2916 trusted saved bank/select-return/selector.
- 2917..3839 unallocated for renderer/launcher; 3840..4095 original
  sector buffer untouched; 4096..6143 original source staging untouched
  by VM. 14752..16383 verified executable first segment (1632 words),
  beyond existing monitor fixups. 1632+416=2048 words. Header resides
  in first segment; every 2-word instruction pair starts at even offset
  so no pair straddles the segment boundary. Loader validates full
  source before copying precisely the verified word count to both
  segments. Invalid input never modifies either copy. Source staging
  may subsequently be overwritten with no effect on execution.

## External word banks (candidate reservation, existing 4K-word window)

| Bank number (decimal) | External word range | Purpose |
|---|---|---|
| 208 | 0xD0000..0xD0FFF | committed state A (64 locals + up to 2048 words) |
| 209 | 0xD1000..0xD1FFF | committed state B |
| 210 | 0xD2000..0xD2FFF | frame A (3764 words max) |
| 211 | 0xD3000..0xD3FFF | frame B |

Beyond native RGB332 surfaces and cursor bank 192. Candidate reservation
is for the combined graphics/ATX3 profile only, not a general allocator
or new MMIO. All device DMA/physical owners must continue to be isolated
from these banks. No permission to use HPS memory outside the exclusive
128 MiB guarded region. Existing BANK_CTRL 0x6430 and window 0x7000..0x7FFF.
Trusted boot profile marker RAM20=2 is required; classic rejected before
window access. Save and restore full BANK_CTRL incl WP; every selection
is read back before using aperture. Untrusted program never supplies a
bank selector or direct native address. Select active banks WP for reads.

At event start copy committed state into local work RAM, or zero on
START. Select inactive frame bank and execute native interpreter using
local validated code/working state and direct RAM frame aperture. ACTION
scans prior committed GUI frame read-only. On successful empty-stack
sealed YIELD, copy local state into inactive committed state bank, restore
original bank selector, then publish paired state+frame selector and mode.
Fault status returns without changing committed selector/mode/banks and
restores selector. A partial inactive bank is never published. Hardware
bus fault is pre-existing fail-stop, not a resumable error guarantee.
The renderer, once integrated, must read published frame while owning
selector and restore it; no application state or code may alias it.

## Native text presentation candidate (M5-APP3b)

The ROM routine ATX3_TEXT_RENDER accepts only the validated Hack+
profile, loaded ATX3, committed TEXT mode and applied TEXT display.
It checks staging readiness before touching the bank or shadow. A
trusted caller serializes native events and presentation, owns the
text shadow and supplies return PC at RAM 2928. RAM 2929 returns
0 accepted stage commit, 1 busy (retry), 2 deterministic failure or
3 unavailable/wrong mode. Scratch 2930..2963 is exclusively reserved
while rendering. The routine preserves state, executable code and
both external frame banks, and restores the bank selector including
its original write-protect bit before any text-plane MMIO write.

The active frame is read through the bank window with write protection.
A bounded first pass checks header, maximum 32 records, contiguous
payload offsets and exact sum, one optional text view, geometry,
ASCII, caret and lengths. It rejects GUI button records in TEXT.
Only after complete validation does it clear the 106 x 34 cells
in RAM 10000..13603, draw clipped labels in order and overlay the
text viewport. Soft wrap occurs before a character at column width,
including end of input; LF starts the next logical row. The caret
determines vertical scrolling. The cursor inverts the attribute
without changing the original character. Background is 0x1e20;
normal attribute 0x1e, cursor 0xe1, matching the yellow/blue shell.
The existing TEXT854_FLUSH publishes every 3,604-word shadow to
the back bank; the hardware acknowledges at the frame boundary.
Accepted commit is not physical HDMI acceptance. Invalid preflight
or metadata does not change shadow or displayed cells. A restoration
or stage failure can dirty the shadow but cannot publish an incomplete
frame; the caller must handle the error and restore its own shadow.

Measured standalone renderer size is 881 words; 4,888 words remain
in the arithmetic compact combined budget after banked interpreter
and renderer, not yet linked or full-fit. Actual 84 direct native
cases and 5,439,518 Hack instructions checked independent text-cell
results, clipping, wrap, end caret, full payload, malformed records,
bank select/restore failures and staging failures. Actual synchronous
CPU / delayed bank window / retired text MMIO / native 720p plane
verified 10 complete frames (108,120 cell comparisons over shadow,
stage and acknowledged front) from genuine AtlasEdit and BASIC apps,
including busy rejection. Full shell launch/exit, saving the shell
shadow and GUI presentation remain separate integration work.

## TEXT shell lifecycle candidate (M5-APP3c)

Opt-in --app-text links the loader, VM, renderer and lifecycle into
the normal ROM. Only after the verified file-read status does RUN
dispatch ATX3 magic rather than ATX1/2. Current candidate supports
TEXT and BOTH apps launched in TEXT; a GUI-only app or display
already in graphics mode is rejected. START runs before any text
presentation. Bank 212 (0xD4000..0xD4FFF) is exclusively reserved
for 3,604 saved shell shadow words; every save write is read back,
restoration uses write protection and checks the original selector.
Text console cursor/attributes remain intact. A failed restore can
reset the console; unknown bank ownership quarantines the shell
until reset rather than allowing later file operations.

State 13 retries busy rendering, state 14 accepts translated Hack
keyboard codes (including arrows, Home/End/Delete), state 15
quarantines uncertain bank ownership. ESC restores the shell and
queues APP CLOSED through the normal native console. No arbitrary
mode switching or GUI actions in this candidate; no file save from
apps. ROM test 12,626 words with compact shell; full compact desktop,
sound and monitor profile links at 28,430 words, 4,338 free.
Combined link is not a full RTL/Quartus or hardware pass.
