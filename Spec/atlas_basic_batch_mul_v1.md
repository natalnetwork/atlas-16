# Atlas BASIC batch crosscompiler 0.3 — word multiplication

The native BASIC interpreter and BASIC APP crosscompiler already implement
multiplication; the older ATX2 batch crosscompiler did not. This incremental
extension is PC-side only; it does not add an on-device compiler, a new VM
opcode, an OS call, a ROM bank or hardware.

```basic
LET A = 6
LET B = 7
PRINT A * B
EXIT A * B
```

Compile with `python3 Software/sdk/atlas_basic.py EXAMPLE.BAS EXAMPLE.ATX`
and run the output on a compatible Atlas ATX2 guest. The compiler refuses
to overwrite files. The signed displayed result is 42; the exit word is
42. The existing `COUNT.BAS` compiles without source changes and prints
0, 1, 2, 30, 4 on separate lines, followed by exit status 42.

Multiplication binds more tightly than addition/subtraction and uses
16-bit modulo arithmetic (0xFFFF * 0xFFFF = 1). Unary minus and parentheses
bind more tightly still. Each inline sequence uses at most 16 rounds,
four private VM locals (57..60), and no new opcodes. Both operands are
already on the stack, so nested expressions cannot overwrite one
another. A file containing an arithmetic multiplication reserves
these four slots and limits user scalar variables to 57; numeric print
continues to reserve 61..63. Files without multiplication retain their
previous local-slot limits and emitter. Division, MOD, FOR, strings,
arrays and INPUT in the batch crosscompiler remain separate extensions.
The APP compiler and native BASIC interpreter are unchanged.

## Verification and cost

Red-green: fourteen prior missing-operator errors, then ten test groups
passed including 256 seeded random word pairs, register boundary,
precedence, negative and nested operands. Real Hack guest and RTL API
regressions: 231 cases each; RTL 1,777,485 retired instructions. The
separate measured RTL cycle ledger is
[atlas_basic_batch_mul_cycles_v1.json](atlas_basic_batch_mul_cycles_v1.json).
It measures the actual Hack CPU RTL with an asynchronous memory fixture,
not the full system or physical timing. The existing VM budget remains
4096 steps. This deliberately small software implementation gives a
working baseline against which constant folding, shared arithmetic
routines and future hardware acceleration can be compared. No switching
between compute paths without tests and measured cost.
