# DOS2ai: actual FAT32-format regular-image exchange reference

## Scope

The AtlasFS native private generation store and its journal deliberately
do not assume FAT32 semantics. This independent PC/Linux reference
demonstrates exchanging real-format FAT32 files with AtlasFS using
ordinary disposable *regular volume-image files*. It does not mount,
format, program or seek any real filesystem device. No physical SD/USB,
Windows mounting, ARM/HPS daemon, or native AtlasDOS FAT32 integration
has yet been qualified.

`Software/tools/atlas_fat32_exchange.py` accepts immutable bytes,
produces a separate complete image, and never modifies its input.
The Linux CLI accepts bounded regular input files only (no symlinks,
FIFOs, raw devices), publishes new verified output files exclusively,
and refuses an existing output pathname including the original image.
The output directory must be owned and not group/world writable.
Flush, full staged readback and directory sync follow the existing
safe-copy discipline; if publication occurred but directory sync
fails, outcome is uncertain, not a permission to retry.

## Narrow, explicit exchange profile

- FAT32 volume image without MBR/GPT offset; 512-byte sectors,
  mirrored two FATs, clean reserved FAT entries, valid matching
  primary and backup boot sectors, both FSInfo signatures. Up to
  128 MiB regular-image size, valid FAT32 cluster count; cluster size
  512 bytes through 32 KiB.
- Root only, conservative DOS 8.3 ASCII uppercase names (case-insensitive
  command input). Up to 256 files, 4 MiB each; valid empty files.
  Existing multi-cluster root directories are walked; root extension,
  subdirectories, long filename entries, unsupported attributes,
  dirty FAT, reserved/out-of-range links, malformed layout, crosslinked,
  cyclic or orphan chains are denied rather than repaired.
- The parser independently checks every active chain and both full FAT
  copies. FSInfo free count is advisory; the writer computes actual
  free count and next free cluster, updates both FSInfo copies and
  preserves FAT reserved high bits.
- `save` allocates only a separate free chain, skips FAT bad-cluster
  markers and temporarily blocked data sectors (not permanently marked
  bad). Replace requires explicit permission; read-only file denied;
  unchanged identical authorized replacement yields unchanged bytes.
  Data and both FAT copies are staged in a private byte copy before
  directory entry update; old chain released in the new copy only.
  Metadata blocked sectors and data read blocked sectors have exact
  LBA diagnostics. Insufficient root slots or capacity denies; no
  overwrite of a file without explicit replace. The valid deterministic
  laboratory timestamp is 1980-01-01, not a claimed RTC timestamp.
- `import_into_atlas` and `export_from_atlas` translate one explicitly
  named file through the existing canonical AtlasFS codec to a new
  image. No lossy filename renaming or invented content.

## Verified real format

dosfstools 4.2 mkfs.fat produced an actual 64 MiB image, with 129,022
allocatable clusters; GNU mtools 4.0.48 independently populated
and read the FAT32 files. Six new/replace/export/bad-cluster/multi-root/
4-MiB outputs were independently accepted by read-only fsck.fat and
read byte-for-byte via mcopy. Also an external mtools write into an
Atlas-produced copy was read by the new parser, and the actual AtlasFS
codec was used for bidirectional selected-file interchange. Full-root
failure preserved old data; original SHA unchanged. Nineteen explicit
negative checks including bad/blocked sectors and crosslinks, seven
executable omission mutations rejected. CLI list/import/export and
exclusive output / symlink / FIFO / existing source refusal verified.

The ZIP generator `Tools/package_atlas_fat32_exchange.py` makes compact
test kit with two regular images, German START-HIER, both source
modules and SHA256SUMS. The extracted kit was used, not just direct
Python function calls: list/import/export, actual image validation,
mcopy readback and unchanged originals all passed. It needs Python 3
on Linux; optional independent mtools/fsck on PC. No hardware needed.

## Next steps

This is an offline exchange codec/reference, not a USB storage driver.
Production HPS Linux should use the existing vfat filesystem driver
for administrator-authorized physical mounts, with independent mount
identity, conservative filename handling (LFN and directories must
not silently disappear), safe explicit read/write capability/flush,
detach/loss handling and verified eject synchronization. Integrate
guest-visible mount/read/write and remount into actual AtlasDOS,
separately qualify actual Windows and Linux interoperability,
physical SD/USB, board identity/FPGA and ARM target. Do not copy the
private-image POSIX generation protocol onto a FAT32 mount.

Prior AtlasFS v1 parser/build (10) and update-copy (3) tests still pass.
