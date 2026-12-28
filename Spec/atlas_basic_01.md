# Atlas BASIC 0.1 — source language and compiler contract

> Historical 0.1 grammar. The tested structured control and numeric output
> extension is documented in [Atlas SDK 0.2](atlas_languages_02.md).

A small, GFA-inspired structured syntax, not a GFA BASIC compatibility
implementation and not a full native on-machine interpreter. The
compiler runs on a modern PC or HPS with Python 3.10+ and produces ATX2
for the existing native AtlasOS interpreter, with no new OS API IDs.
Source never executes as host Python; there is no eval or host-call
opcode. Keywords and identifiers are ASCII case-insensitive.

## Grammar (line-oriented)

```text
program    = { line, end-of-line }, [ line ] ;
line       = [ comment | statement ] ;
comment    = "REM", [ whitespace, printable-text ] | "'", printable-text ;
statement  = [ "LET" ], identifier, "=", expression
           | "PRINT", string
           | "EXIT", expression ;
expression = factor, { ( "+" | "-" ), factor } ;
factor     = decimal | identifier | query, "(", ")"
           | "-", factor | "(", expression, ")" ;
query      = "OSVERSION" | "OSABIVER" | "OSCAPS"
           | "ABIVERSION" | "CAPABILITIES" ;
```

Whitespace (space/tab) between tokens; a single statement on a line,
blank lines and whole-line comments permitted. No line numbers or
colon-separated statements. Decimal literals are 1–5 digits, 0..65535;
identifiers start with A–Z, followed by A–Z/0–9/underscore, max 32
characters, not a keyword or query name. An identifier must be
assigned before its first read; variables are 16-bit words and
case-insensitive. Arithmetic is modulo 65536, addition/subtraction
left-associative, unary minus and parentheses bind tighter. Quoted
printable ASCII strings use doubled quotes for a literal double quote.
PRINT always includes a newline; no numeric PRINT yet. EXIT returns
a word; no subsequent executable statement allowed. Implicit return 0
at end of source, with comments allowed after EXIT.

| BASIC | Native ATX2 emission |
|---|---|
| decimal | PUSH word |
| identifier | LOAD slot |
| LET identifier = expr | expr then STORE slot |
| + / - | ADD / SUB |
| unary -x | PUSH 0, x, SUB |
| OSABIVER() / ABIVERSION() | SYS 1 |
| OSVERSION() | SYS 2 |
| OSCAPS() / CAPABILITIES() | SYS 3 |
| PRINT "literal" | PUSH character, SYS 4 per character including LF |
| EXIT expr | expr, HALT |

Limits: 16,384 ASCII bytes of source (including comments), no control
characters other than tab/CR/LF, 4,096 tokens, nesting depth max 48,
64 local slots, 1,020 emitted instructions, 256 output bytes including
LF, existing ATX2 runtime stack and instruction budget. Unknown syntax,
undefined variables and exceeded compiler limits are diagnosed at
compile time; malformed binaries still rejected by the native runtime.

## Native program and compilation

```basic
PRINT "HELLO ATLAS16"
LET RESULT = 41 + OSVERSION()
EXIT RESULT
```

Actual compiler, Linux or Windows PC:

```text
python3 atlas_basic.py HELLO.BAS HELLO.ATX
python3 atlasfs.py pack MYDISK.ATLASFS HELLO.ATX=HELLO.ATX
```

The example is 34 instructions (16-byte header + 34 × 4 bytes = 152 bytes).
Use an API-enabled AtlasOS ROM, load the AtlasFS image, MOUNT then
RUN HELLO.ATX. Output HELLO ATLAS16 and return word 42. The equivalent
AtlasPython source emits exactly the same bytes. This is native
interpreted ATX2, not direct Hack assembly generation or a new CPU
instruction. Both compilers share atlas_os_api.py; underlying execution
and memory map are unchanged.

Not yet supported: branches, loops, procedures, array and string
variables, numeric formatting/input, editor, native compiler,
filesystem/network/graphics/audio services not yet allocated in the
API. No physical deployment approval implied.
