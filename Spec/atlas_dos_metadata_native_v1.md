# AtlasDOS DOS1b — metadata bound to a validated mount

**Status:** isolated co-resident native Hack candidate, executed through
the actual CPU RTL with a mock read-only directory-sector HAL. Uses the
actual AtlasFS directory/lookup parser and the actual DOS1a iterator.
Not linked into the full banked AtlasOS ROM, not a public SYS ABI,
not an executable SDK release, no data-sector reads or writes,
no hardware fit, no physical-media acceptance.

## Why names are not enough

The validated DIR cache contains the length and eight packed name
words per entry. It does not contain file length or extent. DOS1a can
find a name with an independent, owner-bound search token, but the
application also needs its byte length. For example, 65,537 bytes
are represented as low word 0001h and high word 0001h, not as the
single word 0001h. The existing parser verifies the full unsigned
size, contiguous extent, rounded sector count (129 in this example),
volume bounds, reserved fields, sorted canonical names and checksum.

A cached index is not a sector number. The new internal service
resolves the index/name through the actual parser and publishes only
after the *complete* directory is checked. It never trusts a
caller-provided LBA, raw address or length.

```mermaid
flowchart TD
    A["Trusted validated header + mount lease"] --> B["Actual DIR parser"]
    B --> C["Name cache + metadata CRC per sector"]
    C --> D["Owner-bound DOS1a search token"]
    D --> E{"One cached entry matches?"}
    E -->|No| F["SCAN / END: no payload"]
    E -->|Yes| G["Re-read directory with actual parser"]
    G --> H["Exact name/index comparison + metadata CRC"]
    H --> I{"Entire directory valid?"}
    I -->|Yes| J["Commit internal name, size pair, extent"]
    I -->|No| K["Zero output; revoke mount and every token"]
```

## Lifecycle and isolation

- Trusted mount entry revokes all old tokens **before** rebuilding the
  cache, retains the monotonic high-water mark, snapshots the five
  validated header words, requires canonical bounded directory shape
  (1–16 sectors, 0–256 entries, data start = 1 + directory sectors)
  and uses the existing DIR parser/sector-submission logic.
- Mount publication happens only after the actual parser validates all
  declared sectors. A failed mount never enables handles. Header parsing
  and storage transport are upstream prerequisites in this isolated
  fixture, not reimplemented.
- Caller operations 1–3 are DOS1a OPEN/STEP/CLOSE; owner teardown and
  mount/unmount are trusted dispatcher entries. Untrusted op 4/5/6 are
  rejected. Before each ordinary operation on a mounted cache, the
  header/count and HAL-ready state are rechecked.
- SCAN/END/errors carry status only and read no directory sector.
  A matched STEP's index and packed name are **private** DOS1a
  output. They become the real LOOKUP query; the cache is not refreshed.
  The actual parser verifies every ordered name against its immutable
  snapshot including length and all padded words, and verifies the
  matched entry's exact index. The parser's original capture and
  publication of extent words are used.
- Public fixture result is held all-zero during outstanding sector
  requests. Name/size/metadata are copied before success status is
  written last. A new status-only call, including owner teardown or
  invalid request, cannot retain a previous raw lookup status 9.
  Mutating the request scratch after an asynchronous yield cannot
  retarget the in-flight query.
- Only serialized RESUME advances an outstanding scan. Other
  dispatcher attempts during a scan leave state unchanged; the
  trusted caller must drain the HAL before reusing the workspace.
  No app dispatcher or abort/rollback protocol is claimed yet.
- A failed sector read, changed header/name/metadata fingerprint,
  malformed entry, count or extent aborts and zeroes the response,
  revokes mount and all four tokens, zeros the visible name-cache count
  and invalidates raw metadata. Token high-water is preserved; a clean
  remount does not reuse old tokens.

## Metadata fingerprint and its limits

CRC-32 uses polynomial 04C11DB7h, initial FFFFFFFFh, MSB-first
16-bit words in address order, no final XOR. The optimized profile
fingerprints the five variable metadata words (entry offsets 10–14)
for all sixteen slots in each directory sector, including the zero
metadata of unused slots. Every remaining word is checked by the
actual parser (fixed markers/reserved/unused) or exact immutable
packed-name comparison. This avoids redundantly hashing names.

There are two 16-bit CRC words per sector, at most 32 retained
words, plus a five-word header snapshot. The nine-word name cache
layout stays unchanged. The full-sector fingerprint profile is
retained only as the comparison build.

