# Guarded vfat replacement with preserved original

**Goal:** Enable an explicit file replacement in the conservative host
exchange path without writing to actual removable media or pretending FAT32
supports atomic transaction/power-loss semantics.

The pinned Linux vfat driver accepts only RENAME_NOREPLACE among rename flags;
RENAME_EXCHANGE is unsupported. Stage and read-verify new bytes; verify
independently expected original bytes and keep its descriptor pinned. Rename
original to reserved ATLASOLD.BAK with NOREPLACE; flush and verify backup;
rename stage to observed original spelling with NOREPLACE; flush and readback
both; remove only the exact old backup and flush/reverify. After the first
move, every ambiguity fences the session, never replay or silently roll back.
Before that, clean only our own exact stage while admission remains valid.
A crash can leave missing original name, backup/stage; separate recovery
and real USB/FAT32 acceptance remain open. No RENAME_EXCHANGE or plain rename.

- [x] Write guarded normal, mismatch, reserve-name and injected failure tests.
- [x] Implement explicit old-byte guarded replacement; preserve create API.
- [x] Run baseline and fault regressions and mutation checks.
- [x] Document conservative result semantics and actual kernel capability.
