# Atlas BASIC native immutable slices (SDK 0.14 candidate)

## Scope and syntax

This is the bounded on-target native BASIC source interpreter, not
the PC App BASIC compiler. It remains a separate opt-in three-page
instruction-ROM candidate for the functional browser, synchronous
CPU/overlay RTL and logical top. The flat SDK0.11 hardware remains
unchanged; no new board programming file or physical mapping.

New expressions and string values (case insensitive function names):

```text
stringvar = letter "$"
stringvalue = literal | stringvar | slice
slice = LEFT$ "(" stringvar "," expression ")"
      | RIGHT$ "(" stringvar "," expression ")"
      | MID$ "(" stringvar "," expression "," expression ")"
factor = ... | LEN "(" stringvar ")" | ASC "(" stringvar ")"
```

Allowed in string assignment (including LET) and direct PRINT;
ASC and LEN are numeric factors and can appear inside ordinary
numeric expressions, array indices, conditions and loop bounds.
The source is an already-defined string variable (not a literal or
nested string function), and all slice numeric arguments use the
existing numeric expression grammar, including nested parentheses,
LEN, ASC, array references and checked division. Spaces are permitted
around separators, but the variable's dollar suffix is adjacent.
No nested dynamic string operations, implicit omitted arguments,
mutable strings, concatenation, INPUT, native APP compilation or
arbitrary raw memory address.

| Operator | Result |
|---|---|
| ASC(A$) | first displayed character's printable ASCII code; empty is error 10 |
| LEFT$(A$, n) | first n decoded characters |
| RIGHT$(A$, n) | last n decoded characters |
| MID$(A$, start, n) | n decoded chars starting at **one-based** position start |

All numeric results are standard 16-bit words interpreted as signed
for bounds. n must be in 0..LEN(A$). MID start is 1..LEN(A$)+1;
start-1+n must not exceed LEN(A$). A zero-length slice is valid,
including MID at len+1. Out-of-range positions/counts are status
10; **no silent clipping**. Syntax errors status 2; undefined
string/number/array status 4; division by zero status 8.
A failed statement does not change any target descriptor or publish
partial PRINT output; native whole-program errors keep output atomic.

For `A$="a""b""c"`, raw source text has seven bytes, decoded length
5. `MID$(A$,2,3)` returns decoded three characters `"b"`, not
a broken quote. `ASC` returns 34 when the first character is a quote;
a literal consisting of two quote-escape pairs has LEN 2.

## Implementation boundary

The original descriptors (pointer, raw length + 1 tag, decoded
length) remain at 5728..5805. Existing handler scratch 5806..5811
remains; new private interpreter scratch 5812..5829:
function selector, probe fallback, string mode/kind, original
line length, source start, bounded scanner index/depth/delimiter,
numeric start/count and decoded-to-raw advance cursor/end/return.
This region is within existing exclusive 4096..6143 foreground
workspace and not active while editor/file/app services own that
space. No new guest-visible physical register allocation.

The source is immutable verified RAM256..2303. The scanner finds
a top-level delimiter without reading past the source-record length,
temporarily clips the existing numeric parser to that delimiter,
and restores its original extent and return path before any later
source read. Ordinary numeric parser semantics and values are
unchanged (including modulo arithmetic, nested array expressions,
errors). Validate decoded ranges and original descriptor pointer and
length first. Advance the source cursor by one decoded character at
a time, consuming exactly two raw quote bytes for a quote pair.
The resulting descriptor references a contiguous span of original
literal bytes. Empty slices use tag=1, length=0 and may point to the
end boundary, with no data read. Copying descriptors or later
reassigning the source variable does not change earlier slices or
already-buffered PRINT. The implementation uses bounded signed
arithmetic after checking the length and pointer, never arbitrary
caller-supplied memory addresses.

Implementation:
- `Tools/atlas_basic_slices.py`: opt-in source extension for existing
  native expression and line parsers. `ASC` shares LEN's validated
  single-variable argument, then uses the actual first raw char.
- `Software/apps/atlas_edit_languages_sdk14.json`: SDK14 profile,
  only four additional BASIC builtin word stems ASC, LEFT, RIGHT,
  MID (the dollar remains punctuation). Prior JSON unchanged.
- `Tools/build_atlas_os_overlay_candidate.py --basic-slices`:
  exact SDK11 prerequisite plus existing banked SDK13 source feature
  set; records flag, APPS14.IMG, SLICE.BAS/SLERR.BAS and SDK14 profile.
  Prior SDK13 image and disk reproduced byte-for-byte, SHA respectively
  3c6d04f81ecdfd8c7c121d57e569f7ee8287bbb66791080f3d65e154234714a6 and
  bf31bfb58ffbec21375a8196a69adad35ee00d4cc9eaebd1dba7517fc00738bc.
  New SDK14 exact image SHA
  708547e9267f6a5ff798426ad46ccbb410b3b368bb5d1dcd0f1de34d91f055,
  disk SHA b202ac7d5902e638c9fb673240bbebb036565e1a34d6057b30864a5d0f454cad.
  Common 21755/24576 words, page0 5589, page1 5322 (+722),
  page2 2886, 10779 free across three active pages. No canonical map change.

## Verification

- New native slice/ASC tests first failed on the exact prior interpreter
  (syntax on LEFT$). Then 273 actual assembled Hack programs and
  4477386 instruction steps, including previous strings/arrays/literal
  tests. Independent oracle maps decoded character boundaries to actual
  raw offsets; random quote-heavy samples, zero lengths, bounds,
  malformed syntax, nested numeric arguments, reassignment, atomic
  errors and source preservation.
- Actual synchronous CPU + exact partitioned guest: 543 programs,
  19116764 clocks, 9558382 retirements, 2064497 guarded reads,
  975914 guarded writes, 7049 checked index words, 147456 loader checks.
- Actual offline Chromium: command BASIC SLICE.BAS returns 65; direct
  editor run TEXT and GUI, resident syntax highlight, unchanged
  source/caret/disk, SLERR.BAS atomic bounds error; prior Hello World
  direct action/cancellation, automount/history, three desktop apps
  and Writer font menu/PDF download also tested without JS/web errors.
- No physical HPS, FPGA, SD or HDMI qualification. See TEST_REPORT.md
  for the logical full-top acceptance and remaining blockers.

Exact SDK0.14 logical native TEXT full-top ATO1 run:
35932799 checks, 11173529 retirements, 107 selectors, 399 native timer
IRQs, 39 sectors, 381549 guarded synthetic DDR reads/10269 writes.
Prior font/BASIC/monitor plus SLICE.BAS result 65, exact rendered rows
and SLERR.BAS status 10 line 3, no partial output, lease revoked.
No physical access.
