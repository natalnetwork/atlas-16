# Atlas BASIC cooperative native INPUT v1 (SDK 0.16, PC preview)

## Language and transactional semantics

`INPUT A` accepts a single numeric scalar A..Z; the keyword is
case-insensitive, separated by whitespace, with no trailing expression.
No string variable, array, multi-target list or custom prompt. A program
may execute INPUT repeatedly or within a loop. The guest displays
`? A: `, receives a line and accepts a signed decimal 16-bit value.
One to six ASCII characters, optional leading + or -, at least one
digit, no spaces, strict range -32768..32767. Leading zeros allowed
within the six-character limit. Empty, malformed, overflow or a seventh
character are invalid: show a fresh prompt, do not assign. Backspace
edits the buffered characters; overflow remains sticky until Enter
(which retries), so a truncated line is never accepted. Enter/LF/CR
submit; Escape cancels the program with error 11 and the INPUT line.

Normal PRINT is *transactional* as before: the interpreter stages the
records and publishes them only on successful program completion. INPUT
prompt and the typed echo are intentionally immediate interactive
console output, not PRINT records. An error after a completed INPUT
does not publish the staged PRINT records; it cannot erase the prompt
and echo the user already interacted with. This is a deliberate
bounded dialect, not full GFA BASIC.

## Native interpreter contract

Tools/atlas_basic_input.py enables four isolated source extensions.
BASIC_LINE parses kind 7 into 4452 (scalar number 0..25), 4453 (kind).
BASIC_CONTROL publishes status 12 to 4482 at the INPUT statement,
without an assigned value, without advancing the current indexed
record, and without publishing 4483..4485. Source, structural index,
execution budget, variables, output records and descriptors remain
live. The only resume entry checks active state and target bounds,
commits the signed 16-bit input word plus assignment flag, then jumps
to BCF_EXEC_ADVANCE exactly once. Cancel clears the active flag and
uses the existing BCF_ERROR with status 11 and correct current source
line. Stale resume/cancel returns status 2, no result/output; starting
a new program clears the active flag.

| Word address | Meaning |
|---|---|
| 5847 | suspended flag, 0/1 |
| 5848 | target scalar index, 0..25 |
| 5849 | provider's validated 16-bit value |
| 5850 | reserved, isolated test caller only; not product code |
| 5851..5856 | bounded raw ASCII characters |
| 5857 | raw length |
| 5858 | decimal parser result, 1 valid / 2 invalid |
| 5859 | decimal parser same-bank return PC |
| 5860..5865 | index, magnitude, sign, two multiply temps, digit |
| 5866 | shell INPUT phase |
| 5867 | sticky overflow |
| 5868 | input buffer pointer scratch |

BASIC_CONTROL_PARSE_INPUT accepts 1..6 ASCII words, validates every
digit, and limits the magnitude before multiplying by ten. If the
current magnitude equals 3276, final digit <=7 for positive and <=8
for negative; negative minimum is represented by 0x8000. Only
successful conversion writes 5849; no variable assignment occurs
until explicit resume. This is native Hack assembly, not host parsing.

## Shell, console, keyboard and ownership

SB_EXEC_RETURN intercepts status 12 *before* restoring the displaced
AFN1 state (9994..9997) or releasing exclusive BASIC work area 9664.
State 19 in 155 holds this ownership throughout INPUT; 9990..9993
are 12,0,0,0. A new source file, app, shell command or mount is not
executed while suspended. On final completion or cancellation the
regular path restores AFN state, removes exclusive ownership and
publishes the final result.

The common cooperative scheduler calls native console service and
SHELL_STEP. State19 enters the BASIC page through a checked common
bank gate; common timer IRQ remains independent. Prompt phase 0..5
emits LF, '?', space, scalar letter, ':', space one character per
ready console mailbox (145/146/147). Phase 7 is the prompt-publication
barrier; phase 6 is keyboard-ready, phase 8 validates after Enter
and phase 9 cancels after newline. Phase7 flushes the old keyboard
event marker (RAM24 to 156) only once the entire prompt is published.

