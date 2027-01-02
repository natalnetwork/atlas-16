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

## Linked kernel and exact fitted address inventory

The isolated R11 kernel has now been linked from the pinned R10
source with only the diagnostic observer patched. It reuses the
existing reset-manager mapping and refuses the two observations
unless CPU1 is held in reset (MPUMODRST exactly 2), the two DT
nodes are unavailable, and the compiled single-core restrictions
hold. It never resets CPU1. The exact vendor CPU reset fields
were independently checked. Actual zImage 7,371,736 bytes,
SHA-256 b740056724369cde08d9711ca1309ed53dd2d3f2cc61099439684b09dda7ecad.
The linked symbols contain neither the secondary CPU startup nor
hardware-breakpoint registration routines, and the observer has
no LW effect call. Build-only; physical CPU1 readback remains open.

The Qsys source and generated SOPCINFO of the actual fitted R9
Seed5 were checked against the exact fit and assembly archive
hashes/source manifests and exact compressed RBF identity. Six
direct routes (including one subordinate Avalon bridge) and
seven subordinate routes produce twelve nonoverlapping leaf
address windows. Their decoded widths are independently checked
from the generated interfaces. Four mutated maps are rejected.
This establishes the static fitted address inventory, not the
runtime absence of accesses or a drained bridge.

## Isolated CPU1-reset boot candidate

The linked SPL observes MPUMODRST twice before peripheral
configuration (requires exact 2). U-Boot repeats the observation
throughout the existing pinned file read and final SD shutdown
sequence. It only reads CPU1-reset and reset-status registers;
no CPU or debug reset effect. The actual paired Thumb compare
and fail branch, final launch ordering and bridge-isolation code
were checked in the linked binaries. Four mirrored SPL copies,
SFP size 462,173 bytes, SHA-256
b1f3d69079b5d67090b0d2101dd57e051769e72a56e2a8b65539d7dfa798d62f.
The regular-file SD image is 70,254,592 bytes; FAT readback,
fsck and six structural mutations passed. Image SHA-256
b83739f75b3af519f911de2670961a9774d9cce4dbd0d1d5ae4218e48955d3a5.
R11 UART reviewer retains all R10 checks and requires one ordered
SPL CPU1 readback, three U-Boot CPU1 pairs and two kernel CPU1
pairs. Eight corrupted synthetic log variants were rejected.
No physical R11 test, ETR witness, bridge release or provider.

## Read-only ETR observation (R11 extension)

The Cyclone V [CoreSight component address table](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/coresight-component-address)
places ETR at HPS address 0xff006000. The original Arm DDI0461B
[TMC state machine](https://documentation-service.arm.com/static/5f1060dd0daa596235e7ab7a#page=30)
and [status register](https://documentation-service.arm.com/static/5f1060dd0daa596235e7ab7a#page=52)
require functional mode, capture disabled, Ready and FtEmpty
set and no memory error for our narrow idle observation.
Full/Triggered/Empty cannot substitute for this result. The
[configuration identifier](https://documentation-service.arm.com/static/5f1060dd0daa596235e7ab7a#page=86)
confirms ETR rather than ETB or ETF; CoreSight component ID
and integration-mode value are checked. No trace data is read.

The component is only read while all FPGA bridges remain reset,
CPU1 is held, debug APB and AT clocks are observed enabled,
and debug/system/TAP resets are clear. The main PLL clock-enable
bits 4/5 are cross-checked in the archived Altera TRM (2014,
[p. 75](https://people.ece.cornell.edu/land/courses/ece5760/DE1_SOC/cv_5_HPS_tech_ref.pdf#page=75))
and exact U-Boot clock source/Linux DTB. The clock owner mapping
is reused; the reset owner supplies two read-only fields under
its existing lock. A private ETR register mapping is bounded to
one page, acquired and released, with no write or enable API.
An unavailable or changing scope refuses, never releases a
bridge. Paired samples are checked again before and after
FPGA configuration. External DAP exclusion, cold-empty LW
and runtime absence of any fabric aperture access remain
separate prerequisites; no full alternate-master grant.

Pure policy: 443 native x86/emulated Cortex-A9 test cases,
identical output SHA-256
f22faf79d07f37e3877131cb381377a84b98c28707a96dba706f828576732d9b;
eight compiling policy mutations rejected. Synthetic UART
review rejects eleven corruptions, with no physical-origin claim.

The ETR extension is now linked into the actual single-core
ARM kernel: 7,372,944 bytes, SHA-256
05ea95edf97aeadd17da2e9833e888566e2d9b860b0babeb758f84fc177b05ef.
Exact compiled object review confirms one bounded 4 KiB ETR
mapping, eight specific register reads, no store into the
mapped address, and separate read-only clock/reset accesses.
No LW effect call is linked into the observer. New linked
SFP 462,165 bytes, SHA-256
e18901db8b1b50bc1d5bb6fa9469bec0b44c016bcd2b0949e9a7b1c76599608b.
The 70,254,592-byte regular-file image passes FAT fsck, exact
readback and six structural mutations; SHA-256
5fe04c51aa7c90790b445e4a71e53f59cba3ed291ab7307b170f6aabe91e4adb.
This is the combined R11 CPU1/ETR observation candidate; no
physical qualification or bridge authorization.

## Actual R11 DE10-Nano observation, 2027-01-02

The scoped boot-area write was verified by complete readback of
the exact candidate image. On the physical DE10-Nano, SPL,
U-Boot and both Linux before/after observations showed CPU1
held at MPUMODRST 2. Both ETR observations returned identical
clock gate 0x3ff, debug reset zero, component ID 0d/90/05/b1,
DEVID 0x1a40, integration/capture zero, status 0x0c. The
existing R10 MMC shutdown and GP witnesses also passed. The
actual parser found 15 additional raw reset measurements in
each ETR observation (five ordered triplets), which are now
independently validated before replaying the prior R10 checks.
Twelve synthetic corruption cases refused; the actual
36,067-byte UART transcript was independently replayed with
zero issues. 47 GP guard snapshots and 30 ETR bridge reset
measurements; no bridge release or provider admission.
Sanitized raw-value record: atlas_r11_etr_physical_observation_v1.json.
External DAP, cold-empty LW and runtime no-aperture authority
are still distinct outstanding gates. No RC1 release.
