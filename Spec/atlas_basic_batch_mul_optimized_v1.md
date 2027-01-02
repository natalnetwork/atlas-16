# Atlas BASIC batch crosscompiler 0.4 — literal multiplication optimization

Uses the identical ATX2 instruction set and guest ROM from 0.3.
Two adjacent literal PUSH operations are folded modulo 65536.
If only the right operand is a literal and was already evaluated,
the compiler emits a short bounded shift/add sequence; zero, one,
powers of two, and multiplication by 65535 have special simple forms.
The left operand is never skipped or evaluated twice. A branch target
is never erased. Multiplication with two runtime operands is identical
to 0.3. The conservative 57 user-local cap for programs containing
multiplication is unchanged.

Use `--no-optimize-mul` to reproduce 0.3 output (batch only).
The prior cycle ledger is still reproducible with
`python3 Tools/test_atlas_program_rtl.py --basic-cycle-report /tmp/baseline.json`.
For directly paired comparisons, run
`python3 Tools/test_atlas_program_rtl.py --basic-mul-pair-report /tmp/paired.json`.
The paired reference is
[atlas_basic_batch_mul_optimized_cycles_v1.json](atlas_basic_batch_mul_optimized_cycles_v1.json).

| Program | Baseline CPU clocks | Optimized CPU clocks | Saving |
|---|---:|---:|---:|
| EXIT 2+3*4 | 38,750 | 1,392 | 96.41% |
| EXIT 65535*65535 | 47,556 | 1,093 | 97.70% |
| EXIT 32768*2 | 38,451 | 1,093 | 97.16% |
| EXIT 3*(2*7) | 78,237 | 1,093 | 98.60% |
| PRINT -6*7; EXIT 42 (separate lines) | 73,129 | 36,504 | 50.08% |
| COUNT.BAS (whole program) | 141,363 | 105,281 | 25.52% |

All six pairs preserve exact output/result, reduce static ATX instructions,
dynamic ATX steps and retired RTL CPU instructions. The measurements are
from the actual Hack CPU RTL fixture with asynchronous RAM/ROM and no bus
holds, not the physical clock or entire computer. A constant may be
computed at compile time instead of runtime; the saved cycles are real
within this fixture, not speedup of a hardware multiplier.

Additional cases: 256 seeded dynamic-left/literal-right comparisons and
256 fully dynamic operand checks; precedence, nesting, zero, one, sign
and overflow; the older 0.3 cycle ledger reproduced byte-for-byte.
