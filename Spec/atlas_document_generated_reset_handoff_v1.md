# Actual document v2 Qsys reset and handoff evidence (DOS2cg3c2e0)

The generated ADW1/AFSM v2 document source-only Qsys package was
successfully processed by Quartus Prime Lite 25.1. Its source inventory
was independently compared with the canonical generator, including
119 referenced files, eight exact custom RTL, 36 native AXI wires and
256-bit native FPGA-to-SDRAM data. The vendor artifacts remain separate
from this repository. No vendor Tcl is run by this review.

## Observed reset topology

| Reset controller | Active-high reset input(s) | Selected consumers |
|---|---|---|
| `rst_controller` | inverted `reset_reset_n` | existing LW bridge, legacy mailbox |
| `rst_controller_001` | inverted `hps_0_h2f_reset_reset` | LW AXI master agent, DDR guard |
| `rst_controller_002` | both inverted sources above | file windows, admin, ADW, overlay ingress, its interconnect reset |

All three generated controllers use `clk_clk`, deassertion
synchronization, depth 2 and a minimum assertion parameter of 3;
reset request inputs are terminated. This is an inspection of declared
parameters, not a proof of physical minimum pulse duration. Both admin
and ADW exported active-high resets originate from the **same** combined
controller. They must not be used as if they were independent host and
CPU reset witnesses. The native document service receives the actual
core `rst` and `cpu_rst_combined`; the latter also includes the loader
hold/host halt. A continuity monitor must observe those real reset
inputs, not manufacture independence from the two conduits. In
particular, CPU release occurs only after trusted ROM loading and RUN;
a continuity gate must not require CPU release before allowing that
bootstrap, or it creates a circular availability dependency.

## Generated F2SDRAM configuration

`hps.pre.xml` and the generated SOPC report agree: one command port
used (`0x1`), four read lanes (`0xF`), four write lanes (`0xF`),
configured reset port mask `0x1FF`. The hard primitive bindings show
four 64-bit read and write slices, four corresponding 8-bit byte
strobe slices, one command/address/burst path and all nine clocks from
`f2h_sdram0_clk`. This is a generated **candidate** mask, not actual
preloader handoff readback or a command to set reset registers.
It must agree with the exact protected image's independently verified
boot-time handoff and live register observations. All 14 physical
port-control bits still need to demonstrate isolation; observing only
those nine configured bits does not prove that the others are fenced.

Run `python3 Tools/review_document_reset_handoff.py <extracted-evidence>`
only on the exact generated source package. Run
`python3 Tools/test_review_document_reset_handoff.py <extracted-evidence>`
to replay independent checks and 26 modified-input rejections; no
Quartus-generated source is embedded in the test. The tests reject
changes to reset controller inputs/polarity/options/clock, aliases and
extra drivers, disconnected service/fabric resets, handoff fields,
metadata and hard SDRAM lane/clock/configuration bindings. The review
is intentionally specific to this generated serialization; unknown
serialization is rejected. It does not execute any generated script,
prove vendor interconnect semantics, timing, all-master drain, live
handoff or privilege, or authorize programming, JTAG or MMIO.
