# AtlasFS v1 — immutable boot/application volume (M6a prototype)

Status: first native guest filesystem format; the host packer/validator
is the reference codec, **not** the mounted guest driver or a raw disk
formatter. Atlas-16 owns the format/namespace. HPS only serves explicitly
selected regular image files through the sector HAL. Physical media,
write support and crash-consistent updates remain separate projects.
The format is intentionally simpler than FAT and avoids a linked
allocation table for the first native read-only guest.

## Encoding and bounds

All sectors are exactly 512 bytes, or 256 little-endian 16-bit words.
All offsets below are word offsets unless stated otherwise. The
contiguous image includes exactly 2..32767 sectors (at most about
16 MiB), so sector bounds can be checked with signed Hack comparisons.
No partition table, compression, encryption, or subdirectories.
Revision 1 is immutable: no in-place change supported. A later writable
format must use an explicit compatible revision or separate feature
flag and its own commit/recovery design, never silently change v1.

Names are flat, 1..16 ASCII bytes, start with A-Z or 0-9, remainder
A-Z, 0-9, dot, underscore or hyphen. Names are case-sensitive canonical
uppercase and sorted lexicographically by unsigned ASCII bytes.
No path separator, whitespace, path traversal, lowercase or duplicate
name is admitted. Up to 256 files, including empty regular files.

`sum16` is the modulo-65536 sum of all little-endian words in a
sector-aligned byte sequence. This simple checksum is for accidental
corruption detection (not cryptographic authenticity). Zero padding
must be exact; all reserved words are zero.

## Superblock: LBA 0

| Word | Description |
| --- | --- |
| 0 | 0x5441 (bytes A T) |
| 1 | 0x5346 (bytes F S) |
| 2 | Revision 1 |
| 3 | Flags exactly 1 (immutable/read-only image) |
| 4 | Total sector count 2..32767 |
| 5 | Directory start LBA exactly 1 |
| 6 | Directory sectors: max(1, ceil(entry_count/16)), 1..16 |
| 7 | Number of active entries, 0..256 |
| 8 | Data start: 1 + directory sector count |
| 9 | sum16 over all directory sectors |
| 10 | Superblock checksum complement; sum16 over entire sector must be 0 |
| 11..255 | Reserved, all zero |

Reject any unknown flag/version, noncanonical directory shape, illegal
bounds, or checksum mismatch before publishing a mounted state.

## Directory: LBA 1 through data_start-1

16 fixed-size entries per sector, each 16 words. Active entries occupy
the leading count positions, strictly sorted; trailing slots all zero.

| Entry word | Description |
| --- | --- |
| 0 | Active marker exactly 1 (unused slot all zero) |
| 1 | ASCII name length 1..16 |
| 2..9 | Packed name bytes (low byte first), remaining bytes zero |
| 10 | First data LBA, 0 only for empty file |
| 11 | Allocated sector count, ceil(byte_length/512) |
| 12..13 | Unsigned byte length (low/high words) |
| 14 | sum16 of entire allocated sector sequence, including zero padding |
| 15 | Reserved zero |

Data extents for nonempty files are packed contiguously from data_start
in directory order, with no gaps, overlap, overflow or tail space.
Empty files require start=0, size=0, sectors=0, checksum=0. If an extent
ends outside the image, reject it. Unused bytes in the last allocated
sector must be zero.

### Host reference and future guest gates

- `pack` builds deterministic new image bytes from explicitly named regular
  files and refuses to overwrite an existing output or open a device.
- `inspect` validates the complete image (header, exact length, canonical
  directory/name/bounds, every file checksum and padding) and displays
  metadata; it never writes.
- Native guest mount will issue READs through the M5c mailbox, validate
  header and whole directory before mount and validate each extent
  before exposing file contents; it cannot assume the M5c transport
  alone verifies filesystem metadata. A disk image's untrusted
  content is never interpreted as an executable until a separate
  program loader validates it.

## Reproduce the reference codec

From repository root, an example regular image can be created with:

    python3 Software/tools/atlasfs.py pack atlas-volume.img HELLO.TXT=hello.txt
    python3 Software/tools/atlasfs.py inspect atlas-volume.img
    python3 Tools/test_atlasfs.py

The pack command requires a new output path and explicit filename
mappings. Use the existing HPS media service in **read-only** image
mode for any future physical guest mount, never on a raw card device.
The validator is not an authenticity checker; keep untrusted images
read-only and do not invoke programs based on directory metadata.

M6a verification (2026-12-26): 10 Python test groups, including exact
independently specified minimal wire image, deterministic ordering,
empty and full directory, maximum volume, malformed headers/entries/
checksums/padding and duplicates, exclusive output, device/symlink/FIFO
rejection, and every byte through the production read-only C regular
image API. All passed. Disk layer regression 77 checks; actual Avalon's
host/RTL sector co-simulation 15,329 checks passed. These use only local
temporary regular files / simulated MMIO, never an SD card or real HPS
memory. Guest mount and file lookup have not yet been implemented.

## Immutable copy/update service (M9-COPY1)
Revision 1 is still immutable. To save source or an application without
discarding the rest of a volume, the host may now construct a fresh
canonical image. Both the entire input and the complete generated
output are validated. Untouched files remain byte-identical.
The browser's optional editor-copy adapter accepts the exact committed
AtlasEdit source snapshot, an explicitly chosen canonical text filename
and a separate replace-in-copy checkbox. It validates every header,
directory/extent, checksum and padding value independently of the
mounted guest. The output is a new Blob download; it never replaces
the loaded image, alters guest RAM, starts a command, or mounts the
new copy. The user can later mount the downloaded regular IMG.
Wrong name, duplicate without explicit consent, corrupt image,
capacity overrun, non-editor/queued input or inactive editor fail.
The editor text adapter cannot replace executables, font, or setup
resources. The PC CLI accepts explicitly provided regular source files
(including binaries) and builds a new named output:

    python3 Software/tools/atlasfs.py copy APPS08.IMG MYWORK.IMG MYAPP.ATX=myapp.atx
    python3 Software/tools/atlasfs.py copy MYWORK.IMG UPDATED.IMG MAIN.BAS=main.bas --replace

The --replace option only permits replacement of an existing entry
within the new copy, never the input or an existing output pathname.
A same-directory exclusively created staged file is fully written
and fsynced, then atomically linked to a new name (existing target,
including device or symlink, is refused). On POSIX, the directory
is fsynced. Failure before link leaves no published target; failure
after link reports a complete possibly published copy with uncertain
durability; no auto-retry or deletion of that target. Only regular
temporary files and injected syscall failures tested. No guest
WRITE opcode, physical HPS storage or raw SD operation in this step.

## Host generation transactions (DOS2a)

The tested [generation store](atlasfs_generation_v1.md) adds
persistent, copy-on-write publication of complete immutable v1
images on a compatible Linux regular filesystem. CURRENT points
to a verified generation, replaces only after data fsync and
independent readback, with explicit uncertainty on failed commit.
Previous images are retained read-only. This is intentionally not
an in-place writable v1 format, not a direct FAT32 implementation
and not a guest WRITE opcode. Synthetic blocked logical LBAs are
rejected rather than silently used in the packed v1 allocation.
