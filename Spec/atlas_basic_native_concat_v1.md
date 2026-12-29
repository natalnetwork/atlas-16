# Experimental native BASIC typed string concatenation

SDK0.22 adds plus-concatenation to string assignments and PRINT:
A$=B$+" "+C$, PRINT "Hello "+NAME$. An operand is a printable
literal or initialized scalar string variable, including variables
previously populated by INPUT, STR$, or slice functions.
No implicit numeric-to-string conversion, function invocation inside
concatenation, nested string expression, or concatenation in IF.
Use intermediate variables to compose functions. Single strings and
mixed numeric errors retain earlier behavior.

At first plus, retain each checked pointer and raw length in the
exclusive 32-word input staging buffer 5900..5931 (16 descriptors).
Track decoded length separately from raw encoded quote-pair length.
Verify source span (256..2303, empty at end permitted) or already
committed arena span (5932..RAM[5878]-1, empty at cursor permitted),
and total raw length <=212. Validate all operands before writing the
result, check remaining arena capacity, copy each immutable raw span in
order, then publish cursor and new descriptor. Earlier aliases and
buffered PRINT cannot change when a variable is reassigned. Empty
concatenation uses no raw words. Over 16 operands or arena capacity
returns error6, malformed syntax error2, undefined scalar error4,
invalid descriptor error10. No partial arena write/assignment on error.
The shared per-program arena is still append-only, no garbage collection.

Scratch 5887..5899 (exclusive, no numeric expression executed inside
concat); staged operand metadata 5900..5931. The source and arena do not
overlap. The raw maximum in slice/compare validation expands from128 to
212 for the new arena while individual spans remain bounded. LEN/ASC,
VAL, and slices can consume concatenated variables. No host eval.

RED exact SDK21 native isolated syntax2 on A$+" "+B$. GREEN 105 new
actual Hack programs / 1618944 steps; typed INPUT and quote-pair
aliases, exact capacity atomically, 212-character slice/comparison,
empty and 16/17 operands tested. 893 combined functional cases,
11047911 steps; previous INPUT, PROMPT, VAL and STR passed. Exact
synchronous CPU/overlay RTL 1163 programs, 32377642 clocks,
16188821 retirements, 3531596 guarded reads/1692860 writes,
7049 index words, 147456 loader checks. Actual isolated CPU RTL
453082 steps, 102300 reads/48282 writes. Actual Chromium shell and
direct TEXT/GUI: CONCAT.BAS input Atlas produces Hello Atlas!,
Answer: 42, Hello Atlas!, BASIC OK 12; CONCAP.BAS error6 line4 and
no Withheld output. Source and disk unchanged. Previous SDK21 ROM,
disk and HTML reproduced byte-identically.

ROM 209f996643d9f450b752f71161d8b20ed8ddd19b3a98e804f0a83a2288cbf74c.
Disk 166d5ca355cc639234a9a3504b1772cc42fc683989806fd2ba9ca574124c7d62.
Common 21793; page0 5589, page1 7835 (+281), page2 2886, free8266.
Only 357 words remain in the BASIC overlay page; further sizeable
native language features require explicit repartition/space recovery.
No physical FPGA claim.

Exact ATO1 native logical TEXT top 34651525 checks, 10760967
retires, 8770 bank switches, 382 IRQs, 27 sectors, 368289
synthetic DDR reads/10269 writes. Exact concatenation descriptors
5939,5951,5939, final cursor5961; rejected capacity case preserved
cursor5932 and unset C$ descriptor; monitor and revoke passed.
