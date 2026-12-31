# DOS2ak — Verified interchange across AtlasFS and mounted-volume service

## Composition

AtlasFS keeps immutable, SHA-256-verified generations in a guarded internal
regular-image store. The external Linux vfat service from DOS2aj deliberately
does not participate in this CURRENT-pointer scheme.

- `atlas_store_read_file` captures the selected file from the exact current
  receipt (generation, image name, sector count and SHA-256) while holding
  the cooperating store read lock. Guarded mount required, whole canonical
  image verified, no arbitrary path or stale retained generation allowed.
  Missing file, read failure/blocked LBA, invalid receipt or insufficient
  output capacity release zero bytes; no mutation.
- `atlas_vfat_interchange_export` links the captured source to the external
  create-only file service. A result records source receipt, length, exact
  content SHA-256, destination outcome and failing half. A later source
  generation does not retroactively change the verified captured snapshot.
  Uncertain publication is never replayed automatically.
- `atlas_vfat_interchange_prepare_import` captures and hashes the external
  bytes (again no partial data). Optional independently specified SHA-256
  must match. This step does not modify any AtlasFS generation or establish
  a guest write lease. The actual existing durable FWR transaction must
  receive those exact bytes and authorize and commit against its own current
  receipt. There is intentionally no host shortcut to the backing save
  callback and no new guest authorization mechanism.
- External read of an existing name pins it with O_PATH, verifies regular
  type/inode, and opens only the verified descriptor through procfs.
  A raced name cannot cause a FIFO, symlink or special-file read open.
  Insufficient space and digest mismatch are separate diagnostics.

The public APIs here are trusted host-only composition points, not options
for untrusted guest pointers, names of host roots or admission claims.
The actual guest transport/file manager routing, mount supervisor and
privileged unmount remain separate.

## Reproduction

```sh
python3 Tools/test_atlas_vfat_interchange.py
python3 Tools/test_atlas_vfat_interchange_mutations.py
python3 Tools/test_atlas_vfat_mount.py
python3 Tools/test_atlas_vfat_exchange.py
python3 Tools/test_atlas_vfat_exchange_faults.py
python3 Tools/test_atlas_vfat_mutations.py
```

Six C interchange test groups (including stale/forged receipt, missing,
unqualified/blocked source, loss during read/stage, destination exists,
4 MiB export, 515-byte staged import and actual C journaled FWR transaction).
Six compiling interchange mutations fail the oracle; 15 earlier mount and
file exchange mutations fail, including a direct unpinned data open.
Previously existing store, guarded store and durable FWR tests also run.

The ARM fixture builds the same production sources for x86 and statically
for ARMv7 Cortex-A9 hard-float, executes ARM with QEMU user mode, and
compares independently generated source bytes, external file bytes,
staged import, and the final native AtlasFS image. The test drives the
existing C journaled FWR process after capturing import bytes; it does not
simulate a new hardware owner or claim a native USB command.

```sh
python3 Tools/test_atlas_vfat_interchange_arm.py \
    --cc /path/to/arm-linux-gnueabihf-gcc \
    --qemu-arm /path/to/qemu-arm --sysroot /path/to/cross-root
```

Observed (GCC 14.2, QEMU 10.0.13, ARM Cortex-A9):

| Evidence | x86 and ARM identical |
|---|---|
| 4,194,304 byte export SHA-256 | 2b07811057df887086f06a67edc6ebf911de8b6741156e7a2eb1416a4b8b1b2e |
| 515 byte import SHA-256 | faec168a18a2e723594e8a779e30b2127fb72e63cb6604f7ab9b6638161f6ec0 |
| New generation 1 AtlasFS image SHA-256 | 49794195417f8a4b7fcdc59a3b203530a649e840e8f68bba4da4d2b505f96370 |

Original generation retained and external source unchanged; stale receipt
and existing destination refused. The cross linker emitted generic static
OpenSSL/glibc warnings about dynamic loading and name-service functions;
these test paths used neither network nor dynamically loaded providers.
A successful QEMU test with the host Linux kernel does not prove that the
board kernel, driver, runtime, or physical USB controller is compatible.

All live I/O was to disposable regular-directory fixtures; the real
FAT32-format image proof from DOS2ai and actual ARM ISA test here remain
separate layers. No actual vfat/FAT32 mount, SD/USB hardware, physical
HPS/FPGA, Windows, native guest transport or power-loss durability claim.
