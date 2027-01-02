# R11: restricted single-CPU control-plane preflight (not a bridge release)

The real R10 transcript shows Linux started both Cortex-A9 cores.
Its reset readback showed MPU reset register zero. That is not
evidence that an alternate CPU was held in reset. The R10
boot chain did establish all earlier peripheral and bridge
checks, but cannot be reused as a full LW access grant.

The exact R10 DTB was separately audited after disabling CPU1
and the PMU. The pinned Linux Kconfig was resolved using the
actual kernel Kconfig tools with SMP, ARM perf/PMU, dynamic
tracing, hardware-breakpoint support and CPU frequency/idle
management removed from this diagnostic configuration. Debug
information is also disabled to reduce build disk space.
This is an intentionally narrow diagnostic configuration,
not the final Atlas HPS configuration. The full-system
configuration retains both cores and the USB driver.

The resolved configuration retains the same FPGA manager,
exclusive observer, reset driver, serial console and
embedded firmware and initramfs. 73 injected forbidden
or missing-config cases are rejected. The exact R10 config
fails the new audit. No kernel link or board access yet.

Altera's [module reset signal table](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/module-reset-signals)
and official RC11 map establish CPU1 reset bit 1 in
MPUMODRST (reset value asserted). The exact Linux source
`arch/arm/mach-socfpga/platsmp.c` explicitly clears it
when starting CPU1. The R11 boot must observe CPU1 held
throughout; Kconfig and DTB alone cannot prove this.
No CPU reset after possible activity is permitted.

The [debug reset description](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/debug-resets)
and [DAP description](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/debug-access-port)
distinguish the debug domain from the system domain.
ETR and external DAP exclusion remain separately unproven;
warm reset does not establish cold-empty LW. No claim of
runtime no-aperture, no alternate master, or physical access
authorization is inferred from this configuration.
