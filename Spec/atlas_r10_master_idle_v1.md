# R10 peripheral master shutdown evidence (read-only contract)

The exact pinned R9 U-Boot source uses the DW MMC internal DMA
path, observes transfer completion and clears its historic DMA_EN
control bit after transfer. However, it can leave internal DMA
enable indicators set, and the existing SPL/U-Boot reset path
releases peripheral resets generally. Disabling DT nodes later
in Linux cannot by itself prove prior masters are inactive.

Altera's [Cyclone V HPS interconnect master table](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/system-interconnect-master-properties)
identifies SD/MMC, NAND, USB0/1, EMAC0/1, PL330 DMA, FPGA-to-HPS,
MPU/L2 and the ETR/DAP debug masters. The
[SD/MMC internal DMA operation](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/internal-dma-controller-functional-state-machine)
describes return to the idle state following descriptor completion.
The official [Cyclone V HPS Register Map RC11](https://docs.altera.com/v/u/resources/r642178/cyclone-v-hps-register-map),
vendor ZIP SHA-256
afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805,
was obtained directly from the manufacturer and parsed privately.
The 42 field positions/types and exact peripheral reset mask used
by the fixture were independently compared. The reference archive
is not redistributed.

The pure `atlas_r10_mmc_idle` check requires two matching snapshots:
command-start/boot-mode flags off, command and data state clear,
card nonbusy, FIFO empty/count zero, no IDMAC fault fields and
IDMAC FSM 0. Both actual internal DMA enable indicators (CTRL[25]
and BMOD[7]) must agree. A successful state can be either idle
with both still enabled or idle with both disabled; the former
must not masquerade as the latter. The historical driver bit
CTRL[5] is additionally checked, but only the documented
register fields give the controller-state observation.

The separate raw reset predicate checks stable asserted EMAC,
USB, NAND, SD/MMC and DMA reset bits (mask 0x1040001f), all eight
DMA-interface reset bits, preserved SDR/UART0/watchdog0/timer0,
the three bridge bits equal 7 and zero FPGA DDR port bits.
It does not assert these resets. Nor does it decode ETR/DAP,
MPU, or prove that a reset assertion did not interrupt an
outstanding transfer. In the eventual restricted boot path,
the final pinned reads must finish and be verified before any
controller shutdown; no active master is forcibly reset.

## Reproducible proof

`Tools/test_atlas_r10_master_map.py` checks the exact vendor ZIP
and 42 field positions. `Tools/test_atlas_r10_master_idle.py`
passes 72 native x86/emulated Cortex-A9 pure observations,
identical output SHA-256
b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac;
six independent compiled weaknesses are rejected. Neither test
reads any actual device register. Next step: bounded, source-pinned
bootloader controller idle/readback path, and independently
qualified ETR/DAP, no alternate master and no-aperture evidence.
No access grant or hardware effect.

## R10 early peripheral-reset source stage

Exact R9 SPL and U-Boot release all peripheral resets before
the final SD reads, although USB, Ethernet, NAND and the external
PL330 DMA driver are not built in the pinned configuration.
Instead of attempting to stop these masters after release,
`Tools/prepare_atlas_r10_spl_isolation.py` stages two source
files from exact R9 source/configuration hashes. Keep EMAC0/1,
USB0/1, NAND and PL330 in the already-asserted early reset-all
state (0x1000001f). The release path refuses if any of those
reset bits or any of the eight DMA-interface reset bits was
not already asserted; it does not forcibly reassert a previously
released master. Preserve the previous release of all other
peripherals and bridge isolation. SPL accepts only SD/MMC boot
selection 4/5 and releases only SDMMC on that path, not PL330.
The pinned DW MMC driver uses its own internal DMA, independent of
PL330. The final SDMMC master is deliberately not reset yet.

Vendor [internal DMA initialization](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/internal-dma-controller-initialization)
states that disabling DE mid-transfer is not an immediate halt;
do not apply it until the actual final transfer is idle.

Nine source/config/overwrite groups pass. Source-stage SHA-256:
`spl.c` 32e373e889016a6a191b01da25895a56ea7187af2690f2cbb5399f5f68fed60d;
`reset_manager.c` cc831410414f7e153d50f889ed673d059cfee0c81ebe5b52861a002060542579.
`Tools/test_atlas_r10_spl_objects.py` replays the exact R9
compiler argument vectors (not shell commands) into separate
relocatable ARM objects. Actual disassembly shows the single
SDMMC release selector 0x116, no other release call, and the
reset handoff's mask 0x1000001f, paired initial/final DMAIF
checks and one peripheral-reset register store. SPL, SPL reset
and U-Boot reset objects all compile. The prior R9 build and
source remain unchanged; no link, boot or media access. This
is an early source gate, not actual measured reset/idle evidence
or permission to access LW. The final verified MMC read must
be followed by a separately bounded idle/disable/readback path,
and ETR/DAP/MPU and no-alternate-master scope remain independent.