The console normally batch-publishes text shadow 13619 only at idle
shell. INPUT extends the flush eligibility to phase7/6. Therefore
a visible prompt precedes accepting keys, and each echoed character
or backspace is published before the next accepted key. It is not
necessary to commit a full display per ordinary PRINT byte. The
existing current-key HAL delivers changed nonzero events via RAM24/25;
no fictitious FIFO, no repeated held key. Input processing compares
event counter 24 to the saved value 156. The native shell only writes
the exclusive buffer, emits console characters and resumes native
BASIC; no HPS writes or live-board accesses are performed in this SDK.

## Browser/AtlasEdit

Primary shell: BASIC INPUT.BAS, click on screen, type numbers and
Enter. The command field and Send button are disabled until return.
AtlasEdit: OPEN INPUT.BAS and BASIC testen, in either TEXT or GUI.
The second guest runs the same native ROM and a fresh read-only
single-file copy. It pauses only at native state19/phase6 after
display publication and returns a prompt/transcript to the browser.
The browser accepts up to 64 printable ASCII characters as key
events (not as validated numbers), or Escape. It awaits a real user
response without spinning the guest instruction budget. It feeds
each character and Enter through the actual guest keyboard and
waits for native acknowledgement; only native conversion determines
validity. Native cancellation is distinct from aborting the whole
second-guest test. Neither operation modifies the primary editor
source, caret, display mode or read-only image. INPUT is a keyword
in the editable SDK16 language JSON and derived BASIC.ASP/L1.ASP.

## Evidence and limits

RED: actual SDK15 Chromium with same fixture reports syntax2 line2
instead of suspension; intermediate SDK16 native console initially
failed to publish its prompt because text-shadow flush only accepted
idle shell. After explicit ready INPUT flush policy, Chromium console
and direct editor passed (invalid value/overflow, corrected backspace,
repeat, cancel/error atomic, signed boundary). Syntax highlight RED
showed plain INPUT, then configuration was corrected.

Isolated 277 strict decimal fixtures, 171325 native Hack instruction
steps including suspension, 377 previous functional fixtures/5991188
steps. Actual isolated CPU RTL: 60681 steps, 12967 guarded reads,
6931 writes. Exact linked synchronous CPU+overlay regression: 647
programs, 22283554 clocks, 11141777 retires, 2410895 guarded reads/
1140948 writes, 7049 index words, 147456 loader checks.
ROM a7c0e9564a4f81e9a61fc79101f70863e71f2840dd267c06d699b6ca2407767b;
APPS16.IMG SHA 096858fab50fbc178826cccb65f835f99f4cee37784b34c9249c7e5885c1129a.
No physical FPGA programming file or board validation.

Browser-specific key serialization: real short keydown/up events can
occur during a native text-buffer publication. For state19 only, the
browser queues actual key codes and feeds them one at a time through the
existing HAL acknowledgement and release handshake. It does not write
BASIC variables, source or input buffer. Typing ahead after Enter or Esc
is discarded, and held-key repeats remain suppressed. RED fast real
Chromium typing lost characters; the opt-in queue is tested against
zero-delay typing. This is a host keyboard adapter, not a change to the
native key/MMIO protocol or to the physical hardware.

Final exact logical native 720p TEXT full-top ATO1 run using the
final APPS16.IMG and externally pinned ROM passed: 82,435,934 checks,
26,177,461 actual retirements, 38,339 bank selections, 999 common
timer IRQs, 72 read-only sectors, 858,909 protected synthetic DDR
reads and 10,269 writes (boot/font only; INPUT itself writes no DDR).
Actual HPS host testbench keys validated complete prompt publication,
overflow retry, backspace 21->20, second value 22, result42, cancel
11 line2, error8 line3 with no withheld PRINT, protected lease revoked.
Final browser runtime rechecked using actual zero-delay typing and
native acknowledged keys, signed extrema, both editor modes,
native cancellation and external second-guest abort.
