# AOG1: relative selected OPEN offer register adapter

Source-only continuation of AOF1 and the exact AON1 ROM profile. No
physical address assignment or guest-visible register. This adapter is
not a file I/O capability. The protected receipt, separately bound
owner grant, source selection and actual scheduler remain independent.
AOG1 has a distinct capability word from the read-only AOR1 result
window; they must never be interchangeable.

## Register contract

All addresses are relative **32-bit word indices**; little-word order,
full-word accesses only, no concurrent read/write. Inaccessible reads
are zero, inaccessible writes cannot stage a new job. Host-only,
serialized, single outstanding, starting from coordinated drained
reset. The actual bus mapping, independent HPS observations, physical
CDC timing qualification and Linux reset ownership are not yet supplied.

| Index | Direction | Meaning |
| --- | --- | --- |
| 0 | R | 0x31474f41 (AOG1) capability |
| 1 | R | status (see below) |
| 2–13 | W | fixed identity, strictly ordered 0 through 11 |
| 14 | W/R | GO with monotone nonzero nonce / exact historical reply nonce |
| 15 | W | exact ACK of successful historical response |

Payload is 384 bits, 12 words low first. Bit 0 is least significant
in word 0. Fixed fields:

| Bits | Field |
| --- | --- |
| 31:0 | native version (= session = freeze generation) |
| 63:32 | already separately bound transport epoch |
| 127:64 | lease |
| 159:128 | ticket |
| 191:160 | serial |
| 192 | save (must be zero) |
| 193 | bank |
| 201:194 | mode |
| 209:202 | profile |
| 225:210 | owner |
| 289:226 | generation |
| 353:290 | boot |
| 383:354 | zero/reserved |

The RTL snapshots the independently observed live HPS context and grant
on the first word, insists on exact ordered staging, checks its entire
payload (including reserved bits) before GO, and refuses if context or
access changes. It forwards the same matched current HPS identity
through AOF1, which checks the distinct current CPU context and grant
before the actual registered scheduler acceptance. It never substitutes
an unchecked staged identity for a trusted current grant.

Status bits, low to high: READY, BUSY, OK, VALID, FAULT, ARMED. READY
requires joint drain; ARMED is possible only after all 12 words exactly
match the still-live snapshot; VALID/OK report historical scheduler
acceptance and echoed nonce. All other bits zero. A wrong ACK, uncertain
write, incomplete, repeated/out-of-order, non-full-width or simultaneous
read/write transaction, stale nonce or loss of the independent
qualification fences the local window. A full-width but nonmatching
payload leaves ARMED deasserted: a GO attempt fences; the C driver
instead revokes without GO. After an in-flight loss the crossing must
drain; no automatic replay. A local prelaunch rejection need not reach
the CPU CDC and grants no actor access. Independent grant withdrawal
remains mandatory; a reset must be coordinated externally. Inactive
reply data and CPU offer payload are masked.

## C producer

The new explicit AON1-only dispatcher entry consumes the same previously
resolved actual guarded choice; it internally calls the atomic
twice-observed C job selection and packs the exact returned fields
into twelve 32-bit words with bit extraction independent of struct
padding or host endianness. No outside filename, opaque buffer,
unqualified peer, or ad-hoc hash can be used. After checking capability
and READY, it selects exactly once, writes all words, requires ARMED,
uses the already monotone ticket as GO nonce, polls boundedly for
VALID+OK, checks echoed nonce twice, ACKs that exact nonce and waits
for READY/joint drain. A known or ambiguous fault fences dispatcher
and revokes its independent lease. The output job ID stays zero on
failure; if selection previously succeeded, its terminal job can be
determined by the original serial and ticket to acknowledge cleanup.
Neither an old ticket nor an uncertain ACK may be retried.

## Tests

`Tools/test_atlas_office_open_offer_window.py --mutations` exercises
actual RTL over three clock ratios, including two successful offers
without reset; partial/order/byte-enable/identity/reserved-bit/replay,
wrong ACK, host/access loss, reset, and independent CPU mismatch.
5,165 checks; eight compiling mutations are independently rejected.
No physical synthesis or timing claim. The new dispatcher C code
compiles for ARM Cortex-A9 hard float with warnings as errors.

`Tools/test_atlas_office_open_route.py --dispatch --aon1-fixture
--export-offer` includes the new test with the real selected C job and
a deliberately adversarial relative bus model: exact payload packing,
11 distinct faults including dropped stage, GO, ACK and drain timeout;
one additional successful selection and six actual AFSB frames.
All failures revoke, preserve durable state, and cannot replay.
Actual AFSB transport total for this test: 24 frames.
The earlier C selection export tests remain included.

The complete native `--continuous-open --aon1 --offer-cdc
--offer-window` option uses the actual C producer's reads and writes
on the actual AOG1 RTL, AOF1 CDC, native scheduler, actor, AFSB,
AOW3 and actual CPU import and redraw. Independent HPS/CPU current
qualification and underlying DDR/video are still functional test
fixtures, not hardware release. The `--wrong-offer` variant changes
one staged owner bit after C packing; no GO or file transfer is
permitted.

### Verified complete native results

| Profile | H:C | Checks | Retirements | AOG1 reads | AOG1 writes | AFSB words | AOW3 queries |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 7:5 | 1,666,396 | 4,164,096 | 16 | 14 | 2,064 | 15 |
| DB | 3:11 | 1,593,622 | 3,086,046 | 35 | 14 | 2,064 | 15 |
| DB2 | 11:3 | 1,595,279 | 3,081,315 | 14 | 14 | 2,064 | 15 |
| Total | | 4,855,297 | 10,331,457 | 65 | 42 | 6,192 | 45 |

Each complete test reached the exact imported banks and pixel-exact
ordinary redraw after grant withdrawal. The held malformed staged
owner negative at 7:5 passed 1,191,505 checks / 794,047 retirements;
it stopped before GO, no actor or AFSB transaction, C job revoked and
journal clear, old app pixels and protected state unchanged. Exact ROM
pin 28276ebd4a3773545de98b4823f3d6187e41a5b7813f87aa4cb92c965b1d481c
unchanged. Prior AOF1 RTL unit regression 1,395 checks / nine
compiling mutants also passed. Native repeat without reset is not
qualified by these single-import runs.
