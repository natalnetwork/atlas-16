# M11f — Atlas C 0.8: structured early value returns

Extend C 0.7 without a new opcode, ROM change, callable binary ABI,
hardware claim or relaxed source bounds. Keep one exact entry and
acyclic inline expansion. A value return is valid inside a braced
if/else/while/for body. Every syntactic fall-through from a function
must have an explicit value return: an if with both arms returning
counts, but loops conservatively may fall through even if a constant
condition appears to be true. Braces and declaration restrictions stay.
Statements following a definitely returning statement in the same
block are rejected. Unselected branches are still compiled/checked.

Approach: maintain a separate list of unresolved return jumps for
each expanded helper and main. Evaluate return expression once,
leave exactly one word, then jump to that function's own continuation.
A final top-level return falls through without an extra jump.
Main's continuation is its single HALT. Helpers join immediately
before caller continuation; restore caller's name, return and loop
contexts. No dynamic return address or additional memory word.
Alternative multiple HALTs could disrupt the shared builder's final
HALT contract; a general CALL/RET ABI is a separate milestone.

Acceptance: paired true/false branches, both-arm returns, nested
helpers in return expressions and below existing caller operands,
argument order, loop return vs break/continue, no-return rejection,
void return rejection, unreachable code rejection, dead-branch
validation, fault transactionality, legacy byte identity. Exercise
reference runtime, actual assembled guest, CPU RTL, packaged offline
browser with new C example and independent source compilation.

## Verification and example
`CRETURN.c` demonstrates a bounded numeric clamp, returns 42 from
the upper-bound branch. Test with `RUN CRETURN.ATX` or read the
source using `OPEN CRETURN.C`; C08.IMG is embedded in the kit.
`Tools/test_atlas_c_m11f.py` validates all cases against independent
expected results and the native guest. `Tools/test_atlas_program_rtl.py
--c-m11f-only` drives actual CPU RTL with a bounded asynchronous
RAM fixture. This is not a fitted FPGA or physical cycle result.

## Paired performance measurement
The same result-local and early-return clamp forms use the same ROM
and actual CPU RTL with asynchronous RAM/ROM (no hold). Entry
trampoline through KEY_POLL, including interpreter setup/return;
identical input, result and empty output. Clock count equals retired
CPU instructions in this test fixture only, not a whole-system
synchronous/physical timing model. For -7 / 21 / 73 the baseline
3983 / 4033 / 4266 clocks become 3134 / 3512 / 3544. Each early-return
form saves three static ATX instructions and one local word. Source
forms differ; this is not a general compiler performance claim.
Machine-readable [pairs](atlas_c_08_cycle_pairs.json) via
`Tools/test_atlas_program_rtl.py --c-m11f-only --cycle-report Spec/atlas_c_08_cycle_pairs.json`.
