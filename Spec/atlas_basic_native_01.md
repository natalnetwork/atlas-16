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

## 0.2 structured program and unified shell candidate

native_basic_control.asm builds an exclusive line index **before**
executing source. It supports the earlier numeric statements plus
IF condition THEN / ELSE / ENDIF; WHILE condition / WEND.
Conditions are the previously documented expression or signed
comparison. Keyword boundaries are exact, horizontal whitespace and
ASCII case fold accepted. IF/WHILE require nonempty condition; THEN final
token. ELSE/ENDIF/WEND must be standalone. Maximum block depth 32.
Pre-pass validates ASCII, line boundaries and complete nested block
structure including after EXIT or in skipped blocks. Normal statement
syntax and arithmetic in nonexecuted branches are not evaluated.
False IF jumps to ELSE body or after ENDIF; reached ELSE jumps after
ENDIF; false WHILE jumps after WEND; WEND jumps to WHILE condition.
Caller supplies reachable-line budget 1..8192, every reached ordinary,
control or blank line consumes one. Status 7 indicates budget exhausted,
diagnostic current line and zero result/output count. EXIT immediately
stops execution after successful structural prepass. Bounded nested
loops, no dynamic native code or device access.

The earlier isolated numeric program entry is preserved. New structured
entry BASIC_CONTROL uses the same 4480..4485 result ABI, 4600 read-only
budget, 4601..4640 scratch, 4641..4672 structural stack. Compact 7-word
records at 2304..4095 (formerly 8192..9983): source offset, length, kind (0 ordinary,
1 IF, 2 ELSE, 3 ENDIF, 4 WHILE, 5 WEND), condition start, condition
end-exclusive, target record pointer, diagnostic line. Targets patched
only by pre-pass, never by BASIC source addresses. The record region
stays below the console shadow and the mounted directory cache; it reuses closed-app/sector scratch only after verified file read. 105 programs, 2,222,980 actual
Hack CPU RTL retires, 481,679 guarded reads, 210,946 writes, 7,049
index word comparisons against independent structural oracle.

### Native BASIC shell and shared ROM profile

BASIC NAME.BAS is a TEXT-mode command, verified AtlasFS read path
and 2048-byte unpack limit. No explicit PC compilation needed for
this numeric dialect. Guest unpacks little-endian file bytes from
4096..6143 into 256..2303 before the interpreter reuses packed
file/ATX work area. No filesystem operation during execution,
timer IRQ only touches private HAL words. Fixed 2048 reached-line
budget for shell. No partial output on error; signed decimal
formatter produces -32768..32767. BASIC OK <return> or
BASIC ERROR <status> LINE <1-based line> followed by prompt.
Outside TEXT or busy mode: BASIC NEEDS TEXT. File errors use
existing MOUNT/READ errors, no interpreter result.

Native shell status publication 9990..9993 (status, return, count,
error line) is disjoint from file staging, index and text shadow. RAM9994..9997 temporarily preserve the four persistent AFN1 fields (3000,3001,3034,3035) across structured BASIC; no active app or sector transaction overlaps this phase.
Cleared at each valid BASIC/usage command; set only after actual
interpreter returns. Core 4482..4485 may contain staged file bytes
before execution and is not public shell status. Source staging and
ATX work are exclusive foreground; subsequent RUN initializes
its own state. Shell scratch 4673..4707; state17 cooperative
console output. No change to physical address map or application
ATX3 ABI. Program source is read-only throughout execution.

Build profile --native-basic with compact TEXT apps: 31,832 ROM
words. Union with --app-gui selects compact checked cold banner,
static desktop scene and bounded folded shell matchers; 32,079 words,
689 spare (FreeSans Regular 14 px test font). Shared GUI widgets
remain ROM-resident; desktop tables reinitialized only during DESKTOP,
folded command copy leaves original input unchanged. The GUI/TEXT
ATX3 crosscompiler continues to work, but the native numeric source
interpreter cannot yet create or run APP/ON/DRAW source directly.
Further language expansion, editing in guest, source compiler and
SD writes remain open. No claim of full GFA BASIC.

Linked shell oracles: 17 cases each TEXT and unified, 1,793,952 and
1,803,104 actual Hack instructions, repeated native BASIC/RUN/native
TEXT app, real AtlasFS checksum and corrupt file rejection, signed
numeric output, mode gates, budget. Offline unified full ROM browser
tested BASIC COUNT.BAS and BAD.BAS followed by native GUI/TEXT
applications; direct source and app events do not overlap.
Full physical FPGA/timing acceptance remains open.


### 0.2.1 foreground ownership correction and compact ROM

The old structured source and index positions 6144..8191 and 8192..9983
overlapped the mounted directory cache 6912..9215. A subsequent DIR or
MORE could read overwritten names while the validated count remained
unchanged. The reduced fixture reproduced it before the correction.
Structured interpreter source is now 256..2303, index 2304..4095.
The separate original BASIC_PROGRAM isolated numerical entry retains
its original mapping. The structured shell executes only after the
verified read completes; the sector buffer and unloaded app work area
may be reused. Save committed AFN1 marker, bank selector, ascent and
line height at 9994..9997 before indexing and restore on every return.
No change to the ABI, physical MMIO or language grammar.

The current complete candidate links at 28,282 words, 4,486 free;
the 32,079-word SDK 0.5 image is historical. The 105 control cases
were rerun after relocation on actual CPU RTL (2,222,980 retires,
7,049 exact index words), the linked shell 19 cases include success
and failure beyond 200 source lines, poisoned directory and loaded
font metadata. The SDK0.5.1 exact embedded core integration test runs
an independently packed 128-entry volume, DIR, BASIC, MORE, FONT,
ASM/DISASM, custom BOTH app, F1/ESC and complete static DESKTOP raster.
No browser UI or physical FPGA timing qualification is implied.

### Optional M8-BASIC-DIV1: signed integer division
Build flag `--native-basic-division` enables `/` at the same
precedence as multiplication, left associative. Operands are signed
16-bit words, quotient truncated toward zero, result wraps modulo
65536. For example `PRINT -9/2` prints -4, `PRINT 9/-2` prints -4,
`PRINT 1+12/3*2` prints 9. -32768/-1 wraps to -32768.
Division by zero reports status 8, including inside a condition;
the program's previously buffered print output is not published.
A separate opt-in extension avoids changing already distributed
SDK0.5.1/0.6 builds. The routine uses sixteen restoring binary
division rounds, no native multiply/divide instruction, scratch
4294..4298 and 4300 only. CPU RTL expression fixture passed 623
cases; the linked full editor/BASIC functional guest passed file
evaluation, fault rollback, and preserved font and directory.

## SDK0.13 native data extension, three-page emulator candidate

See [atlas_basic_native_arrays_strings_v1.md](atlas_basic_native_arrays_strings_v1.md).
The optional native interpreter now supports count-based DIM A(n) for
1..32 cells, checked index expressions, A$ string variables, immutable
literal/copy assignment, PRINT A$, LEN(A$). Base scalar/loop/output
limits unchanged. App compiler continues its existing separate profile.
Direct editor BASIC testing creates a separate functional guest with
verified snapshot and read-only single-file image, not on-target write.
Physical FPGA qualification remains open.
