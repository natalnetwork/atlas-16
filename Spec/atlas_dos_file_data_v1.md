# DOS1d3a — checked complete-file staging through the actual sector HAL

**Status:** isolated source-only native code, no public SYS, no linked
application or new boot ROM. Builds on the DOS1d2 metadata contract
but does **not** yet bind that dispatcher's checked record or owner
authority to this service. A fixture supervisor must supply a trusted
owner, exact checked metadata and immutable-media lease, and exclusive
ownership of sector HAL RAM27..42, its sector buffer and candidate
data bank219. This is not a physical allocation or a security boundary
against other bus masters. No media-write operation is requested.

## Bounded contract

One file slot, at most 4096 payload bytes. Zero-length files have no
extent and checksum zero. Nonempty files require exactly ceil(size/512)
sectors, first LBA at or beyond the validated data start and end at or
before total sectors; only the existing low 15-bit volume range is
supported. Large requests fail before touching the HAL or data bank.

The candidate request is fixture RAM3530..3539:

| Offset | Meaning |
|---:|---|
| 0 | 1 OPEN, 2 RESUME (trusted scheduler), 3 FETCH, 4 CLOSE |
| 1 | trusted owner identity, nonzero |
| 2 | file token for FETCH/CLOSE |
| 3 | zero-based word index for FETCH |
| 4..8 | validated first LBA, sector count, byte length low/high, sum16 |
| 9 | supervisor authority (1) |

OPEN snapshots owner, exact five metadata words (after rejecting
nonzero size-high), header RAM45..49 and 64-bit nonzero lease
RAM3250..3254. It does not allocate a public token until the **entire**
file passes the data checks. This single slot rejects a second OPEN
while already verified; calls other than trusted RESUME during a
pending OPEN yield without publishing. At a drained HAL boundary
the service rechecks authority, exact retained header and lease,
and the submitted LBA fields. While command/phase/status are active
it yields, even if a lease is lost, rather than abandon outstanding
transport ownership. The supervisor must continue servicing the
HAL and then revoke; correct cancellation across a real reset is
not implemented by this isolated component.

Every sector request uses existing HAL words 27..30 and unchanged
`Software/os/storage.asm` with a fixed return continuation. The existing
HAL checks device ownership, arms a READ, collects 256 indexed words
and ACKs on completion; timeouts/cancellation use its existing path.
The stage derives the actual `FILE_WORD` payload, odd byte, zero padding
and sum16 checks from `Software/os/fs_file_read.asm` at build time.
The destination is relocated to candidate bank219, not the legacy
file buffer. After writing each complete sector, select write-protect,
read back all 256 words and compare against the owned HAL buffer.
Restore the previous data-bank selector and revalidate the lease
before submitting the next sector. A mismatch, lost lease, invalid
metadata or transport failure revokes the private slot; partially
written bank data is not an output. A bank-response fault holds the
CPU with no success publication.

The actual AtlasFS v1 sum16 is an integrity check, **not** collision-
resistant or cryptographic. The fixture additionally checks exact
protected-bank readback and relies on immutable media and exclusive
bank access; neither an attacker who can rewrite a valid file and
checksum nor later arbitrary physical writes are detected by sum16.
The service never claims to authenticate file contents.

## Result and fetch

| Word RAM3540..3544 | Meaning |
|---|---|
| 3540 | Status, cleared on entry, published last |
| 3541 | Newly allocated token or validated token on FETCH |
| 3542 | exact payload byte length |
| 3543 | requested little-endian word only on FETCH |
| 3544 | 1 or 2 valid bytes only on FETCH |

Status 1 OK, 5 BAD_HANDLE, 9 BAD_REQUEST, 10 CORRUPT, 11 BUSY,
12 LARGE, 13 IO, 14 EXHAUSTED; 0 pending. Successful CLOSE is
status-only. All errors are status-only. The lease is checked before
and after bank selection/read, and once more immediately before
status publication. This remains a fixture contract, not an atomic
physical lease. Word indices are unsigned 0..2047 with
2*index < byte length. The final odd word returns only one valid
byte and checks the high byte is zero again. Empty files have no
readable word. Wrong owner, wrong token, past end and closed token
cannot expose bytes; no wrap/reuse of the high-water token in a
running session. A future trusted cold-reset owner/session proof
must prevent previous callers from surviving a reset.

Candidate RAM3545..3573 contains retained file slot and work words,
with saved selector 3561, busy 3562, lease 3565..3568, exact header
3569..3573. No new actual allocation. The payload bank is 219,
0..2047 used at most; untouched offsets cannot be fetched even
after opening a shorter file. Stage is only protected while
selected with the bank write-protect bit; actual global protection
requires independent DMA/HPS/monitor privilege and ownership proof.
RAM44, 110..114, 131 and 4096..6143 (legacy file data) are not
written. HAL buffer RAM3840..4095 and HAL control words are shared
under **fixture-exclusive** ownership, not concurrent filesystem use.
No production scheduler, directory handle or raw data pointer exists.

## Reproducible checks

- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_dos_file_data.py`
  executes actual assembled staged reader + actual native sector HAL
  with independently modeled device registers. Sizes 0, 1, 2,
  odd/even sector edges, maximum 4096, larger and size-high; exact
  block/byte bounds, readback failures, bad padding, payload checksum,
  wrong owner/token, stale/shorter reopen, late lease and header changes,
  HAL device failure/timeout, no partial data, exhaustion.
- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_dos_file_data_rtl.py --iverilog-root ...`
  actual synchronous CPU, ROM, bank bridge/window, sector MMIO and
  sector transport. The host fixture drives the actual tokenized
  port, not RAM buffer injection. Delayed bank response/errors,
  sector transport partial/error/cancel, status-last, exact bytes and
  no legacy metadata/file buffer writes are checked. Host sectors
  and external memory remain offline fixtures. CPU entry PC is
  placed only at quiescent continuation boundaries. No FPGA timing,
  physical DDR/SD/HPS, linked overlay or production immutable lease
  evidence.
- Previous DOS1d2 linked snapshot reader and original file-reader
  tests remain independent regressions.

Next: bind this bounded service to actual checked DOS1d2 record
and owner through the fixed common/page3 gate. Explicitly serialize
HAL ownership, handoff across cooperative yields, reset/revocation
and dynamic RAM/DDR privilege before public application API. Then
larger files need immutable multiple-pass verification or protected
staging with safe length bounds; writing requires a separately
specified transaction-safe format, not a modification of this
read-only reader.
