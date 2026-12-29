# Atlas BASIC App 0.11 — ASCII case conversion (SDK 0.32)

Only a complete assignment accepts `A$=UCASE$(B$)` or
`A$=LCASE$("AbC")`. Source is a whole declared string or printable
ASCII literal. Same-source assignment is allowed; bare UCASE$ and LCASE$
remain contextual variable names. No nesting, concatenation or Unicode.

Compiler checks source length 0..1024 and capacity before storing any
data. The bounded helper processes the string in ascending address order,
maps exactly the 26 target characters, and publishes length last.
An unsigned subtraction/range test implemented via signed comparison
checks the alphabet in eight ATX3 operations per character;
conversion itself is a fixed +/-32 only for the selected range.
The two helpers are emitted on demand. No ATX3 opcode or ROM changes.
APP_MEMORY rejects overflow and rolls back state. Event instruction
budget still applies; one full-length conversion is covered by tests.

CASECHK.BAS demonstrates normalized comparison while retaining input
as typed, one state and two ROM-rendered presentations.
The feature is not exposed by native batch BASIC.
