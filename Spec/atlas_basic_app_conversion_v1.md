# Atlas BASIC App 0.7 — native decimal text conversion (SDK 0.28)

The Python and offline browser APP crosscompilers emit existing ATX3
instructions. Native ROM, API, memory map and standalone batch BASIC
interpreter are unchanged. This is not a native APP compiler.

```text
[LET] dst$ = STR$(word-expr)
[LET] dst$ = dst$ + STR$(word-expr)
word-expr := ... | VAL(declared-string$)
```

STR$ interprets the evaluated 16-bit word as signed two's complement,
produces canonical decimal text (no leading space or zero, optional
minus, 0 to "0"; 32768 maps to "-32768", 65535 to "-1"), and copies
the 1..6 character result into the destination. The existing
numeric LABEL formatter is reused; the six scratch character words
are not persistent storage. Destination capacity is validated.

VAL accepts exactly one declared string variable; no literal or
nested string expression. It accepts optional ASCII spaces at the
edges and a single optional plus/minus directly before one or more
decimal digits; leading zeroes are legal. The whole input is parsed
and values must fit -32768..32767. Empty, sign-only, embedded spaces,
decimals, exponents, nondigits and range overflow produce the native
APP_MEMORY (6) fault. This differs from the native batch BASIC's
more specific syntax/range status categories. No partial event
state, string modification or frame publication occurs on fault.
Very long input remains subject to the existing native VM execution
budget; no new unbounded loop or firmware service.

Before incorporating a digit d, the parser checks magnitude m <=
3276 and, for m == 3276, d <= 7 for positive or <=8 for negative
input. Then m*10+d is computed as 2*m+8*m+d without invoking another
scratch-using subroutine. The accepted signed-minimum magnitude is
0x8000, negated modulo 16 bits. Parser inputs and returns are on the
existing operand stack; locals 56–63 are serially reused. Nested
numeric expressions evaluate completely before invoking another
shared helper; cached return IDs do not overlap between activations.

Previously legal bare STR$ and numeric VAL/VAL arrays remain valid;
new syntax is recognized only for explicit string function calls.
The existing numeric formatter's legacy call sites emit the same
bytes unless new operations are used.

## NUMFIELD.BAS

APP BOTH with one input string S$(6), result R$(6), native TEXTVIEW,
Enter event to compute N=VAL(S$), R$=STR$(N+N), and GUI Double button.
Printable digits, a leading minus, and Backspace update S$. F1
switches mode with state retained. Ordinary word arithmetic is still
modulo 65536; doubling may wrap (the example is not saturating).
Invalid input triggers native diagnostic APP_MEMORY rather than
silently treating it as zero. The primary editor remains intact.
