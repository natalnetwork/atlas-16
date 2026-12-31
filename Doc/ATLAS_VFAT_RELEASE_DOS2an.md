# DOS2an — Graceful external volume release preparation

This source-only coordinator connects the external file session to the
trusted native file-service drain gate. It does not execute mount,
umount, USB power-off, sysfs write, eject, or raw device operations.
It is intentionally not an automatic unmount command or a declaration
that a physical stick is ready to pull.

## Ordered release

1. Require the exact paired production vfat witness and exchange
   session. An arbitrary regular-directory backend, unrelated witness,
   guest path or guest-supplied "drained" flag cannot prepare a ticket.
   The owner must serialize against new native grants and external file
   operations for the entire release and external unmount sequence.
2. The actual existing HPS service gate is read-only: idle service,
   no active session and clear persisted journal; independently
   recheck original internal roots, both relative capabilities and
   actual AFSB and AFGE STOP/propagated/drained status twice. Require no
   outstanding/pending/visible reply, no active/inhibited epoch on AFGE,
   and stable snapshots and journal identity. No grant writes. A
   retained uncertain journal cannot qualify, even after transport
   drain; explicit recovery and final release are separate.
3. Capture the independently verified live mount identity (path, mount
   ID, partition major/minor, same namespace). Retain a namespace
   descriptor so identity cannot be reused, but not a removable-volume
   descriptor in the eventual ticket. Read the actual fixed procfs
   mountinfo, bounded and to EOF. Require the original mount still
   present, exact vfat root/options and no same-partition alias,
   path replacement or descendant mount.
4. Flush through the existing guarded exchange session and close its
   file-service directory descriptor. A retained temporary artifact,
   unknown publication outcome or failed sync blocks release. Recheck
   the trusted drain, original mount witness and mountinfo again,
   then consume both owned volume handles, returning the opaque ticket.
   If a check fails after flush, the exchange remains fenced, no
   ticket is returned, and explicit inspection is required.
5. The administrator must independently perform a normal, non-forced,
   non-lazy unmount in the same exclusively controlled namespace.
   Immediately before any such action, check the exact ticket again.
   This source neither performs the privileged action nor grants it.
6. Re-observe the same namespace and require the original ID absent,
   no same-device aliases and no replacement/descendant mount at the
   original path. This is only **partition-mount absence in the
   captured namespace**. It does not prove other partitions of the
   physical disk, mounts in other namespaces, kernel/driver buffers,
   open device handles or actual USB removal safety. No cached success:
   later observations can report a replacement or alias.

The parser checks all rows, not just the original mount. A malformed
unrelated record, duplicate mount ID, missing root row, partial/oversized
read or changed namespace is not successful absence. Kernel path escapes
are explicitly decoded and the exact device and path boundary compared.
A reused mount ID with different root/type/options/device/path is a
changed identity, not absence.

## Evidence

```sh
python3 Tools/test_atlas_vfat_release.py
python3 Tools/test_atlas_vfat_release_lifecycle.py
python3 Tools/test_atlas_vfat_release_mutations.py
python3 Tools/test_atlas_file_hps_service.py --case release-gate \
    --font /path/to/FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python3 Tools/test_atlas_file_release_gate_mutations.py \
    --font /path/to/FreeSans.ttf --iverilog-root /path/to/iverilog/usr
```

- 31 pure release-mountinfo cases; actual ordinary-directory/foreign
  handle refusal; 9 lifecycle groups against real disposable POSIX files
  and a test-only mount provider and procfs fixture. Busy pre/post,
  mount loss, new alias, stale temporary file, fsync failure and
  incorrect pair do not produce a ticket. Re-observe rejects replacement,
  alias, malformed record and namespace change after an earlier absence.
- 13 compiling release-parser/lifecycle mutations rejected.
- Actual pinned native ROM RTL and actual C HPS service release gate
  tested: active session denied, separate AFSB and AFGE drain-bit fault
  denial, active grant, lost read, unstable status and sticky internal
  root loss; no new grant or AFSB writes. Three compiling bad gate
  variants rejected. Actual corrupt-commit CPU RTL (1,044,990 checks)
  refused an ambiguous journal and a recovered-but-not-drained journal;
  only verified final drain enabled the gate. Prior startup retained.
- Earlier FAT32 image/guarded exchange/export and ARM Cortex-A9 QEMU
  regression retained. Both x86 and ARM executable fixtures also call
  the new absence parser (present, absent, alias, no-ticket cases).
  These are not verified real USB unmounts or FAT32 mounts.

## Remaining

Physical administrator-owned mount admission, actual exclusive mount
namespace, graceful kernel unmount adapter, whole-device/partition
inventory and independently verified on-board USB/HPS operation remain
open. The trusted board authority provider and actual physical
Qsys/FPGA release are still outstanding. Do not equate this preparation
or a namespace observation with a user-facing "safe to remove" status.
