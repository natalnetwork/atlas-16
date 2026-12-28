# M6n2d5c – NE2000 CDC path inventory and candidate timing budget

Scope: actual optional `atlas_ne2000_host_cdc_frontend`, not an
installed board design. No HPS physical clock, register address,
pin, fitter result, MTBF or live Ethernet is inferred from the
offline tests. The ordinary host and NIC clocks remain independent.
Trusted administration, guest ports and packet memory remain NIC
clock local.

## Launch/capture inventory

All ordinary CDC paths terminate at registers. The run command
used to be a combinational decode of NIC state. It is now a
separate NIC-clocked launch flop, with async assertion from the
local reset-release chain and local-clock release; this avoids
a combinational state-decoder hazard at the synchronizer input.
Its asynchronous reset deassertion remains subject to ordinary
recovery/removal analysis. No interface or handshake semantics
change.

| Launch | Capture | Width | Host/NIC direction | Physical treatment |
|---|---|---:|---|---|
| transport.h_launch | transport.d_capture | 183 | H→N | full bus path delay and skew |
| transport.d_launch | transport.h_capture | 186 | N→H | full bus path delay and skew |
| transport.req_toggle | transport.request_sync[0] | 1 | H→N | first stage only |
| transport.reply_toggle | transport.response_sync[0] | 1 | N→H | first stage only |
| transport.h_reset_release[1] | transport.h_up_sync[0] | 1 | H→N | first stage only |
| transport.d_reset_release[1] | transport.d_up_sync[0] | 1 | N→H | first stage only |
| run_enable | run_sync[0] | 1 | N→H | first stage only |
| ack | ack_sync[0] | 1 | H→N | first stage only |

There are six two-stage control synchronizers and four local
async-assert/two-stage release chains (transport h/d reset and
supervisor h/d control release). The first stage must have no
functional fanout, and the path between stages must retain
normal clock timing.

```mermaid
flowchart LR
  Q["Source launch register Q"] -->|"183 or 186 stable bits"| D["Receiver capture register D"]
  T["Source toggle"] --> S0["RX clock edge n<br/>Sync stage 0"]
  S0 --> S1["RX clock edge n+1<br/>Sync stage 1"]
  S1 -->|"old registered value permits capture"| D
  D --> NEXT["RX edge n+2<br/>data captured"]
```

At source launch, the payload and request toggle are captured
on the same source edge. Even with ideal zero-delay control
and arbitrary relative phase, the first receiver sample can
occur no earlier than launch. The second stage observes the
first stage on the next receiver edge. The receiver captures
the bundle on the following edge (nonblocking assignment
semantics). Thus, in the ideal earliest-capture case, there
are at least approximately two receiving periods between source
launch edge and capture. Metastability can delay the observed
toggle; it must not be used to promise a fixed transfer delay.
The producer holds the launch register through the entire
request/reply round trip, including the receiver's capture.
The mirror direction uses the same rule.

The physical inequality to verify at the worst PVT corner
is conservative: source tCO + routed data path + destination
setup + total relative clock latency/uncertainty/variation
margin < **one** receiving period. This leaves another period
of guard before the earliest normal capture. Check minimum
delay/hold separately using the protocol's proven launch
retention and actual receiving edge, including reset release.
This inequality is a design target, not measured delay.

## Candidate constraints (not installed)

`Hardware/ne2000_cdc_fit/atlas_ne2000_cdc_candidate.tcl`
defines a procedure only. A future physically reviewed top
must call it with the exact hierarchy prefix ending in `|`
(or empty for the profile as top), and the **actual** host and
NIC clock names. No implied 50/100 MHz clock. The procedure
preflights all named registers, exact identities, bit counts,
and every endpoint's unique expected clock before any timing
exception is applied. Different synthesized names, renamed or
merged chains, wrong clock or missing bits stop the process.
Never repair a mismatch by replacing the exact selectors
with broad wildcards.

* Six `set_false_path` exceptions only from a single launch
  register to its corresponding first synchronizer stage.
  No clock-group exception, no cut to second stages, no
  global reset exception.
