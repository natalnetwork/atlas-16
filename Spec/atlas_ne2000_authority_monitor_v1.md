# M6n2d12c — hold a coherent observation for one lease

M6n2d12b's per-word full CAPTURE/read/release sequence is deliberately
conservative but timed out in the actual logical RX fixture before
the first byte. The existing observer hardware already keeps a stable
snapshot with sticky invalidation. An exclusive portable observer
context can therefore retain a single snapshot for exactly one lease,
read the identity once, and check its actual status once before and
after each ordinary word. The existing C packet guard and the
per-edge tagged hardware remain unchanged. No authorization is
cached without a real hardware status read.

- A fresh monitor probes the observer signature, CAPTUREs, obtains all six
  words and checks actual held/authorized status after the last word.
  A captured view that is inactive, invalid or malformed cannot bind.
  It never invents or changes a lease.
- For each observation, read actual held-status. Only status 3
  (PRESENT|AUTHORIZED) authorizes publishing the cached immutable full
  identity. Hardware status5 (PRESENT|INVALID) is definitive loss; return
  coherent unauthorized with zero identity, retire this monitor's
  authority, and never read a status to reactivate it. Missing or
  impossible status and bus errors are sticky faults.
- A separate explicit RELEASE may be attempted exactly once while the
  context still has definitive local snapshot ownership. For valid
  held state 3, release may return 3 or 5; invalid5 must remain5.
  Inactive1 may release as1/5. No implicit release after ambiguous
  transport; external observer fence/reset is required for recovery.
- No retry, auto-renewal, stale identity publication or physical map.
  Real independent observer fencing and exact per-edge tagged provider
  are still required. Optimization changes the number of observation
  transactions, not the existing source watchdog or protection.
- A new service must explicitly obtain a fresh lease, create a new
  monitor and bind exact identity. Snapshot cannot be taken over or
  reset as a workaround for uncertainty.

## Tests

Portable exact fixture tests every initial bind exchange, status
loss, discontinuous/invalid status, explicit release success/failure,
reentry, close and no reactivation. Test actual managed observed
NIC with cached monitor status on each real word, exact retained
reconciliation, then actual 60-byte RX with the existing 16,384-
clock fixture budget. Compare actual source counter and all guest SRAM,
FCS and IRQ. No production timeout change or line-rate assertion.

## Implemented evidence

- Portable monitor 969 exact checks, ten mutants rejected, native
  ASan/UBSan and ARMv7 Cortex-A9 hard-float static QEMU exact counts.
- Real observed managed three-clock NIC C/RTL with the original
  diagnostic 16,384-clock source-idle budget: actual 60-byte RX,
  exact guest SRAM/header/FCS/IRQ. 1,527 frame steps and 29,626
  ordinary transfers in the RX provider experiment, 59,054 protected
  observer words during frame versus about 531,405 in the corresponding
  fully fresh-snapshot test (the latter needed an explicitly relaxed
  diagnostic budget). Maximum actual NIC source idle fell from 98,738
  clocks to 15,589, a 6.33-fold reduction; this leaves only 795 clocks
  in this test fixture. No RTL timeout was changed. The default 4,096
  clock production profile and actual HPS timing/ETH0 remain unqualified.
  A separate diagnostic fixture set to that default numerical budget
  (4,096 clocks) returned real TIMEOUT code10, zero accepted bytes,
  commit or receive IRQ, unchanged guest ring; 47,401 checks. Neither
  test changes production RTL.
- Same retained monitor and existing fixture budget for real 60-byte
  TX as well: immutable TX snapshot after actual guest SRAM overwrite,
  2,217 service steps, 85,724 observer words, exact local PTX/IRQ.
  Combined guarded RX/TX provider test 1,748,311 checks, 72,488
  ordinary transfers, 144,986 observations. No physical transmission.
- Lease loss after real frame: exact status invalidated, old guard
  issues no more ordinary words, explicit known-invalid snapshot
  release, new lease4 read independently. No replay or wire traffic.

```sh
python3 Tools/test_atlas_ne2000_authority_monitor.py --mutations
python3 Tools/test_atlas_ne2000_authority_monitor.py --sanitize
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --observed --guarded-frame-fast
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --observed --guarded-frame-fast-tight
```
