# DOS1f0 — compact the common revocation paths

Source-only predecessor to DOS1f trusted immutable-media lease. DOS1e
leaves only 134 common ROM words. No new public file entry, boot lease,
or physical authority. Keep all existing parser/file/owner guards.

The common owner lifecycle and DOS1D_FATAL both clear the same sparse
private handle, result, ticket, and file words. After the owner
revocation's checked FAIL continuation, the original FAIL clears those
same words again. Consolidate only this exact common-RAM zero-write
sequence. Retain the distinct mount invalidation, active/launch
withdrawal, owner words, checked six fixed return continuations, GFX
receipt invalidation and original FAIL bank/status writes.

Use D as an internal mode marker (0 lifecycle, 1 terminal fatal).
The zero-write body touches A and M, not D. The fixed timer ISR and
precise IRQ return preserve D. The fatal branch reaches DOS1D_TRAP
without resuming a guest. Normal path still restores original saved
D and validates the specific fixed return. Pending file state still
takes the preexisting fail-stop path before the shared clear; HAL
command/phase and selectors survive. No bank switch, new storage,
new device read, or dynamic return address.

Alternative relocation to page2 would add selector transitions and
guard checks; pure common dedup avoids that. A loop-based clear might
save source words but introduces more cycles and indirect address
validation. Keep exact explicit sparse writes. Dedup FAIL only if
the generated code proves the immediate fixed continuation and
no external branch to it; no interrupt may modify those private
words during the sequence, given the linked timer-only kernel model.

Acceptance: reproduce exact previous linked image; exact source
anchors and no interior external references. Pair same seeded private
RAM, HAL and selectors all four pages, all six lifecycle entries, idle
and verified file, pending/GATE_BUSY/BANK_BUSY/lifecycle-busy fail-stop,
normal and pending DOS1D_FATAL, invalid saved return.
Exercise actual logical synchronous CPU/overlay/DDR adapter with
timer interrupt, validate resulting private words/HAL/status and
selectors, require no external DDR transactions. Compare actual
clocks/retires and read/write intents; normal lifecycle overhead and
fatal entry overhead must be explicitly measured, not hidden.
Ordinary FAIL should save redundant writes. Re-run existing owner
native/RTL file and real extracted browser lifecycle tests.

## Implementation and measured result

Candidate SHA256
`857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047`.
Common 24,236/24,576 words (**340 free**), 206 reclaimed from DOS1e;
all four page sizes unchanged. No extra RAM words or selector switches.
The actual shared body is exactly 53 distinct fixed local zero writes
(106 instructions). The source checker rejects unexpected D-modifying
or out-of-range instructions, label collision, alternate FAIL
continuation references and altered timer ISR. Base image SHA pinned.

[Paired clock ledger](atlas_dos_cleanup_cycles_v1.json), actual
synchronous logical CPU/overlay/bank adapter, four selectors, all six
lifecycle entries and terminal fatal/invalid-return cases. 320 paired
cases (5,554,289 baseline / 5,548,225 candidate checks), exact all
16,384 local words per case including HAL state, timer carry/return and
selectors; external DDR requests forbidden, pending seeded faults
retain HAL. Terminal fatal has no meaningful returned D; caller D
preserved on every normal return. Separate actual full HAL integration
with outstanding HPS sector requests validates the pending path.

| Routine (no injected IRQ) | DOS1e clocks | DOS1f0 clocks | Local writes |
|---|---:|---:|---:|
| FAIL through original IDLE | 634 | 428 | 122 to 69 |
| APP_RESTORE | 334 | 340 | 63 to 63 |
| Other ordinary lifecycle | 322–370 | 328–376 | 63 to 63 |
| Fatal, nonpending | 244 | 254 | 59 to 59 |
| Pending teardown | 68 | 68 | 10 to 10 |

An injected real timer IRQ adds 28 clocks in each matched pair.
All busy/short pending faults unchanged. FAIL still has the same
one original bank reset and four stall clocks. The measured normal
cost is six extra clocks and fatal cost ten extra clocks, a tradeoff
against 206 common ROM words and 53 redundant FAIL stores removed.
No hot renderer/file-gate speedup claimed, no physical board timing.

160 native paired cases, four native mutation probes, two static
topology rejection probes. Full prior owner suite runs on the new
image including the real loader, generation exhaustion and checked
file read/EOF, and the previous six owner mutants still rejected.
Full owner RTL: 8 cases, 73 FILE calls, 11 completed sectors,
989,053 retires/2,088,241 checks, 152 IRQs and four actual pending
sector requests retained on teardown; no new public file ABI.
Actual extracted SDK32 Node and Chromium lifecycle and Writer
no-effect/changed-frame/pixel/font regressions passed.

```sh
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_cleanup.py /path/FreeSans.ttf
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_cleanup_rtl.py /path/FreeSans.ttf --iverilog-root /path/iverilog/usr --report /tmp/cleanup-cycles.json
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_owner.py /path/FreeSans.ttf --compact
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_file_integration_rtl.py /path/FreeSans.ttf --iverilog-root /path/iverilog/usr --cleanup-profile
```

Next actual immutable media provider and preservation of verified
snapshot across read-only executable lookup, then scheduler-safe
pending drain/cancel and typed public read/write. No new release.
