# Guarded vfat replacement with an explicit preserved original

The ordinary host-only create path is unchanged: stage, fsync,
read-back, RENAME_NOREPLACE, directory fsync/syncfs, final read-back.
It never implicitly overwrites another file. Replacement is now a
separate typed function:

```c
struct atlas_vfat_exchange_result
atlas_vfat_exchange_replace(atlas_vfat_exchange *volume, const char *name,
    const void *expected_old, size_t old_length,
    const void *new_data, size_t new_length);
```

All existing exact-volume and exclusive trusted-service guard requirements
remain. No guest can request arbitrary paths or acquire independent
authority through this call. Names are conservative root-only 8.3,
case-insensitive lookup, actual spelling retained. Each old/new payload
is bounded to 4 MiB. The caller must supply the complete expected old
bytes (not an unchecked overwrite flag); size/content mismatch returns
AVX_VERIFY, whereas read error and mount loss retain their distinct
status. The old descriptor is pinned before data is opened and kept
through the replacement; the staged descriptor is pinned as well.

## Why two moves instead of an exchange

The pinned actual Linux 5.15.1 target file
`fs/fat/namei_vfat.c`, SHA-256
`0f7e861f09d529b9a67fb4977ddef2d9512b49da918c3ab6b77fb0e99192531f`,
rejects rename flags other than RENAME_NOREPLACE. Therefore Linux
RENAME_EXCHANGE cannot be a portable FAT32 replacement primitive
for this target. We exclusively use RENAME_NOREPLACE, not a
destructive plain rename.

1. Read and verify old named file.
2. Exclusively create ATLASNEW.TMP, write bounded chunks, fsync and
   independently reopen/read all new bytes. Revalidate the original.
3. Move original to reserved ATLASOLD.BAK, without overwriting an
   existing entry; flush directory/filesystem, reopen and verify backup.
4. Move ATLASNEW.TMP to original observed name, without overwriting a
   competing target; flush and independently reopen/read new file.
5. Verify the backup again. Only now unlink the exact old backup inode,
   flush and verify new file and absence of backup.

New phases AVX_BACKUP and AVX_RETIRE are appended to the existing
result enum. Before the first move, only the exact stage inode may
be cleaned under the still-valid guard. An existing reserved name
requires recovery; ordinary create/read/replace/eject does not
implicitly remove it. Any uncertain operation from the first move
on stops the session and returns AVX_UNKNOWN (or AVX_RECOVERY for
an established first-move backup collision). No rollback or replay.

| Verified namespace observation | Original name | ATLASNEW.TMP | ATLASOLD.BAK |
|---|---|---|---|
| Before staging | old | absent | absent |
| New fully staged | old | new | absent |
| First move | absent | new | old |
| Second move | new | absent | old |
| Backup retired | new | absent | absent |

A competing entry or a failed/uncertain syscall can leave different
observations; never infer commit status from names alone. FAT32 is
not journaled; neither the pair of renames nor backup removal is a
power-loss atomic transaction. A successful result establishes
readback and flush calls in the tested guarded backend, not device
cache persistence on physical USB/SD. There may temporarily be no
file at the original name while its old bytes survive under the
backup name. An inspection/recovery workflow must independently
identify and verify all surviving files before any recovery action.

## Verification

14 guarded behavior groups including 4 MiB, zero length, exact wrong
old content and size, name restrictions, pre-existing backup,
competing mutation and guard loss. 22 actual syscall-injection cases
cover disk-full, stage write/read/flush, both renames, backup/new
readback, directory/fs sync and backup unlink, plus two competing
entry cases. Eleven compiling defects rejected, including destructive
rename, stale original, missing readback and early backup removal.
All tests use disposable ordinary POSIX directory/file fixtures,
not a real FAT32 mount, physical media, HPS board or Windows.
Previously existing 21 create-only groups, 16 syscall faults,
15 compiling legacy defects, 34 mountinfo and seven live non-vfat
refusals, six interchange, 31 release mountinfo and nine release
lifecycle groups still pass. ARM/physical integration and read-only
interruption inspection remain separate work.

## Read-only interruption observation and AtlasFS export composition

