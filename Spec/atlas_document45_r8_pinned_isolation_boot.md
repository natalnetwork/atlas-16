# R8 isolated HPS cold-start diagnostic (not AtlasOS RC1)

This is a separately scoped test of the real DE10-Nano HPS startup
chain after the R8 QTS/Assembler work. No FPGA RBF is contained in
the image; the FPGA bridges remain isolated by the source policy.
This is not the final HPS provider, device access, storage service,
or physical acceptance. No board, SD, or other device was modified.

## Fixed boot contract

The exact R8 disabled-provider Device Tree was recompiled from the
actual R8 kit. It reproduces the R7 DTB byte-for-byte
(20,766 bytes, SHA-256
42d81b1cd74482d2c9a7f44e3009346ea3348c00c30b8006d3c997b271c78209).
Nine tree mutations and three C resource-descriptor mutations
were refused. The existing 7,177,968-byte no-fallback isolated
Linux zImage is pinned by SHA-256
9d00672663c4b83caebdb67d6fe155258cb6bac578fc19be22f6c93e8e8307c2.

The new separate U-Boot main has no command loop. It checks 1 GiB
RAM geometry plus actual reset/handoff register readback (not a
claim of L3 write-only remap state or all-master drain). It reads
only fixed FAT files on mmc 0:1, checks exact file size, exact
read count and SHA-256 for each, then rechecks isolation immediately
before direct bootz with fixed arguments and no external initrd:

| Path | Load address | Bytes |
|---|---:|---:|
| ATLAS16/ISOLINUX.BIN | 0x02000000 | 7,177,968 |
| ATLAS16/ISOLINUX.DTB | 0x03f00000 | 20,766 |

Both are disjoint from the known 16,560,892-byte decompressed
Image plus its ARM load offset, and the DTB is inside the first
64 MiB boot-map. The exact no-fallback embedded initramfs has
compiled forced arguments and no shell, no FPGA provider and no
external rootfs. Standard U-Boot FDT fixups after initial hash
verification are not described as hash-identical runtime FDT.
The portable two-file gate's eight step failures, a returned boot,
and a missing callback all fail closed. No mutable command script
or automatic fallback to a different Linux image is introduced.

The actual ARM EABI5 soft-float SPL and U-Boot linked. The compiled
reset path still asserts the three bridges; SDRAM checks retain the
nine-port declaration and all 14 port bits reset. ELF inspection
confirmed direct fixed boot, SHA routines and pinned file/hash
constants and absence of the specified FPGA/raw-memory/CLI symbols.
The combined diagnostic SFP is 459,917 bytes, SHA-256
d82beea154c8c4daccfe472e33eeaf092c709c684ca730e5b1f4d6544a499007.
Old compiler warnings remain, including CONFIG_SHA256 redefinition
between the legacy image header and explicit hash config; link
succeeds. No cold-boot proof follows from this.

## Regular-file image only

The separate offline disk image has a 67 MiB extent (70,254,592
bytes), with the FAT partition first at LBA 2048 (131,072 sectors)
and the single 0xA2 preloader partition at LBA 133,120 (4,096
sectors). This is bound to the actual resolved SPL partition-type
and +0x200-sector build configuration. The exact SFP contains four
identical 64 KiB Cyclone V SPL copies and the U-Boot image at
relative sector 512; legacy U-Boot header and data CRCs pass.
mkfs.fat / mtools versions were locally pinned by executable
hash. fsck.fat -n exits 0 and both FAT files were independently
read back byte-exact from the full MBR image using the explicit
partition offset. Six changed MBR/A2 structure variants refused.
No loop-mounted filesystem or physical drive was accessed.

Image SHA-256:
c98c070ea927febe48ded01dd0142aa7338605214b8d4dee4b91ac3e03559495.

## Physical test acceptance, separate approval

This is a **diagnostic cold-start candidate**, not a full RC.
Use only a positively identified spare SD with its contents
approved for complete overwrite. Preserve the working card.
Confirm a true power-off before insertion, leave JTAG/FPGA
programmer inactive, use UART monitoring. Expected output, in
addition to standard boot diagnostics:

- Atlas16 R8 pinned isolation diagnostic; no command shell
- Atlas16 isolation readback (bridges low bits 7, all 14 port
  bits zero, handoff 7/1/0x1ff), twice.
- Atlas16: pinned isolated Linux and disabled-provider DTB verified; no FPGA load
- Atlas16 isolation-only userspace; no device admission.

Any unexpected marker, boot failure, memory geometry, reset or
handoff observation stops the test. No bridge access, MMIO, retry,
configuration load or release is implied. Actual board power-off
provenance and isolation observation are distinct from built
evidence; actual product provider/boot, external I/O and full
AtlasOS acceptance remain separate work.

UART review is prepared as Tools/review_atlas_r8_isolated_uart.py.
It requires a single boot sequence, two exact readbacks satisfying
the reset/port masks and handoff values, fixed image verification,
kernel start and the terminal isolated userspace marker in order.
Ten synthetic wrong, partial, failure or duplicated logs are refused.
A matching log is only diagnostic evidence, not independently
verified cold-power provenance or authorization for FPGA access.
