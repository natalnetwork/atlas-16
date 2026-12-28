# Atlas BASIC native interpreter foundation 0.1 (numeric subset)

This isolated experimental **source interpreter**, not the Atlas BASIC
0.3 app crosscompiler, executes regular Hack machine instructions.
It is intentionally not linked into the full AtlasOS ROM. Its fixed work
area overlaps existing filesystem staging; a future combined profile
needs verified placement/ownership, ROM optimization and native file,
console and app services. Do not copy these absolute addresses into
the normal runtime or an active board. No device I/O is performed.

## Implemented source grammar

```text
program = { line, LF-or-CRLF }, [ line ];
line = [ assignment | PRINT expression | EXIT expression | comment ];
assignment = [ LET whitespace ], letter, "=", expression;
comment = "'" printable-or-tab | REM [ whitespace printable-or-tab ];
expression = term, { ("+" | "-"), term };
term = factor, { "*", factor };
factor = decimal | letter | "-", factor | "(", expression, ")";
letter = A..Z | a..z;
```

ASCII, case-insensitive keywords/variables, spaces and tabs between
tokens, mandatory whitespace after LET/PRINT/EXIT and REM if more
characters follow. No inline comment, unary plus, strings, memory
addresses, explicit line numbering, branches, loops, division, comparison,
user-defined functions, or ATX3 app drawing yet. Values are 16-bit
words, wrap modulo 65536. Multiplication exactly 16 mask rounds;
decimal literals 0..65535, arbitrary leading zeroes within the line
limit. Operators left associative, unary '-' highest precedence, then
'*', then '+' and '-'. Parentheses override. Variables must be assigned
before use; A-Z (26). Assignment after complete successful expression
only. PRINT yields a numeric word, not a rendered text string. EXIT
terminates immediately; remaining source is deliberately not executed
or parsed. End of source returns zero.

## Isolated test ABI (not physical or combined-ROM mapping)

| Address | Contract |
|---|---|
| 4096–4223 | One line ASCII words, max 128 |
| 4224–4249 / 4250–4275 | 26 values / assigned flags |
| 4280–4283 | line length, expression status, committed result, trusted return PC |
| 4284–4301 | scratch, source cursor; BASIC_EXPR_FROM enters with validated existing cursor |
| 4320–4383 / 4384–4447 | value / operator stack, depth 64 each |
| 4450–4453 | line return PC, status, last result, statement kind (1 assign, 2 print, 3 exit, 4 no-op) |
| 4454–4475 | line scratch |
| 4480–4485 | program return PC, source length, status, return word, committed output count, diagnostic line |
| 4486–4500 | program scratch |
| 4512–4575 | private numeric output buffer (max 64 words) |
| 6144–8191 | program ASCII words (max 2048) |

Max 256 logical lines, each <=128 chars; lengths are explicit. Source
memory always read-only. Source is copied one line at a time into the
line staging area. Variables persist between successful line evaluations;
the batch program initializes all values/flags before executing.
The parser's expected-value/expected-operator states and bounded
stacks reject malformed, unbalanced or unknown source. Invalid source
words (including embedded NUL or negative words) are not EOF.

Status: 1 success, 2 syntax/length, 3 overflowing decimal literal,
4 undefined variable, 5 expression stack capacity, 6 line/output
capacity. On expression failure the prior result remains unchanged.
On line error, prior result, statement kind and all variables remain
unchanged. Batch errors publish zero return/output count and 1-based
diagnostic line (0 for invalid overall length); the private work area
may still hold partial values, but these are not published as outputs.
No partial console printing. On success the numeric result/print count
are committed, caller can format those words. No host eval or execute.

## Tests

```sh
python3 Tools/test_atlas_native_basic_expr.py --rtl
python3 Tools/test_atlas_native_basic_line.py --rtl
python3 Tools/test_atlas_native_basic_program.py --rtl
```

Actual classic Hack CPU RTL, behavioral RAM fixture with guarded
accesses. Expression: 353 independent cases, 830,894 retires,
187,801 guarded reads, 72,597 writes; 523 ROM words including fixture
trampoline. Line: 516 sequential lines, 501,636 retires, 100,728 reads,
39,790 writes, 330 assignment writes; 981 ROM words. Program: 23
programs, 271,459 retires, 52,640 reads, 26,779 writes; 1179 ROM words
including fixture trampoline. Entire source and variables are checked
against independent expected cases; invalid assignments never modify
state. Examples include signed wrap, mixed precedence, nested
parentheses, 256-line and 64-output boundaries, malformed text,
unassigned variable and failed program output nonpublication.

Next: comparison/control-flow parse and bounded loop execution with
source-line index, longer identifiers/string values, native numeric
formatting and console, editor language service and program file
load, then real UI/API bindings or on-target ATX3 compile. Full
combined ROM, RAM bank placement, V1.0 fit and hardware remain open.

### Isolated condition routine, preparation for structured statements

`native_basic_condition.asm` accepts a numeric expression or one
top-level =, <>, <, <=, >, >= comparison. Signed ordering checks the
signs before subtracting, avoiding overflow in comparisons such as
-32768 < 32767; equality is raw 16-bit. No chained comparison or
relational operators within parentheses. Input length in 4280
and start cursor 4284; return PC 4580, status 4581, committed truth
4582 (0/0xffff); 4583..4595 scratch. Restores original source length,
preserves prior truth on failure, does not mutate variables or text.
Still no integrated IF/WHILE statement execution; this routine is
not linked in the numeric batch runner.

`python3 Tools/test_atlas_native_basic_condition.py --rtl`: actual
Hack CPU 1,813 cases, 2,725,811 retires, 563,839 guarded reads,
210,920 guarded writes. Independent signed oracle, all six comparisons,
random pairs, signed-edge cross-product, arithmetic truth, malformed
conditions, prefixed source ranges. 841 ROM words including expression
routine and trampoline.
