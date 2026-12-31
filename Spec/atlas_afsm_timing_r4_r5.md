# AFSM R4 result and placement-only R5 candidate

The reviewed Quartus Prime Lite 25.1 R4 fit is complete. It retains
the 50 MHz clock target and the exact fixed constraints:
- Hot slow corner (100 °C) setup: -0.101 ns, TNS -1.355 ns.
  R3 hot setup was -0.612 ns, TNS -91.941 ns.
- Cold slow corner targeted worst setup +0.132 ns; same-domain sys_clk
  Fmax 50.33 MHz cold, 49.75 MHz hot. Minimum reported hold +0.076 ns.
- 13,605 ALMs, 19,424 registers, 265 RAM blocks, 2 DSP blocks.
  All 172 expected pins matched; zero negative HPS DDR interface margins.
- 28 negative targeted hot paths: 27 from the mailbox saved_addr[0]
  to sector transport host_seen bitmap bits, one from saved_data[15]
  to a RAM input register. Not yet timing closure.
- Three unconstrained clocks remain, with 35 unconstrained input ports
  (19,767 paths) and 39 output ports (327 paths). Detailed independent
  CDC/IO analysis is still mandatory.

R5 preserves the exact R4 RTL, generated Qsys manifests, QSF assignments
other than one Fitter placement Seed, SDC, pins, and clocks. The actual
R4 report gives initial placement seed 1. R5 appends only
`set_global_assignment -name SEED 2` and reruns the same Map/Fit/STA
flow with complete fresh evidence, hoping to improve placement without
changing the logic, frequency or timing exceptions. It does not claim
improvement before actual R5 evidence. The reviewer binds exact manifests
and independently verifies the actual Fitter report's Seed 2.

This is a non-programming test profile. The package checksum and
byte-for-byte diff, shell syntax and source checksums are verified.
Tests reject R4 result files with either their original manifest or
a substituted R5 manifest when the actual fit report still says Seed 1.
No physical operation is authorized until actual nonnegative complete
timing, independent clock-domain/pin/IO constraints and driver review.
