# Atlas16 storage proposal — separate boot, private journal and exchange

This is an offline layout experiment, not a released image and not a
request or authority to write a card. It starts from the exact accepted
R9 isolated diagnostic image and preserves both boot partition entries,
boot payload bytes, and the MBR signature. Only the two currently empty
partition table entries are proposed to change. Physical R9 qualification
comes first; do not extend the test image in place.

## Candidate 128 GB-class card geometry

Measured-size example: 243,597,312 logical sectors of 512 bytes
(124,721,823,744 bytes). All partition starts and lengths are aligned
to 1 MiB. The plan uses no extended partition or GPT conversion.

| Partition | Starting LBA | Length (sectors) | Purpose |
| --- | ---: | ---: | --- |
| 1 | 2,048 | 131,072 | Existing 64 MiB FAT32 boot volume |
| 2 | 133,120 | 4,096 | Existing 2 MiB raw A2 bootloader |
| 3 | 137,216 | 16,777,216 | Proposed 8 GiB internal ext4 storage |
| 4 | 16,914,432 | 226,682,880 | Proposed 108.09 GiB FAT32 exchange |

The internal volume is suitable for the HPS-mediated AtlasFS storage
and durable transaction journal. It is not a native 16-bit address
space. Reserve the root itself and private root-owned directories `/atlas16/journal`
and `/atlas16/journal/vfat-intent` (0700), and a separate private
`/atlas16/files` directory. Only a trusted provisioning path may
admit them by the actual descriptor, mount and device identities;
a name, partition index, volume label or this plan alone is not
authority. No automatic external-volume write, repair or retry.
An internal journal on the same physical SD as a second data
partition does **not** make them independent failure domains.

Partition 4 is intended for ordinary Windows/Linux FAT32 exchange
via HPS. It uses 32 KiB clusters in this candidate; the filesystem
formatter may leave sub-cluster end alignment padding in the partition.
The current verified boot media and 16 GB fallback remain untouched.

## Verified regular-file experiments

The offline planner checks the exact 70,254,592-byte R9 prefix
SHA-256 before calculating anything. It will refuse altered boot
bytes, invalid sector size, geometry outside the 32-bit MBR range,
insufficient capacity or overlapping/unaligned partitions. In this example
the candidate MBR is SHA-256
`5b2055b8c36205af6371b3ed032b23db69b7f31191de06f4c27c1c05d5b020ea`.
The CLI emits a JSON plan only, no media command.

The exact proposed FAT32 length was tested in a sparse regular
file, with dosfstools 4.2 and pinned mtools. The BPB describes
226,682,820 sectors, leaving 60 sectors of padding (less than one
cluster); 3,541,052 clusters. A generated 4 MiB test file was copied
in and independently read back unchanged; `fsck.fat -n` exit 0.
The exact proposed 8 GiB ext4 length was separately tested in a sparse
regular file using pinned Debian e2fsprogs 1.47.2 binaries.
Explicit feature masks 0x2c / 0x2c2 / 0x46b avoid relying on default
formatter feature changes. Root-owned 0700 private journal directories
and exact 4 MiB readback were verified using debugfs; `e2fsck -fn`
exit 0. The current isolated kernel config includes EXT4_FS, but
neither this filesystem nor the future Atlas data service has been
mounted on the target. All tests are file-only; no block device,
partition writes or real media access.

The package versions/checksums are recorded in [the pinned tool input](atlas_sd_data_ext4_tools_v1.json); local package extraction uses `dpkg-deb -x` without host installation, and tool binaries are checked in the test itself.
Target storage provisioning, independent trusted mount admission,
recovery, USB hot-unplug and native OS presentation still require
separate integration/acceptance. The proposed capacity split is
a configurable design choice, not a change to the user's card.
