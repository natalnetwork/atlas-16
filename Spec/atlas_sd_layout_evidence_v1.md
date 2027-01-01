# Proposed Atlas16 data-volume geometry evidence

This is a pure C consistency layer for the offline storage proposal
in [atlas_sd_data_partition_plan_v1.md](atlas_sd_data_partition_plan_v1.md).
It does not open any device or authorize mounting, formatting, recovery,
media access or guest I/O. It is not a trusted boot identity acquisition.

The independent privileged provisioner must obtain the raw 512-byte MBR
from an independently identified boot disk, bind its descriptor to its
parent major/minor and disk sequence, and capture all four actual kernel
partition identities and geometries from that same disk. The evidence
must be rechecked across admission; neither user-supplied paths,
partition names, labels nor matching data on a different device qualify.
A duplicate partition device or different parent is rejected. Geometry
must be 512-byte sectors with a nonzero disk sequence and a capacity
below the 32-bit MBR limit. The last partition ends on the previous
1 MiB boundary, with at least 1 GiB exchange capacity.

The C check reconstructs the exact proposed MBR sector independently
of the Python planner, including zero unused boot bytes, canonical
partition table entries, signature and preserved 64 MiB FAT/2 MiB A2
geometry. It compares all 512 bytes, not just the data partition slots.
For each index 1–4 the kernel evidence must match start and count;
an independent actual partition ID is used, not a calculated device
number. Only the matching internal/exchange major/minor and disk
sequence are returned; errors clear the result. Mount ID and root
ownership must still be checked by the existing journal scope.
An exact copied layout can exist on multiple disks: this check cannot
by itself distinguish them or prove the origin or authenticity of the
boot payload. No physical target integration has happened.

## Reproducible verification

Use the exact R9 isolated diagnostic boot image, pinned ARM GNU toolchain
and user-mode QEMU as input to `Tools/test_atlas_sd_layout.py`.
The actual Python planner supplies the byte sequence for the
243,597,312-sector example. Native x86 and emulated Cortex-A9 C both
accept the canonical sector and reject every one of 512 single-byte
bit mutations and 36 malformed identity/geometry observations;
the aligned tail and missing result pointer are checked separately.
Their stdout is byte-identical (SHA-256
`3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45`).
Five independently compiled weakened implementations fail the fixture
(partial MBR check, wrong parent, duplicate devices, wrong size,
missing disk sequence). Prior Python planner and live scope host tests
also pass. These are synthetic identity observations, not live kernel
block-device evidence. Next step: independently capture and bind
actual disk geometry/identity on disposable Linux VM storage, then
integrate fixed-path trusted boot provisioning and actual mount admission.

## Live Linux read-only descriptor and partition observation

`atlas_sd_layout_capture` is the next layer. It duplicates an already
open read-only whole-block-disk descriptor and verifies its actual
major/minor and BLKGETDISKSEQ against the independent provisioner's
trusted inputs. It obtains actual size and logical sector size through
BLKGETSIZE64/BLKSSZGET; reads exactly one 512-byte MBR sector with pread;
and captures canonical sysfs parent and all four children twice.
The two MBRs and all measured identity/geometry fields must coincide.
It does not open block devices or derive the expected boot identity
from a guessed path. The existing external-vfat whole-disk refusal
with partitions remains unchanged; only the separate read-only
layout observation permits a full four-partition inventory.
The 5.15.1 target kernel source contains the BLKGETDISKSEQ ioctl and
diskseq sysfs attribute; actual target execution remains untested.

The generic ARM Linux 6.12.117 vexpress-a9 VM test starts with three
sparse **regular** disk images using the exact candidate geometry,
presented to the isolated guest as read-only virtio disks. Two are
byte-identical in their boot prefix, one has a one-byte MBR mutation
outside the partition table. The guest observes actual Linux kernel
block descriptors, not mocks. Matching raw descriptor and all four
actual kernel partition IDs pass. Identical alternate disk, wrong
sequence, wrong disk identity, partition descriptor, regular file,
invalid descriptor and altered MBR are refused. Independent host
readback confirms all three exact boot prefixes unchanged.
Two separately compiled weakening mutations fail inside the VM:
ignoring raw descriptor identity/sequence (allows the wrong identical
disk), and skipping the canonical MBR comparison (allows changed
boot metadata). Whole-device scope regression and all 12 prior
scope mutations pass. No authorization to mount or write, no actual
boot-media identity proof, no physical board result. Trusted source
of the independently supplied boot disk and sequence is still needed.

Additional regressions: 17 scoped receipt/recovery groups and all six broker-entry plus 13 native broker groups passed (simulated unmount, no real device action). Icarus emitted existing constant-select/unique-case notices; exit 0.
