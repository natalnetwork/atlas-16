# FAT32 off-line first-stage header check (DOS2aj2m)

**Status:** bounded read-only classifier verified, including actual Linux
virtual-device abrupt stop. No physical SD/USB access or writable mount
release. This is not a filesystem consistency checker or a mount receipt.

Linux VFAT may accept a filesystem whose previous mount was interrupted.
It uses the extended FAT32 BPB byte at offset 65 to track an unclean
mount; Windows-defined reserved FAT entry 1 additionally has independent
clean-shutdown and prior hard-I/O-error flags. Check these on an
**unmounted** volume; normal live-mounted media can have dirty flags set.
No flag is automatically cleared.

- [Microsoft FAT32 specification, on-disk format, pp. 9–19](https://www.scs.stanford.edu/~zyedidia/docs/_other/fat.pdf)
  (Microsoft-authored original document hosted by Stanford).
- [Linux FAT on-disk struct](https://github.com/torvalds/linux/blob/master/include/uapi/linux/msdos_fs.h)
  and [Linux FAT mount-state handling](https://github.com/torvalds/linux/blob/master/fs/fat/inode.c).
- [UEFI FAT media format](https://uefi.org/specs/UEFI/2.11/13_Protocols_Media_Access.html).

`atlas_vfat_clean_header` accepts a caller's exact bounded read callback,
the independently established volume capacity and logical sector size.
No path, syscall or write callback. Little-endian decoding; up to four
full-sector reads (primary BPB, backup BPB, first sector of each FAT).
Conservative first profile: FAT32 cluster count, 512/1024/2048/4096-byte
logical sectors, cluster size up to 32 KiB, exact region capacity,
version 0 and exactly two mirrored FATs. Reject unknown or contradictory
geometry instead of guessing. Check signature, root-cluster/fat-capacity
bounds, primary/backup geometry and extended identity, both copies'
reserved FAT entries and both boot-state bytes. Ignore reserved high
nibble of FAT entries. Return distinct clear-marker, dirty, hard-I/O,
inconsistent, unsupported, read-failure and invalid-input results; all
non-clear outputs zero. Clear markers are **not** evidence that the chain
graph, allocation, directory structure or all sectors are clean.

Independent steps before a production writable mount:

1. Administrator-selected exact block device, pinned read-only
   exclusive FD, actual geometry, same boot/device/disk generation and
   whole-disk member set, no holders/swap/mount aliases in dedicated
   private namespace. Recheck throughout; absence in one namespace alone
   is not absence of all host users.
2. Header classifier; fail closed on any non-clear result. Independently
   qualified read-only consistency check (e.g. pinned `fsck.fat -n`),
   time/size and exit/error discipline. No automatic repair. Keys,
   arbitrary guest paths, stale receipts and operator assumptions cannot
   authorize media.
3. Separately qualify the transition from exclusive observation to
   the actual mounted VFS identity. A closed FD followed by a pathname
   mount is not proven race-free. Assume no adversarial root only after
   the dedicated target environment and competing services are qualified.
   A changed device, boot, namespace or holder invalidates evidence.
4. Only then bind the existing live mount/volume receipt and file service.
   Preserve completely separate normal eject and explicit recovery paths.

Verified: 52 real-mkfs and header mutation cases, eight diagnostic
descriptions, exact x86 / emulated Cortex-A9 results for all 52.
Actual QEMU guest opened the isolated synthetic block volume read-only
with O_EXCL and real logical-size/capacity ioctls. The pre-mount refusal
was RED against the legacy mount pathway. After abrupt QEMU interruption,
new guard returned DIRTY before *any* second FAT mount. Exact entire raw
FAT image SHA-256 unchanged across that refusal; all three files remained
byte-identical and four 184-byte ext4 intent records retained. FAT fsck
still returns 1 (dirty). No repair. Actual clean reboot and historical
dirty-mount reproduction regressions pass. The guest is a single isolated
PID1 and releases the observation FD before its controlled first mount;
that is intentionally not a proof of a production mount handoff.

## DOS2aj2n: pinned pre-mount scope

The first part of the production read-only scope now exists. The admin
selects a direct `/dev` basename and independently observed device
numbers and kernel disk generation. A pinned O_PATH node is checked
before opening via its own procfd magic link; character devices,
symlinks, wrong numbers and replacement nodes cannot satisfy the
preflight. The actual held descriptor is O_RDONLY|O_EXCL; BLKGETDISKSEQ,
BLKGETSIZE64 and BLKSSZGET are re-observed, plus exact pinned inode and
named node. The same kernel diskseq and size must match the independent
whole-disk sysfs inventory (including partition bounds). All member
mounts absent in one complete private namespace; no swap anywhere
in the checked table and no holders/slaves. A failed scope or header
fences the handle (no retry or automatic repair). The existing release
scope remains separate, with its previous semantics unchanged.

43 independent unmounted-scope test cases, existing release/device-scope
regressions and 25 compiling legacy mutations pass. In actual isolated
QEMU Linux the exclusive descriptor blocks a second exclusive claim and
an already-mounted volume is refused. A symlink, wrong device and
disk generation are refused; replacing a device-node inode with the same
rdev fences the scope permanently, even after restoration. Dirty media is
refused before the second mount; raw image unchanged. Native Cortex-A9
objects cross-compile with 64-bit offsets; target kernel source provides
BLKGETDISKSEQ, but target execution remains untested.

The API still returns scope-only success, **not** a clean-media admission
token. The complete independently bound read-only consistency check and
controlled transition to a real mount remain prerequisites. The VM test
closes the scope before its controlled first mount; it does not establish
a race-free production handoff.
