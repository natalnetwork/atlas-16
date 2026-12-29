# Native BASIC signed infix MOD (SDK 0.18 PC candidate)
A case-insensitive contextual binary operator with mandatory ASCII
space/tab before and after the keyword. Precedence equal to multiplication
and division, left associative. The remainder is A - trunc(A/B)*B,
sign of dividend; division by zero status8. -32768 MOD -1 is zero.
No percent-sign alias, no host arithmetic. Reuses native 16-round
restoring division; token37 selects signed remainder RAM4296 instead
of quotient, RAM5876 retains dividend sign. Prior quotient semantics
unchanged. See Tools/atlas_basic_mod.py.

RED SDK17 native syntax2 on PRINT 7 MOD 3. GREEN 152 new native
programs/965106 Hack steps, 377 preceding functional programs/
5991918 steps. Isolated actual Hack CPU RTL (including prior INPUT
and prompts) 141284 steps, 31163 reads/15907 writes. Exact linked
synchronous CPU/overlay RTL 799 programs, 24210832 clocks,
12105416 retires, 2631625 reads/1256167 writes, 7049 index words,
147456 load checks. Actual Chromium native console and direct
TEXT/GUI editor, configured MOD keyword, atomic zero divisor and
immutable disk/source passed.

New opt-in candidate ROM bebbf8d6b162ec027ebb1bb9c84e7f3754de160bd18775f9d8ae8fd069bc5;
disk 5eb7addfd786d17c4ce782365759f0710c006f729a44d29563575234f2d12088.
Common 21793; page0 5589, page1 6737 (+126), page2 2886, free9364.
No physical DE10-Nano test or board programming file.


## Exact expression semantics

The lexer recognizes the three letters M/O/D (ASCII case fold) only
when preceded and followed by a horizontal separator. Its internal
operator token 37 occupies the existing operator stack but is not
accepted as a literal percent-sign operator. When an incoming MOD
is encountered, the precedence implementation uses the same
multiplicative reduction rule as * and /. Thus 10 MOD 4*3 is
(10 MOD 4)*3 = 6, whereas 10 MOD (4*3) = 10. A malformed word or
missing whitespace is rejected rather than silently interpreted
as a different variable.

Both operands are signed 16-bit. The existing native 16-round
restoring division converts inputs to unsigned magnitudes, shifts
the partial remainder and conditionally subtracts the divisor;
the same quotient and remainder are available in RAM4297 and 4296.
For quotient, the signs of both operands still determine the sign.
For remainder, only the dividend determines the sign, saved in
BASIC-exclusive RAM5876 before magnitude conversion. This preserves
the identity A = trunc(A/B)*B + (A MOD B) over mathematical
integers; the 16-bit quotient of -32768/-1 is represented modulo
65536, while its remainder is zero. MOD itself never requires a
17-bit result. The zero-divisor check remains native status8 at
the source line; staged PRINT output is not published.

Example: 7 MOD 3 = 1, -7 MOD 3 = -1, 7 MOD -3 = 1,
-7 MOD -3 = -1. This is signed remainder, not always-positive
mathematical modulo. It is a useful parity, clock/time or cyclic
index primitive. The separate PC APP compiler is not extended
by this native interpreter keyword; no extra MMIO is allocated.

Final focused exact full native TEXT top via protected ATO1 with
the pinned SDK18 ROM and APPS18 image: 57,899,175 checks,
18,260,949 native instruction retirements, 29,178 bank selections,
682 common timer IRQs, 42 read-only sectors, 606,969 guarded
synthetic DDR reads / 10,269 writes (boot/font only). Native
MOD.BAS returned 42 with exact staged output words 1,-1,1,4,6;
MODERR.BAS status8 line2 with earlier PRINT withheld. Previous
literal prompt quote/retry, malformed prompt, plain INPUT and
third-bank monitor tested, preserved font/directory, drained and
revoked ATO1 lease. This is a focused full-top test on the new
image, not all prior SDK16 scenarios. Previous SDK17 exact ROM,
disk and HTML reproduced byte-identically. Actual browser
previous INPUT/prompt, compare/slices/arrays, editor/Writer,
desktop/history and automount regressions passed. No actual
physical FPGA/HPS access.
