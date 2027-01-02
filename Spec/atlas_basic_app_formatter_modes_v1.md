# Atlas BASIC App 0.12: decimal formatting code/time choices

Two optional PC-crosscompiler flags; no new ROM, MMIO, SYS,
local or memory allocation. Default numeric formatter stays
byte-for-byte compatible (old delivered binaries remain pinned).
Flags are mutually exclusive and require `--app`:
- `--fast-formatter` preserves the unrolled five decimal powers.
  After sign extraction, bias the unsigned magnitude once by
  exclusive-OR with bit 15. Comparing signed biased values orders
  the corresponding unsigned magnitudes. Subtract the positive
  actual power only after a successful comparison, which proves
  the resulting biased magnitude is still in range. The old
  unrolled loop biased the residue on every comparison instead.
- `--compact-formatter` shares the subtract/digit loop across
  all five powers. After signed handling, the existing private
  signed-mode local becomes the biased decimal power. Explicit
  constants and balanced transitions establish inductively that
  it remains one of 10000,1000,100,10,1 (biased). The final unit
  digit always emits, including zero. This is a code-size
  alternative, not a speed improvement.

  Both paths use the original formatter scratch and return
  protocol; no source variable can address private helper locals.

Identical signed/unsigned labels and STR$ results for zero,
limit, powers of ten, signed minimum, and unsigned maximum.
Native failed string assignment retains original frame/state.
Focused comparison uses 180 native events, 42,840 aggregate
image bytes to 32,520 (24.09% smaller) and 16,980,025 baseline
to 20,352,237 compact native instructions (+19.86%). For fast
mode, 84 paired native events, 19,992 to 19,656 aggregate bytes
(1.68% smaller), 5,719,995 to 5,355,898 native instructions
(-6.36%). Exact workload/event/cold load differences documented;
these are instruction oracle results, not physical MHz/time.

Actual application fixtures, identical visible state and user
memory:
- SHEET.BAS: default 4,088 bytes / 10,696,907 instructions;
  compact 3,744 / 14,160,331; fast 4,064 / 10,216,509.
- DB.BAS: default 4,088 bytes / 1,528,890 instructions;
  compact 3,744 / 2,015,418; fast 4,064 / 1,472,304.

Fast is the recommended performance profile after independent
native acceptance. Compact frees 86 instructions in each app
but increases runtime instructions by 32% in these two short
fixtures, so use only when capacity is the blocking constraint.
Do not silently recompile pinned Sheet 0.1/DB 0.1 or claim a
board-speed gain. Existing kit compiler sources 0.11 preserved
as atlas_basic_08.py and atlas_basic_app_011.py for reproducible
old Sheet/DB kits. Old default compiles unchanged.

Independent four-state RTL: compact/default 12 images, 36
events, 6,780,278 retires; fast/default 12 images, 36 events,
5,989,352 retires. Six separately compiling wrong formatter
variants rejected (missing/double bias, wrong subtraction,
skipped power or required zero). Existing twelve prior app
examples and exact Sheet/DB ZIPs preserved; basic batch
23 tests pass. Conflicting CLI flags refuse executable emission.
