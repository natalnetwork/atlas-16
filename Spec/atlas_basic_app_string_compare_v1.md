# Atlas BASIC App 0.8 — lexical string conditions (SDK 0.29)

String conditions are accepted in IF and WHILE; each operand must be
a declared string variable or printable ASCII literal.

```basic
IF S$ = "YES" THEN
 R$ = "Accepted"
ELSE
 R$ = "Type YES"
ENDIF
WHILE S$ < "xxxx"
 S$ = S$ + "x"
WEND
```

All six relations are supported (=, <>, <, <=, >, >=). Comparison
is case sensitive lexicographic ASCII, not locale-aware sorting and
not numeric conversion. A shorter equal prefix sorts before the
longer string, empty is equal to empty and sorts before nonempty.
For example "YES" differs from "YEs"; "9" sorts after "10".
Doubled quotation marks in source literals are decoded before
comparison. There is no implicit string-to-word conversion, string
truthiness, mixed string/numeric condition, arbitrary string
expression or comparison used as a numeric expression. Assign
slices/STR$ to a temporary string variable before comparing.

The parser distinguishes conditions by the first token. Numeric
conditions and their old bytecode are unchanged. The two compiler
emitters pass two checked (pointer, length) pairs on the existing
operand stack to a shared native ATX3 helper. It checks lengths
before reading, traverses the common prefix, compares the first
unequal character or shorter length, returns -1, 0 or 1, and
applies the requested relation against zero. Existing scratch
locals 56–63 are serially reused, no new RAM, MMIO or service.
The helper reads only compiler-owned string spans. Source strings,
committed frame and transaction semantics remain unchanged.
Maximum 1024 characters; execution remains subject to ordinary
ATX3 budget and code size. No new ROM or native APP compiler.

MATCH.BAS (APP BOTH) starts with YES. Enter in TEXT or Check button
in GUI accepts exactly YES. Backspace and lowercase s produce YEs
and the message Type YES. Restoring uppercase S accepts again.
This is a teaching example of case-sensitive application input,
not an authentication mechanism. Source and resulting ATX3 are
provided on APPS29.IMG.
