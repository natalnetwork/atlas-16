# Atlas BASIC App 0.9 — bounded two-span concatenation (SDK 0.30)

In addition to established self-append, assignment now accepts two
literal or whole-string operands:
```basic
A$=B$+C$
A$="Hello, "+NAME$
A$=B$+A$
```
Both operands are evaluated before any destination write. Each
length and their sum must fit the declared destination. The two
source spans are compiler-owned memory regions, not arbitrary
pointers. General concatenation is deliberately limited to two
literal/variable operands; numeric conversion, slices or CHR$ are
permitted through separate assignments. The existing self-append
A$=A$+CHR$(x), A$=A$+STR$(x) and previous bytecode stay unchanged.

Aliasing when the destination is the second operand requires a
right-to-left copy of its original characters into the final suffix
positions. This suffix is copied first, then the prefix forward.
The new length is published last; overflow faults APP_MEMORY and
rolls back the entire native event. Literal/variable regions are
disjoint except identical variable storage. No new ROM/service,
heap or native compiler. Shared APP locals 56–63 are serially
reused. The native VM budget and 2048-word limit remain.

GREET.BAS / GREET.ATX are a dual-mode example: one editable name
string, a derived greeting made using literal+variable then
self-append. In TEXT and GUI, changing the name changes the
greeting; clear via the GUI button. All UI is rendered by the
native ROM, not JavaScript application HTML.