`atlas_vfat_recovery_inspect_guarded` (or mount-bound
`atlas_vfat_recovery_inspect`) takes exact complete independently
expected old/new bytes. It returns presence, length and old/new match
bits for the selected target, stage and backup, plus a conservative
content-observation classification. It is not a writable exchange
session and never authorizes or performs repair or asserts the
previous operation committed. Unrecognized or competing entries
remain explicit. A missing target, staged new and verified old
backup is reported distinctly from published new plus old backup.
If both byte expectations are equal and only the target exists,
classification is CONTENT_EQUIVALENT rather than an invented history.

Each file is pinned before data is opened, read with O_NOATIME
(and the directory snapshot also uses O_NOATIME), and rechecked;
two complete sorted directory snapshots must match. A failed
identity/read/guard invalidates the entire report (all zero).
No rename, unlink, write, sync or mount syscall is issued. A new
read-only inspection does not revive a previously fenced session.
The production wrapper retains the existing exact-vfat admission
guard; it does not silently admit a read-only or ordinary directory.

The explicit `atlas_vfat_interchange_export_replace` uses the
same exact current AtlasFS generation receipt and captured source
digest as the create path, plus the old destination bytes. Source
failure therefore cannot publish or change the external destination.
The caller must preserve old/new byte expectations for recovery
observation; durable transaction-intent storage, guest routing and
physical FAT32 tests remain open.

Verified 19 recovery observation cases, six actual read/fault groups,
ten compiling recovery defects, 24 actual interrupted replacement
states re-observed independently, nine interchange groups with eight
compiling defects (including stale/blocked source and external loss).
No physical FAT32 mount or media accessed.

Actual bounded host I/O counter baseline for 4 MiB fixture files:

| Operation | read calls / MiB | write calls / MiB | fsync / syncfs | rename / unlink | guard samples |
|---|---:|---:|---:|---:|---:|
| create | 128 / 8 | 64 / 4 | 2 / 1 | 1 / 0 | 207 |
| replace | 448 / 28 | 64 / 4 | 4 / 3 | 2 / 1 | 556 |
| inspect new + backup | 128 / 8 | 0 / 0 | 0 / 0 | 0 / 0 | 140 |

Replacement performs extra old/new readbacks and flushes intentionally.
These are C backend logical operation counts on ordinary files, not
Hack+ guest cycles, Cortex-A9 cycles, real USB bandwidth or wall time.

## Digest-only recovery (DOS2aj2c)

The read-only observer also accepts two independently retained SHA-256
and byte-length identities via `atlas_vfat_recovery_inspect_digest`.
The same pinned, no-atime, bounded snapshot reader and final guard are
used by both byte and digest profiles. SHA-256 comparison is constant
length, and the complete read count remains unchanged. This allows a
later trusted host ledger to retain the old/new expectations without
retaining two 4 MiB payloads. It does not by itself qualify the volume,
prove commit, or permit any repair. Seventeen digest cases and seven
compiled digest mutations passed on regular POSIX fixtures. The existing
exact byte profile and all ten recovery mutations continue to pass.

## Immutable internal transaction intent (DOS2aj2d)

A dedicated internal private POSIX transaction directory may retain a
canonical 184-byte `INTENT.AVI` record. It contains a version, nonzero
16-byte transaction ID, nonzero 32-byte independently supplied volume
receipt, canonical 8.3 name, old/new length + SHA-256, zero reserved
bytes and SHA-256 integrity over the preceding 152 bytes. This is not a
signature, volume qualification or authorization credential. A trusted
provider still has to establish the exact external volume receipt.

The writer holds an independent exclusive root lock, refuses nonempty
or non-private directories and FAT storage, creates only an exclusive
0600 regular file, writes the complete record, syncs file then directory,
and independently reopens the pinned entry for exact readback. Any failure
once the record has been created returns UNCERTAIN, retaining even a
partial record; no cleanup or replay. Reader uses shared lock, NOATIME,
no-follow pin, full canonical wire/integrity and expected identity checks.
Wrong, missing, corrupt and unavailable records cannot produce a
partial result. Read success does not retroactively prove the original
fsync completed. No automatic clearing or permission to write media.

