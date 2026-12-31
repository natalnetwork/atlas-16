# ROMBANK9k — cold native boot helpers

BOOTMODE1 leaves 846 common words. Before expanding AtlasAES Window, reclaim
at least 300 words by relocating only the three cold helpers: checked
configuration-file setup, bounded ASCII parser, and fixed error notice.
Keep their original common entry labels and all boot outcomes. The logical
file extent, parser, notice strings, native mode decisions, and existing
reader remain unchanged. No new public ABI or hardware MMIO.

Use existing private gate scratch, BUSY=5 exclusive (DOS=1, messages=2,
scene=3, alerts=4), one new checked gate to page6, and fixed return destinations.
Before entering require correct phase, no other renderer/owner or gate,
original selector 0..3, and no active IRQ context (if IRQ enabled, only the
common timer vector). Recheck page/state before accessing staged data.
Restore and read back original selector before any common continuation.
Uncertain state fails closed; no arbitrary return address or host bypass.
Do not change common hot paths or old image profiles. Physical qualification
remains separate.

Next Window service: compact typed 16-bit object table, opaque handles,
per-window Closable/Maximizable flags, normal/maximized state and saved
geometry. Shared ROM rendering/event state, app-selected properties, no
minimize or background processing without multitasking. Language-specific
bindings to the same table, not a mandatory object runtime. This is the
approved direction, not an already implemented public API.

## Implementation and verification plan
1. RED budget test against actual pinned BOOTMODE1 image; verify insufficient
   common ROM. Rebuild exact previous images from SDK32.
2. Add opt-in source relocation and fixed checked dispatch/return, preserve
   original phase gates, remap host observer labels and allow only the new
   checked selector site. Check predecessor SHA; no default changes.
3. Run actual linked guest boot corpus and parser RTL (all previous selectors
   and timer returns), add denial and selector-write/ownership assertions.
   Compare old/new mode traces, notices, file hashes, instruction counts.
4. Repeat direct desktop and modal/file ownership tests; verify actual browser
   boot. Document exact cycle/ROM budget and any open physical tests.

## Realized banked candidate
The common entry stubs check phase and idle scratch, stage a private ordinal
1=setup, 2=parse, 3=notice, then enter the shared guard. Any failing guard
stops execution before selector switching or staging reads; an unconsumed
request may remain, but BUSY is not acquired. Successful entry stores page
0..3, acquires BUSY=5 and calls the single linker gate. Page6 repeats guard
and phase checks, uses the original bounded parser and response literals,
and can only return to the three fixed common continuations. A failed
post-entry check halts without pretending the page or operation is valid.
The actual timer may interrupt before the gate, during page6, or at return;
precise IRQ semantics preserve the original bank.

Common ROM 23730 -> 23370 words (360 reclaimed, 1206 available). Page6
2779 -> 3528 words, gate count 57 -> 58. Total program grows to isolate and
validate the cold path. Actual 22 paired native guest boots preserve mode,
mount, font, status and media bytes; valid TEXT +529 instructions, valid
DESKTOP +516, absent config +260, max +820 for malformed config. Manual
TEXT/DESKTOP and bad-volume fallback exactly unchanged. This is a startup
tradeoff, not a physical timing measurement. Ordinary UI, F2, file proof
and owner regressions are unchanged as tested. See exact ledger
[atlas_native_boot_banked_cycles_v1.json](atlas_native_boot_banked_cycles_v1.json).

## Reproduce
```sh
export PYTHONPATH=Tools:Software/tools
python Tools/package_atlas_boot_banked_candidate.py /tmp/boot FreeSans.ttf /tmp/banked
python Tools/test_atlas_boot_banked_budget.py /tmp/boot /tmp/banked
node Software/simulator/test_atlas_native_boot_mode.cjs /tmp/banked /tmp/bootvec /tmp/boot.json
python Tools/test_atlas_boot_banked_rtl.py /tmp/banked --out /tmp/boot-rtl.json
python Tools/test_atlas_boot_banked_mutations.py /tmp/banked /tmp/bootvec
python Software/simulator/test_atlas_native_boot_browser.py /tmp/banked/candidate.html /tmp/bootvec /tmp/drvec/oracle.json --chromium /path/to/chromium --screenshot /tmp/desktop.png --report /tmp/browser.json
```
