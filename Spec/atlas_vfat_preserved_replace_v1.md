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
