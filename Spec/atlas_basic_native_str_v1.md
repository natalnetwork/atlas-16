# Experimental native BASIC STR$(expression)

SDK0.21 candidate extends a typed string assignment or PRINT with
STR$(numeric expression). It formats a native signed 16-bit value
as decimal with no leading zeroes, no plus sign and no padding;
zero is "0", -32768 is "-32768". Reuses the bounded slice parser's
numeric operand scanner including nested parentheses, LEN, ASC, VAL,
arrays and arithmetic. Numeric expression errors propagate unchanged.
A literal string operand is not a numeric expression; undefined numeric
variables can produce error4 before malformed suffix error2.

The formatter stages the complete result in the exclusive former input
buffer at 5900..5920; no suspended INPUT exists during expression
evaluation. Five decimal divisors 10000,1000,100,10,1, repeated at most
nine subtractions per place, sign-bit magnitude 32768 is handled at the
first divisor. A high-place zero is omitted until a nonzero digit or the
units place. The result is 1..6 ASCII words. Check capacity against the
same immutable arena 5932..6143 before copying any words, append then
publish the descriptor or staged PRINT. Reassignment never invalidates
earlier aliases/slices or buffered PRINT. If no space, error6 prevents
any partial allocation or assignment; program output remains withheld.
The shared arena is reset before each new program, not per statement.
No dynamic concatenation, nested string expressions or garbage collection.

RED exact SDK20 isolated native expression gives syntax2 on STR$.
GREEN 131 native programs, 1530679 actual Hack instructions, and
an exact capacity atomic snapshot. 788 combined prior/new programs,
9419285 steps; numeric INPUT 172065, string INPUT 177438, prompts 143317.
Exact synchronous CPU/overlay RTL 1058 programs, 29130830 clocks,
14565415 retires, 3170562 guarded reads/1525295 writes,
7049 index words, 147456 load checks. Isolated actual native CPU RTL
388015 steps, 87031 guarded reads and 41842 writes. Previous SDK20
ROM, disk and HTML byte-identical after retaining the original
STRERR.BAS slice/string error fixture under its existing name.

ROM e602587e93da679995bfc16d62208c0213bea1dd5ff1ab5779e881f99eef623e.
Disk b39d32733ba3bf077a5424fa829c77663cb940660f217c602d2cba49bd48891e.
Common 21793; page0 5589, page1 7554 (+236), page2 2886, free8547.
Physical hardware acceptance separate.

Exact ATO1 native logical TEXT top: 26903996 checks, 8260964
retires, 31 switches, 282 IRQs, 27 sectors, 288729 synthetic
DDR reads/10269 writes. STR.BAS produced exact signed results
42,-32768,49,6 and return42, raw descriptor addresses 5932,
5934,5940; STRCAP.BAS error6 line5 preserved cursor6142 and
previous descriptor pointer6136. Monitor and final revoke passed.
Actual Chromium shell and direct TEXT/GUI, configured STR stem
highlighting, capacity error, immutable source/medium passed.
