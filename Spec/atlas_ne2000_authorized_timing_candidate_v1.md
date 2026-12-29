# M6n2d15c – authorized NIC combined timing preflight

This is a review-only candidate for the actual optional
`atlas_ne2000_authorized_remote_frontend`, not an installed QSF module,
an actual TimeQuest result, or a live HPS/ETH0 route. It composes the prior
three-lane NIC and grant CDC inventories without duplicating their
selector definitions. Actual Quartus hierarchy, pin/clock resources,
routed delays and provisioning remain separate physical work.

## Complete endpoint plan before emission

The candidate `Hardware/ne2000_cdc_fit/atlas_ne2000_authorized_candidate.tcl`
defines `atlas_ne2000_authorized_constraints prefix host_clock nic_clock`.
Source it only in an explicitly reviewed candidate timing session. A
prefix is either empty at top or ends in `|`; its child entities are
`atlas_ne2000_bulk_remote_frontend:core|` and
`atlas_ne2000_grant_handoff:grant|`. Both clock names refer to actual and
distinct clock objects, not assumed frequencies.

The existing two child procedures have been separated into non-emitting
plans and compatibility entry points. Both complete plans are created
and checked before a single timing exception is emitted. They resolve
every exact named launch and capture register, both synchronizer stages,
both bits of each reset release chain, complete bundle widths and unique
clock ownership. Missing, renamed, duplicated, aliased or clock-ambiguous
registers fail preflight; do not repair that by widening an SDC wildcard.

| Group | Scalar first stages | Data banks (bits) | Reset release chains |
|---|---:|---|---:|
| Three ordinary transport lanes | 21 | 315, 302, 193, 267, 276, 268, 386 | 18 |
| Trusted grant/echo | 7 | 192, 192 | 2 |
| Combined | 28 | 9 banks / 2,391 bits | 20 |

All scalar source and destination identities must be individually unique,
as must second stages, reset chain bits and bank launch/capture identities
within each class. The only legitimate cross-role overlaps are the
192 grant capture bits reused as the return echo launch and eight specific
second reset-release bits used as peer-up sources. No first-stage cut may
overlap a second stage, reset bit or bundle. The ordinary reset bits that
also form peer-up launch sources stay timed locally. Both plans must use
the same clock periods, and all four required timing commands must exist
before emission.

## Candidate constraints and limitations

The combined procedure emits precisely 28 single-register first-stage
`set_false_path` calls and three constraints per complete data bank:
max delay = 0.5 times receiving period, min delay = minus one receiving
period, max skew = 0.25 times receiving period. In total 55 calls.
No blanket clock group, reset exception, second-stage cut or false path
across bundled data. The budgets are engineering candidates. Negative
min delay relaxes arbitrary independent-clock edge relation; it does
not prove physical hold. Recovery/removal of local reset release must
still be examined. An error while applying a vendor command invalidates
the STA session and requires a clean rerun; the preflight does not
claim rollback of already applied commands.

See [earlier CDC methodology](atlas_ne2000_cdc_timing_candidate_v1.md)
for launch retention, setup/skew and physical path verification. A
future post-fit TimeQuest run must report data path delays, actual clock
latency and uncertainty, synchronizer stage timing and recovery/removal
at applicable corners. Review exact physical names and fanout, verify
margin independent of exception slack, document any fitter optimization,
and revalidate before integrating the candidate into a board QSF.

## Verification

```sh
python3 Tools/test_ne2000_authorized_constraints.py
```

The Tcl collection/command mock (not TimeQuest) independently inventories
all endpoint names and clock ownership. In the positive combined case,
the recorder verifies that every expected register has been resolved
before the first constraint call, exact first-stage-only cuts and ordered
full data banks, receiver-clock ratios with unequal 13/20 ns periods and
complete unique output calls. Nineteen negative cases include a missing
late grant echo bit, a missing second stage or reset, invalid/ambiguous
clock, alias/duplicate/wrong name, bad prefix, unavailable skew command,
duplicate or cross-role plan corruption, mismatched width and differing
child clock periods. Every negative rejects with zero attempted
constraint calls. Seven unchanged predecessor profile suites also run
as standalone entry points, 97 positive/negative fixtures total,
89 rejected. No synthesizer/RTL change or physical acceptance follows.

The [typed C host and durable lifetime candidate](atlas_ne2000_bulk_service_v1.md) are now tested offline with the actual authorized NIC. The next physical-integration preparation is binding trusted lifetime
and peer confirmations and the typed host service to the real
authorized frontend, with source-only platform interfaces and end-to-end
offline tests. Until physical clock/pin and authority mapping are known,
no actual MMIO address, online Ethernet or final M10 fit is asserted.
