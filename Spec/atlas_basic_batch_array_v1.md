# BASIC batch compiler 0.7: fixed integer arrays

This is an increment of the PC BASIC-to-ATX2 crosscompiler. It
does not add instructions, ROM routines or an on-device compiler.
The original native BASIC interpreter independently supports a
larger array model; see its native array specification/tests.

## Supported compiled subset

`DIM A(6)` declares six 16-bit words (indices 0 to 5, not 0 to 6).
A DIM is a single top-level declaration, with one ASCII letter and a
literal count 1..32. It initializes all words to zero. A scalar A
and array A() are separate variables, as in the native interpreter.
Read using `A(expression)` and write using `LET A(expression)=value`
or `A(expression)=value`. Nested indices, scalar arithmetic,
conditions and FOR/WHILE bodies may use arrays.

The batch compiler deliberately refuses dynamic DIM counts,
redeclaration, DIM inside control blocks, multidimensional arrays,
undeclared arrays and excess compiled locals or instructions.
The native interpreter's extended dynamic DIM and repeated DIM
semantics are not claimed for this subset. All array words share
the existing ATX2 64-local-word budget with scalars. Numeric print
reserves slots 61..63; multiplication reserves 57..60; division/MOD
reserves 54..60; FOR/NEXT reserves 45..53. These overlap only where
the compiler's arithmetic temporaries deliberately reuse them.
The allocation guard rejects a program whose live user locals
would overlap any reserved slots. The ATX2 limit remains 1,020
instructions, so a program may exhaust code capacity before its
local-word limit.

## Code generation

There is no indirect guest memory instruction in this layer.
A literal in-range index emits direct local LOAD/STORE. Otherwise
the index expression is evaluated once, checked with unsigned
word comparison (negative signed words are out of range), and
dispatched through a balanced comparison tree. The valid path
requires at most five index decisions for a 32-element array.
The leaf consumes exactly the index and the assigned value when
applicable. No scratch slot is used by the array lookup, including
nested lookups. Invalid indices enter the existing bounded stack
fault path and discard buffered output; the existing ATX2 guest
reports ATX_STACK, not the native interpreter's specific range
diagnostic. The assignment's index is validated before RHS
evaluation. No guest memory outside the fixed local slot set is
accessible to compiled array code.

## Example

```basic
DIM A(6)
S=0
FOR I=0 TO 5
    A(I)=I*I
    S=S+A(I)
NEXT I
PRINT S
EXIT S
```

The existing SDK ARRAY.BAS compiles without modification and prints
each square and 55 as the sum. ARRERR.BAS faults at index 2 of a
two-word array, withholding preceding output.

## Verification

Host compiler: 23 unit groups including all prior scalar program
bytes matched against frozen 0.6, ten array successes, eight actual
transaction fault inputs and eleven compile-time rejection cases.
Four compiling weakened array implementations (off-by-one, signed
bound acceptance, misrouted branch, overlapping local allocation)
are rejected, plus a targeted MOD/array-capacity red/green test.

Actual independent guest assembly and CPU RTL: 279 scenarios,
5,961,145 real CPU RTL retirements (full suite). Array timing
ledger `atlas_basic_batch_array_cycles_v1.json` measures each ten
successes using the exact same ATX runtime and asynchronous
standalone CPU fixture; no physical or whole-board wait-state
claim. ARRAY.BAS: 561 generated ATX instructions, 3,311 VM steps,
489,458 CPU-clock/retirement observations; dynamic full 32-element
case: 552 ATX instructions, 2,691 VM steps, 382,866 CPU clocks.
Absolute values include guest loader/print work and are not a
comparison with the native BASIC interpreter.

The delivered 0.6 kit remains reproducible from the exact 0.6
compiler source in `Software/sdk/atlas_basic_06.py`; the public
0.6 archive SHA-256 is unchanged
`69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad`.