An additive AtlasFS checksum alone cannot distinguish every changed
directory: an increment in one word and decrement in another can
preserve the sum. Fixtures demonstrate this for changed names and
metadata. The additional fingerprint also is **not cryptographic
authentication** and can have collisions. Exact name/index comparison
does not authenticate file contents. A trusted immutable-media lease,
HAL error handling, protected RAM and correct mount-change notification
remain mandatory for the eventual OS. No active external media changes
are authorized by this fixture; verified file data/padding and
streamed reads are a different layer.

## Test-only composition and layout

The generator excerpts the actual expanded DIR/LOOKUP source from
the existing boot builder, redirecting scheduler yields to the fixture
trampoline and wrapping the exact cache hooks. DOS1a uses an explicit
test relocation; both default isolated iterator assembly profiles
were verified byte-identical to their prior sources.

| Word range | Purpose (test-only) |
|---|---|
| 20..245 | Existing parser/sector request/header/lookup state; cache count 245 |
| 249 | Trusted fixture dispatcher: 1 mount, 2 call, 3 resume, 4 unmount, 5 owner teardown |
| 250, 260 | Mount/probe mode, ordered probe entry index |
| 263..267 | Trusted validated header snapshot |
| 280..290 | CRC working state and bounded pointers |
| 320..351 | 16 × 2 fingerprint words |
| 400..416 | Internal committed result: status, handle, index, length/8 packed words, LBA, sectors, low/high size, checksum |
| 1000..1088 | Relocated private DOS1a request, working/result and lifetime state |
| 1200..1327 | Four independent 32-word DOS1a records |
| 3840..4095 | Existing read-only incoming sector buffer |
| 6912..9215 | Existing validated name cache (256 × 9 words), read-only during probe |

These are fixture addresses only (some overlap real editor/app memory).
The actual eventual public API must return only the named status,
handle, name and size pair, not the physical extent, internal address
or private index. No new hardware MMIO or raw-write permission.

## Verification

```sh
python3 Tools/test_atlas_dos_metadata.py
python3 Tools/test_atlas_dos_metadata_rtl.py
python3 Tools/test_atlas_dos_find.py
python3 Tools/test_atlasfs_lookup_oracle.py
python3 Tools/test_atlasfs.py
```

Independent Hack oracle and actual CPU RTL use **364 calls**, **133
directory sectors** and identical 17-word expected results, including
separate owner-bound records (four-slot capacity from DOS1a regressions), interleaved
owners, wrong owner, untrusted administrative operations, repeated
END, empty file, 65,537-byte file, empty directory, the maximum 256
entries/16 sectors, late malformed sector and I/O failure, failed
remount, stale header, same-additive-sum rename and metadata changes,
corrupted cached identity, high-water preservation and revocation.
The testbench guards memory reads/writes, immutable cache/fingerprints,
directory-only LBA sequence and publication order. Independent CRC
reference verifies each populated table word. Two targeted gate
mutations (skip exact name comparison / skip CRC comparison) were
rejected by the same oracle. Additional instruction-level test verifies
in-flight non-reentrancy.

Actual optimized native CPU RTL retired **10,050,970 instructions**;
the instruction-level comparison used the same outputs and sectors
with 26,054,778 full-sector fingerprint instructions (61.4% fewer).
Fixture ROM: 2,608 vs 2,590 words; the default production ROM is
unchanged. Largest observed matched probe: 1,215,060 retired
instructions over 16 sectors; largest mount: 1,203,420. These are
instruction counts, not real elapsed time or physical storage speed.

## Further work before public release

Full revalidation on every matched entry is conservative and useful
for proving provenance, but costly for an interactive 256-entry
directory listing. The subsequent [DOS1c native bank snapshot candidate](atlas_dos_snapshot_native_v1.md) now demonstrates the alternative in actual CPU/bank RTL. The earlier proposed minimum was a mount-private, fixed-size metadata
snapshot in a separately reviewed protected data-bank window:
1,280 words for 256 × 5 metadata words, no change to the current
name-cache stride. Publish the entire snapshot only after validation;
invalidate handles before any replacement. Verify immutable-media
lease, bank protection, CPU/ROM overlay and local workspace budget
before selecting a real bank. Use this same parser as the authoritative
producer and retain revalidation for cases that require it. Measure
actual listing and file-opening costs before freezing the API.

Next public gates: trusted ATX3 owner/capability dispatch, verified
disjoint final ROM/RAM placement, read-only file handles with checked
byte counts and bounded buffers, application teardown/rollback and
actual full SDK testing. A writable transactional filesystem format
and recovery path are separate requirements; no in-place AtlasFS v1
writes.
