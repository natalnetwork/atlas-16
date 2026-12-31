# DOS2ao — Whole-disk scope and one-shot normal unmount adapter

This is code for an isolated, administrator-owned exchange profile.
It is not a physical-removal authorization, a guest-callable command,
or a production privileged broker executable. No real mount, block
device, USB controller, device power-off or unmount was exercised.

## Identity and scope

Before consuming the original admitted mount and exchange session,
capture a separate read-only disk scope. The Linux block-device number
from the actual mount witness is resolved through fixed kernel
`/sys/dev/block/<major>:<minor>` links. Directory and attribute reads
must be from sysfs; identity must agree with the canonical block
device link. The live disk number, disk sequence number, inode,
partition numbers, start offsets and size (512-byte sectors) are
captured. The initial profile accepts a single physical-style disk
without stacked slaves/holders; a whole-device filesystem with
enumerated partitions is refused. At most 255 partitions plus the disk,
8,192 directory entries, and 2 MiB of mountinfo are inspected. Missing,
malformed or oversized evidence does not authorize anything.

A process-local, monotonic admission serial binds scope and release
ticket to the *same* mount witness, not a later admission with identical
mount ID, path and device number. It is not a persistent owner or boot
credential. Disk sequence and complete inventory are compared on each
fresh observation; the selected partition must be an enumerated member.
No member may have a block-layer holder and the whole disk may not have
slaves. The conservative profile refuses active swap globally (even
unrelated swap), since swapfiles and device mappings can outlive a mount
view. The full mount table must have no mount of the entire disk or
another partition on it, no alias/replacement/descendant of the original
mount, and no shared/master/propagate_from records. Unknown optional
fields and invalid propagation tags are denied for this profile.

The scope uses two independent fresh inventory/swap/mountinfo rounds and
an additional final inventory read. They are observations, not an atomic
kernel-wide snapshot. A separate administrator must continuously prevent
other namespace/device changes, raw access and new native file sessions.
The namespace must be a deliberately isolated profile, not a guess based
on the process-private mount table.

The disk sequence attribute is required. Older kernels without that ABI
are unqualified; do not silently substitute just the device name.
Sources: [Linux sysfs access rules](https://docs.kernel.org/admin-guide/sysfs-rules.html),
[stable block ABI, diskseq](https://docs.kernel.org/admin-guide/abi-stable.html),
[proc mountinfo format](https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html).

## Ordinary unmount adapter

`atlas_vfat_unmount_admin.c` is separate from the ordinary exchange
service. Its independent `atlas_vfat_admin_guard_held` provider has no
production definition in this commit. Linking a standalone executable
that uses the adapter requires an implementation. The provider must
hold exclusive authority over the private mount namespace, a stable
root-owned path, disk admission/release and the actual native STOP/drain
and clear journal for the entire call and post-observation. This is
not satisfied by a caller-provided boolean, the guest or an MMIO flag.

Before the syscall, require root privilege, a prepared unused ticket,
same original disk scope, present original mount, no sibling/holder/
swap/propagation conflict, and protected path ancestors (root owned,
not group/world writable, no symlinks). Reopen the actual original
vfat witness and close it. Recheck independent authority and live
scope, then recheck authority immediately before a single
`umount2(path, UMOUNT_NOFOLLOW)`. No force or lazy detach, shell
command, device power-off or raw-device operation. Any attempted call,
including EINTR, consumes the attempt; do not automatically retry.
EBUSY is meaningful only if the original scope is still present and
authority remains valid. Even success requires a new complete disk
observation yielding ABSENT_SCOPE_ONLY, and the same live guard.

The system call can block on real kernel/storage work; there is no
claim of a physical time limit or safe removal based on an interrupted
or uncertain result. An independent administrator and explicit fresh
admission/inspection are required after an attempted failure. See the
[Linux umount2 API](https://man7.org/linux/man-pages/man2/umount.2.html).

Neither disk sequence nor mount absence proves all other namespaces,
raw handles, kernel caches, multipath/LUN relations or controller
writeback. The eventual physical-removal message also needs real
administrator/device evidence and actual HPS/USB acceptance. In
particular, the underlying device can be removed or replaced at any
time; the repeated scope checks refuse observed changes but are not
a hardware lock. The broker must not use a general host namespace.

## Evidence

```sh
python3 Tools/test_atlas_vfat_device_scope.py
python3 Tools/test_atlas_vfat_device_scope_mutations.py
python3 Tools/test_atlas_vfat_unmount_admin.py
python3 Tools/test_atlas_vfat_unmount_admin_mutations.py
python3 Tools/test_atlas_vfat_unmount_arm.py --cc /path/to/arm-linux-gnueabihf-gcc \
  --qemu-arm /path/to/qemu-arm
```

- 26 independent whole-device scope fixture groups (actual regular
  directory traversal and inode checks, synthetic sysfs/procfs);
  12 compiling defective variants rejected.
- 17 independent privileged adapter fixture groups, wrapping the
  syscall and using a test-only trust provider. EBUSY, EINTR, stale
  identities, late siblings, wrong mount, unsafe ancestry, no root
  privilege, lost guard, repeated calls and apparently successful
  syscall with continuing mount are tested. 10 compiling mutants
  rejected, including a lazy-unmount mutation.
- Seven exact same x86 and emulated Cortex-A9 results, each using the
  actual C scope/adapter and ordinary disposable files. GCC 14.2,
  QEMU 10.0.13; actual native mount witness also compiles for ARM.
  The ARM test wraps libc large-file/time64 symbols explicitly.
- Previous 34+7 mount checks, 21 exchange groups, 16 syscall injection
  cases, 6 interchange groups, 31 release-parser and 9 lifecycle
  groups and 34 previous compiling mutations passed.
- The production adapter object still has unresolved administrator
  guard authority; no test-only provider is deployed. Physical
  DE10-Nano, HPS kernel, FAT32/USB and full Quartus fit remain open.

There is no implementation of physical connect/disconnect, actual
namespace provisioning or autonomous data/media modification. The
next implementation must qualify the real exclusive broker/provider,
whole-board source and user-supervised physical acceptance before
delivering a "safe to remove" operation.
