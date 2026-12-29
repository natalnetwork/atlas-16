# Candidate: native counted BASIC loops

Atlas BASIC's direct source interpreter should support the same
integer counted-loop behavior as the documented PC App compiler:
`FOR A = expression TO expression [STEP expression]` followed by
`NEXT A`. The control variable is one ASCII letter A..Z, case
insensitive, as for existing native numeric variables. NEXT requires
the matching variable and no trailing tokens. TO and STEP are exact
case-insensitive words delimited by space/tab; all expression syntax
and signed 16-bit arithmetic otherwise remain the existing native
parser. The initial value is assigned before evaluation of upper bound
and step. Both are evaluated once, with default step +1. Explicit
step 0 is an error (status 9); no partial output is published.

Enter only if the initial value is in the signed inclusive bound in
the direction of the step. NEXT adds the frozen step only when the
signed sum does not overflow and remains within the bound; otherwise
the loop exits leaving the last actual control value. A body can
explicitly assign its control variable (the next increment uses that
value). Nested FOR/IF/WHILE uses the existing 32-block structural
limit, with frozen limit/step stored in the matching NEXT record,
not global variable-dependent slots. A reachable FOR inside an
outer loop reinitializes its own frozen fields each entry. Skipped
blocks still require valid structural header separators and matching
NEXT; arithmetic evaluation remains reachability-dependent just
as in IF/WHILE. A zero-trip loop still assigns its initial value.

No new hardware, no BASIC APP on-target compilation, no writable disk.
Record kinds 6/7; existing 7-word index stride unchanged. Record 3/4
are FOR variable number/initial-expression start. NEXT's 3/4 are
variable number/zero before execution, frozen bound/step after FOR
has been evaluated; links 5 point to after NEXT/from NEXT to FOR.
The fixed independent source area is not modified. Scratch in
4673..4687 is exclusively interpreter-owned during execution and
borrowed by shell decimal formatting only after interpreter returns.

Acceptance: isolate actual native CPU with program and independent
output oracles, malformed structure, zero/budget/undefined errors,
nested loops, signed extrema and signed step overflow; compare all
legacy WHILE/IF records and examples; run actual Hack CPU RTL with
bounded memory guards, then full linked runtime with editor, GUI, and
existing source behavior. The optional profile must fit 32K instruction
ROM without removing features. Timing/physical board acceptance
remain separate.
