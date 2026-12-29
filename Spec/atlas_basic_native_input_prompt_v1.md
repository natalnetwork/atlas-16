# Atlas BASIC optional literal INPUT prompt (SDK 0.17 PC candidate)

## Syntax

```basic
INPUT "First value";A
INPUT "He said ""yes""";B
PRINT A
PRINT B
EXIT A+B
```

The existing `INPUT A` form remains byte-for-byte compatible when the
new profile is disabled. The optional literal label is separated from
the one numeric scalar by a semicolon. Spaces/tabs between tokens are
allowed; the literal itself accepts only printable ASCII. Doubled
quotes represent one displayed quote. Maximum 64 displayed characters
within the 128-character source line; empty labels are allowed. A
nonempty label produces the literal, then a space and the normal
`? A: ` prompt. Every invalid numeric attempt repeats the entire
prompt. A malformed literal, missing semicolon, extra variable,
array or string target reports syntax 2 at the INPUT source line.
No runtime prompt expression or string INPUT.

This permits a useful calculator or unit converter even when ordinary
PRINT stays transactional: label and input echo are immediate native
console output, PRINT is released only after success. No changes to
the signed decimal range, six-character buffer, retry, backspace,
native cancellation or editor source-copy policy from SDK16.

## Parser and immutable descriptor

Tools/atlas_basic_input_prompt.py is a separate opt-in source extension.
At BLI_INPUT, clear the previous raw length and line offset. BLI_VAR
dispatches on a leading quote or the existing scalar parser.
BLIP_SCAN reads the immutable staged line bytes, counts decoded
characters while retaining raw source boundaries, verifies the
closing quote and exact semicolon, and invokes the old audited
scalar parser. No variable is assigned at parse time. A prompt
literal is not a PRINT record and never occupies a dynamic heap.

BCFI_SUSPEND resolves the line-relative prompt start to the
immutable full program source: 256 + RAM4623 + offset. The source
and exclusive work area remain held throughout INPUT suspension.

| Address | Contract |
|---|---|
| 5869 | absolute immutable prompt source pointer |
| 5870 | raw prompt length, zero for plain/empty |
| 5871 | temporary line-relative raw start |
| 5872 | decoded character count, <=64 |
| 5873 | publishing cursor |
| 5874 | raw remaining characters |
| 5875 | current character scratch |

These are BASIC-exclusive RAM words immediately following the
previous 5868 input pointer, not a physical external MMIO map.

Native shell phase 10 emits the validated label in the normal
console mailbox one character per ready step. A raw quote requires
a second in-range raw quote, both consumed while only one is
displayed. On exhaustion, the shell emits a space and resumes the
SDK16 prompt sequence. A retry rewinds cursor and raw remaining
length. Plain/empty uses the SDK16 prompt unchanged. The existing
phase7 text-shadow publication barrier prevents keyboard acceptance
until the *complete* label and prompt are visible. The same
secondary editor guest forwards real key events in TEXT/GUI.

## Evidence

RED actual SDK16 Chromium read-only fixture returns syntax2 line1
instead of the literal prompt; isolated SDK16 native code returns
syntax2 line2 for the prefixed PRINT fixture. GREEN 142787 actual
Hack steps of native prompt syntax, descriptor bounds/immutability,
empty case, doubled quote, 64-char max, invalid delimiters/targets,
loop and cancel. Also prior INPUT + 277 strict decimal cases/171519
steps, 377 previous functional fixtures/5991188 steps. Actual
isolated CPU RTL with both plain and label cases: 96784 steps,
20788 guarded reads, 10965 writes. Exact linked synchronous
overlay regression 647 programs, 22283554 clocks, 11141777 retires,
2410895 reads/1140948 writes, 7049 index words, 147456 loader checks.
Actual Chromium custom prompts in shell and second editor guest
(TEXT, GUI), retry, decoded quotes, result42 and atomic syntax error.
Prior SDK16 image, disk and HTML reproduce byte-identically.

ROM e58b245986e57356323aa1e93577ec9e921724c5558cdd3fafea6b9620d1c204.
Disk 4959a3fe68c9c3d129f5c2fc9f7b3d3af2e673a8bf5c6fe3f25b390ead856810.
Common 21793; page0 5589, page1 6611 (+212), page2 2886, free9490.
No physical FPGA programming file or board validation.

Final focused exact logical native 720p TEXT top via ATO1 with
the externally pinned SDK17 ROM and APPS17 disk: 52,732,741 checks,
16,594,300 native instruction retirements, 29,184 bank selections,
616 timer IRQs, 32 read-only sectors, 553,929 protected synthetic
DDR reads / 10,269 writes (boot/font only). Independent native HPS
keyboard fixture saw full labels/decoded doubled quote, invalid
range re-prompt, 20+22=42, precise malformed label syntax2 line2
without Withheld, unchanged plain INPUT result42, preserved font/
directory, third bank monitor and revoked lease. This is the
focused full-top run for the newly added feature, not a rerun of
all earlier SDK16 full-top scenarios; 647 exact linked regressions
and earlier browser features also passed. No physical DE10-Nano test.
