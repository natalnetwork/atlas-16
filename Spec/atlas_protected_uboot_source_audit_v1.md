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
