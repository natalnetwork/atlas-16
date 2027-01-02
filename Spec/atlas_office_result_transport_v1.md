# AOR1 read-only Office result crossing (source-only)

The native chooser result is not a storage grant. Replace the direct
test observation with a separate synchronous-domain observation
transport. Reuse the proven bundled-data mailbox, with a different
exact context and no native acknowledgement output.

Context (226 bits, high to low): boot64, generation64, owner16,
profile8, mode8, bank1, save1, notice serial32, ticket32. Both serial
and ticket are nonzero and exact (no discovery). Independently supplied
CPU expected context and actual result context must agree with the HPS
query. CPU qualification requires original notice live/pending,
independent result pending, qualified native cleanup and free gate.
The result is a 9-bit row (0..255) or 511 for cancel, with one cancel
bit. A result observation carries 236 bits (context, cancel, index),
plus exact nonzero monotonically increasing query nonce and success.
A denial has zero payload. A held result snapshot is historical;
context/source changes poison the observation, with the unavoidable
synchronizer delay on remote revocation. It is never an authority;
actual result ACK/rearm must wait for separately qualified result
transport drains and independent binder revalidation.

No new source can send a file name, write native RAM, grant a job or
retire the notice. No production map or board timing is assumed.
Test first: three unrelated clock ratios, exact context/replay,
qualification loss, stopped clocks/reset and held sample poisoning;
then relative window and host C client before native integration.

## Relative HPS interface (not a physical address)
| Word | R/W | Meaning |
|---:|---|---|
| 0 | R | 0x31524f41 (AOR1) |
| 1 | R | Ready bit0, busy bit1, valid bit2, OK bit3, sticky fault bit4, context live bit5 |
| 2 | W | GO with nonzero query nonce; captures independently supplied exact host context |
| 3 | R | Exact reply nonce, zero when no valid reply |
| 4..11 | R | Little-endian 256-bit reply; 20 high reserved bits zero, payload masked on denial |
| 12 | W | Transport ACK with exact nonce |
| 13..15 | R | zero |

Only full 32-bit byte-enabled accesses are accepted. No host-provided
filename, ticket staging, raw data write or native command. Invalid
writes/context withdrawal fence the window, mask data and drain.
The client pins ADPH1, double-reads every reply, rechecks exact nonce,
status, independently observed context and both drains before returning.
It spends a queried serial/ticket even on a CPU denial; a same-pair
re-observation must retain identical context, and an already observed
result is immutable. A newer pair requires both counters strictly
increase. A lost or ambiguous command poisons the client; no restart
or replay is attempted.

The optional ADR1 result-drain guard requires a synchronized single
HPS witness closed AND drained AND not fenced, plus local CPU drain,
before the independent terminal result ACK. The guard continues to
require closed/drained through actual notice ACK and observed clear.
Neither a transport ACK nor an idle flag may consume the native
result. The repeat co-sim gates actual terminal ACK after explicitly
closing the test-only host access controller. Its initial app state,
trusted context, scheduler hold, post-publication confirmation and
functional video model are still source fixtures, not production
control/Quartus/board qualification.

## Independent component evidence
Three HPS:CPU ratios 7:5, 3:11, 11:3, each 3,621 direct CDC checks
(10,863 total), including every bit of the three exact contexts;
seven compiling mutants rejected, including both redundant CPU
admission comparisons, gate/cleanup, row, nonce and source change.
C/window/CDC 87 checks per ratio (261 total), including torn/forged
payload, loss, denied-then-replayed identity, invalid bus writes and
closed/fenced drain distinction. Supervisor 131 optional-result
checks and 106 legacy checks pass. Old AOI1 CDC 540 and C/window 70
checks pass; old guarded choice 56 checks pass.

Actual x86 and QEMU Cortex-A9 C callback traces against the same
relative RTL are byte-identical for repeat/denial and lost ACK:
7:5 191/41, 3:11 257/53, 11:3 181/39 trace events (762 per
architecture). No physical ARM timings inferred.

## Full native integration evidence
Optional `--bind-choice --result-cdc` repeats the actual ordinary
native dialog chain with no direct result snapshot (op27 explicitly
disabled), actual AOR1 C/window/CDC into the guarded binder and
independent original context. Transport ACKs leave the independently
retired native result pending until closed/drained and terminal ACK.

| Profile | HPS:CPU ratio | Checks | Actual CPU retired |
|---|---:|---:|---:|
| Calc | 7:5 | 1,635,560 | 2,118,533 |
| DB | 3:11 | 1,619,798 | 1,595,527 |
| DB2 | 11:3 | 1,620,682 | 1,579,099 |
| Total | | 4,876,040 | 5,293,159 |

Each run: two successive dialog contexts, four exact AOR1 transport
nonces 1..4 with no reset, three correct OPEN proposals across profiles,
three refused existing SAVE proposals; six replay denials; joint
closure/drain, native scrub, app restoration, immutable file image
and receipt. ADPH1 pin unchanged
`8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02`.
No file payload read/write, file job dispatch or physical activity.
