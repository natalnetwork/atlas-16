# DOS2cg3c2e1 — independent configuration-lifetime reset monitor

The document AFSM v3 and both service nonce domains reset their own
state. They cannot alone witness a service reset that occurred and
then disappeared during the same configured FPGA image. A separate
configuration-lifetime guard is needed before a physical reset event
can be qualified. This standalone source candidate has **no service
reset input and no software clear**. Its state lives from the FPGA's
configuration power-up until the next complete FPGA configuration.

## Behaviour and limits

- Independently latch both raw domain-reset assertions. Synchronize
  reset levels and observed-assertion flags to an always-running
  guardian clock. Require a real overlapping assertion sampled while
  both assertion witnesses are present, then stable simultaneous
  release with the independent loss input inactive. Initial synchronizer
  power-up values cannot count as a reset observation.
- Once that first qualified release is observed, a later assertion of
  either raw reset or independent loss input asynchronously latches
  loss, even before a protected arm command, even when the guardian
  clock is stopped. Loss cannot clear until reconfiguration.
- The one-time arm request must be privileged and synchronous to the
  guardian clock. Require it to be observed low after release and then
  a rising edge. An old request held through startup cannot grant
  authority. Additional arm requests cannot create a new event.
- A valid output is immediately inhibited by the live raw loss/reset
  conditions and sticky loss. Physical downstream use must implement
  async inhibit/synchronized release and actual timing/CDC constraints.
  The standalone status bus is NOT a durable kernel event or physical
  authorization. No new address, register profile, pins or Qsys mapping
  are specified here.

Test with Icarus: missing domain, no overlapping coordinated assertion,
early/stale arm, qualified release, explicit new arm, after-release
pre-arm reset, short host/CPU reset pulses while guardian clock stops,
external loss, frozen invalidity and multiple arm attempts; executable
mutations should demonstrate fault detection. Real Cyclone V async
preset, minimum pulse width, startup initialization and CDC require
Quartus fit/STA and board measurement. The guard cannot observe its own
clock outage or latch across full reconfiguration; independent HPS
configuration/clock/watchdog evidence and actual manager ownership,
protected reset drive, all-master drain and bounded bus access remain
mandatory. Future integration must preserve AFSM v1–3 behaviour, use a
separate opt-in reviewed profile, and not allow a reset of the guardian
via KEY/service reset.

## Implemented isolated candidate and verification

`Hardware/atlas_fpga_continuity_guard.sv` implements the one-shot
configuration initialization, redundant synchronized sampled set
paths and async preset paths for the three sticky reset/loss registers.
A first generic synthesis run of the simpler set-only code inferred
three level-sensitive latches. It was corrected to retain actual
async-preset flip-flop semantics with the independent sampled sticky
set path (host/CPU reset synchronization starts low, and joint reset
still requires actual raw overlap and both seen-reset witnesses).
Icarus verifies immediate combinational inhibit before the async sticky
NBA update, pre-arm post-release loss, and short host/CPU/external loss
pulses with the guardian clock stopped. 30 checks pass; 10 executable
RTL defects are rejected. Generic Yosys 0.52 structural check gives
53 logical cells, three actual positive async-preset registers
initialized zero, no latches, no combinational SCCs. The netlist check
also requires the exact raw host/CPU and loss event preset connections.

```sh
python3 Tools/test_atlas_fpga_continuity_guard.py \
    --iverilog-root /path/to/iverilog/usr --mutations
python3 Tools/test_atlas_fpga_continuity_synthesis.py --yosys yosys
```

This is not yet a board wiring or protected AFSM profile. The next
integration must bring independently qualified domain reset observations,
trusted one-shot arm, safe nonstalling status access within reviewed
resources, and hardware immediate inhibit into the actual guard/
supervisor. It must preserve existing AFSM v1–3 behaviour and avoid
feeding the guard through its own reset. Generic synthesis is not
proof of Cyclone V async preset mapping, minimum pulse width, timing,
clock availability or external bitstream continuity.
