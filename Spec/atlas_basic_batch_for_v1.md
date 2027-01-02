# Atlas BASIC batch crosscompiler 0.6 — bounded FOR/NEXT

```basic
FOR A = 1 TO 5 STEP 2
  PRINT A
NEXT A
EXIT A
```

Prints 1, 3, 5 and returns 5. The 0.6 ATX2 crosscompiler evaluates
initial value, inclusive limit and step exactly once, in that order.
Default step +1. Signed ranges may count down, skip the entire
body, and terminate without wraparound at -32768/32767. NEXT
preserves the last actual control value; assignments inside the
body affect the next iteration. Zero step faults transactionally
as ATX_STACK under the existing ABI. Native interpreter status 9
has a distinct descriptive error; this is not a new ROM change.

TO/STEP are exact contextual words with horizontal separators.
NEXT requires the same variable. Nested FOR/IF/WHILE are supported,
up to four simultaneous counted loops and the existing depth 32.
As in the prior batch compiler, declare variables before entering
nested control blocks (e.g. B=0 before a nested FOR B). A top-level
FOR declares its control variable. An initialized variable may be
used in any loop. This intentionally preserves existing static
initialization rules rather than treating a skipped nested
declaration as a usable variable. Nine private words 45..53
(four pairs of frozen bounds and steps plus one transient next
value) are separate from arithmetic 54..60 and print 61..63.
Programs using FOR allow up to 45 user scalar words. The VM
instruction/step/output bounds are unchanged.

## Evidence

21 host groups, 128 randomized signed small-range reference cases,
signed boundary and zero-trip tests, nested four/invalid five,
frozen variable mutation, early EXIT, arithmetic/print slot independence,
two zero-step transactional faults. FORDEMO.BAS compiles without
source changes. Actual guest and actual CPU RTL: 261 cases,
4,377,375 RTL retired instructions. Separate 25-case
[cycle ledger](atlas_basic_batch_for_cycles_v1.json) covers 15
positive loop cases, 1,062,958 RTL retirements, reproducible with
`python3 Tools/test_atlas_program_rtl.py --basic-for-cycle-report /tmp/for.json`.
Previous 0.5 division ledger is byte-identical. FORDEMO has 255
static ATX operations, 514 executed VM steps and 86,336
asynchronous-fixture CPU clocks. Not a physical system timing claim
or a native on-device compiler.
