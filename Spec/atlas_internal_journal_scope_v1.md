# DOS2aj3g — live private internal journal scope in ARM system VM

The earlier pure mountinfo profile now has a live privileged read-only
adapter. `atlas_internal_journal_scope_open` accepts the expected mount
ID and block-device numbers from an independent trusted provisioner.
It does not choose, mount, reformat or open the backing block device.
It opens the two fixed root-owned 0700 directories:

- `/run/atlas16/internal`, ext4 filesystem root (inode 2);
- `/run/atlas16/internal/atlas16/journal/vfat-intent`.

The existing Linux mount witness reopens and compares each exact
directory, descriptor, mount namespace and mount ID. The additional
scope guard binds both witnesses to the independently expected mount
ID and device numbers; root and child must also share the same device
and both be ext4, root-owned UID/GID 0 with private permissions.

Every status-read callback repeats the live full private mount-table
observation (read-only `/proc/self/mountinfo`, bounded and complete),
the root and journal identity checks and a final exact check. Loss
is sticky: alias, nested mount, changed device/ID/permission, read-only
remount or namespace change cannot silently re-admit the old object.
A successful status result only indicates a readable retained intent,
not transaction success, rollback, write permission, or retry authority.
No raw file name, digest, transaction or device receipt is exposed to
the status consumer.

## Verification

The exact Debian 6.12.117 armmp kernel and vexpress-ca9 DTB used in the
earlier ARM-system tests were restored with pinned packages. The new
fixture runs on QEMU Cortex-A9 system emulation (single CPU, no virtual
network, a disposable 128 MiB regular ext4 volume). Actual in-guest
mount and descriptor observations, not synthetic mountinfo, verify:

1. wrong mount ID/device and non-root group ownership rejected;
2. exact live ext4 scope, absent intent and real durable creation record;
3. actual bind alias and sticky loss after its removal;
4. actual nested tmpfs mount and sticky loss after its removal;
5. changed journal permissions and sticky loss after restoration;
6. actual read-only remount refusal.

The fixture uses the existing guarded intent writer only to create
a synthetic test record, not a production permission to mutate external
media. After clean unmount and power-off of the virtual guest, the host
independently ran read-only e2fsck and read the complete record using
debugfs; 184 bytes, SHA-256
`8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb`.
Three compiling mutants (skip full mount table, forget sticky failure,
ignore private group) were rejected by real VM tests. Existing Linux
mount witness, redacted-status and Cortex-A9 user-mode regressions
still pass. The host did not mount anything. No actual Atlas target
provisioning, root device proof, physical SD writes, boot changes,
native diagnostic routing or RC1 admission are claimed.
