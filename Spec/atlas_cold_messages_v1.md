# ROMBANK9i: bounded cold shell-message overlay

Status: isolated opt-in eight-page ROM/functional host candidate;
not a new SDK, public file service, physical fit or board release.

## Motivation and resource budget

DOS1f4b2b consumes 24,573 of 24,576 common instruction words. A
16-bit word is two bytes; the common region is 48 KiB. Do not scatter
frequent rendering, application dispatch, BASIC arithmetic or file
iterator operations across instruction pages just to save space.
Select 29 infrequent status/help/error prefixes identified in
`Tools/atlas_cold_messages.py`. Preserve the original entry labels in
common ROM. Move their literal display preparation to page4 and
duplicate the small static shared tails there, leaving the common
versions available for other messages. No arbitrary guest pointer or
computed PC is used. Page4's previous owner-check and CRC code remains
at its exact previous offsets.

| Linked region | DOS1f4b2b words | ROMBANK9i words |
|---|---:|---:|
| Common | 24573 | 24306 |
| Common free | 3 | 270 |
| Page0 | 5591 | 5591 |
| Page1 | 7270 | 7270 |
| Page2 | 3523 | 3523 |
| Page3 | 7846 | 7846 |
| Page4 | 1881 | 2953 |
| Pages5-7 | 4 each | 4 each |
| Linker gates | 52 | 53 |

267 words (534 bytes) reclaimed in common at the cost of 1,072
additional words in page4; total initialized words increase by 805.
This trade is useful because the common area, not the full store,
is the constrained region. 270 common words remain; RAM and ROM
address widths, IRQ vector, file ABI and selector fixture address
do not change. Reserved pages5-7 are still not enabled for ordinary
execution by the host overlay adapter.

## Exact transfer

A static message entry tests BASIC phase RAM9926 and gate BUSY RAM3526
before any scratch is written. Positive entry uses the existing
candidate DOS shared gate words, not additional local RAM:

| Word | Cold gate meaning (BUSY=2) |
|---|---|
| 3523 | fixed ordinal during acquisition, then final D on return |
| 3524 | original instruction selector (0-3) |
| 3525 | fixed one-based message ordinal (1-29) |
| 3526 | exclusive BUSY=2; existing DOS gate uses BUSY=1 |

Entry checks idle saved page/event and protected bank BUSY3277, then
validates selector 0-3. One linker-generated D-preserving checked
common gate requests page4. Page4 checks BUSY=2, selector=4, saved
page range, and ordinal range before dispatch by balanced direct
comparison tree (no computed jump; maximum five comparisons).
Each moved prefix and the finite duplicate tail chain are checked
at build time for literal writes only to the explicit allowlist
(RAM158,159,188,193-224,3615,9917); no memory reads, external writes,
implicit RAM variables, embedded calls, uninitialized caller D,
untyped targets or outgoing jumps other than exact existing
static tails and the two common renderer continuations. Original
common tail labels and hot TYPE/DIR/empty prompt entries remain.
The page4 routine saves its final D and returns via common code.
That code rechecks BUSY, selector, ordinal and the saved caller
page, writes the original selector and compares readback. It
clears scratch and restores D before jumping to the fixed
SHELL_SHARED_PROMPT (VERSION) or SHELL_PACKED_NEXT (all other
prefixes). The original renderer owns all visible output and
completion. The real timer ISR touches neither scratch nor selector
and restores interrupted A, D and PC. No foreground reentrancy.
The busy/phase guard rejects overlap before writing scratch; other
invalid states fail stopped, without a new message or new authority.
A missing page causes hardware selector rejection and the linker
readback guard routes to the existing common FAIL entry (not a
claim that the RTL selector fault itself blocks the CPU).

This candidate is still trusted kernel assembly, not protection
against arbitrary privileged RAM corruption. Valid-value corruption
of a scratch ordinal or saved-page word is not independently
authenticated. No broader arbitrary dispatch API, public SYS,
physical MMIO allocation, persistent write or untrusted overlay
loading is introduced.

