# M6n2d7d — retained-profile CDC/reset inventory and review-only timing

The actual `atlas_ne2000_retained_frontend` nests the existing
three-clock NIC under `nic`, the FPGA admin owner under `owner`,
and the independently sourced loss monitor under `reset_source`.
This is a generic flattened Yosys register audit, not Quartus
post-fit STA. It intentionally does not constrain or configure
a real board. Prior candidate path names are not directly valid
for this new hierarchy.

```sh
python Tools/test_ne2000_retained_inventory.py --yosys yosys \
  --mutations --inventory retained-inventory.json
```

## Functional paths, reset paths, primary domains

| Transition | Launch clock → receive clock | Width |
|---|---|---:|
| nic.core.nic.transport.h_launch → d_capture | h_clk → clk | 183 |
| nic.core.nic.transport.d_launch → h_capture | clk → h_clk | 186 |
| nic.admin_transport.admin_mailbox.h_launch → d_capture | a_clk → clk | 195 |
| nic.admin_transport.admin_mailbox.d_launch → h_capture | clk → a_clk | 397 |
| ordinary mailbox request/reply toggles and local-up | h_clk ↔ clk | 4 |
| ordinary run + ack | clk ↔ h_clk | 2 |
| admin mailbox request/reply toggles and local-up | a_clk ↔ clk | 4 |
| **Functional total** | | **971** |

The unchanged 961 data bits and ten first-stage control paths
are checked for exact bit correspondence, clock, and sole
first-stage fanout. In addition, two registered reset origins
in NIC clock domain, `nic.core.supervisor.reset_q` and
`reset_source.loss`, now reach the same ten generic h_clk
sequential-input sink entries through precisely
`nic.core.nic.mailbox_reset`. The report lists 20 entries
(origin × sink), not 20 distinct final routed physical pins.

| Ordinary sink group | Inputs per origin |
|---|---:|
| req_toggle, h_launch, h_capture | EN (3) |
| h_state[0], h_state[1] | D (2) |
| h_state | EN (1) |
| ack | D and EN (2) |
| h_reset_release, h_control_release | ARST (2) |
| Total per origin | 10 |

Both register origins also reach the same eleven ordinary
externally masked output groups through that reset net, and
neither has a bypass. The only direct primary ancestor of
the ordinary reset cone is coordinated rst; the raw HPS reset
is captured separately and cannot propagate combinationally
to any ordinary/admin command or response. Raw HPS reset
and rst form the two-input OR to a shared ARST of the
two-bit `reset_source.reset_hold` cell. This is one generic
sequential-input entry (shared vector ARST) in the inventory.
The raw source has no other sequential sink or primary output.
The separate first-stage/second-stage sample chain receives
the last hold bit; each preceding bit has sole next-stage
fanout. Its last sample bit and trusted clk-synchronous
service_loss feed only the registered loss OR. The capture
and sample stages are not new inter-clock payload paths.

All six original mailbox/RUN release chains remain, including
two admin release chains reset **only** by coordinated rst.
The monitor's own two hold bits, two sample bits and loss
register are separately checked. No direct functional
h_clk↔a_clk path. The 55 non-clock/non-system-reset primary
ports comprise 21 admin a_clk, 19 ordinary h_clk, 14 NIC clk
and one asynchronous raw HPS reset. The coherent ingress
fence and access/lifetime/offer/retire are exclusively a_clk;
proof and service loss are exclusively clk; each input,
register and output is checked for all foreign-domain
dependencies. Root rst remains an external coordinated
constraint prerequisite, not an assumed synchronous clock.

The exact 793 retained-owner register bits are all in
a_clk. Identity, command key, reply, result-valid, counter,
generation, and state are stored independently of HPS loss;
ordinary loss cannot reset them. Fixed-value synchronous reset
on retained fields is checked against rst only. The 64-bit
boot-lifetime register is enabled only by rst with D equal to
the external token; the dynamic identity-fault bit and
two admission-arm bits use their defined local synchronous
logic (arming may clear on ingress fence intentionally).
No owner async reset. Exact local wire key/reply alias order
into existing admin mailbox is verified.

## Timing candidate: no broad exception

`Hardware/ne2000_cdc_fit/atlas_ne2000_retained_candidate.tcl`
preflights three distinct actual clocks, the five loss-monitor
registers, all 793 owner register bits, and then calls the
existing **three-clock** procedure with the nested prefix
`atlas_ne2000_three_clock_frontend:nic|`. It verifies all
prior exact bundle and control register names, first/second
stages and six mailbox release chains and supervisor reset_q
before applying anything. Candidate constraints remain
exactly ten one-bit launch-to-first-stage false paths and
twelve full-bundle max/min/skew constraints. Receiving period
factors are 0.5, -1.0 and 0.25. No extra false-path for the raw
HPS reset, loss monitor local sample, reset fanout or owner.
A fitter merge/rename or missing endpoint causes preflight
failure, not wildcard substitution. There is no actual
clock selection in this file.

The restored HPS reset source needs physical assertion pulse
width/polarity/ancestry, hold-chain recovery/removal, sample
first-stage resolution/placement/MTBF, and the registered
loss path through all masks and ordinary async reset/enable
sinks reviewed at the actual target. Consider raw assertion
and clock-stopped cases; the simulated short pulse is not
electrical qualification. Synchronous downstream loss
does not remove the need to fence actual HPS ingress before
the loss monitor's detection latency; source ingress fence
is separately trusted and held over a_clk. An authenticated
independent external peer proof and boot-lifetime provisioning
are still prerequisite. Do not infer them from this inventory.

Synthetic fixture uses 13/20/17 ns host/NIC/admin periods
only for collection and budget arithmetic (not target clocks),
with no real TimeQuest or Quartus fitting:
```sh
for mode in good missing missing_reset wrong_name duplicate wrong_clock \
  multi_clock no_clock bad_period same_clock missing_loss missing_hold \
  missing_owner wrong_owner_clock wrong_loss_clock; do
  tclsh Hardware/ne2000_cdc_fit/tb_ne2000_retained_constraints.tcl \
    "$mode" Hardware/ne2000_cdc_fit/atlas_ne2000_retained_candidate.tcl
done
```

The JSON report is generated on demand, not a fitted netlist.
It includes 992 named entries (971 functional, 20 registered
reset entries, one raw shared ARST), six mailbox reset chains
and the separate loss chain, all port domains and owner field
widths. It is not an electrical signoff.

## Offline acceptance (28 Dec 2026)

Yosys 0.23 structural audit passed the exact 971 functional,
20 registered reset entries, one raw shared ARST, 55 primary
port domains and 793 owner bits. Eighteen deliberate structural
mutants rejected: prior ordinary CDC/control/reset defects plus
incorrect owner clock/reset/ingress, raw reset bypass/OR logic,
early hold or sample stage usage and raw source bypass.
Synthetic Tcl fixture positive case recorded 22 calls, fourteen
negative selections rejected before any constraint call (nine
inherited and five new owner/loss selections). Original
three-clock candidate fixture passed unchanged. Actual
retained frontend regression: 127,009 functional comparisons,
306,247 wire correspondence samples, 42 actual admin takes/
replies with exact owner correspondence, four synchronous
packet memories. No physical timing or actual HPS qualification.
