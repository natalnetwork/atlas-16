# Candidate: native BASIC PRINT string literals

The numeric interpreter gains `PRINT "text"` (one literal only).
Printable ASCII 32..126 and doubled quotes (`""` inside a literal
encode one quote) are accepted. Empty literals print a blank row.
No trailing tokens beyond horizontal whitespace; tabs inside a
literal, missing/extra quotes and concatenation are errors.
Expressions/PRINT numeric behavior are unchanged. This is not
dynamic string variables, INPUT, concatenation or general app
compilation.

The interpreter still withholds **all** output on program error.
The 64-slot output list at 4512..4575 gains a parallel tag array
at 4800..4863 in exclusive, already-expanded foreground file
workspace. Tag zero is numeric and the output word is a 16-bit
value. Nonzero tag is raw source length plus one (including any
doubled quote pairs), output word is the immutable absolute address
of the literal contents. Empty strings have tag one. Every
committed output slot gets its own tag; stale tags beyond the
published count are ignored. The source remains immutable at
256..2303 until the shell finishes streaming the successful
result. No output bytes are published before successful completion.
The shell prints the exact ASCII literal (folding doubled quotes)
or uses the existing signed decimal formatter for numeric values.
No untrusted pointer is read: raw pointer/length derive solely
from the validated bounded line and source index.

Acceptance: independent descriptor/output expectations; ASCII quote
escaping, empty, whitespace, case preservation, max length/count,
mixed numeric and literal output, repeated/failed program, signed
FOR loop print, no source modification or unauthorised RAM; actual
Hack CPU RTL and exact linked shell transcript. No native dynamic
strings or hardware release claim.
