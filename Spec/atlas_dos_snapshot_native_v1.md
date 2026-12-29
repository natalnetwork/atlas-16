# AtlasDOS DOS1c — protected, lease-bound directory metadata snapshot

**Status:** source-only native candidate, exercised on the actual
synchronous Hack CPU, existing CPU bank bridge and existing bank
window with a delayed synthetic backend and read-only mock sector
HAL. Actual canonical directory parser and DOS1a owner iterator.
No public SYS number, released full ROM, raw media read/write,
physical bank allocation or board acceptance. The external-memory
offset and RAM range below are reviewed candidates, not an installed
physical memory map.

## From repeated directory scanning to a mount-private snapshot

DOS1b proved the identity of a matched name and byte size by
revalidating the whole canonical directory for each match. This is
too expensive for a file browser listing many files. DOS1c reuses
the same actual parser once at mount: after an active entry passes
marker, name, size, extent and order checks, the producer copies
its exact packed name and five metadata words to an external
record, writes the complete record, selects write protection and
reads it back exactly. After all declared sectors, the existing
actual parser still verifies the total extent and directory
checksum. Only then is the mount published and the independent
search token table enabled. A failed mount revokes every owner,
even when some staged records are already written.

```mermaid
flowchart TD
 H["Trusted validated header / immutable-media lease"] --> D["Actual directory parser"]
 D --> S["Staged record: exact name, metadata, CRC"]
 S --> W["Write selected private bank; WP readback"]
 W --> V{"Entire directory valid?"}
 V -->|No| F["Revoke mount / handles"]
 V -->|Yes| M["Publish mount and validated count"]
 M --> Q["DOS1a owner-bound match"]
 Q --> I["One exact indexed record; WP read"]
 I --> C{"Name, lease/index CRC, size bounds valid?"}
 C -->|No| F
 C -->|Yes| R["Commit internal result; status last"]
```

The existing DIR name cache remains nine words per entry, without
a size field or changed stride. A simpler metadata-only external
table requires 1,280 words (256 × 5). We deliberately use one
4,096-word candidate bank, with sixteen words per record. The
additional nine exact name words and two integrity words make a
cross-check independent of the local name cache and retain simple
index × 16 addressing. No second external bank or directory
sector reread is needed on a match.

| Word offset in record | Content |
|---:|---|
| 0..8 | Name length and eight exact packed name words |
| 9 | Canonical first LBA (zero for empty file) |
| 10 | Canonical sectors |
| 11,12 | Unsigned byte-size low/high |
| 13 | Existing AtlasFS file checksum |
| 14,15 | CRC-32 high/low |

Candidate bank 218 corresponds to external *word* offsets
0xDA000..0xDAFFF; it fits all 256 records. The CRC-32 is MSB-first
polynomial 04C11DB7h, initial FFFFFFFFh, no final XOR. It covers the
14 record words in order, followed by the four trusted retained
lease words and exact 16-bit index. At mount, every staged record
is additionally verified by exact write/readback comparison, not
just by its CRC. Existing file checksum is not a verified file-data
result; that comes from the actual bounded data-reader layer later.

## Trusted lease, bank ownership and publication

The fixture receives a separate 64-bit nonzero immutable-media
lease and a trusted valid flag. The grant belongs to the sector
provider and OS supervisor; no untrusted app supplies or renews
it. Snapshot the lease at mount, compare before continuing each
sector, at final mount publication, before ordinary operations,
before and after scoped bank accesses, and again before committing
a matched result. Owner teardown also invalidates all owners when
the lease was lost. New mount revokes all handles before refresh;
token high-water is retained. Raw sector-HAL gating and real
media-change notification are still independent requirements.
If a lease disappears during a read or a suspended parse, no
metadata result is published. Unmount is trusted; no file-sector
requests happen through this service.

Each matching STEP uses the actual DOS1a index/name. The record
address is derived from the exact selected index (0..255 and
strictly below the validated count). The read uses the existing
BANK_CTRL write-protect bit and reads only that sixteen-word
record. Compare all nine exact name words (including padding)
against the independent iterator result. Recompute CRC including
retained lease and index. Recalculate ceil(size/512), require
canonical zero metadata for empty file, reject out-of-volume
extent or invalid size-high, and publish internal raw metadata and
typed result only after complete validation (status last).
No public API exposes raw LBA, private index or arbitrary pointer.

The bank owner saves the old selector, marks an interrupted-access
flag, checks the selected value, and restores and verifies the
original selector before any return or asynchronous sector yield.
Writes occur only during trusted mount staging; all snapshot reads
are write-protected. A physical-adapter backend error stops the
CPU before retirement. The fixture proves no partially published
output and detects retained bank ownership after CPU-only restart,
restores the selector and revokes mount/handles before another
request. Real startup must establish clean ownership after
reset; real IRQ scheduling must serialize bank use.

