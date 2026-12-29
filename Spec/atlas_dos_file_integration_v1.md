# DOS1d3b — checked metadata-to-file handoff in linked AtlasOS

**Source-only fixture candidate.** Derived from the exact SDK32/0.39
DOS1d2 four-page image and isolated DOS1d3a complete-file stage. No
normal shell or public SYS/app dispatch reaches the new FILE gate.
No new physical allocation, boot image or real immutable-media provider.

## One-use match ticket

A successful matching STEP has already located the correct directory
index and verified the protected name, CRC, exact header and lease,
size and extent. DOS1d3b adds a four-word private ticket:

| Candidate word | Meaning |
|---:|---|
| 3574 | trusted iterator owner |
| 3575 | actual iterator token |
| 3576 | exact matched directory index |
| 3577 | valid (set only after successful checked match) |

Each new QUERY invalidates this ticket before inspecting its request;
no-match, error, OPEN, CLOSE or owner teardown do not issue one.
A normal header, lookup, remount, parser failure or cold boot revokes
ticket and file slot. A FILE OPEN while idle requires the existing
ticket and exact owner/token. A wrong or stale ticket cannot expose
data or initiate sector I/O; any idle OPEN attempt consumes the ticket.
The common gate uses a new fixed event/return (no request-supplied PC).

The file request contains only operation, trusted owner identity,
token and word index at RAM3530..3533. OPEN's token is the iterator
token; FETCH/CLOSE use the independently generated file token.
RESUME is a supervisor operation, not an app authorization.

Before opening, the file gate clears its internal metadata fields
RAM3534..3539, checks the ticket, exact still-current query result
status/index/name, retained header/lease and idle HAL, then invokes
the **same protected DOS1d2 record reader again**. After CRC, extent
and exact name validation, a fixed FILE continuation checks that
owner/token/op remain unchanged and that all five freshly verified
metadata words equal the previous match. Only these words are copied
into the private file ingress and its internal ARM flag set.
Fixture values at these fields are never trusted for OPEN.
No raw extent can be supplied through the FILE request.

An already verified file slot rejects another OPEN as busy. A later
query may issue another ticket, but it does not replace the live file.
Closing the slot or ending its trusted owner revokes the file handle;
unrelated owner teardown leaves it intact. Tokens are retained
monotonically until cold boot resets the fixture lifetime.

## Cooperative shared sector HAL

The actual linked SDK's `SECTOR_STEP` runs the existing indexed
storage HAL. The file stage yields after posting a read and resumes
only when that command, phase and status are drained. While file
state=1, a normal `FS_STEP` defers legacy commands at the existing
console continuation without changing the queued command or status.
New directory queries return status 11 BUSY (fixture only); competing
file operations yield with no file output. A legacy command queued
during the pending read causes the file to revoke after drain; the
queued command is preserved. Direct forced parser entry or a stale
bank-busy gate fail-stops rather than abandoning an in-flight HAL
request. There is deliberately **no general concurrent scheduler**
or application access here. The test supervisor services HAL and
calls trusted RESUME at the fixed continuation.

The data page is the actual DOS1d3a stage/word-fetch code with its
test-only HAL/terminal loops removed. It uses the SDK's existing HAL;
all page returns/yields go through the checked common FILE gate.
The header/lease/count/state and pending legacy command are checked
again at every readiness checkpoint. After full bounded read,
padding, sum16 and protected bank219 readback, the file result
RAM3540..3544 publishes status last; FETCH enforces owner, file
token, 2*word_index < byte size and exact odd final byte count.
Directory and file outputs are separate. Corruption invalidates
the mount/ticket/file; device failure revokes only the file slot
after drain. An actual bank response error fail-stops before file
result publication. Cold bootstrap disarms file and ticket, but
real reset/recovery across outstanding HPS operations is not proven.

## Resource boundaries and compatibility

Candidate common ROM 24,310 / 24,576 words (266 free), fourth
page 6,314 / 8,192. Image SHA256:
`ec30d866a11a5d1701853f52e3fca1eb39f3ba1f8c1057df3dba1cfea7109f1e`.
Previous DOS1d2 digest unchanged. Data-bank selectors restored at each
yield/return; common D restored. Candidate RAM3530..3577 and
external bank219 for file, prior metadata bank218 and RAM3200..3526.
Actual CPU reads/writes bounded by the fixture. The shared HAL
and its RAM3840..4095 are exclusive while the file read is pending;
legacy raw status/metadata and file buffer survive normal operations.
No candidate allocation or global indirect access/DMA/monitor/HPS
privilege claim. The immutable lease and trusted owner are still
fixture assertions. AtlasFS v1 sum16 is not cryptographic integrity.

## Verification

- `PYTHONPATH=Software/tools:Tools python Tools/test_atlas_dos_file_integration.py FONT`:
  actual linked instructions, full directory parser, protected
  bank re-read and actual native storage HAL against independent
  MMIO fixture; all sizes/odd/large, wrong owner/token, stale ticket,
  exact metadata mutation, re-open/closed token, teardown,
  corrupted record/header/lease, shared HAL busy/queued legacy
  command, late commit, error/timeout, direct gate fail-stop and
  cold disarm. Seven targeted authorization mutations rejected.
- `Tools/test_atlas_dos_file_integration_rtl.py`: actual
  synchronous IRQ-capable CPU and transactional overlay load,
  delayed bank adapter/window, real sector MMIO/transport port.
  Directory sectors fixture-supplied as before; file sectors
  driven through tokenized HPS register port, including transport
  partial completion/device error/timeouts. Native SECTOR_STEP,
  deferred FS_STEP, exact WP readback, owner teardown, IRQ return,
  selector restoration and fail-stop checked. No physical device or
  production HPS driver.
- `Software/simulator/test_dos1d_snapshot_browser.py SDK32.zip FONT --file-reader`
  and with `--chromium`: exact old SDK workflows with no supplied
  lease. Guards reject nonzero private file/ticket/lease/bank
  activity. Original SDK distribution unchanged; no release.

Next: actual trusted immutable media/session and owner authority,
cooperative global scheduler (including exact file/legacy/IRQ
handoff), global protected RAM/bank and reset contracts, then
typed public file handle interface and persistent transactions.
A verified internal fixture does not yet grant an application
access to these private words or imply hardware acceptance.
