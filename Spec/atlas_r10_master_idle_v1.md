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

## Final read completion: bounded internal-DMA disable policy

`atlas_r10_mmc_quiesce` is a one-shot, fail-closed policy.
The trusted boot path must establish successful exact pinned
file verification and promise no further MMC commands before
even observing the registers. Two identical observations must
classify the real controller as idle; if both enable indicators
are already clear, there is no write. If both are enabled but
idle, the only planned operations are clear BMOD.DE bit 7, then
clear CTRL.USE_INTERNAL_DMAC bit 25. Recheck exact otherwise
unchanged register values through two observations after each
step. The intermediate mixed-enable state is not an idle proof.
On any failed or changed observation or uncertain write, stop
with no retry and no reset. Final proof is stable idle with both
indicators disabled. The eventual hardware callback must reread
the exact expected register and apply device barriers; no actual
callback, reset or boot linkage is authorized here.

54 independent groups on native x86 and emulated Cortex-A9,
identical output SHA-256
82566cd0641f6973f5438f7b91b1e13d3bd0b4abc0593757bf0798633c1462fe.
Eight compiling mutations rejected (consumed attempt, pin and
final-read fence, unqualified controller, wrong bits, stable
but changed readbacks after either step). The previous pure
idle/reset classifier also passes all 72 groups on both targets.
Actual U-Boot adapter and final pinned image binding remain
separate; no physical MMC write or reset performed.

An unlinked U-Boot adapter now supplies the real Cyclone V
SDMMC register offsets from the pinned vendor-derived U-Boot
headers. `Software/boot/atlas_r10_mmc_uboot.c` observes the
five registers with ordered readl, and permits only the two
specific enable clears after checking the exact old value.
No reset, filesystem read or controller command call exists.
`test_atlas_r10_mmc_uboot_objects.py` actual pinned ARM object
compile checks five read barriers, the two authorized register
addresses and clear masks, and just one store instruction in
the checked clear callback. Three objects compiled (adapter
SHA c280216e9896f2596b113fdbec36edca4802ed4b3ccbe959b36d66d164e481f9),
existing pinned U-Boot CONFIG_SHA256 redefinition warning only.
The original 54/72-group host and A9 policy regressions pass.
No linked kernel/bootloader yet: the verified final-files
launch hook, remaining independent scope evidence and physical
test still need a separate build/approval.

## Final SDMMC reset after complete pinned reads

The independent `atlas_r10_final_reset` one-shot policy verifies
two stable reset-manager/DDR-port snapshots before MMC quiescence:
all other masters already held by the staged SPL, SDMMC still
live, the four required live peripheral resets clear, all eight
DMAIF bits held, all bridges reset and FPGA DDR ports zero.
After the actual MMC quiescence callback succeeds, the same
state must be observed twice again. Only SDMMC bit 22 may be
asserted, followed by two exact expected snapshots and the
original peripheral-reset classifier. Never reassert an
unexpectedly released master or reset while evidence is
uncertain; no retry. Pinned-image verification and the
no-further-MMC-command fence are mandatory.

55 native x86 and emulated Cortex-A9 groups with identical
output SHA-256 3f28a8e7e42dacb98680a047c804192119754b7c6bc68350615cd89327cf0b34;
eight compiling mutations rejected. Actual unlinked U-Boot
adapter `atlas_r10_final_uboot.c` compiles with pinned flags;
its disassembly contains five barriers and one conditional
store to the existing peripheral-reset register, only
SDMMC bit 22. It also logs the actual raw reset and MMC
samples for later replay. The 54/72-case MMC and reset
classifier fixtures still pass; no board I/O or reset occurred.

## R10 linked isolated preflight and physical observation, 2027-01-02

New R10 read-only kernel linked from the pinned R9 kernel stage
using the exact previous configuration plus two diagnostic
options. Reuses the existing reset controller mapping, reads
five raw registers under its existing lock, validates stable
reset evidence before and after R9 FPGA configuration. The
LW adapter is linked but deliberately has **no caller**; this
does not authorize any bridge effect. New restricted DTB is
unchanged from its separately verified candidate. Actual
ARM zImage 8,687,568 bytes, SHA-256
2bf34bb3af74a0202bcef29b2cc87e7b53cc6cb7a2489bace46a32fe168eede8;
new SPL/U-Boot SFP 462,053 bytes, SHA-256
7b35e5dd6efbbfb360e7d8357a4f971469cc38da8a758bedc35e5cbca15eb5d5.
The exact pinned RAM boot launch calls the final MMC/SD reset
gate first, then re-observes all-isolated scope before bootz.
The generated 70,254,592-byte regular-file SD image has valid
FAT32, exact file readback, four identical SPL copies, six
rejected structural mutations; SHA-256
1c0a1a777d8d35960be70dfbe82f149c5f50dc6fa1c2dfeb9b8c1fcc0504fb1a.

The explicitly authorized physical R10 preflight on the
known DE10-Nano and diagnostic card reached isolated init.
Full UART transcript was independently replayed with
`Tools/review_atlas_r10_preflight_uart.py`: **zero issues**.
Exact observed MMC CTRL 0x02000000 and BMOD 0x82, idle
STATUS 0x8906, IDSTS 0; BMOD 0x02 then CTRL 0 with
paired exact readbacks. SDMMC reset changed peripheral
mask 0x1000001f to 0x1040001f; per2 remained 0xff, bridge
remained 7, FPGA DDR ports remained zero. Kernel before
and after FPGA configuration reported the same peripheral
mask, per2 and bridge values; all three GP samples 0x6fb,
47 GP bridge observations. The raw transcript stays private;
sanitized exact witness in
`Spec/atlas_r10_preflight_physical_observation_v1.json`.

This is the actual peripheral-isolation and pinned-boot gate,
not a physical LW test. The reset-status and MPU-reset
registers both reported zero, so no cold-power or CPU1
inactivity is inferred from them. ETR/DAP, trusted MPU
scope, absence of aperture access/cold-empty LW accounting
and fault-hold remain separate prerequisites before the
next actual one-shot LW-only control test. No device admission,
DDR traffic, native application, GUI or RC1 qualification.
