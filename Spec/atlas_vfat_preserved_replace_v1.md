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
