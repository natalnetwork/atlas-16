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

## DOS2aj2o: exact offline checker on held read-only block FD

Actual `fsck.fat 4.2` in isolated Linux VM, trusted executable pinned by
digest and re-read after execution, exact exclusive FD inherited as
descriptor 3; fixed arguments `-n /proc/self/fd/3`, C locale, closed
unrelated FDs, no untrusted shell arguments. Caller is dedicated root,
single thread, default SIGCHLD; child has no_new_privs and restrictive
seccomp syscall profile, no writable open/fork/network/mutable block
ioctl/raw write, writes only stdout/stderr. Read-only check output is
bounded and not forwarded to users, clock/size limits and resource
limits enforced. Only exact two-line clean result from this pinned 4.2
profile and exit zero is accepted; unexpected warnings, errors,
truncation, incompatible volume counts or output fail closed. No auto
repair. Scope/identity and header are checked before/after. The test
includes a strict parser with 27 cases.

Real virtual clean 64 MiB image: one file, two allocated clusters, exact
same raw SHA after checker. A second real synthetic image has identical
clear header flags but a file's allocated cluster deliberately freed in
both FATs; it is refused by the full checker with no mount and unchanged
raw image. Independent checker confirms 0/1 respective exits. Approved
synthetic probe verifies actual seccomp refusal of writable reopen,
file creation, pwrite, raw write, socket, mutable block ioctl and clone;
wrong checker digest, timeout and excessive output fence the scope.
No media writes or mount in either check. Probe is test-only, not an
approved production checker. ARM objects cross-compile; execution on
the actual Cortex-A9 kernel has not been tested.

**Target blocker:** the current protected 5.15.1 candidate config has
`HAVE_ARCH_SECCOMP=y` and `HAVE_ARCH_SECCOMP_FILTER=y`, but
`CONFIG_SECCOMP` disabled. The checker refuses to proceed if the filter
cannot be established; a separately built and verified kernel with
`CONFIG_SECCOMP=y` and `CONFIG_SECCOMP_FILTER=y` plus exact trusted
ARM checker/loader/codepage packages is required. The syscall profile
is not a complete hostile-process containment proof: read-only path
access is still possible, so a restricted trusted rootfs/namespace and
controlled dedicated process remain prerequisites. Process timeout
does not guarantee recovery from uninterruptible kernel/device I/O.
No production or physical writable-media release; race-free transition
from exclusive check to exact live mount still must be qualified.

## DOS2aj2q: actual ARM offline checker and protected kernel link

The exact Debian armhf dosfstools 4.2, libc/loader and codepage module
were acquired by pinned package SHA-256 from the official Debian
archive. Actual Cortex-A9 QEMU user mode and native x86 checkers yielded
byte-identical exit and output for six separate synthetic image cases:
clean, 4 MiB file, dirty byte, freed referenced cluster, divergent FAT
mirror, incorrect FSInfo count. All raw images unchanged; four corrupt
cases refused. See `atlas_vfat_arm_checker_results_v1.json`.

A separate ARMv7 Cortex-A9 *system* emulator (QEMU vexpress-a9, Debian
armmp Linux 6.12.117) executed the same production exclusive scope and
seccomp checker using actual ARM userspace and actual ARM Linux kernel
filter enforcement. Initial clean run failed because the ARM EABI
loader could not set its own TLS under the x86-focused filter. The
specific ARM `__ARM_NR_set_tls` syscall is now allowed; no broad
allowance. Clean, clear-header/free-cluster corrupted and test-only
sandbox-probe cases all pass; actual prohibited syscalls rejected,
wrong executable pin, bounded timeout/output failures fenced. Host
independent fsck confirms clean/corrupt results; all raw images unchanged.
The x86 result-parser and sandbox probe regressions also pass.

Separately, the exact protected SoCFPGA Linux 5.15.1 no-fallback candidate
with the minimal seccomp options is fully linked. Verified compiled
config, exact embedded diagnostic initramfs in ELF/raw Image/LZ4 zImage,
no alternate init/root calls, original protected bridge symbols and
new seccomp symbols. Generic Cortex-A9 system emulation is **not** a
boot of this protected SoCFPGA image; target rootfs does not yet include
checker/service and verified mount transition. No FPGA programming,
physical-media access, production write approval or boot qualification.

## DOS2aj2r: detached read-only transition

The next isolated step does not attach a mount to a pathname or allow
writes. `atlas_vfat_provisional_ro_open` repeats the entire exclusive
read-only offline preflight with the exact checker. It creates a kernel
filesystem context with fixed VFAT source via the still-pinned device
node, sets **superblock ro before creation**, and fixes spellings/flags
(shortname=winnt, utf8=1, errors=remount-ro). The kernel exclusive block
claim and a userspace O_EXCL claim cannot coexist; close only the
owned exclusively opened descriptor and consume the old scope before
creating a detached mount. No path mount or automatic retry.
`fsmount` requests readonly/nosuid/nodev/noexec independently.

The detached root is verified against the original device number,
root inode, filesystem magic, actual VFS flags and unique statx mount ID.
The exact pinned block is re-opened *read-only* while the detached VFS
claim is held; verify disk generation and geometry again, absence of
all attached whole-disk-member mounts in the same private namespace,
and competing exclusive open returns EBUSY. Repeat the full checker
against this same block descriptor while the verified detached read-only
mount holds its VFS claim, compare file/used-cluster counts to the first
check, and re-observe the mount identity. Failure after consumption
closes both mount and device references; before consumption the original
scope is fenced. Success returns only an opaque read-only witness;
closing it drops detached mount, never automatic pathname unmount.

Actual Cortex-A9 ARM Linux system tests verified successful two-check
handoff, no namespace attachment, competing exclusive claim refused and
fresh exclusive preflight possible after close. A real clear-header
corrupt image is refused before mount. Two compiling observation faults
(missing readonly witness and refusal of second full check) were
injected while actual mount remained readonly; both fail closed, close
the detached mount, and allow a fresh independent preflight. All seven
ARM system cases PASS with unchanged entire raw images. The 5.15.1 target
source has generic ro→SB_RDONLY and fsopen/fsconfig/fsmount syscalls;
actual SoCFPGA kernel boot remains untested.

This is not atomic against malicious privileged writers in another
namespace: userspace exclusive claim must be released before VFS
creation. Readonly creation and complete re-verification prevent a
premature writable mount; sole trusted device ownership in the target
environment still must be qualified. No RW transition, namespace attach,
or physical storage release has been implemented here.
