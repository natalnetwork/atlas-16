# DOS2cg3c2a — bridge declarations are not isolation proof

The protected HPS file transport requires all physical paths capable of
reaching its FPGA bus and reserved DDR window to have independently
verified ownership and a bounded failure path. The current kernel image
loader does not supply these witnesses. There were already three
registered HPS/FPGA bridges in previous read-only board evidence.
A review of the previously collected diagnostic boot DT confirmed that
the separate FPGA-to-SDRAM bridge node was explicitly disabled, while
the lightweight HPS-to-FPGA, full HPS-to-FPGA and FPGA-to-HPS bridge
nodes were declared okay. The manager node had the default available
status. This is a useful concrete gap in the old diagnostic boot
profile, not evidence that the hardware is broken or that a bridge is
currently enabled/isolated. The old 128 MiB memory diagnostic tested
data, not this protected lifecycle. No new board access took place.

## Reproducible read-only review

`Tools/review_hps_boot_evidence.py` now inventories the unique exact
five SoCFPGA compatible roles in the captured device tree and reports
missing, disabled, unavailable, malformed, ambiguous or non-explicit
bridge declarations. An unavailable ancestor makes its child
unavailable. The manager may use the standard implicit available
status; the dedicated profile must declare its four bridge nodes
explicitly available. This means driver binding can be prepared, **not**
that traffic should be enabled at boot. The reviewer always returns
`runtime_state_verified=false` and `physical_access_allowed=false`.
It works on the previous evidence archives, does not require the user
to resubmit them, and does not infer a handoff mask or physical access
from DT names or the sysfs manager state string.

17 synthetic topology cases passed, including disabled/missing F2S,
ambiguous role, malformed strings, disabled ancestor, duplicate
compatible, multiple status, missing soc and manager disabled; 9
existing archive/DDR-review fixtures also pass. Actual existing
read-only diagnostic evidence was re-reviewed privately (5.15.1-based
kernel); the expected FPGA-to-SDRAM disabled gap is detected. No private
archive contents or credentials are part of public source control.

## Source audit: Linux v5.15 bridge API caveats

- The [SoCFPGA HPS/FPGA bridge driver](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/altera-hps2fpga.c)
  reports the reset controller status in its show callback. It is not
  a generic positive statement of enabled traffic. The L3 remap
  register uses a software shadow rather than a normal readback.
- The [FPGA-to-SDRAM driver](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/altera-fpga2sdram.c)
  reports whether all bits in its handoff mask are set, and the
  original show callback does not propagate the regmap read error.
  A false result can also be partial enablement. Therefore false is
  not proof that all FPGA SDRAM ports are isolated. A zero or
  unverified handoff mask must not be used. Port configuration is
  established by early boot, not reconfigured while Linux uses DDR.
- The [upstream DTS](https://github.com/torvalds/linux/blob/v5.15/arch/arm/boot/dts/socfpga.dtsi)
  contains four separate bridge nodes. The
  [upstream build](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/Makefile)
  includes both bridge drivers under SOCFPGA_FPGA_BRIDGE. Actual target
  sources, device tree, exact early handoff and enabled drivers still
  must be reviewed together. No invented live physical address.
- The [bridge framework](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/fpga-bridge.c)
  takes a mutex on bridge get; the v5.15 implementation sets the image
  information pointer before trying that lock. Thus the intended
  exclusive worker must also prevent alternative region/overlay/unbind
  and raw access paths, not merely trust cooperative locking.

## Next implementation / acceptance

1. A distinct protected boot profile with all required bridge driver
   nodes and verified preloader handoff, traffic held disabled by
   policy until independently qualified. Keep the existing diagnostic
   profile and media unchanged. Do not copy previous diagnostic DDR
   proof into a new boot configuration.
2. Acquire real manager/bridge references on the dedicated kernel
   worker, avoid unverified masks or stale shadow state, and require
   exact checked readback of all relevant paths (distinguish asserted,
   deasserted, partial, missing and error). Verify that no masters
   remain outstanding **before** isolating/resetting the FPGA. If the
   target callbacks do not provide this evidence, extend the audited
   target driver or use an independently qualified safe control path;
   never read unbounded LW MMIO behind unknown clocks/bridges.
3. The current v3 shell connects the board button to a reset input and
   combines board readiness and service resets. These reset paths do
   not by themselves establish a kernel-owned physical reset across
   both domains or an independently latched unexpected reset. Design
   a protected, separately clocked/lived sticky loss monitor and
   fail-safe board guard with evidence independent of the reset it
   monitors; audit actual Qsys wiring and actual device-tree resources.
4. Only after same-thread manager and bridge ownership, continuity,
   reset, drain, exact fitted image, QMR1 and full fit/CDC/STA evidence:
   physical read-only preflight and disposable regular-volume test.
   No actual bridge operation is supplied by this review module.
