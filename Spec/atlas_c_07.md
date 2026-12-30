# M11e — Atlas C 0.7: bounded local functions

Extends [Atlas C 0.6](atlas_c_06.md). The host compiler emits the same
ATX2 bytecode, SYS 1–4 and ROM; no new opcodes, runtime call stack,
hardware ABI, C GUI or on-target compiler.

## Language and entry

One exact `int main(void)` and up to eight named helper definitions
per source unit, before or after main. Helpers return a supported
16-bit scalar (int, signed, unsigned, int16_t, uint16_t), and take
either `void` or one to four distinct named 16-bit scalar parameters.
No prototypes, globals, variadic arguments, pointers, array parameters,
qualifiers, storage specifiers or external/linkable functions. Names
may not shadow helper names or the reserved entry/intrinsics.
All helper definitions must be reachable from main in the compiled
source (even a short-circuited branch is type/shape checked).
Direct and mutual recursion are rejected; maximum expansion depth 8.

The existing body rules apply separately to each function: initialized
local declarations before statements, braced control blocks,
checked arrays, loops and supported AtlasOS intrinsics. Exactly one
explicit final value return at the function's top level. No early
return, nested declarations or C void helper. A helper may be called
as a value expression or a standalone statement (result discarded).
A caller local is invisible inside the callee; parameters and callee
locals are separate words. They initialize on every execution, even
inside a loop. No side-effecting assignment/increment as expression.

```c
int add(int a, int b) { return a + b; }
int twice(int n) { return add(n, n); }
int main(void) { return twice(21); }
```

All argument expressions are evaluated exactly once, left to right,
in caller scope. This explicit dialect rule is not ISO C's unspecified
argument evaluation order. Each argument is passed by word value,
without copying back. Signedness of the declared parameter governs
its use within the helper, and the declared return type governs the
call expression in its caller. Same 16-bit modular representation;
no widening/truncation or signed-to-unsigned conversion changes bits.

## Inline expansion convention

Acyclic calls are expanded at each syntactic call site, not linked.
Evaluate arguments on the existing operand stack; pop them in reverse
order into distinct fixed local slots. Compile the callee body using
only its parameter/local name map; separate loop break/continue scope.
A declaration reserves its contiguous slot(s) before its initializer
so nested calls cannot overlap its allocation. Caller values remain
below callee evaluation on the operand stack. Final helper return
leaves exactly one word; standalone invocation drops that word.
Only main's return emits HALT. This is a compiler-internal convention,
NOT a binary callable ABI or general CALL/RET mechanism.

Each syntactically expanded site reserves its own locals for this
program, including nested parameters and arrays. Executing the same
site in a loop reinitializes its slots. A later site consumes separate
slots, even if a previous site has finished. This conservative strategy
makes aliases impossible but can exhaust the bounded capacity quickly:
64 total words, 61 with numeric print, 57 with multiplication/shifts,
55 with division/remainder. Scratch words remain disjoint; operations
finish before the caller proceeds. Code 1020 instructions, stack 64
words, run budget 4096 steps, output 256 bytes. Code exceeding a static
bound is rejected; runtime overflow/budget/zero division/invalid
subscript failures retain transactional ATX output semantics.

## Verification and kit

`Tools/test_atlas_c_m11e.py`: reference and assembled native guest,
nested arguments, recursion rejection, word return signedness, repeated
site execution, caller isolation, array initialization, output order,
short circuit, faults, unchanged prior binaries.
`Tools/test_atlas_program_rtl.py --c-m11e-only`: actual CPU RTL.
`Tools/package_atlas_c03.py SDK32.zip C07.zip --m11e` embeds C07.IMG
as the default disk; CFUNC.C and CFUNC.ATX plus all six previous C
examples. `Software/simulator/test_atlas_c03_sdk32_browser.py C07.zip
SDK32.zip --chromium ... --m11e` tests extracted offline browser,
source OPEN and native RUN, independent own compilation and fault
recovery. No FPGA release or on-device native compiler.
