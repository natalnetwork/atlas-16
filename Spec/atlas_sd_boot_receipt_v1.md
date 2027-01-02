# Future same-boot SD-card receipt, source-only fixture

The separate R12 supervised candidate and its operator challenge
remain frozen. There has been no physical R12 test and no storage
activation. This portable receipt is independent of the R12
receipt, uses no existing operator token and must not be inserted
into a released boot image without another separately qualified
source/payload/physical cycle.

## Why an additional receipt

The exact staged U-Boot R12 source currently calls
`fs_set_blk_dev("mmc","0:1",FS_TYPE_FAT)` before each size/read,
then independently verifies the pinned kernel and DTB bytes in
RAM using the isolation boot gate. Final SDMMC isolation and
operator receipt occur before bootz. There is currently no
independently exported raw boot-card CID or capacity and no
identity attestation for later internal storage admission. An
operator receipt for LW-only bridge control is not storage consent.

The pinned U-Boot MMC startup code copies the four numeric R2
CID response words into mmc->cid. The pinned Linux MMC SD code
prints raw_cid[0..3] in that same word order as eight hex digits
each. Explicit big-endian numeric serialization avoids dependence
on Cortex-A9 little-endian memory representation.

Future integration must sample the **actual descriptor used by
the FAT selection**, not merely a separately looked-up card with
a guessed number. In the staged U-Boot filesystem implementation
fs_set_blk_dev sets an internal fs_dev_desc using
blk_get_device_part_str; the actual FAT callbacks then use that
descriptor and selected partition. A qualified adapter must
bind the MMC object to that exact descriptor, verify controller
and partition and actual SD card presence/initialization, and
capture before/after the kernel and DTB reads. A cached
mmc->cid alone is insufficient to prove a card remained present;
the later qualified device lifecycle must also address media
removal or replacement. The existing exact image hash checks
and final isolation/quiescence checks must not be weakened.
No U-Boot source was changed in this cycle.

## Portable wire contract

Initialize a state to zero. Submit exactly four observations,
kernel-before, kernel-after, DTB-before, DTB-after, in that
order. Source must be MMC controller 0, FAT partition 1,
512-byte sectors, SD type, valid MBR-sized nonzero sector count
and nonzero/not-all-one 128-bit CID. All four raw identity
observations must coincide. Missing/out-of-order/changed evidence
or reuse fails closed. This is only a fact sequencer; it does
not perform or authenticate the observations.

The one-shot make operation consumes the state and requires all
four observations, independently verified kernel/DTB pins, final
media quiescence, and fresh independent operator challenge facts.
The caller supplies the challenge and exact image digests.
Arrays, output and state must not overlap. The 128-byte wire
has deterministic big-endian integer encoding:

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | ATSD, version 1, reserved zero, length 128 |
| 8 | 8 | required fact bits 0..3; reserved zero |
| 16 | 16 | distinct future same-boot challenge |
| 32 | 16 | observed raw CID words, big-endian |
| 48 | 8 | observed total 512-byte sectors |
| 56 | 8 | sector bytes 512, MMC controller 0, partition 1 |
| 64 | 32 | independently verified kernel SHA-256 |
| 96 | 32 | independently verified DTB SHA-256 |

Lost or malformed input returns no card data. The validator
requires an independently provided current challenge and exact
expected kernel/DTB digests. CID and capacity are observations,
not authenticated fields; a structurally valid altered CID is
deliberately not claimed detectable by the wire validator alone.
The next layer compares them against the actual Linux SD
descriptor, canonical disk layout and capacity. Only the future
trusted boot path can attest the origin of the receipt; no
keyed authentication, signed boot chain or physical interlock
is claimed here. The fresh challenge is not a secret or itself
a permission to mount/write. Do not use this receipt to grant
access without the independently qualified boot/provisioner
lifecycle.

## Verification

Pure source `Software/boot/atlas_sd_boot_receipt.{c,h}`.
`Tools/test_atlas_sd_boot_receipt.py` builds native x86 UBSan
and emulated Cortex-A9 with byte-identical output SHA-256
`af3f7f451db8296c6945d7005b1a7cf700b343b91d5d502c59fb5449ea47eea9`:
ordered observation state, changed CID/geometry, wrong order,
one-shot/replay, absent facts and pins, exact immutable header,
challenge and hash checks; 232 structure/length refusals plus
invalid observation cases. A changed valid CID observation is
accepted structurally as expected, not as proof. Eight compiling
weakenings rejected. Freestanding Cortex-A9 source-object build
succeeds with no unresolved symbols. This is not a linked actual
U-Boot image or target execution; source audit only, no hardware,
boot, SD write or bridge action.
