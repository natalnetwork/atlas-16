# M6n2d7c — retained administration on actual three-clock NIC

Compose the source-clock retained owner and NIC-clock HPS loss
monitor with the validated actual three-clock NE2000 frontend.
No raw admin opcode/ID injection port is exposed by this new
optional profile. The administrative service sees only coherent
offer/retire, lifetime/generation and retained view; command IDs
are allocated by the FPGA. The ordinary and guest ports are
unchanged. The owner and both admin mailbox domains receive only
coordinated reset. All packed request/reply fields must correspond
exactly to the existing wire protocol.

Inputs:
- `hps_reset_active` raw asynchronous candidate HPS hardware reset
  to the loss monitor; `service_loss` trusted NIC-clock synchronous
  indication. Monitor's registered loss drives actual frontend.
- `ingress_fence` independent trusted synchronous **a_clk** level
  from the future protected adapter, held across at least one
  source edge per HPS-only reset or service replacement episode.
  It is not the NIC loss or a raw asynchronous reset. The adapter
  must fence ingress before stale writes, even during the NIC
  monitor's qualification latency; discard partial staging, ensure
  old writers cannot submit, and hold fence while a_clk is halted.
- `peer_reset_confirmed` remains separately provided by a trusted
  external NIC-clock synchronous source; no generated proof from
  HPS release, local mailbox state or timer.
- `boot_lifetime` and access tags, command offer and exact retire
  use the owner contract. No actual authentication, boot token source
  or bus address is supplied by this profile.

The HPS candidate reset source reports NIC loss even if a_clk
halts; on resuming a_clk, independently held ingress fence is
sampled and advances generation before admitting or retiring.
Packet-service loss may occur while trusted admin service remains
authorized; a queued request then receives actual STALE. HPS-only
loss must fence both affected services via the future external
adapter. An already accepted immutable command may still complete
and its real reply remains held; no automatic rerun.

The test extends the actual packet fixture to use only owner
offers/retire, no externally assigned wire ID. Epoch discovery is
a STATUS with epoch zero and a newly allocated nonzero ID, real
STALE result. Startup fail-closed loss monitor advances the NIC
epoch once after coordinated reset. Actual RESET/REVOKE do not
clear owner identity. HPS reset capture, halted admin clock, real
retained TX ticket, old-generation retirement/offer rejection,
real reply and exact ABORT, greater session, and full coordinated
new lifetime are exercised. Test-only hierarchical observations
verify exact real wire correspondence, not drive private state.

This is offline RTL composition, not proof of independent real HPS
bridge or service isolation, physical clock/reset timing, or ETH0.
No board profile, physical register mapping or live actions.

## Offline acceptance (28 Dec 2026)

`python Tools/test_ne2000_retained_frontend.py --mutations --yosys yosys`
(Icarus 12.0, Yosys 0.23) passed 127,009 functional comparisons,
24,987 ordinary operations, 42 administrative operations (42
owner allocations, wire takes and wire replies; 42 actual NIC
takes and replies), 1,585 actual keyed ordinary verdicts,
1,514 immutable TX bytes, one RX frame/FCS and full 16 KiB
packet-SRAM comparison. 306,247 additional correspondence
samples. Actual ticket 3 survives HPS-only reset with a halted
admin clock; old generation cannot retire the held STATUS,
replacement retires exact key, stale original offer cannot
allocate another ID. Separate owner-only queued ABORT survives
HPS reset before CDC take and receives actual keyed STALE,
no ticket retirement; admin queued during packet-service loss
also receives actual STALE. Another accepted real STATUS
survives packet loss before reply capture. Stale peer proof,
wrong full-width ticket and premature OPEN remain refused;
fresh externally supplied proof permits the exact real abort
and greater-session OPEN. Coordinated reset establishes a
new externally supplied lifetime, rejects old lifetime and
discovers epoch 2 (startup loss).
Nine deliberate wrapper binding defects rejected. Generic
synthesis checks ten existing control synchronizer chains,
961 ordered bundled payload bits and four synchronous packet
memories, no SCCs/latches/undriven signals. New registered
loss and reset/port cones need a separate full structural
inventory and physical timing; old candidate constraints
are not automatically applicable to this new hierarchy.
Individual owner (3,121 checks, 19 mutants) and loss
(147 checks, ten mutants) regressions pass. The existing
Icarus RX-plan constant-select sensitivity warning is unchanged.