**Limitations:** BANK_CTRL write protect qualifies only that CPU
window selection, not privileged raw DMA, HPS, monitor, or another
untrusted bus master. The ROM-resident app runtime must prevent raw
bank control, the kernel must reserve this bank exclusively and
invalidate mount before maintenance, and the media backend must
guarantee the immutable lease. CRC is not cryptographic
authentication or protection against a malicious privileged writer
who recomputes it. A trusted media lease must not be reused across
changes. Cached metadata does not verify the current contents of
a changed disk; file reading must independently check the live
lease, extents, bounds and data checksums. No in-place AtlasFS v1
writes are introduced.

## Candidate local RAM and instruction store review

The native fixture originally used low test addresses that overlap
editor work memory. The new explicitly relocated profile uses
candidate RAM 3200..3517 in the already reserved kernel area;
the actual parser's existing 20..245, sector buffer3840..4095
and name cache6912..9215 stay unchanged.

| Candidate RAM | Internal purpose |
|---|---|
| 3200..3207 | trusted fixture dispatch, mode, header snapshot |
| 3210..3229 | CRC, checked record pointers, scratch |
| 3230..3246 | internal 17-word staged/committed result |
| 3250..3298 | trusted lease, retained lease, record, selector ownership, CRC input |
| 3300..3388 | relocated independent DOS1a request/state/result/work |
| 3390..3517 | four 32-word owner search records |

This is **not** a production allocation. Exact current SDK32
(ROM digest bcb5dc82…e1954caa) and Runtime 0.39 native DIR
candidate (199b24b7…af5d0) were reproduced from pinned font and
actual source. Audit of the generated Runtime0.39 source reviewed
all fourteen numeric operands in the candidate range: scroll count,
assembler instruction values, decimal/renderer bounds, packed
shell response, graphics stride and run-table value; none is a
direct access to the candidate workspace. Two existing @218
operands refer to local shell-message RAM, not bank selection.
The explicit current reservations up to 3190 and from 3840 do
not overlap the proposed range. This review is not a proof of
every indirect dynamic write or future renderer allocation; those
must be tested in the final linked ROM.

The actual current instruction store supports four 8,192-word
pages beyond a 24,576-word common region. Runtime0.39 uses three
pages, common 23,621 words (955 free). A source-only fourth-page
capacity experiment places the relocated fixture at logical
PC 0x6000 on page 3 (3,171 words including a terminating guard,
5,021 free) and verifies the previously initialized 98,304-byte
three-page image prefix is byte-identical. No common call gate or
production entry is added; no operational image is emitted.
Real integration must add common D-preserving/selector-preserving
call and return gates for the existing parser and typed event
dispatcher, verify dynamic workspace bounds and actual trusted
ownership, serialize IRQ/foreground accesses, and test the full
linked guest before releasing any public ABI.

## Verification

```sh
python3 Tools/test_atlas_dos_snapshot.py
python3 Tools/test_atlas_dos_snapshot_rtl.py
python3 Tools/test_atlas_dos_snapshot_layout.py /path/to/FreeSans.ttf
```

The instruction oracle exercised both native placements with
identical 361 calls, 49 directory sectors, 13,861,066 retires,
14,377 protected bank reads and 9,744 staged writes. All 256
entries of the maximum directory are returned and checked with
no post-mount sector reads. Maximum matched instruction count
15,849. Exact actual synchronous CPU/bridge/window RTL using
the relocated candidate: 369 calls, 51 directory sectors,
13,903,655 retired instructions, 14,399 / 9,764 external
reads/writes; maximum matched call 15,849 instructions / 31,868
fixture clocks. All 16 expected words of each populated record,
name cache, selector, read/write boundaries, raw status and
status-last publication checked. Actual delayed backing injects
write and read response errors: CPU fail-stop, no output,
CPU-only recovery restores and revokes before any new access.
No physical DDR timing or throughput conclusion follows.

Cases include empty volume, maximum count, 65,537-byte file,
independent owners/masks, invalid administration and owner,
stale token, failed late remount, lease invalidation during
sector wait and actual bank response, stale old-lease record,
corrupt cache name, deliberately mismatched CRC, independent
valid-CRC out-of-range extent, and writeback corruption.
Five targeted mutations bypassing exact name, CRC, late lease,
extent bound and readback each rejected against the oracle.
Both DOS1b default assembly profiles remain byte-identical.

The identical 24-entry directory listing compared DOS1b with the
new snapshot: 3,621,409 versus 370,983 retired instructions for
matches (89.76% fewer); including mount/open, 3,770,231 versus
749,465 (80.12% fewer). Directory sector requests fall from 50
to 2. This is measured in the independent native instruction
oracle, not a physical DDR/SD latency or elapsed-time claim.

Next: actual shared parser hooks and typed dispatcher in the
reviewed overlay/RAM candidate, protected external bank ownership
and trusted immutable-media lease provider. Then separate
read-only file-open/read/close state, verified data checksum and
bounded app buffers, app termination/event rollback, and full
SDK/browser/RTL regression. Transactional persistent writing,
ROM widget APIs and actual FPGA acceptance remain open.


DOS1d1 now links the staging producer to the real SDK32 common
parser through a protected fixed return gate. See
[the integrated source-only candidate](atlas_dos_snapshot_integration_v1.md).
The owner iterator and record-consumption dispatcher still need
binding; no actual trusted lease or physical bank ownership is implied.
