# DOS2ag: independently pinned Linux private volume root

The file bus now has a logical system-top routing test. The next host
boundary is to ensure the actual storage service cannot silently switch
to a different directory or mounted filesystem. This patch is a
**Linux private regular-image** backend, not a FAT32 writer or real
removable-media mount implementation.

## Witness and lifetime

`atlas_file_mount_witness.c` accepts only an administrator-provided
absolute private directory (0700, effective UID). No guest path,
dot components, traversal, or symlink in any component. The directory
descriptor is kept open. Capture device, inode, Linux mount ID from
`/proc/self/fdinfo/<fd>` (not device number alone), mount namespace
device/inode and writeability. Reopen the original path without
symlinks and compare identities to the originally pinned descriptor.
Loss, replacement, unsafe permissions, read-only status or unavailable
procfs proof deny admission; revocation is sticky until explicit
new witness. A root FD on a sibling directory, even the same device,
also fails. No mount, umount, block device or raw sector operation.

`atlas_store_open_guarded` duplicates the passed root FD and uses the
trusted guard on that *exact* FD, not a second path-based open. The
guard context lives until store close. Legacy unguarded reference
entry retains its prior behavior. The guarded version rechecks before
lock admission, phase transitions, staging, flush and publication, and
at most every 32 successful transfers (16 KiB, count not latency
bound). If test instrumentation is present, recheck after each hook.
The FD pins the original root while the named-path proof checks whether
the service should continue. A replacement path can never become this
store's write target. A concurrent Linux namespace/device change may
occur between a check and a syscall on the pinned original, so the
host supervisor must serialize authorized mount/umount/eject
operations. Existing I/O retry, staging, verified readback and
journal semantics remain. No guarantee about surprise unplug or
physical power failure is inferred.

Missing storage means independent current-image verification may be
impossible even before CURRENT replacement. A backend access error
remains ACCESS (or WRITE_PROTECTED), but the durable adapter turns
an unverified UNCHANGED outcome into UNKNOWN, retaining the pending
journal and preventing replay. The actual tests demonstrate original
CURRENT unchanged when the directory is detached before replacement
and changed when detached after replacement, while the replacement
directory remains untouched in every case. The API intentionally does
not infer either result from missing media.

## Evidence and latency

- Eight independent Linux witness groups: original identity and FD,
  sticky loss, symlinks, permissions, path syntax, missing/recreated
  directory, wrong FD. Six guarded store cases: committed normal,
  path replaced before commit, at pointer commit, after pointer
  replacement, during batched image write and mismatched FD.
- All loss cases: actual C durable RPC ACCESS/UNKNOWN, no replay,
  pending journal retained; the original regular-image contents
  independently verified offline after the test. Five compiling
  omissions of identity, no-follow, sticky revocation, per-operation
  guard and event guard rejected.
- Prior 12 store and 14 durable tests, 6 valid/102 invalid canonical
  parser corpus, 29 store mutations passed.
- A 4 MiB same-content paired host test showed expensive per-sector
  proof (0.0341 s unguarded, 1.0283 s guarded); grouping 32 successful
  transfers, preserving all critical boundaries, gave a separate
  measured pair (0.0584 s unguarded, 0.0871 s guarded).
  These are single x86/Linux host samples, not ARM cycle measurements
  or physical media bandwidth. The guarded 4 MiB byte oracle passed.
  Test fixture paths only; all commits used disposable regular images.

The remaining integration is a trusted supervisor that obtains this
witness from the configured mounted volume, binds it to the independent
boot/lease/owner and hardware adapter, handles drain before detach,
and explicitly qualifies the on-target Linux kernel and FAT32/USB
semantics. No physical SD/USB or FPGA/ARM acceptance here.
