# Atlas Sheet 0.1 – first actual spreadsheet prototype

This is a small, genuinely native Atlas BASIC ATX3 worksheet,
not the prior arithmetic calculator demo and not the complete
planned AtlasCalc. It runs on the already qualified-format ATX3
guest, using the existing ROM label/button and shared event API.
There is one program with common editing and drawing logic in
TEXT and GUI. It requires the new optional compact bounds and
shared DRAW BOTH host compiler. It does not add guest/ROM
opcodes, an actual application launcher entry, a native on-device
compiler, persistence, ODS compatibility or physical qualification.

- Nine integer cells in a 3 x 3 row-major grid. Display IDs
  1..9 map to formula names A..I. N/P select next/previous;
  GUI clicking a cell selects its existing native button action.
- E edits a signed integer literal with up to magnitude 999;
  Enter commits; Q cancels. A too-large input keeps edit stage
  6 and cannot be committed, even with Enter.
- = begins a formula of the form =A+B or =A-B with single-letter
  cell references. Enter commits. The literal result range is
  -999..999; formula computations are bounded to -9999..9999.
  Unsupported operations are not part of this first subset.
- F1 changes the explicit application frontend without losing
  the same worksheet. The app does not write any files.
  Closing or restarting loses this volatile worksheet.

The row-major arrays V, F, L, R store cell data, formula kind,
left and right references. F=0 means literal, positive 1 or 2
means pending addition or subtraction, and negative 1/2 means a
computed formula. On commit, previously computed formulas become
pending. Up to nine bounded passes resolve those whose dependencies
are already available; a result outside the stated range is not
published. This also rejects circular/unresolved dependencies.
The visible ERROR marks a cycle, dependent error or out-of-range
result; old values on unresolved formula cells are not shown.
Repairing a literal dependency recomputes the graph.

The source `Software/sdk/SHEET.BAS` compiles to 1,016 instructions
(4,088-byte ATX3 image, 66 application memory words, 32,767
event budget); the baseline unoptimized compiler correctly
refuses the code capacity. Both frontends use the same existing
UI frame contract (31 GUI records, 22 text labels). No private
hardware memory handling is introduced.

## Tests

Native functional instruction oracle checks 51 actual guest
events, 34,136,851 instructions for entry/edit/formula/click/
mode-switch/circular recovery/cancel and rejected numeric
overflow. Additional exact native test of sum dependency
overflow and correct recovery: 46 events, 39,496,163 instructions.
There is no physical timing claim.

The exact offline kit
`Atlas-Sheet-0.1-Testkit.zip` (227,044 bytes, SHA-256
`3faf39eaad4b500a74dfb4aac4887a1f549d07170ea77d62fcd03c5960f84e7d`)
is reproducibly built from the exact 0.7 kit:
`python3 Tools/package_atlas_sheet01.py BASIC07.zip Sheet01.zip`.
All 93 prior AtlasFS entries remain unchanged, only SHEET.ATX
added. Same 0.38 runtime code and native ROM; HTML embedded disk
changes, updated PC crosscompiler sources and BASIC worksheet
source included. No replacement of the old calculator or old kits.

`Tools/test_package_atlas_sheet01.py` verifies repeatable ZIP and
exact disk/ROM preservation and executes the actual packaged
JavaScript native runtime core. Text entry 12+7=19, GUI cell click
changes first value to 20 and recalculates 27, actual GUI value
glyphs confirmed visible in the unoccluded region of the
rendered native framebuffer. Cycle error recovery, F1 and close
work, immutable disk and no unmodeled accesses, 45,035,642
runtime CPU steps. The 854x480 screenshot is captured from the
actual native logical RGB332 front surface, not a mockup.
Actual browser DOM and physical FPGA tests remain separate.

Independent four-state CPU RTL: seven images, 90 events,
35,609,216 retired instructions including startup/trampolines.
The separately exercised overflow/dependency worksheet path:
46 events, 39,592,659 retired instructions. Banked synchronous
CPU/bridge/window: one sheet image, 22 events, 31,822,603 clocks,
15,837,726 retires, 5,487 external reads and 9,368 writes. These
are simulation results, not physical timing or board validation.
