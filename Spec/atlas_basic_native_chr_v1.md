# SDK0.23 native CHR$(numeric expression)

Typed string assignment or PRINT may convert a printable ASCII value
32..126 into a one-character immutable string. CHR$(65) gives "A";
CHR$(34) encodes one quotation mark as two raw quote characters in
the shared arena. No control characters or arbitrary character-set
encoding, no implicit text-mode escape sequences. Nonprintable,
negative or out-of-range values return error10 without arena mutation;
numeric expression errors propagate unchanged.

As with STR$, reuse the bounded numeric expression scanner (nested
parentheses/grouping, arithmetic, variable, array, VAL etc.). Stage
one or two raw characters in the shared exclusive INPUT scratch,
measure capacity, and reuse STR$ atomic copy and publish. Tag is raw
length+1, decoded length always1. The arena is still shared append-only.
CHR$ directly in string concat is not supported; assign to a temporary
scalar string variable first. Existing syntax setup uses the stem CHR.

RED SDK22 first CHR$(32) syntax2; GREEN 112 actual Hack programs,
1260360 instructions covering every printable ASCII, quote pairs,
concatenation, invalid syntax, division and range. 1005 combined
functional programs / 12317681 steps; prior typed INPUT, VAL, STR
and concat atomicity passed. Actual isolated CPU RTL 482299 steps,
108587 reads/51184 writes. Exact linked common-expression candidate
1275 programs, 34899990 clocks, 17449995 retires, 3799460 guarded
reads/1825449 writes, 7049 index words, 147456 load checks.
Actual Chromium shell and direct TEXT/GUI: CHR.BAS prints "A",
3,B, BASIC OK 65; CHRERR.BAS control value13 error10 line2,
no Withheld output. Configured CHR highlighting and editor/disk
immutability passed. Predecessor SDK22 bytes reproduced exactly.
ROM bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa.
Disk 4497ef85f77d287119870e05324b00f06e08327689f0bef5902d85afcdcca523.
Common 23115; pages 5589/6621/2886, free9480. Physical acceptance separate.

Exact SDK23 ATO1 native logical TEXT top passed 39806939 checks,
12423559 retires, 8324 bank switches, 449 IRQs, 43 sectors,
421329 synthetic DDR reads/10269 writes. Native CHR quote handling,
control rejection, previous concatenation input and error,
third-page monitor, drained protection and exact typed lease revoke.