30 behavior groups, nine injected syscall/short-I/O groups and eleven
compiled defects passed on ordinary disposable host files. The digest
reader and all previous byte recovery, exchange and interchange tests
also passed. No host power interruption, real vfat mount, ARM or physical
USB test. The next step is explicit composition of this evidence writer
before the external replacement operation; guest/physical integration is
separate.

## Explicit verified intent + replacement composition (DOS2aj2e)

`atlas_vfat_intent_replace_guarded` copies the two bounded payloads,
computes full SHA-256 identities, samples an independently trusted volume
provider on the exact live exchange FD and persists the immutable ledger
BEFORE any external mutation. It then pins the ledger inode and validates
an independent full record read. A second volume/record check succeeds
before the existing two-rename replacement begins. Every existing live
guard sample additionally checks the independent receipt, internal root
and retained ledger inode/timestamps/mode/link count. The original mount
check is never replaced. A vanished/changed ledger or receipt stops the
operation; the old backup/stage remain when a move may already have
happened. The evidence record is never automatically cleared, reused or
used to retry. An immutable buffer snapshot prevents later caller callbacks
from mismatching the persisted identities and bytes actually transferred.

`atlas_vfat_intent_inspect_guarded` accepts the independently retained
transaction ID and an exact FD-bound volume provider, reopens and pins
that record, verifies its volume receipt, observes the three files by their
persisted lengths/SHA-256 and zeroes any failed report. It performs no
write, rollback, cleanup or authorization. The data-source provider remains
an explicitly unqualified privileged fixture boundary, not a physical
FAT32 serial, mount ID, caller string or guest credential.

14 host behavior groups, including volume loss after backup, missing or
uncertain record before mutation, mid-move ledger loss and callback payload
mutation, and eight compiling defects passed. No actual removable media,
physical power-loss proof, ARM daemon, native guest authorization, or
physical volume provider is claimed. The host allocations and extra guard
checks are intentional safety overhead, not Hack+ CPU cycles.

`atlas_vfat_intent_export_replace` composes the new guarded transaction
with precise immutable AtlasFS generation selection. It hashes the exact
captured source, then gates the external operation on the retained internal
intent. Source failures (including wrong generation receipt and blocked
sector) create no intent and cannot change the destination. Verified
source capture and external failure remain separately visible; no automatic
replay. Eight native host groups and five compiling defects passed,
including exact 4 MiB transfer, empty file, independent receipt inspection,
wrong old bytes, stale and blocked source, and lost internal guard.

## Same-kernel-boot volume receipt provider (DOS2aj2f)

`atlas_vfat_volume_receipt_open/observe` supplies an independently
qualified live *candidate* callback for the explicit intent path. The
current exact vfat mount and private namespace are checked against the
existing whole-disk scope collector, and the complete sorted sysfs block
inventory (diskseq, major/minor, partition number, start, size, sysfs inode
and device) must remain unchanged, with no sibling/parent mount, holder,
slave, propagation or swap conflict. The actual fixed procfs kernel boot
UUID is strictly parsed with procfs type and bounded EOF checks before
and after the scope observation. SHA-256 binds a domain-separated boot
UUID and canonical little-endian whole inventory, including the selected
partition. Process-local admission and mount IDs still gate the live FD,
but are not included as purported stable physical IDs.

This permits re-observation after an application restart on the same
kernel boot with unchanged connected media, subject to new explicit
trusted admission. A new boot, replug/diskseq or any scope drift refuses
automatic matching, even if the user says it is the same card. It is not
a cross-reboot physical serial or proof of FAT32 format; the intended
conservative manual-reconciliation path remains required. No raw device
or physical mount access is performed by these read-only observations.

17 scoped/provider groups passed, including a real C 4 MiB replacement
and independent digest-only recovery against the provider using synthetic
kernel metadata and ordinary files; eight compiling provider defects and
all 26 existing whole-device scope groups plus twelve compiling scope
defects passed. With a 3-byte old file and 4 MiB new file the host fixture
performed 306 provider samples and completed in approximately 0.05–0.08
seconds on the development host. These samples include conservative
multiple complete scope observations; not physical media/HPS throughput
or Hack+ cycles. Real hardware qualification and measured optimization
are still open.

