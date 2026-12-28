# M6n2d6d — exact three-clock CDC inventory and review-only timing candidate

Actual flattened optional profile: `atlas_ne2000_three_clock_frontend`,
with three independent clock ports. This is a generic Yosys register
inventory, not a Quartus post-fit netlist or Timing Analyzer result.
No board QSF is changed, no actual clock is selected by this work.

Run:

```sh
python Tools/test_ne2000_three_clock_inventory.py --yosys yosys \
  --mutations --inventory three-clock-inventory.json
```

The optional inventory JSON enumerates every audited functional pair
and each reset-related sink with RTL names/bit indices, six local
reset release chains, all 51 nonclock/nonroot-reset port domains and
ordinary reset output masks. Numeric Yosys IDs are deliberately not
used as durable endpoint names.

## Exact functional crossings

| Launch → capture | Direction | Width |
|---|---|---:|
| core.nic.transport.h_launch → d_capture | h_clk → clk | 183 |
| core.nic.transport.d_launch → h_capture | clk → h_clk | 186 |
| admin_transport.admin_mailbox.h_launch → d_capture | a_clk → clk | 195 |
| admin_transport.admin_mailbox.d_launch → h_capture | clk → a_clk | 397 |
| Ordinary mailbox req/reply toggles, local-up signals | h_clk ↔ clk | 4 |
| Ordinary run_enable, ack | clk ↔ h_clk | 2 |
| Admin mailbox req/reply toggles, local-up signals | a_clk ↔ clk | 4 |
| **Total** | | **971** |

The audit checks each launch bit to corresponding capture bit,
actual clock, every first-stage control source and second stage,
first-stage sole fanout, registered run launch, six local asynchronous
assertion/synchronous release chains. A conservative combinational
cone walk from every register or memory output into every foreign
sequential input finds the complete registered crossing set, including
D, enables and resets. Port-domain checks reject raw primary-input
or register dependencies into a foreign clock or output except the
explicit reset masking below. No h_clk↔a_clk functional path.

## Extra reset-assertion fanout (not payload, not a blanket cut)

The actual composition adds a registered NIC-clock reset request,
`core.supervisor.reset_q`, also the trusted NIC-domain input `loss`.
Both reach ordinary `core.nic.mailbox_reset` (as does coordinated
`rst`). In addition to the 971 functional pairs, the generic audit
found **10 sequential-input sink entries** from reset_q into h_clk
through that exact reset net. Primary loss reaches the same sinks.
This is an exact generic representation; shared vector EN and ARST
are recorded once using the first Q, and not an assertion that
there are ten physical routed reset endpoints.

| Ordinary h_clk sink | Input |
|---|---|
| transport.req_toggle, h_launch, h_capture | EN (3) |
| transport.h_state[0], h_state[1] | D (2) |
| transport.h_state | EN (1) |
| ack | D and EN (2) |
| transport.h_reset_release, h_control_release | ARST (2) |

Raw reset immediately masks ordinary externally visible eleven
output groups (h_req_ready, h_drained, h_rsp_valid and all reply
fields). The ordinary host ack uses local drain, which is intentionally
masked while reset is asserted. Deassertion does not grant admission:
the local release chains and peer-ready synchronizers run first.
Audit proves neither reset_q nor loss has a foreign path bypassing
mailbox_reset, and that only reset_q, rst and loss drive this reset
cone. Admin mailbox's two release chains have **only** coordinated
rst, independent of ordinary loss. The six chains are ordinary
mailbox host/destination, run-control host/destination, admin
mailbox host/destination. No unexpected admin-reset coupling.

These extra reset/enable paths are **not** included in the ten
control cuts; their real assertion pulse, local release, recovery
and removal, and any guarded combinational mask paths must be
reviewed on the post-map/post-fit target. A generic audit does not
make an asynchronous reset path timing-safe.

## Review-only TimeQuest candidate

`Hardware/ne2000_cdc_fit/atlas_ne2000_three_clock_candidate.tcl`
must be invoked explicitly only after defining three actual,
distinct clock objects and checking post-fit net names.
It reuses exact collection/clock helpers from the prior ordinary
candidate, but does **not** invoke its two-clock procedure.

All synchronization endpoints, downstream second stages, six
reset chains and registered reset_q, and all four complete launch/
capture collections preflight before applying anything. Exactly
ten scalar first-stage cuts and 12 data constraints (four full
bundles × max/min/skew). No blanket clock-group or reset exception.
The candidate budgets retain 0.5, -1.0 and 0.25 receiving-period
factors; negative min relaxes arbitrary async hold relationship
but does not prove actual bit skew. Synthetic fixture only:

| Bundle | Example receiver | Max ns | Min ns | Skew ns |
|---|---:|---:|---:|---:|
| ordinary request | 20 | 10 | -20 | 5 |
| ordinary reply | 13 | 6.5 | -13 | 3.25 |
| admin request | 20 | 10 | -20 | 5 |
| admin reply | 17 | 8.5 | -17 | 4.25 |

These **13/20/17 ns are fixture examples, not selected board clock
periods**. Real reports must confirm every correspondence, no missing
or unconstrained endpoints, actual per-bit delay plus setup and
uncertainty, actual skew, synchronizer placement and review MTBF
and reset release timing. Merged/renamed/missing endpoint must
fail preflight and trigger review; do not silently select wildcards.

Run fixture (Tcl only, no TimeQuest):

```sh
for mode in good missing missing_reset wrong_name duplicate wrong_clock \
  multi_clock no_clock bad_period same_clock; do
  tclsh Hardware/ne2000_cdc_fit/tb_ne2000_three_clock_constraints.tcl \
    "$mode" Hardware/ne2000_cdc_fit/atlas_ne2000_three_clock_candidate.tcl
done
```

Nine structural mutations are rejected: unregistered run launch,
first-stage fanout, rotated data bits, foreign functional enable,
early reset stage, admin reset coupled to ordinary loss, raw
foreign output, reset bypass, and raw foreign admin input.
Nine synthetic bad endpoint/clock cases are rejected before any
constraint call; positive fixture records exactly 22 calls. No
physical STA, board fit, real HPS register mapping or Ethernet
operation. The genuine external peer loss/reset source and
trusted admin ID lifetime/reconciliation remain separate work.
