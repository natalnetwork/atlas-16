# AtlasOS DIR wildcard filter — native Runtime 0.39

The optional `native_dir_glob` shell profile extends the existing
paginated read-only validated AtlasFS directory snapshot. The legacy
profile remains byte-identical. Runtime 0.39 is a small standalone
Emulator update based on the exact SDK 0.32 source and disk; no
device, MMIO, new disk format or SOF/RBF programming file.

## User contract

- `DIR` lists all directory entries in the existing order.
- `DIR *.BAS` lists BASIC sources, `DIR W*.*` lists names starting
  with W, `DIR TEST?.C` lists names with exactly one character
  after TEST before .C. `DIR *.*` includes extensionless files.
- Case insensitive: ASCII lower-case folds to uppercase. A valid
  mask is one to 20 ASCII characters following exactly one space:
  A–Z, a–z, 0–9, dot, underscore, hyphen, star, question mark.
  Star matches zero or more characters, question mark one. A
  trailing `.*` may also match a name with no extension/dot.
  There is no pathname, quoting, regex or multiple-mask syntax.
- Empty mask, extra space, path separator, invalid characters
  or missing separator produce INVALID MASK; a valid mask with
  no match produces NO MATCHES. A new DIR resets pagination;
  MORE preserves the filtered selection until a new DIR or MOUNT.
  A filtered page never reports MORE solely for unmatched entries.
- 16 names per legacy text page, 112 names in four columns for
  current 106-column text rendering, no disk writes.

## Implementation

Native code folds and validates the bounded command argument.
The guest walks the canonical cached entries using one cooperative
scan step per filename, decodes validated packed ASCII bytes and
uses a bounded greedy wildcard matcher (remember the last star
and advance its retry position). The extensionless trailing-dot
case is explicit. No arbitrary memory addresses derive from user
characters. One bit per raw cached entry in a 256-bit private
bitmap, plus remaining matches and bit/pointer cursor, permit
pagination over matches instead of all names. The original
6912..9215 cache is never modified. The new private volatile RAM
13763..13799, 13974..13999 and reused foreground scratch
250..252/254 are disjoint from current graphics stage, desktop,
history, monitor, text shadow and app memory. File parser/sector
I/O are not active during scan; normal IRQ remains independent.
Reset/mount invalidates the filter. No public new MMIO.

```sh
python3 Tools/test_atlas_shell_dir_glob.py
python3 Tools/package_atlas_dir_glob.py SDK32.zip FreeSans.ttf DIR39.zip --candidate candidate
python3 Tools/test_atlas_dir_glob_rtl.py candidate
python3 Software/simulator/test_dir_glob_browser.py DIR39.zip SDK32.zip --chromium /path/to/chromium
```

The pinned SDK32 source ROM is reproduced exactly before native
linking. Runtime 0.39 embeds the new linked ROM and updated
BASIC/APP entry references; original disk, browser compiler and
other resources remain unchanged. Candidate physical addresses
are not allocated. The separate Atlas C 0.3 disk can also be used
with this runtime as before.
