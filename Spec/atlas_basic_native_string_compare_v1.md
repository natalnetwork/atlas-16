# Atlas BASIC native string relations (SDK 0.15)

Opt-in native BASIC source interpreter, not App BASIC compiler.
Supports existing IF/ELSE/ENDIF and WHILE/WEND conditions:
```text
condition = expression [ comparison expression ]
          | stringoperand comparison stringoperand
stringoperand = stringvar | literal
stringvar = letter "$"
comparison = "=" | "<>" | "<" | "<=" | ">" | ">="
```

Two string operands must be simple already-defined string variables
or printable ASCII literals. Variable names and keywords remain
case-insensitive; **string contents are case-sensitive**. Comparison
uses decoded ASCII character ordering. Two equal contents compare
equal even if descriptors/addresses differ; if one is a prefix of
the other, the shorter string is smaller. Empty strings valid.
Doubled quote pairs are one decoded quotation mark. Comparison
operators inside a literal are data, not relation tokens.
A bare string truth test, mixed string/numeric operands or nested
string functions in a comparison yield syntax/type error 2.
Undefined string variable in an otherwise typed string relation
yields status 4. Assign slice result to a variable first. Ordinary
numeric comparisons and nonzero numeric truth tests remain signed
and unchanged. No general string comparison inside numeric PRINT
or numeric assignment expression, no INPUT, no dynamic heap.

## Implementation

`Tools/atlas_basic_string_compare.py` extends the existing bounded
native condition evaluator. The scanner finds only a top-level
comparison outside parenthesis and intact quoted literal;
escaped quote pairs are skipped. The operand parser probes
string type and bounds, never evaluates an undefined numeric
scalar as a string, and rejects mixed types before the numeric
path. Bare string conditions are rejected. Numeric-only conditions
fall through to their exact original evaluator.

A string variable references its original immutable source
descriptor (RAM 256..2303, descriptor slots 5728..5805).
Literal operands are bounded spans of the current copied source
line 4096..4223, consumed immediately and never stored as variable
descriptors. Both spans retain raw start/end and decoded length.
Advance each span by one decoded byte (two raw bytes for quote pair)
without mutating source. ASCII codes 32..126 fit checked signed
subtraction; first unequal character determines order, then
shorter prefix, then equality. The original signed relational
outcome branches are reused; the equality/inequality pre-dispatch
is explicit for unequal strings, so <> works in both directions
and = is false for either unequal order. Length/extent and source
line return state are kept within the existing interpreter region.
Private scratch 5830..5846; slices scratch/descriptors unchanged;
no physical or guest-exposed register changes.

Source example CMP.BAS compares equal slice descriptors, case,
quotes, embedded comparison signs and an actual string WHILE.
CMPERR.BAS mixes A$ and numeric value, expects error2/line3
with no buffered Withheld output. Syntax profile unchanged from
SDK14; already highlights IF/WHILE and string slices.

## Verification

Expected red baseline prior SDK14 condition evaluator fails
string comparisons. Green 377 functional native programs,
5979670 actual Hack instructions, 5276 isolated ROM words.
Independent Python lexicographic oracle for 84 random strings
and all six relations; include variable/literal combinations,
empty strings, quotes, embedded operators and THEN, prefix,
case, while, mixed type and undefined errors. Prior slices,
strings, arrays and literal output tested.

Exact partitioned synchronous CPU+overlay RTL 647 programs,
22249922 clocks, 11124961 retirements, 2409648 guarded reads/
1140301 writes, 7049 index words, 147456 verified loader checks.
Prior SDK14 pinned image and disk reproduced byte-identically.
New image SHA
e32419f14192efee0aa0c60cb2241cbf0f21d90750bb5bb7a9c2e0c5f516d789,
disk SHA 207aba9f92fb2edce1a2a737e69100e9bc2fe441375421418487ec5e5be0b412.
Common 21755, pages 5589/5843/2886, page1 +521, 10258 free
across active pages. Functional PC preview; no physical release.

Exact native TEXT top via read-only ATO1 lease also passed 42388867
checks, 13256954 retires, 140 bank switches, 482 IRQs, 47 sectors,
447849 protected DDR reads/10269 writes. CMP.BAS returns 15;
CMPERR.BAS reports syntax 2, line 3. Chromium command and direct
TEXT+GUI editor passed; prior BASIC, highlighting, cancel, desktop,
history, Writer font selector and PDF regressions pass.
