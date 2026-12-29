# SDK0.23 candidate: numeric expression evaluator in common ROM

SDK0.22 placed the entire native BASIC shell/control/condition/line/
numeric expression code in instruction page1. After string concatenation
page1 occupied 7835 of 8192 words. Common region used 21793 of 24576.
Move the complete contiguous expression evaluator from label BASIC_EXPR
through the boundary preceding SETUP_LOAD to the end of common region
after removing the existing monitor page. Both segment boundaries must
have explicit tail jumps; no arbitrary cut inside routines.

The evaluator is called from the native BASIC interpreter while page1
is selected. Common instructions are visible regardless of page; a
near jump into common does not change the selector. Numeric expression
continuation pointers are therefore still valid on return to page1.
All symbol references are resolved by the original partition/linker;
unresolved or non-direct cross-page references are rejected. Gate count
42 and redirected sites 66 unchanged. Page0, page2 word occupancy unchanged.
Not a new ISA or board programming file. Does not authorize a new caller
from an arbitrary bank without explicit continuation contract.

RED original partition BASIC_EXPR points at page1 PC31087. GREEN
BASIC_EXPR/BASIC_EXPR_FROM/BE_VAL common, BASIC_CONTROL/BASIC_LINE
remain page1. Common 21793->23115; page1 7835->6513, frees 1322 words.
Remaining common 1461, BASIC page1 1679, total overlay 9588. Pure
relocation exact ROM e42970f2f94f8689dcbeb3575efd9bd2fd3ca621d1ad97d98bc7cea89ba30eb3;
disk unchanged. Exact CPU/overlay RTL 1163 programs, 32377642 clocks,
16188821 retires, 3531596 guarded reads/1692860 writes, identical
to predecessor. Actual browser concat/STR/VAL/INPUT/MOD/prompt
passed. SDK22 original opt-in profile still byte-identical.

Exact pure relocation ATO1 native logical TEXT top matched SDK22
34,651,525 checks, 10,760,967 retirees, 8770 bank switches,
382 IRQs, 27 sectors, 368289 reads/10269 writes, monitor and
revoke. Same instruction count and hardware traffic, no new
selector overhead. Final SDK23 CHR common profile separately tested.
