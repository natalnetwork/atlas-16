# Atlas BASIC native string INPUT and bounded immutable arena (SDK 0.19 PC candidate)

## Language and ownership

INPUT A$ or INPUT "Label";A$ accepts zero to 32 actual printable
ASCII characters including spaces and quotes. The '$' immediately
follows one scalar identifier; no string array or multiple targets.
The optional label is the existing validated immutable literal.
Numeric INPUT A, precision, ranges, and custom labels remain
unchanged. Enter accepts the string, backspace corrects the
uncommitted buffer, overlong input repeats the entire prompt,
Escape returns error11 at the source line. INPUT prompt and echo
are immediate native text output; PRINT records remain transactional.

An input quote is data, not a BASIC source delimiter. It is encoded
as a doubled raw quote in the arena, consistent with the literal
descriptor and existing native PRINT/slice/compare decoding. Each
successful assignment has its own persistent immutable allocation for
the lifetime of this program. This protects both alias variables and
previously staged PRINT or slice values after reassignment. There is
no copying to a mutable variable-sized slot and no host Basic eval.

The new space is part of the exclusively held BASIC foreground
work area 4096..6143 (after source unpack), rather than a new
physical mapping. Source RAM256..2303 and line index2304..4095
remain unchanged. The arena stays live until all committed
PRINT records finish streaming. No app or filesystem transaction
runs while suspended. No GC or general dynamic-memory API.

| Word address | Contract |
|---|---|
| 5877 | input target type 0 numeric / 1 string |
| 5878 | next arena raw word, initially 5932 |
| 5879 | preflight raw length |
| 5880 | input scan/copy index |
| 5881 | raw input character |
| 5882 | new allocation start |
| 5883 | next encoded write word |
| 5884 | checked allocation end |
| 5885 | descriptor temporary address |
| 5886 | ASC checked pointer scratch |
| 5900..5931 | up to 32 uncommitted input characters |
| 5932..6143 | 212 encoded immutable words per program |

The 212-word arena is an explicit development-edition limit. A
double quote costs two encoded words; other printable ASCII costs
one. Empty input costs zero. An exactly full arena still supports an
empty descriptor at the exclusive end. When insufficient capacity,
error6 is returned at the INPUT statement, before descriptor or
arena mutation, and all staged PRINT output is withheld. Starting
a new BASIC program resets arena cursor and string descriptor
validity. At most 26 scalar string variables as previously.

## Native implementation

Tools/atlas_basic_string_input.py provides isolated opt-in patches.
At BLI_INPUT clear target type; immediately after the validated
scalar letter, consume an optional raw '$' before skipping spaces.
BASIC_CONTROL starts a clean arena and preserves existing indexed
statement state on suspension. BASIC_CONTROL_RESUME requires a numeric
type; BASIC_CONTROL_RESUME_STRING requires active suspension, type 1,
index0..25, length0..32, printable actual ASCII. Measure encoding
cost over the whole input, check arena cursor and exclusive end,
then copy and double quotes. Publish pointer into RAM5728+index,
raw length+1 into 5754+index and actual decoded length into 5780+index.
Advance the heap cursor and resume indexed control only after
successful copy. Invalid test caller data gives status2, exhausted
arena gives status6; no partial descriptor assignment.

The existing ASC and slice/condition pointer checks are extended to
accept either original source spans or validated committed arena
spans, not the intervening private workspace. Slices and equality/
ordering comparisons check the exclusive range end. Buffer and
encoded heap are not interchangeable. The encoded source and arena
have the same paired-quote invariant; unchanged native PRINT
stream decoder can render either.

Shell state19 retains the original event-counter, native console
publication and retry invariants. Type1 uses the 32-word input
buffer rather than numeric six-character storage, and phase11
renders '$' after the target letter. Validation dispatches to the
actual string resume instead of numeric parsing. The browser
primary prompt status and second-guest editor label distinguish
Text/Zahl, but host still forwards actual ASCII keys with native
acknowledgement; it never constructs BASIC descriptors or evaluates
source language. Source, caret, disk and original editor stay
unchanged when running a copy.

## Tests and limits

RED SDK18 actual browser and isolated native code return syntax2
instead of suspending for INPUT A$. Green isolated native tests
include quoted input, alias snapshots across reassignment,
source-or-heap slices and comparisons, ASC, empty, numeric/string
same-index independence, exact full arena with empty pointer at
6144, capacity failure without allocation/descriptor mutation,
cancellation, invalid caller bytes and malformed suffix/array
spellings. 177180 actual Hack instruction steps. Prior numeric
277-decimal tests 171909 steps; literal prompt 143185 steps;
529 prior functional programs 6960758 steps. Actual isolated
CPU RTL (including prior INPUT, MOD, prompt and new string cases)
210163 steps, 46385 guarded reads, 23403 writes.
Exact linked synchronous CPU/overlay 799 regression programs,
24221816 clocks, 12110908 retires, 2631759 guarded reads/
1257815 writes, 7049 index words, 147456 load checks.

Actual Chromium shell and direct editor TEXT/GUI: overlong
retry, input Atlas "16" with literal quotes, second string World,
alias and earlier staged PRINT retain Atlas "16", LEN=5, ASC=65,
MID$ returns "16" with quote characters, comparison succeeds.
Empty input, capacity failure at line5 and Escape at line2
demonstrated independently. No external web request or mutation
of original disk/editor. Previous SDK18 ROM/disk/HTML reproduced
byte-identically. No physical DE10-Nano test.

ROM 62b1a9414ae441d1791417ec03e28cca3877f5f5020da9e759fa0841a3aadccf.
Disk d79ee4a1169c1a947858f83ac1b27a2c3420098f65f7e0f3c8aa24ca9be7f60e.
Common 21793; page0 5589, page1 7053 (+316), page2 2886, free9048.
Dynamic string concatenation, resizing/collection, string arrays
and PC APP-compiler string integration are not implemented.

Exact native logical TEXT top (ATO1) focused test passed
64356285 checks, 20344308 retires, 40921 bank switches,
766 IRQs, 37 sectors, 673269 DDR reads/10269 writes.
Staged raw pointers 5932,5932,5944 and slice5938 checked;
empty/cancel, previous numeric INPUT, monitor, immutable
directory/font and drained protection verified.