## Reproduction and checked results

Exact old ROM SHA-256:
`04faf6f5f847426dd36f07a4f3f72a4b9db03a5cc916d7db2b990645d3a2da32`.
Exact candidate physical image SHA-256:
`c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40`.
Exact functional host SHA-256:
`b7423a6006526d8a40c447a249515dee0c48ea0b3ae7441061ba33140e051e70`.
The original defaults remain byte-identical; explicit opt-in
`cold_messages=True` requires all b2b profile flags plus eight pages.
The full packaging tool rebuilds SDK32's prior candidate chain,
checks all pins, then remaps every PC-based host mount/app/owner
observer and adds exactly the new fixed selector-return write site.
No host replacement of native message execution.

- `Tools/test_atlas_cold_messages.py FONT --iverilog-root TOOL`
  compares the actual *synchronous* Hack+ CPU/overlay RTL old/new:
  29 messages × four selectors × two timer conditions = 232 paired
  cases. Exact final D and A continuation, application RAM values
  and ordered message stores; the candidate executes exactly two
  selector writes, baseline zero. Both process the timer correctly
  even on page4. Total 10,776 vs 56,552 retirements; +192–198
  retirements per cold response preparation (+384–396 logical CPU
  clocks), +29–30 read intents and +13 write intents; no bank data
  transfers or bus waits. Actual fixture assertions: 282,853 baseline,
  355,481 candidate, 172,116 missing-page test. Nine denied cases:
  active DOS, active BASIC, stale event, stale save, invalid ordinal,
  invalid saved page, invalid original selector, protected bank busy,
  page4 missing in genuine four-page store publication.
  Four runnable machine-code mutants rejected (`--mutations`):
  busy/phase guard, invalid ordinal guard, selector return write,
  changed visible status. Tests also reject four non-static source
  bodies and invalid profile flags.
- `Software/simulator/test_cold_shell_messages.cjs OLD_HTML NEW_HTML
  VECTOR_DIR`: 18 actual shell commands, including nine cold
  responses, and 12 actual Writer keyboard/mode events. Identical
  visible output and guest state. Cold +192–198 foreground retirements;
  remaining nine commands including MOUNT, DIR, TYPE success, BASIC
  COUNT, font/SETUP and RUN, all 12 Writer events: exactly unchanged
  foreground retirements. Timer retirements counted separately;
  raw cumulative clocks may differ due to timer interrupt phase.
  Text and full 204,960-word graphics frame hashes and app state
  compared, not approximate visual screenshots.
- `Tools/test_atlas_dos_owner_publish_rtl.py FONT --iverilog-root TOOL
  --cold-profile`: exact previous 23-case owner RTL ledger retained,
  4,300,292 checks, 3,971,423 retirements, 4,624 protected reads.
- `Software/simulator/test_dos1f4_owner_publish.cjs OLD_HTML NEW_HTML
  VECTOR_DIR --cold-profile`: four real protected owner publications,
  actual private 36-byte file fetch/close, 37 fault/lifecycle scenarios;
  ordinary app-only path 0 extra instructions with exact results.
  No public file authority added.

Machine-readable budgets: `atlas_cold_messages_rtl_cycles_v1.json`,
`atlas_cold_messages_host_cycles_v1.json`,
`atlas_cold_messages_owner_regression_v1.json`. These are logical
RTL clock counts and functional emulator guest retirements, not
clock measurements on Cyclone V. Native exact private-file-payload
binding, public OS calls and physical timing/fit are separate
next steps. No full-browser DOM requalification or new SDK here.

The separate long-source BASIC phase regression
`Software/simulator/test_dos1f4_basic_phase.cjs` on the exact b2b
and ROMBANK9i HTML/label maps, with the same long-source disk image
(pinned by that script), gives byte-identical complete JSON ledgers:
unarmed 2,047,898, stage 2,047,910, checked 2,047,898, rechecked
3,247,332 instructions; suspended INPUT and lifecycle/fault results
unchanged. Retained as `atlas_cold_messages_basic_regression_v1.json`.
