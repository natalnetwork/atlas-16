# AOF1: selected read-only job offer across the HPS/CPU clock domains

Source-only AON1 extension. No physical host register allocation,
board programming, real media access, production receipt/grant
installation, or file write. The exact already verified AON1 guest ROM
is unchanged; no arbitrary hash or new native address.

## Exact C selection and typed offer

The source-only AON1 dispatcher has an additional atomic launch+offer
function. It consumes the actual guarded selection and independently
observed exact post-rearm owner/context/receipt/grant twice, rechecks
the bound exact route, and selects the real guarded read-only C job.
For the native AON1 profile version == session == freeze and
1 <= version <= 32767 are required before the offer can be returned.
The typed output is the exact twice-observed context used in the
successful selection, not a separately supplied filename, reconstructed
guest command, or independent user-controlled job record. On rejection
both outputs are zero. The legacy factory cannot call the export
variant. No selected plan can be replayed. Previous launch variant and
old pins are unchanged. This context is a private trusted software
data structure, including a receipt; only the fixed identity and
grant fields below cross in AOF1. It is not itself a storage grant.

## Crossing contract

AOF1 is a single outstanding, source-only trusted offer CDC using the
existing bundled-data mailbox. HPS payload: 226-bit native context
(boot64, generation64, owner16, profile8, mode8, bank, OPEN/SAVE,
serial32, ticket32), 128-bit already bound grant (lease64,
transport epoch32, native version32), 32-bit monotone query nonce.
Response: the actual scheduler admission outcome (one bit) and exact
echoed 32-bit nonce. On each side the current independently qualified
context and grant must match the immutable offered identity. The CPU
scheduler must be ready; the crossing emits one exact matching offer
and samples the actual registered scheduler admission, not merely
mailbox acceptance. Invalid input, replay, identity/grant mismatch,
not-ready or declined scheduler, and withdrawal/loss during a pending
transaction fence the crossing and request independent revocation.
A reply remains historical and is masked on HPS current-context loss;
it does not by itself authorize any CPU file access. No stale native
offer payload is visible when the offer is inactive.

Use coordinated reset; drain both clock domains and consume exact
response before considering another offer. Nonce highwater is not
reset by ordinary transactions. CPU-direct current grant and actor
scope remain independent and must mask loss before servicing file
data; HPS-side loss propagates through synchronizers and must not be
treated as asynchronous instantaneous CPU authority. AOF1 does not
qualify physical CDC timing constraints. HPS/CPU post-rearm
independent trust sources and production grant/receipt adapters are
still outside this source-only crossing.

## Native chain test

The --offer-cdc option on the AON1 continuous fixture routes the actual
C-exported selected job through the real HPS-clock crossing into
the actual CPU-clock scheduler; the CPU stays held at ordinary
KEY_POLL until the HPS receives and consumes the checked
admission reply and the offer transport is jointly drained.
No forced cold PC, legacy grant RAM writes, or direct CPU-domain
offer pulse in this case. When released, actual precise entry and
actor reads, AFSB typed read, AOW3 retired receipt, exact banks,
source/request/reply/scratch scrub, withdrawal and ordinary redraw
remain independently verified. The actual current grant echo and
host wrapper/initial ordinary app state still use separately
qualified synthetic fixtures.

The adversarial --wrong-offer variant modifies the exported owner
only at the HPS input test boundary. A different independently
observed owner must not produce a CPU offer, actor read or AFSB
request. The actual trusted C route is withdrawn with the selected
job terminal stale, durable state unchanged and ordinary app still
usable. This is a test of deliberate input mutation only, not a
production external peer or physical attack.

Reproduce the unit with Tools/test_atlas_office_open_offer_cdc.py
--mutations; C route with --dispatch --aon1-fixture --export-offer.
Append --offer-cdc to AON1's verified native dialog test and use
--wrong-offer for the negative path.

## Final verified evidence

CDC unit 412/267/716 checks (7:5, 3:11, 11:3), total 1395;
nine independently compiling mutations rejected. Two offers without
reset at unit scope. The actual C export test covers 3 jobs / 18
AFSB frames, 24 existing fault/replay cases, 2 non-OPEN terminal
choices, three extra native version/session/freeze identity refusals
and old factory rejection. Old dispatcher actual 18 frames passes.
New C source builds Cortex-A9 hard-float, warning-as-error.
Complete exact AON1 native CPU+C chain now takes all HPS offer
fields (boot/generation/lease/epoch as full-width export, plus selected
owner/profile/mode/bank/serial/ticket and version) from the actual C
output, not from the independently observed CPU-side grant.

| Profile | H:C | Checks | Retirements | AFSB words | AOW3 queries |
|---|---|---:|---:|---:|---:|
| Calc | 7:5 | 1,666,338 | 4,164,096 | 2,064 | 15 |
| DB | 3:11 | 1,593,529 | 3,086,046 | 2,064 | 15 |
| DB2 | 11:3 | 1,595,225 | 3,081,315 | 2,064 | 15 |
| Total | | 4,855,092 | 10,331,457 | 6,192 | 45 |

Final wrong owner test: 1,191,481 checks / 794,288 retirements.
Zero native actor or AFSB transaction, exact unchanged original
application screen and banks; actual C job revoked/stale and
cleared journal. Prior preliminary DB 7:5 also passed 1,593,557
checks / 3,088,190 retirements, with the initial test harness
authority fields supplied independently. No actual media writes.
