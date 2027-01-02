# Atlas16: combine canonical SD layout and internal journal scope

This source-only host diagnostic adapter composes the existing
`atlas_sd_layout_capture` and `atlas_internal_journal_scope` checks.
It closes one integration gap: a private journal mount with otherwise
valid ext4 properties must actually belong to partition 3 of the
independently selected boot disk, not an identically provisioned
alternate disk. This does **not** establish the origin of the boot
disk from an untrusted path or label. The independently trusted
provisioner must still supply a read-only whole-disk descriptor,
parent major/minor and disk sequence, and a separately acquired
mount ID. It must serialize disk/mount mutations. The adapter opens
no block device path and never mounts, repairs, formats, writes,
ejects, grants an owner or exposes external media.

The adapter owns a duplicate of the read-only descriptor. It first
captures the complete canonical MBR and four-partition inventory
and brackets that capture with two exact capacity reads. It pins
capacity, parent identity, disk sequence and both data-partition
device identities. The existing internal journal scope is then
opened with the exact observed partition 3 identity and the supplied
independent mount ID; the joint checks are repeated across admission.
The underlying scope enforces an actual private root-owned 0700
ext4 root and journal, exact mount identity, no aliases/nested mounts,
and repeated current mount witnesses.

Every status observation is fenced before and after by fresh joint
layout and journal checks. A loss is sticky until explicit teardown
and fresh provisioner admission. Closing the original descriptor
does not release the adapter's held duplicate. Any identity or scope
loss redacts the result to version 1, LOST, no profile and flags
OUTCOME_UNKNOWN | DO_NOT_RETRY. Malformed evidence is
reported as corrupt, not successful; only a verified profile and
existing all-three-flags retained status may be returned. An
observed record is not proof of a completed external write.
Absence is not proof that an operation never happened. There is no
automatic retry or journal recovery in this adapter.

The checks are not an atomic physical-media lock. They depend on
trusted serialized admission and repeated live observations, not a
guarantee against an adversarial privileged actor. Source-level
coupling is not SoCFPGA target boot binding, mount authorization,
AtlasDOS guest routing, or physical acceptance.

## Verification

`Tools/test_atlas_sd_internal_journal.py`: independent synthetic
capture and journal oracle, native x86 UBSan and emulated ARM
Cortex-A9 outputs agree exactly (SHA-256
`71a53000d047f7d947c7878f00f65818c493b5376c07dd600745bdfd5dfe9d0d`).
Tests include wrong parent/sequence/mount, writable descriptor,
owned duplicate, capacity and p3/p4 drift, I/O/guard loss before
and after status, malformed code/profile redaction and permanent
fencing after restoration. Eight compiling weakenings refused.

`Tools/test_atlas_sd_internal_journal_system.py`: the pinned
generic Linux 6.12.117 Cortex-A9 QEMU VM receives **two disposable
sparse regular files**, each matching the proposed 128-GB-class
R9 boot layout, both with the same 8-GiB ext4 partition 3. No host
block devices are opened. Only the VM fixture mounts these virtual
partitions. Correct partition admission succeeds; the identical
alternate card, stale sequence, wrong mount ID and wrong parent
descriptor are refused. Fresh actual ext4 retained record is read,
caller descriptor can be closed. A synthetic edit to MBR byte 0
(outside partition entries) causes immediate status loss; restoring
the original byte does not revive the old scope. A new authorized
fixture admission succeeds, while private-journal permission loss
also fences it. Both ext4 volumes independently pass e2fsck; both
boot prefixes match exact original candidate bytes, partition 4
remains sparse/unwritten and exactly one retained record exists,
whose SHA-256 is
`8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb`.

This is isolated generic ARM evidence, not the actual DE10-Nano.
The remaining gate is an independent target boot-origin attestation
and provisioner binding, separate from R12 controlled bridge test.

Two additional compiling guard mutations were rejected inside the
actual VM: ignoring the ongoing canonical SD layout and ignoring
the live internal journal scope, respectively. The fault assertions
were reached after valid baseline admission, not compile errors.

## SD-only CID-bound composition

The additional opt-in `atlas_sd_internal_journal_open_card` accepts
an expected binary CID supplied by the independently trusted
provisioner and requires the actual MMC/SD CID check before and
after every canonical layout observation, including admission and
every guarded status. It copies the expected CID into the owned
scope. A wrong CID, non-MMC layout, or later CID mismatch therefore
also causes sticky combined loss. The previous generic layout-only
entry point remains available as an independently tested fixture
and is not target admission authority. See
`atlas_sd_boot_card_v1.md` for the exact CID/descriptor checks and
the remaining boot-origin limitation.

The added host oracle rejects a wrong CID before journal opening,
checks repeated CID observations surrounding a normal status,
and verifies sticky loss on CID observation failure. Paired x86/A9
stdout SHA-256
`bc7dab9e016ca3a19c7581deb4463665c1151633f4ef3a4a58da4873700bf9bd`;
nine compiling mutations rejected, including removal of both CID
guards. The original 128-GB-class generic VM regression still
passes.

The same real mount/journal fixture was run with `--card`: a
16-GiB virtual SDHC card through the actual generic ARM MMCI
driver, plus an identical virtio layout with actual 8-GiB ext4 p3
on both. Correct synthetic CID and exact intended partition mount
pass, wrong CID and non-MMC mount refused even with all other
valid shape/identity facts. A durable retained record is inspected,
the original descriptor closed, a synthetic MBR byte changed
and restored with permanent fencing of the old scope, and private
journal permission loss checked. Both p3 images independently pass
e2fsck and only a single retained record is found with the same
digest above. Both exact boot prefixes restored, no p4 contents.
Three compiling mutations fail in the actual card VM (ongoing
layout, internal scope, CID scope). No physical target card
or bootloader receipt was accessed or authorized.

## Receipt-bound read-only composition

A separate opt-in `atlas_sd_internal_journal_open_receipt` validates
the portable ASBR wire from `atlas_sd_boot_receipt_v1.md` against
an independently supplied current challenge and exact kernel/DTB
pins. It binds the resulting observed CID and sector count to
the read-only descriptor and separately supplied parent identity,
disk sequence and mount ID. Receipt capacity in bytes must match
the actual double-observed capacity at admission and every
subsequent joint scope/status observation. An invalid receipt or
wrong capacity is refused before opening the journal scope.
No authority is inferred from the receipt itself: actual trusted
boot provenance must be established separately by a qualified
target boot path before use. Generic and CID-only fixtures remain
available independently.

In addition to the prior state, source and CID fault tests, the
host oracle verifies valid synthetic receipt, invalid challenge,
changed receipt CID, capacity mismatch before scope opening and
sticky capacity loss. Ten compiling host weakenings rejected,
including removal of the receipt capacity pin. The actual generic
MMCI card VM binds a synthetic receipt (not a U-Boot-produced
receipt) and verifies the wrong challenge and observed capacity
are refused. The existing full mounted ext4 status, MBR mutation,
permission loss and independent readback succeed. Four actual
card-VM mutations fail, including ignoring receipt capacity.
The original generic virtual disk regression passes. No target
boot origin, media permission or physical test.
