# DOS2cg3c2f0 — upstream U-Boot source audit (no boot authorization)

Independent source: official [MiSTer U-Boot revision
8dcc3484aac6f07314538e82530d446083085e12](https://github.com/MiSTer-devel/u-boot_MiSTer/tree/8dcc3484aac6f07314538e82530d446083085e12).
The codeload archive of that exact revision has SHA-256
`d711a2f95721bd8d62390af8383b23e2ad5321635c9e7791948260acd7fb001c`.
Seven exact source files are separately pinned by the executable review
`Tools/review_atlas_uboot_source.py`. This is a source candidate audit;
it is not evidence that the bootloader currently on a particular SD
card corresponds to that exact source revision.

## Why it cannot serve as the protected boot owner unchanged

- `arch/arm/mach-socfpga/spl.c` initially requests bridge reset but then
  calls the release path before SDRAM initialization. The associated
  reset-manager function may clear the bridge-reset register if FPGA
  readiness is observed. An old FPGA image may still be configured.
- `drivers/ddr/altera/sdram.c` saves the board configuration mask in
  handoff slot 3; if FPGA readiness is detected, it writes that mask to
  FPGA-to-SDRAM reset-not control. The upstream DE10-Nano QTS header
  declares `0x3FFF`, while the generated Atlas document profile declares
  only `0x1FF`. Neither value is a measurement of current register state.
- `arch/arm/mach-socfpga/misc.c` calls the release path from U-Boot as
  well. Its bridge CLI's enable path uses cached handoff values; its
  disable branch writes zero to the bridge-reset register. Therefore
  the command's name is not proof of actual isolation. Do not rely on
  that command for Atlas16 protected bring-up.
- The upstream board header's default boot flow loads `menu.rbf`,
  invokes FPGA programming and bridge enable, and can import environment
  from disk or RAM. The config has FPGA/raw-memory commands enabled.
  This is incompatible with a Linux-controlled exclusive pinned-image
  lifecycle. Do not run that flow for the protected target.

## Required separate source profile

1. Derive a separate SPL/U-Boot profile from pinned source; retain the
   old diagnostic media unchanged. Keep all HPS/FPGA bridges and all
   FPGA-to-SDRAM ports reset from the earliest verifiable moment, do
   not enable based on FPGA readiness, never accept an unknown live
   handoff, and verify exact reset register observations. Keep the
   generated nine-port handoff declaration distinct from the actual
   all-ports-disabled register state.
2. Do not load an FPGA image from mutable environment, a boot script or
   a boot menu. The protected kernel must be the exclusive configured
   image owner; omit alternate release/programming/memory paths.
3. Board-specific SDRAM/QTS parameters, the actual cold-vs-warm reset
   origin, physical assertion/polarity, preloader/register readback,
   no in-flight masters and the complete protected image/DTB provenance
   still require independent verification. An isolated SPL source or
   successful binary build alone cannot authorize physical programming.

`python3 Tools/test_review_atlas_uboot_source.py <pinned-source>` passes
on the exact upstream archive and rejects eight changed/missing source
artifacts. No vendor code, boot commands, device operations, or firmware
installation are executed by this review.

## DOS2cg3c2f1: isolated ARM source and build evidence

`prepare_atlas_isolated_uboot.py` stages a separate exact-revision
source candidate. Both SPL's original release call and U-Boot's later
release call are replaced by the assertion-only path. That path sets
only the three known bridge-reset bits (HPS2FPGA, LWHPS2FPGA, FPGA2HPS),
removes the bridge remap request and checks the raw reset-control and
handoff observations. The L3 remap register remains write-only; no
readback of physical remap is claimed. The SDRAM init path writes and
checks an all-zero FPGA-to-SDRAM reset-not word before programming
controller parameters, repeats the check when writing the generated
candidate handoff mask, then checks the 14 port bits and handoff again.
The original QTS **non-port** parameters have not been independently
matched against the generated target profile, and the cold/warm reset
origin and prior master drain remain unknown. This is not permission
to execute the candidate on the board.

The candidate's main loop deliberately prints an isolation-only marker
and calls `hang()`; it does not boot Linux, execute an environment
script, load an FPGA image or run a command shell. Persistent MMC
environment and the alternative bridge command are removed; the
listed raw-memory/FPGA/environment/boot-script commands are disabled.
The bootloader is not a secure-boot system and its build does not prove
that the SoC ROM/SPL loads a trusted image. Do not copy its output to
an SD card. A subsequent controlled boot profile must pin the actual
kernel, DTB, root filesystem and boot-media source before permitting
OS boot, and the actual HPS-owned configuration lifecycle must still
qualify the board, all masters and exact live reset/handoff state.

Actual ARM GCC 14.2 build and fresh wrapper build both linked SPL and
U-Boot and produced a combined 458,413-byte build artifact. The wrapper
uses `CC='arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft'` so the old
build system's CPU-feature compiler probes use the proper ARMv7 target;
without explicit soft-float the old probe selected an invalid ARMv5
fallback. `-fcommon` is retained for old code compatibility. Generic
legacy build warnings (including RWX ELF segment and generated host
make rules) remain visible. Actual ELF/ARM EABI5 soft-float checks,
resolved command/boot environment and disassembly show the main loop
calls only `puts` and `hang`, and the assertion-only bridge functions
and SDRAM init are actually linked. Alternate bridge, FPGA, raw memory,
CLI and environment command symbols were absent. This is build
verification, not physical reset/readback. The build hashes are recorded
in `atlas_isolated_uboot_build_v1.json`; firmware binaries are not
published or provided as a programming package.

Reproduce source checks and build (toolroots are explicit):

```sh
python3 Tools/test_prepare_atlas_isolated_uboot.py <pinned-archive>
python3 Tools/build_atlas_isolated_uboot_candidate.py \
  --archive <pinned-archive> --output <new-build-dir> \
  --arm-root <arm-cross-toolroot> --host-root <host-toolroot>
```
