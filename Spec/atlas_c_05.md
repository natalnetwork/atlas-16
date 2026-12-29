# M11c — Atlas C 0.5: whole-word division and remainder

Atlas C extends the [0.4 contract](atlas_c_04.md) using the existing
16-bit ATX2 instruction set, SYS1–4, ROM and SDK32. This is a PC
crosscompiler, not a native compiler or full ANSI C.

| Expression | Word result |
|---|---|
| a / b | Quotient, truncated toward zero |
| a % b | Remainder, a - (a / b) * b |
| a /= b, a %= b | Same arithmetic, store in left scalar |

The operators share multiplicative precedence and left associativity.
For either operator (including compound assignments), either unsigned
operand selects unsigned arithmetic; otherwise interpret both words
as signed two's-complement. A negative signed dividend has a negative
or zero remainder, independent of divisor sign. The result is a
16-bit word: -32768 / -1 wraps to 0x8000, remainder 0. Negative signed
words mixed with unsigned operands are interpreted as their unsigned
bit pattern. This defined wrap is an Atlas rule, not portable ISO C.

Zero divisor in an evaluated expression causes the existing ATX_STACK
fault and no successful result or partial console output is published.
The compiler emits a bounded DROP loop (maximum 65 DROP attempts;
at most 64 intervening jumps) rather than invent a new error opcode.
The normal VM budget still applies and can terminate execution earlier.
Short-circuited unreachable expressions do not fault.

## Algorithm and bounds

Evaluate both operands before reserving scratch slots 55..60 for
dividend, divisor, remainder R, quotient Q, loop mask and sign flags.
For signed inputs convert to modular absolute magnitudes, keeping
two sign flags (negative quotient and negative dividend). Start at
R=Q=0, mask=1. Each of exactly 16 rounds shifts Q and R left by one,
adds the highest remaining dividend bit to R, and shifts the dividend
left by one. If R >= divisor, subtract divisor and set Q's low bit.
The comparison flips bit 15 of both words to map unsigned order into
the VM's signed order. Double mask until it wraps to zero.

After k processed bits, R equals the unsigned prefix modulo divisor
and Q equals its quotient. Before processing any next bit the prefix
has at most 15 bits; R <= prefix <= 32767, so doubling R and adding
one cannot overflow a 16-bit word. This is why a 17-bit intermediate
register is unnecessary here. Negate the final quotient if signs
differ, or remainder if the dividend was negative.

Every source using /, %, /= or %= (even unreachable) reserves six
private words and may declare at most 55 user locals. Existing
multiply/shift programs retain 57; others retain 64 or 61 with numeric
output. Nested fully evaluated operands can reuse scratch without
aliasing. No change to 1020 instruction, 4096 executed instruction,
64 stack or buffered output limits.

## Acceptance

- Independent signed and unsigned reference quotient/remainder,
  sign boundaries, mixed promotion, short circuit, compound forms,
  scratch isolation and exact legacy output hash:
  `python3 Tools/test_atlas_c_m11c.py`.
- Existing real assembled ATX2 guest and actual CPU RTL:
  `python3 Tools/test_atlas_program_rtl.py --c-m11c-only`.
- Standalone kit built from unchanged SDK32:
  `python3 Tools/package_atlas_c03.py SDK32.zip C05.zip --m11c`.
- Actual extracted offline runtime plus separately compiled own app:
  `python3 Software/simulator/test_atlas_c03_sdk32_browser.py C05.zip SDK32.zip --chromium ... --m11c`.

See [CDIV.c](../Software/sdk/CDIV.c) and the [Atlas C beginner volume](../Doc/AtlasC-Handbuch.pdf).
No FPGA timing, board or native GUI/C editor acceptance is implied.
