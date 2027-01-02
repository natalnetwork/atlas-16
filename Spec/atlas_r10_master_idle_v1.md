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
