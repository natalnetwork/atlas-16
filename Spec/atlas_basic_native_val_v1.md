# Experimental native BASIC VAL(A$)

SDK0.20 candidate extends the native numeric expression parser. VAL takes
one initialized scalar string variable, exactly like LEN/ASC (including
optional spaces around the parentheses). The existing string descriptor
may refer to source text, a slice, or the immutable INPUT arena. Only the
committed span is read; an empty string returns error2, undefined variable
error4. A malformed decimal (empty, missing digits, extra text, decimal
point, internal spaces) returns error2. Optional leading/trailing ASCII
spaces and single sign are accepted; the strict signed 16-bit range
-32768..32767 yields error3 on overflow. Characters are not interpreted
as code and no string is mutated. No floating point, exponent, literal
argument, or host language evaluation.

Parser reuses the bounded LEN/ASC argument path; kind2 dispatches VAL.
Scratch 5887..5894: cursor, end, magnitude, sign, digit-seen, digit,
double-accumulator, raw-length/quadruple-accumulator. Descriptor endpoint
is checked before any dereference, source 256..2303 or allocated arena
5932 up to RAM[5878] (exclusive); no crossing between regions. Each digit checked
before x*10+d, including special -32768 magnitude. Final sign applied
only after successful complete scan. PRINT remains transactionally staged.

RED SDK19 returns undefined variable error4 on VAL(A$).
GREEN 128 actual functional programs (918296 Hack instruction steps),
typed immutable aliases and arithmetic passed. Previous INPUT and prompt
and 657 combined programs passed (7881628 instruction steps). Exact
synchronous CPU/overlay RTL 927 programs, 26074454 clocks, 13037227
retires, 2833950 guarded reads/1359473 writes, 7049 index words and
147456 loader checks. Isolated actual CPU RTL 240963 steps (53080
reads,26681 writes). Actual Chromium shell and direct TEXT/GUI tests
confirm VAL.BAS with input 54 outputs 42,-12, BASIC OK 54 and
VALERR.BAS returns error3 line3, editor syntax highlighted, disk immutable.
Exact SDK19 ROM, disk and HTML reproduced byte-identically.

ROM 6c0ab8dc20e2bd471ad4910e6310525e4e2c3d5c776dc0f8392ef0fa9b82ef28.
Disk 56ea60b8e32cc3c07f6f5fb6e77b05a53882d1969bec1b6bb02b73fc72e69d9f.
Common 21793; pages 5589/7318/2886; free 8783. No physical FPGA claim.

Exact native logical TEXT top via ATO1 passed 30776062 checks,
9510808 retires, 3175 bank switches, 332 IRQs, 27 sectors,
328509 synthetic DDR reads/10269 writes. Input 54 gave 42,-12,
return54; overflow returned error3 at line3 without staged output.
Monitor fixup and final drained lease revocation passed.
