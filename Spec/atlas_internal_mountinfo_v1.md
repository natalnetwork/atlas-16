# DOS2aj3f — private ext4 candidate mount observation

A planned 8 GiB internal ext4 partition is not automatically a trusted
journal. Before its descriptor may be used, a trusted target provisioner
must independently bind the actual device and mount identity (not an
external label, guest assertion, or a parsed mount table alone). The
pure `atlas_internal_ext4_mountinfo_check` now reuses the established
bounded mount-table parser, separately profiled for the fixed
`/run/atlas16/internal` whole filesystem root:

- exact trusted mount ID and block-device major/minor;
- root `/`, filesystem ext4, writable mount and superblock,
  nosuid/nodev/noexec on the mount;
- complete bounded mount table, root present and no duplicate mount IDs;
- no second mount of the device, no overmount or nested mount of
  the internal path, and no propagation elsewhere in the namespace.

The existing vfat release and scope checks retain their original
filesystem and propagation profiles. AVR_PRESENT means only that the
provided complete mount information matches this policy. It is not
permission to mount, write, grant, recover, or release a device.

26 distinct pure internal mountinfo cases and six compiling failure
mutations passed. Existing external regressions: 31 release scope,
9 release lifecycle groups, 26 device scope, 185 unmounted/transition
cases, 17 unmount adapter groups, 13 release and 12 device-scope
mutations; the actual native broker RTL regression (six enter cases
and thirteen native service cases, test-only namespace/umount
substitution) passed using the exact pinned FreeSans ROM predecessor.

The previous redacted retained-status adapter also now runs as actual
C code on x86 Linux and emulated Cortex-A9 userspace. Twelve real
private-directory/immutable journal observations and six synthetic
mount-table scenarios produce identical result strings (SHA-256
`4eda4a37a7d2944c6002435a01e23cc83b7f56074525c3d2dafa1414bf7ee1dd`).
The latter is QEMU user-mode ABI evidence, not an ARM target filesystem
mount. We explicitly invoke the exact ARM dynamic loader with QEMU
`-L /` rather than prefix-remapping the filesystem root: otherwise
opening the real absolute directory through the witness fails
correctly. This is a test harness correction, not a bypass of the
production witness. Source-level tool input pins are in
[the ARM test tool manifest](atlas_internal_journal_arm_tools_v1.json).

Actual target provisioning, the live internal root and journal FD
admission, a bound native status producer and the user-visible native
diagnostic remain subsequent integration steps. No device, physical
card, mount or real unmount has been operated on.
