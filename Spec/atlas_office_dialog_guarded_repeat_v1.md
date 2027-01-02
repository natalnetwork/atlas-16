# ADR3 guarded catalog/binder with repeated actual native choice

A source-only test extension to ADR2. The optional `--bind-choice`
uses a single real guarded AtlasFS store, selection broker and
dialog choice binder across both ordinary dialogs in the same boot
and reset generation. No production C or HDL logic changes.

The broker obtains its catalog from the real guarded C regular-image
store, with independent AOI1 C queries through the actual asynchronous
RTL window for discovery and every revalidation. The exact issued
208-byte page is compared to a separately computed catalog oracle,
then sent by the existing ADP1 C/CDC transfer. The same broker holds
the original catalog and receipt until the actual native user result.

Actual choice values are obtained twice from the independent retired
choice scope after native scrub and at the held ordinary scheduler
boundary. The simulation fixture checks that the choice is still
pending and its modal clean, gate free and original notice live.
No filename or index is fabricated from the test harness. Each
observation includes all nine result fields, and the actual C binder
checks exact context and equality of observations before resolving.
This result-observation adapter is explicitly a *test fixture*, not an
HPS result CDC, physical address or production authorization.

The OPEN selection only produces a read-only proposal for the exact
issued row. Existing SAVE is refused with EXISTS and an empty plan;
never silently overwrite. Repeating the same result is refused.
The guarded immutable filesystem image and receipt are checked after
issue and resolution. ACK/rearm then proceeds exactly as ADR2, with
continuous C client nonces and no broker reset. The existing direct
ADR2 fixture remains available as the default option.

Next: separately protect result crossing with monotone read-only
transport/coherent observation; bind actual result/receipt to a
one-shot trusted job authorization, then revalidate the combined
native OPEN/SAVE receiver and its exact image. New name/overwrite
confirmation still requires independent native decisions. No physical
I/O, production MMIO, file payload read, file write or real job is
authorized by this test.

## Verified (2027-01-02)

| Profile | Clock ratio | Checks | CPU retires |
|---|---:|---:|---:|
| Calc | 7:5 | 1,635,458 | 2,118,533 |
| DB | 3:11 | 1,619,642 | 1,595,527 |
| DB2 | 11:3 | 1,620,588 | 1,579,099 |
| Total | | 4,875,688 | 5,293,159 |

All three OPEN proposals are correct (B.ASH, B.ADB, B.ADB).
All three existing SAVE requests return EXISTS with zero plan.
All six replay attempts return STALE_GRANT, with exact untouched
images and receipt; four coherent actual result observations per
profile. AOI1 and ADP1 nonces remain strictly contiguous.
Original guarded choice binder 56 checks pass. Unchanged ADPH1 ROM
`8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02`.
