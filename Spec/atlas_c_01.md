# Atlas C 0.1: first bounded cross-compiler subset

> Historical 0.1 grammar. The tested structured control and numeric output
> extension is documented in [Atlas SDK 0.2](atlas_languages_02.md).

Goal: executable C source through the same ATX2 OS API as Atlas BASIC
and AtlasPython. This is deliberately restricted C syntax, not full C89
or a native on-machine compiler; no C standard library. The parser is
pycparser 3.00 on the modern PC, no host C compilation, execution,
preprocessor, file includes or user-defined host calls. The only accepted
include lines name atlasos.h or atlasos_graphics_draft.h, as declarative
intrinsic contracts, not arbitrary paths.

Exactly int main(void) with initialized scalar local declarations (int,
unsigned int, signed int, uint16_t, int16_t), assignments, calls to the
known API and an explicit final return. At most 64 locals, source 16 KiB,
AST 4096 nodes, expression depth 64. Integers are 16-bit modular words;
C integer literal decimal/hex/octal and U suffix. Single ASCII char or
supported escape; +, -, unary +/- only. No pointers, arrays, functions
other than main, loops, branches, strings, macros, globals, casts,
multiplication, variadics or recursion.

Default API1.0 SYS1..4, explicit --graphics-reference emits draft SYS5..9.
Graphics reference compiler never touches target or host MMIO; reference
queue effect only, experimental native ROM currently separately qualified.
Return value and printed char semantics same as other languages.
No output file overwrite. Tests: byte-identical BASIC/Python/C HELLO
and GFXDEMO, API1.0 and graphics version/geometry, wrapping/locals and
strict rejection of unsupported source, limits, includes, calls.
