# M6n2d14d — separate protected launch lifecycle in actual frontend

Combine the already verified stage and actual launch/terminal
mailboxes with independent four-phase run/stop and registered
idle proof for the operation lane. Both share the trusted local
host authority, but carry independently tagged source and reader
envelopes. Closing stage admission is mandatory for actual launch,
not a reason to close the operation mailbox. Normal operation
stop blocks new launches, keeps any accepted result until exact
reader or private drain on source revoke. Actual fresh local
session requires stage stop/drain, operation stop/drain, actual
NIC owner drain and freshly withdrawn/reasserted peer proof.
Pass extra operation drain into existing real gate *after* genuine
peer proof tracking; do not generate fake peer low evidence by
masking proof with transport state. Transport reset clears both
mailboxes/control only, still revokes actual core without reset.
TX word interface remains local; physical address and trusted
source/role provision, routed CDC timing, HPS/ETH0 remain open.

## Interface and actual lifecycle

The optional actual top exposes the existing stage 315/302
envelope and a separate launch 267/276 envelope at h_clk.
Both check the same trusted h local authority; each request and
reader still supplies its own complete identity. The stage lane
requires its own stop proof/recorded 193-bit grant for actual
launch. The operation lane can remain RUNNING while staging is
stopped. Its independent control_stop command is a normal
admission stop, not actual NIC revoke. The operation gate follows
actual session active; falling ack requires host gate closed and
raw launch/reply discharged. Independent registered idle proof
covers initial reset release ordering. Destination local idle
alone cannot qualify an operation stop.

The stage frontend optional ENABLE_CONTROL_DRAIN defaults to zero
to preserve previous configuration. The actual remote wrapper opts
in and passes proved control_stopped to the separate evidence
condition; never mask the raw peer_reset_confirmed value reaching
proof_armed, because that would synthesize a false low transition
on old high peer proof. New open requires stage stopped, operation
stopped, actual RX/TX owner drain and true new peer proof. Transport
reset is coordinated only for stage and operation mailboxes and
their control chains; the actual core sees fence, not reset.
TX word, supervisor cancel and guest registers stay local.
No assigned HPS physical addresses.

## Verified actual results

Six independent half-clock ratios 5:7, 7:5, 3:19, 17:3, 5:5,
11:13: 1,121,677 assertions and 24 full 16 KiB guest SRAM scans.
10,164 actual RX bytes, 24 actual launches and COMMIT, 12 actual
ACK, 24 visible host responses including no-accept/lost cases.
Exact 1514-byte FCS/wrap and 60-byte RX. Control stopped while
stage uploads; control START with halted source cannot use stale
ack. Actual stage stop proof still mandatory; independent actual TX
ticket retained on revoke, explicit local cancellation gives TXE,
old actual RX PRX retained. Held real terminal in source clock
alone blocks fresh session even after actual NIC and stage drain;
old source can read historic result, raw drain cannot fabricate
fresh peer low, then genuine peer withdrawal allows new open.
Destination revoke status3 while actual accepted writer survives,
same old grant quarantined; coordinated transport reset with host
clock halted preserves actual writer and blocks fresh open until
both remote reset/idle proofs. Fresh session no replay.

10 deliberate functional faults and four structural defects
rejected. Generic flattened actual composition 6,115 FF bits,
five exact bundled captures: 315/302 stage, 193 stop-grant,
267/276 operation (1,353 bits), fourteen two-stage controls,
twelve reset-release names (optimizer may merge equivalent local
chains). Same underlying RAM shape as prior actual stage
frontend, no SCC/latch/undriven or other raw domain dependency.
Prior actual stage frontend 742,038 checks / 24 complete scans
and 13 functional/4 structural defects reverified after optional
extra drain change.

REVIEW ONLY combined timing candidate exact endpoints and clocks:
14 first-stage only cuts, five full max/min/skew budgets.
Mock periods 13/20 ns and 9 bad endpoint/clock cases rejected
before any exception, not TimeQuest execution. Physical routed
delay/skew, recovery/removal, MTBF, HPS role/mapping and ETH0
remain independent. Protected TX word CDC is next.
