# M11d – Atlas C 0.6: checked local arrays

Extends [Atlas C 0.5](atlas_c_05.md). The PC crosscompiler emits the
unchanged ATX2/SYS1–4 format and runs on the existing SDK32 ROM.
There are no pointer operations or new guest instructions.

## Language

Declare a fixed one-dimensional local array, of any previously supported
16-bit scalar type, before statements in main. The size is an integer
literal (decimal, hexadecimal or octal) in 1..16, and a brace initializer
is required. Evaluate initializer expressions in order, referencing only
already declared locals. Unspecified trailing elements are zero.
Excess elements, designated initializers, self-reference, pointers,
variable size, multidimensional arrays and bare array names are rejected.

```c
int scores[4]={9,12,15,6};
int i=0;
int total=0;
for(i=0;i<4;i++){
    total+=scores[i];
}
```

The subscript is evaluated as one 16-bit word; valid values are 0 through
size-1. Array elements have the declared signed/unsigned type. Reads,
assignments, all supported compound assignments, and standalone
increment/decrement work for scalar and array elements alike. No increment
inside an expression, no side-effecting index assignment. A valid subscript
is evaluated once per array access or compound update.

All array and scalar declarations share the same 64 consecutive local
words, or 61 with numeric print, 57 with multiplication/shifts, 55 with
division/remainder. All code, stack, output and step bounds still apply.
A large series of operations may exceed them even with few local words.
Out-of-range evaluation is a transactional ATX_STACK failure (or budget
failure if the VM budget expires first), never unchecked memory access;
buffered output is not published. Skipped short-circuit expressions do
not access an array.

## Code generation

The compiler allocates a base local slot and size. ATX2 has only direct
local indices. Rather than exposing arbitrary guest memory, emit a
bounded compare chain: DUP the index, push a literal candidate, EQ, JZ.
On a match DROP the index, LOAD or STORE that fixed slot, JMP to the end.
On no match use the existing DROP loop until the existing fault fires.
Assignment places the index and value on the stack, then SWAP so the
index is on top. Compound assignment keeps one duplicate index beneath
the old value and right operand, then stores through the same dispatcher.
Nested expressions need no array scratch slots. Ordinary scalar bytecode
is unchanged. Linear code grows with size; the bounded VM remains in force.

## Acceptance

- `python Tools/test_atlas_c_m11d.py`: independent expected values, native
  assembled guest, rejection and transactional fault tests; 386 earlier
  C programs byte-identical.
- `python Tools/test_atlas_program_rtl.py --c-m11d-only`: actual Hack CPU RTL.
- `python Tools/package_atlas_c03.py SDK32.zip C06.zip --m11d`: C06.IMG
  embedded by default, including CARRAY.C and CARRAY.ATX and all older
  examples; offline runtime unchanged except embedded disk and labels.
- `python Software/simulator/test_atlas_c03_sdk32_browser.py C06.zip SDK32.zip --chromium ... --m11d`:
  actual extracted runtime, example output, own compile/copy, bounds fault,
  demo restoration.

No FPGA programming, hardware timing, native C compiler, pointer ABI or
GUI compatibility is claimed. See [CARRAY.c](../Software/sdk/CARRAY.c).
