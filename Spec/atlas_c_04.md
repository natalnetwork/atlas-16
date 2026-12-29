# M11b — Atlas C 0.4: modular multiplication and bit shifts

The [Atlas C 0.3 contract](atlas_c_03.md) remains the base, including
the ATX2 byte layout, SYS1–4, syntax and resource limits. This increment
changes only the host-side compiler. It does not change RTL, ROM, the
OS ABI, SDK32 runtime or FPGA acceptance status.

## Added word expressions

| Operator | Result |
|---|---|
| a * b | 16-bit product modulo 65536 (regardless of signedness) |
| a << b | word shifted left, zero-filled |
| a >> b | unsigned a: zero-fill; signed a: sign-fill |
| a *= b, a <<= b, a >>= b | same operations, stored in the left scalar |

Precedence and associativity use the C parser. The type of a product
is unsigned if either operand is unsigned; the type of a shift is
that of its left operand, not its shift count. Compound shifts use
the declared type of the destination. The right operand is interpreted
as an unsigned 16-bit shift count. Counts 0..15 have the indicated
meaning; counts 16..65535 (including negative signed words) yield zero
for left/logical right shift, and 0 or FFFF for signed right shift
according to the sign of the left operand. This is a deliberate Atlas
dialect rule, **not** portable ISO C behavior. Signed overflow wraps.

Division, remainder, ternary, arrays, pointers, additional functions
and GUI calls are not supplied by 0.4.

## Bounded implementation

The compiler emits sequences of existing ATX2 instructions. Multiply
iterates 16 times: conditionally add the current doubled multiplicand
when the corresponding multiplier mask bit is set, then double both the
multiplicand and mask; the mask wraps to 0 at the end. Right shift builds
the source mask with at most 15 doublings, then walks source and
destination masks to copy each bit, sign-filling if required.
Left shift uses at most 15 doublings. Large counts are handled by a
single test. No native multiplication, division or shift opcode is added.

Both operands are emitted and evaluated before arithmetic scratch is
used. Private slots 57..60 contain the operands, mask and result. A
program containing any of these operators (even if unreachable) is
limited to 57 scalar user locals, independent of the number of nested
arithmetic expressions. Numeric printing's 61..63 are disjoint.
Programs without the new operations retain their original local limits
64 or 61 with numeric output. Compilation checks the unchanged 1020
instruction ceiling; the runtime enforces its unchanged 4096-step
budget, stack and output constraints. In particular multiple arithmetic
operations inside a long loop can exceed the guest budget. No partial
result on a VM fault.

## Verification

- `python3 Tools/test_atlas_c_m11b.py`: independently calculated values,
  edge shifts, nested operands, compounds, old numeric print, scratch
  isolation, actual assembled Hack guest.
- `python3 Tools/test_atlas_program_rtl.py --c-m11b-only`: real CPU RTL
  with independently specified reference results checked above, actual
  ATX2 interpreter unchanged.
- `python3 Tools/test_atlas_c_m11.py`: previous C examples and tests.
- `python3 Tools/package_atlas_c03.py SDK32.zip C04.zip --m11b`: C kit
  with exact SDK32 runtime and added CMATH.C/ATX.
- `python3 Software/simulator/test_atlas_c03_sdk32_browser.py C04.zip SDK32.zip --chromium ... --m11b`:
  actual extracted offline runtime tests and individually compiled source.

See [CMATH.c](../Software/sdk/CMATH.c) and the [Atlas C beginner volume](../Doc/AtlasC-Handbuch.pdf).