Operator-facing host diagnostics (DOS2aj2g) now explain all ten intent
codes and seven recovery content observations. A failed identity or
inspection never yields a recovery conclusion, unknown/uncertain states
explicitly forbid blind retry, and observed new content is not called
committed. Seven outcome/observation scenarios and four compiling unsafe
message defects passed. The native AtlasOS guest API and UI connection
remain separate; these are host operator messages.

## DOS2aj2h: durable no-replace creation profile

The new-file transaction is distinct from replacement of a zero-length
file. `ATVFI2` (184 bytes) retains the same transaction, volume receipt,
canonical name, new length and SHA-256 layout, with all 36 old-content
bytes zero and independent record digest. `ATVFI1` replacement and
`ATVFI2` creation readers reject one another. Storage discipline is
shared: private directory, exclusive lock/create, file + directory sync,
exact independent reopen; incomplete or ambiguous evidence is retained
and never reused.

`atlas_vfat_intent_create_new_guarded` snapshots caller data, persists
and reopens the distinct intent before any external write, and uses the
existing safe NOREPLACE create under the extra live volume/record guard.
Even an identical existing target cannot count as successful creation.
`atlas_vfat_intent_inspect_new_guarded` observes only: absent, exact new
stage, exact new target, or conflict (including any backup/competitor).
New target content may predate the attempt; observation never proves
commit or authorizes repair. Exact immutable AtlasFS export now supports
both explicit new-file creation and verified replacement through their
respective durable gates. Clear separate creation status messages avoid
confusing the two numeric state types.

Verified: nine distinct record groups; eleven create/observer groups;
eleven injected journal/external syscall failures with retained evidence
and no replay; six new AtlasFS export groups including 4 MiB and empty;
seven compiling defects rejected. Existing 30 durable intent and nine
fault groups, 14 replacement/observation groups, eight export groups,
17 receipt groups, 21 exchange groups, 22 replacement syscall faults
plus two competitors, 19 read-only observation, prior mutations and
operator diagnostics remain passing. Ordinary POSIX fixtures and
synthetic kernel metadata only, no physical removable media or guest.

## DOS2aj2i: cross-ISA durable intent and fault execution

The actual existing `ATVFI1` replacement / `ATVFI2` new-file C code now
runs in a portable typed C harness on native x86-64 and emulated ARMv7-A
Cortex-A9. The ARM target uses hard-float VFPv3-D16, 64-bit file offsets
and time, dynamically linked ARM glibc/OpenSSL. No production code change
is needed. Both architectures use disposable ordinary POSIX directories,
not an actual FAT32 filesystem, and a synthetic exact-FD guard and volume
receipt. The independent Python wire encoder verifies the 184-byte record,
its SHA-256 integrity field and zero old-content field for creation. It
compares the complete canonical journal and all external file digests,
including unrelated preserved files, not architecture-dependent structs.

Nine operation groups per ISA: 515-byte, empty and full 4 MiB creation;
identical/existing competitor refusal; receipt drift before mutation,
during staging and after publication; and explicit verified replacement.
Eleven injected actual Linux syscall faults per ISA cover record write,
record file/directory sync, stage write/sync/read, unsupported/uncertain
rename, final sync/syncfs/read. The ARM wrapper targets the actual
`pread64`/`openat64` link symbols. Failed inspections expose no report,
previous intent evidence remains, uncertain results do not authorize any
automatic replay. Both normal and fault groups have identical return
fields and exact journal/external byte digests on x86 and emulated ARM.
The report is `atlas_vfat_intent_arm_results_v1.json`.

Reproduce with `Tools/test_atlas_vfat_intent_arm.py --sysroot DIR --cc CC
--qemu-arm QEMU --report FILE`. Development test toolchain: GCC 14.2.0,
QEMU user 10.0.13 (Debian), glibc ARM cross 2.41, OpenSSL ARM 3.5.10.
Restored official Debian packages into a private workspace without package
installation or system changes; downloaded bytes matched the SHA-256
published by Debian's HTTPS download pages/package index. The index hash
matched InRelease; signature verification was unavailable (`gpgv` absent).
No actual HPS runtime, FAT32 mount, USB, power-loss, or guest integration
qualification follows from this test. All prior host reference and seven
compiled new-intent defect tests remain green.
