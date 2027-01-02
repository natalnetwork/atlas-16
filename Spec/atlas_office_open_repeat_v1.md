# AOP2: two native Office OPEN jobs without coordinated reset

Source-level verification of repeated actual AON1/AOG1 read-only jobs.
No ROM word changes, no physical mapping, board programming, production
receipt/grant installation, or file write. The same exact source-only
AON1 protected ROM is used for each profile.

## Retained lifetime and two distinct documents

The fixed AON1 witness client now has an explicit managed-lifetime
constructor, using the existing pinned AON1 hash and existing
managed-client implementation. No generic ROM hash injection.
It checks reset generation, independently withdrawn and jointly drained
host/CPU actors, old/new grants inactive, strictly increased lease and
epoch, and never resets its monotone query nonce. The old factories and
prior pins are retained. Tests of all three managed factory variants
exercise three successive leases/epochs, nonce sequence 1,2,3,
active/stale/reset-drift/freshness rejection.

The native test's `--repeat-open` option starts once at the same
existing ordinary app fixture. It opens B (nonempty model) from actual
prior native projection data, completes actual C/AFSB/AOW3 import and
withdrawal, and redraws the ordinary GUI. The next user key opens the
same real modal selector; it chooses A (different earlier model from
the actual native projection dump, independently encoded), with no CPU
or peripheral reset and no forced cold entry. New mode/owner/bank
observations agree; new notice/ticket, lease, epoch and version
monotonically advance from one to two. AOG1 nonce is the ticket,
AOW3 query IDs remain 1..30, AFSB request IDs 1..12. The old grant is
retired and joint drain is observed before a managed rebind; the new
grant remains a separate source-only qualified fixture. Ordinary
dialog and job selection C clients persist rather than being recreated.
Both selected names come from the actual issued catalog page; the file
bytes and journal are independently checked unchanged.

Independent expected state and pixel scoreboards use the verified
prior import as the second initial reference and an independently
constructed typed state/frame for the second newly selected document.
Only test scoreboards and expected fixture context advance after the
first verification, not actual RAM, DDR, CPU PC, scheduler/CDC
or file state. Exact native actor reads, protected old pair, changed
active pair, fonts, scratch/source/request/reply scrub, delivery,
withdrawal and ordinary pixel-exact redraw are verified for both jobs.
A replayed C launch is refused after each. Counters accumulate across
both operations and prove no invisible reinitialization.

## Reproduction

Use the same checked synthetic projection dumps and ordinary flags
from AOG1, then add `--repeat-open` on
`Tools/test_atlas_native_office_dialog_repeat_cosim.py`.
Managed lifetime fixture: `Tools/test_atlas_native_office_open_witness_lifetime.py
--aon1-fixture`; run its previous default and `--hot-fixture`
variants as regressions. Native repeat and rendered result remain
functional co-simulation, not measured FPGA or SD timing.

## Exact verified results

| Profile | H:C | Checks | Retirements | AOG1 reads | AFSB frames | AOW3 queries |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 7:5 | 2,823,284 | 8,040,574 | 33 | 12 | 30 |
| DB | 7:5 | 2,679,151 | 5,896,641 | 32 | 12 | 30 |
| DB2 | 11:3 | 2,683,841 | 5,889,402 | 28 | 12 | 30 |
| Total | | 8,186,276 | 19,826,617 | 93 | 36 | 90 |

84 staged register writes, 12,384 actual AFSB words, six independent
complete imports and redraws. Exact AON1 pin
28276ebd4a3773545de98b4823f3d6187e41a5b7813f87aa4cb92c965b1d481c.
All six source selections read-only; journal cleared and old volume
retained, no reset between jobs. The old split DB dialog with existing
SAVE refusal passed 1,620,282/1,599,815 checks/retirements; single AOG1
DB passed 1,593,617/3,088,190. Three managed lifetime fixture variants
pass; ARM hard-float witness object warning-clean.
