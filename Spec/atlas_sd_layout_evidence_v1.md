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
