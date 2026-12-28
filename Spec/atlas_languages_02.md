# Atlas SDK 0.2 — structured control flow and decimal output

The existing ATX2 ABI is unchanged. BASIC, Python and C compile on a
modern PC/HPS; their emitted ATX2 is executed by the existing native
interpreter. No host evaluation, new CPU opcodes, new SYS calls,
new hardware addresses or physical board acceptance follows.

## Shared control-flow contract

Each statement works on 16-bit modular words and leaves the operand
stack balanced at its boundary. A condition is a single word
(nonzero means true), or a single comparison of two word expressions.
Comparison generates native EQ/LT and optionally NOT/SWAP; false
is zero and true is 0xFFFF internally. Comparisons are not general
value expressions in this version.

IF evaluates once and JZ jumps over its true block; optional ELSE
adds an unconditional JMP over the false block. WHILE loops back
to its condition with a backward JMP. Targets are absolute ATX
instruction indices patched by the shared emitter and validated
before emitting the file. A branch must target an existing
instruction, not a byte address or the position after the program.
No unresolved fixup may be serialized.

All three compilers allow nested blocks to depth 32. Initialize
variables before assigning them in a control block, so an skipped
branch does not accidentally define a variable. EXIT/return remain
top level only, with an explicit final return for C. No break,
continue, goto, function calls other than intrinsics, recursion,
for loops or implicit host actions. All execution is bounded by
the existing 4,096 ATX instruction budget; infinite loops fault and
discard buffered output, as do all other runtime errors.

| Construct | Atlas BASIC | AtlasPython | Atlas C |
|---|---|---|---|
| Conditional | IF X < 5 THEN … ELSE … ENDIF | if x < 5: … else: … | if(x<5){…}else{…} |
| Loop | WHILE X … WEND | while x: … | while(x){…} |
| Equality / inequality | = / <> | == / != | == / != |
| Other conditions | < <= > >= | < <= > >= | < <= > >= |
| Dynamic char | PUTC expr | atlasos.putc(expr) | atlasos_putc(expr) |
| Signed decimal + LF | PRINT expr | print(expr) | atlasos_print_int(expr) |
| Unsigned decimal + LF | PRINTU expr | atlasos.print_u16(expr) | atlasos_print_word(expr) |

BASIC is line-oriented, comments/blank lines allowed, no line numbers.
Python follows AST indentation, no chained comparisons, Boolean
expression operators, while-else or nested imports. C requires braces
on both branches and loop bodies, no nested declarations, and only
the previously defined main(void) and known intrinsic headers.

For relational comparisons BASIC/Python interpret each word as
two's-complement signed; equality tests its raw bits. In the narrow
C dialect relational comparison is unsigned when either expression
uses an explicitly unsigned local, U-suffixed literal or unsigned
AtlasOS query. This maps each operand through XOR 0x8000 then uses
the signed LT operation, preserving unsigned order. Other integers
are signed word comparisons. This is a deliberately explicit subset,
not full ANSI C integer promotions or CPython arbitrary integers.
Expressions still use modular addition/subtraction.

## Decimal formatting is compiled, not an OS operation

The common emitter consumes one stacked word. It reserves local
slots 61–63 for remainder, digit and leading-digit flag only if
numeric output is requested; a program using those high slots
and numeric formatting fails compilation. Otherwise all 64 local
slots remain available. Signed formatting emits a minus sign
for a negative word and computes its modular magnitude; -32768
has magnitude 32768. For each power 10000, 1000, 100, 10, 1 it
subtracts the power while the unsigned residue is at least that
large, counts the digit, suppresses leading zeros and emits ASCII
48+digit through existing SYS 4. It always emits the units digit
and LF. No divide operator, host printf or new OS service is used.

The longest output for one signed word is seven bytes (minus sign,
five digits, LF); unsigned is at most six. The code is inline and
counts against the existing 1,020 emitted instruction limit.
Runtime repeated output remains bounded by the 256-byte transactional
console and 4,096-instruction budget.

## Reproduce

Compile LOOPDEMO in three supported languages; output bytes are
identical and the program returns 42 after printing 12345 and LF.
NUMDEMO prints -32768 and 32768. BARDEMO is the separately enabled
graphics reference profile, four rectangles produced by a loop;
it is not executable in the text-only browser runtime.

```sh
python3 Tools/test_atlas_control_flow.py
python3 Tools/test_atlas_numeric_print.py
python3 Tools/test_atlas_program_guest.py --control-flow-only
python3 Tools/test_atlas_program_rtl.py --control-flow-only
```

## First restricted Jack client

`atlas_jack.py` is a separate Jack-syntax front end for ATX2, not a
replacement for the existing Jack-to-VM/Hack compiler. Exactly
`class Main { function int main() { ... } }` with scalar var declarations
(int/char/boolean), let, if/else, while, do and terminal return.
Jack-style expression order is left-to-right with parentheses; integer
literals 0..32767, `true` = 0xFFFF, `false` = 0. Unary - and ~,
+, -, &, |, =, <, > are available; Jack comparisons produce its actual
Boolean convention. Object instances, arrays, constructors, other
functions, libraries and arbitrary calls remain unsupported.

Whitelisted static intrinsics: AtlasOS.version(), abiVersion(),
capabilities(), putChar(word), printText("literal") (LF appended),
printInt(word), printWord(word); with explicit graphics-reference,
gfxWidth(), gfxHeight(), gfxClear(color), fillRect(...), present().
Only printText consumes a literal string; it creates no object.
The existing native interpreter still uses SYS 1–4 (or opt-in 5–9).

HELLO.jack and BARDEMO.jack yield the same ATX2 as the equivalent
BASIC source. LOOPDEMO.jack uses the standard Jack spelling i<6
rather than i<=5, so the bytecode is 36 rather than 38 instructions
but the output and return are identical. NUMDEMO.jack spells the
minimum signed word -32767-1 because Jack literals are limited to
32767; evaluating the equivalent BASIC expression yields identical
bytes. All four are host crosscompilers, no native Jack compiler.

```sh
python3 Software/sdk/atlas_jack.py Software/sdk/LOOPDEMO.jack JACK.ATX
python3 Tools/test_atlas_jack_sdk.py
```
