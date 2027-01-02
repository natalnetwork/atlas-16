# Atlas BASIC batch crosscompiler 0.5 — signed division, MOD and conditional EXIT

The existing PC-side ATX2 batch compiler now accepts signed word division
and contextual infix MOD. No new instructions, OS service, ROM code, or
FPGA feature is required. Native BASIC interpreter and APP compiler
remain independent implementation paths. For example:

```basic
LET A = -9
PRINT A / 2
PRINT A MOD 2
IF A MOD 2 = -1 THEN
  EXIT 42
ENDIF
EXIT 0
```

Division truncates toward zero; MOD is the signed remainder
`A - trunc(A/B)*B`. Thus -9 / 2 displays -4, -9 MOD 2 displays -1.
The word -32768/-1 wraps to -32768 and its remainder is zero.
Multiplication, division, MOD have equal precedence, left associative.
The infix MOD word requires horizontal whitespace on both sides, but
scalar MOD remains valid in operand or assignment position as in
the native dialect. EXIT is now legal inside IF/WHILE and returns
immediately, without executing any subsequent instruction.

The compiler emits a single shared divider with sixteen restoring
rounds; each invocation uses evaluated operands and an exact checked
return identifier (bit 15 selects MOD). Seven slots 54..60 are reserved
when division is used, separate from numeric printing's slots 61..63.
Multiple operations and nested operands reuse the bounded serial
routine rather than duplicate it. Existing ATX2 faults expose no buffered
output; a zero divisor deliberately triggers ATX_STACK, not a new
native error code. The source interpreter's more specific
division-by-zero diagnostic remains separate. Future ATX ABI work may
provide a separate descriptive arithmetic fault; no silent value or
unsafe OS call is substituted.

Limits remain 1,020 static VM instructions, 4,096 VM steps, 256
buffered output bytes and 64 locals (54 user words with division),
with existing static and runtime validation. The supplied
DIVDEMO.BAS and MOD.BAS now compile without changing either source;
their result and output match the language tests.

## Evidence

18 host test groups, 138 signed input pairs tested with both operators
(276 results), nested and chained expressions, contextual MOD and
early EXIT, slot bounds, and four zero-divisor fault fixtures; six old
accepted SDK batch sources remain byte-identical. Native guest and actual
CPU RTL: 244 cases (including new transactional faults), 3,301,223
retired instructions on RTL. Old APP/SDK/graphics and control-flow
regressions passed; the 0.4 paired multiplication ledger unchanged.
The [cycle ledger](atlas_basic_batch_div_cycles_v1.json) is reproducible
with `python3 Tools/test_atlas_program_rtl.py --basic-div-cycle-report /tmp/div.json`.

| Program | ATX instructions | Executed VM steps | Fixture CPU clocks |
|---|---:|---:|---:|
| EXIT 9 / 2 | 118 | 585 | 87,645 |
| EXIT -9 / 2 | 120 | 597 | 89,243 |
| EXIT 14 / (5 MOD 3) | 127 | 1,192 | 171,473 |
| DIVDEMO.BAS | 622 | 3,498 | 513,136 |
| MOD.BAS | 926 | 3,599 | 543,655 |

The cost is measured in the real CPU RTL asynchronous-memory fixture;
not the whole system or physical FPGA. These are baseline numbers for
future constant division, strength reduction and shared print optimization.