* Two full-bundle `set_max_delay` requirements of 0.5 times
  the receiver period and two `set_min_delay` requirements of
  minus one receiver period (relax the arbitrary cross-clock
  edge hold relation); these are review budgets. The actual
  data hold proof is the handshake, not a negative delay.
* One `set_max_skew` across each whole bundle of 0.25 times
  the receiver period. Skew alone cannot catch all bits
  arriving late. Neither data bundle is marked false path.
* A physical integration must inspect the actual TimeQuest
  path delay and clock-latency accounting independently,
  because max/min constraints are not standalone bounds on
  wire delay. Do not sign off based solely on green slack.

For example, **illustrative fixture only**, periods 13 ns
(host) and 20 ns (NIC) imply H→N max 10 ns, min -20 ns,
skew 5 ns; N→H max 6.5 ns, min -13 ns, skew 3.25 ns.
This does not select the hardware frequencies.

## Required physical acceptance (still open)

1. Create the actual top and approved clocks with the genuine
   HPS transport adapter. Confirm the clock graph, generated
   clocks, reset sources and clock uncertainty.
2. Compare post-map and post-fit node identities, launch/
   capture clocks and per-bit connectivity against all 375
   paths. Check reset chains and local run flop separately.
   Report all data paths, not just a single worst path.
3. Activate the exact candidate only after review; inspect
   ignored/unmatched/overridden exceptions and unconstrained
   paths. Verify two full skew groups and all data setup/hold
   paths. No global clock groups can supersede them. Inspect
   actual tCO/data arrival/setup/latency/uncertainty across
   all 369 bits against the independent physical inequality.
4. Mark identified single-bit synchronizer registers with
   Quartus `SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS"`
   (or targeted FORCED where justified by actual report),
   enable metastability optimization, review chain placement
   and actual MTBF with realistic toggle rates. Do not mark
   bundled data FFs as individual synchronizers.
5. Raw common reset may assert asynchronously; require
   qualified source, minimum pulse width and recovery/
   removal review on release chains and all downstream
   resets. A separate narrowly scoped reset assertion
   exception, if justified, must use observed actual pin
   identities. This candidate contains none. External reset
   distribution, reset port timing and HPS control signals
   are outside the generic register-crossing inventory.
6. Repeat across device temperature/voltage timing models,
   ensure all remaining ordinary paths meet timing and
   report actual hardware transport/traffic only after
   independent supervisor, address and board validation.

Primary references (Standard Edition context, not assuming
Pro-only exceptions):
[Altera TimeQuest max delay](https://resources.altera.com/quartushelp/15.1/analyze/sta/sta_db_set_max_delay.htm),
[min delay syntax](https://resources.altera.com/quartushelp/17.0/tafs/tafs/tcl_pkg_sdc_ver_1.5_cmd_set_min_delay.htm),
[max skew syntax and timing exception precedence](https://resources.altera.com/quartushelp/17.0/tafs/tafs/tcl_pkg_sdc_ext_ver_1.0_cmd_set_max_skew.htm),
[clock collection of actual registers](https://resources.altera.com/quartushelp/21.4/tafs/tafs/tcl_pkg_sdc_ver_1.5_cmd_get_clocks.htm),
[Standard Edition synchronizer identification](https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/identifying-synchronizers-for-metastability-analysis).
The earlier command references and generic Tcl fixture are not
evidence of parsing/placement under Quartus Lite 25.1; that
native check remains mandatory.

## Offline verification

`Tools/test_ne2000_cdc_inventory.py --yosys yosys --mutations`
flattens actual NIC profile, walks FF and memory output
dependencies through conservative combinational cones to
sequential data, enable and reset inputs, checks exact
per-bit direct launch/capture wiring and all first-stage
fanouts. The register-to-register inventory must match
369 data + six control paths exactly. It excludes external
inputs and does not establish routed physical coverage.

The Tcl fixture `tb_ne2000_constraints.tcl` uses synthetic
collections and two representative clocks. It checks
full endpoints and per-period budget, rejects missing,
duplicate, wrong-identity, wrong/multiple-clock, missing
clock, invalid period and same-clock cases before any
exceptions. It does not execute Quartus or produce timing
reports.
