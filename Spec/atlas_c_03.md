# M11a — Atlas C 0.3: structured scalar console programs

Atlas C is the project-specific, bounded C89-inspired cross-compiler for
AtlasOS, built on the prior [0.2 language contract](atlas_languages_02.md).
This increment is not a full C89 implementation and does not provide
a host libc, a native C compiler, pointers, arrays or GUI applications.
The target remains the released ATX2 instruction format and SYS1–4.
No new CPU instruction, ROM modification, memory-mapped register or
external communication is required. The optional old SYS5–9 reference
graphics profile is still not the normal ROM or ATX3 app ABI.

## Source subset

- Exactly one `int main(void)` and explicit final `return expression;`.
  Initialized 16-bit scalar local declarations occur before statements:
  int, signed int, unsigned int, int16_t, uint16_t and equivalent short
  spellings signed/unsigned. No global or nested declarations, functions
  other than main, casts, pointers, automatic arrays or preprocessor.
- Braced if/else, while, for; the latter accepts scalar assignment or
  stand-alone ++/-- in initialization and step, or an omitted clause.
  No declaration in the loop header or comma operator. Omitted condition
  is always true, still subject to guest budget. Empty braced body allowed.
- break and continue target the **innermost** loop. Continue in for jumps
  to the step, then condition; in while it jumps to the condition.
  Both branches preserve balanced stack. Return in nested blocks remains
  unsupported; use a result variable and the terminal main return.
- Scalar assignment =, +=, -=, &=, |=, ^= and stand-alone prefix/postfix
  ++/--. Increment/decrement and assignment **not** permitted as value
  expressions; no evaluation order ambiguity. Plus/minus are modulo
  65536, including signed values, intentionally not ISO C signed overflow.
- Word expressions: +, -, &, |, ^, unary + - ~ ! and comparisons
  == != < <= > >=, logical && ||. C precedence from pycparser. Equality
  checks bits; relational comparisons use signed ordering except when
  an operand has explicit unsigned type (including U literal or OS
  query). The result of comparison or logic is a signed int **0 or 1**;
  direct condition branches can still consume raw EQ/LT FFFF/0. Short
  circuit: the second operand of && only executes if left is nonzero;
  the second operand of || only if left is zero. The compiler validates
  unreachable operands too. No multiplication, division, modulus,
  shifts, conditional ternary or assignment-as-expression yet.
- Decimal/hex/octal integer literals in 0..65535, optional U suffix,
  legacy unsuffixed word semantics. ASCII character constants with
  supported escapes. Only literal printable ASCII/LF text allowed in
  atlasos_print_text; no string objects, pointer or trailing NUL in guest.
  Explicit newline escape; no automatic LF. Adjacent string literals
  are processed by the parser; no arbitrary host file includes.

## OS API and emitted program

| Source call | Argument | Emitted service |
|---|---|---|
| atlasos_abi_version() | none | SYS1 version word 0x0100 |
| atlasos_version() | none | SYS2 OS word 1 in current reference |
| atlasos_capabilities() | none | SYS3 console bit 0 |
| atlasos_putc(code) | word | SYS4 one ASCII/LF character |
| atlasos_print_text("...") | literal only | repeated PUSH + SYS4 |
| atlasos_print_int(word) | word | inline signed decimal + LF, SYS4 |
| atlasos_print_word(word) | word | inline unsigned decimal + LF, SYS4 |

The include atlasos.h is a recognized declarative contract. No external
headers are read; there is no invoking a host C compiler and no
execution of host code. The parser is pinned to pycparser 3.00; CLI
writes exclusively to a new output path and returns 2 on error.

Source size <=16 KiB, AST <=4096, expression depth <=64, nesting <=32,
64 indexed scalar guest slots (61 if numeric formatting uses 61–63),
1020 emitted instruction records, stack <=64 words, runtime 4096 ATX
instructions, transactional console <=256 bytes. Literal output helper
checks printable ASCII/LF; invalid data, exceeded runtime budget,
stack/output fault or malformed program exposes no partial result.
No native direct IO operations, arbitrary MMIO or file write services.

## Verification

Reference test and actual assembled Hack guest:
`python3 Tools/test_atlas_c_m11.py`.
Real CPU fixture: `python3 Tools/test_atlas_program_rtl.py --c-m11-only`.
Old examples remain byte-identical across C/BASIC/Python; original tests
are not replaced. Example C89 source syntax can also be checked by GCC
without execution; the host ABI is not the intended target.

Examples: [CHELLO](../Software/sdk/CHELLO.c),
[CSUM](../Software/sdk/CSUM.c), [CBITS](../Software/sdk/CBITS.c).
Separate beginner volume [Atlas C](../Doc/AtlasC-Handbuch.md).
