# DOS1d2: owner-bound internal directory iterator on the linked snapshot

**Status:** source-only, offline four-page candidate. There is deliberately
no public SYS dispatch, application-visible raw extent, verified file-data
read, actual immutable-media provider, physical allocation or FPGA release.

DOS1d2 extends [DOS1d1](atlas_dos_snapshot_integration_v1.md) without
changing its default three-page or previous opt-in image. The exact
SDK32/Runtime0.39 common directory parser owns validation and staging.
Only after all entries, totals, exact stage count, checksum, captured
header and lease are checked does the private iterator publish its
mounted flag/count. The existing public shell does not call QUERY.
A fixture supervisor can enter the new fixed common QUERY entry; the
same checked D-preserving page3 gate returns to a fixed private stop,
not a caller-supplied PC. Existing parser and gate failure invalidate
the metadata stage, all handles and result words, not the high-water
token counter. No new physical address or syscall number is assigned.

## Private ABI for the source-only fixture

The trusted test supervisor supplies a 25-word request at candidate
RAM3300..3324. The owner value is an opaque supervisor identity;
a future app must not be able to assert its own owner or teardown
another owner. Query operation 4 is **trusted** owner teardown only.

| Operation | Inputs | Successful output |
|---|---|---|
| 1 OPEN | owner, mask length, up to 20 ASCII mask words | new nonreused token |
| 2 STEP | same owner, token | one matched index, name and checked metadata; SCAN if this index is not a match |
| 3 CLOSE | same owner, token | status only; invalidates token |
| 4 OWNER_END | trusted owner | status only; invalidates this owner's slots |

There is no query-supplied mount/unmount. Operations 5 and 6
are rejected at this internal dispatcher. Mount or refresh is owned
by the actual parser. Stage 0 (unavailable) and 1 (building) give
NO_MOUNT, never partial results. A query during parser yield in stage
1 cannot revoke the active staging operation; handles are unavailable
until the parser commits. On valid stage2 the dispatcher checks:
mounted=1, count bounded 0..256, exact common cache count and header count,
the retained exact five header words, HAL state and nonzero retained
64-bit lease equality before and after the iterator. It repeats
these checks before the final status commit. Missing or changed lease,
record, name, CRC, size/extent or invalid private state yields
CORRUPT, invalidating every handle, private stage and result. This is
a fixture-bounded protocol, not an atomic physical lease mechanism.

The same DOS1a four slots, monotonic 16-bit high-water tokens and
pattern matcher are reused. OPEN validates the bounded mask, then
allocates a free slot; generation 65535 is never wrapped/reused.
STEP checks the stored cursor nonnegative and not greater than
the validated count, and rechecks the normalized saved mask
terminates in its 21-word field with only permitted characters before
indirect decoding/matching. Wrong owner, wrong token, exhausted/full
state and invalid operation produce status only. A successful STEP
reads exactly 16 words from the selected protected bank218 record;
SCAN and END do not read external metadata or directory sectors.
CRC-32 binds all 14 canonical words, retained lease and index; exact
packed name is compared with the independently produced name cache
result, and extent/size is rechecked against header bounds. The
existing file checksum is metadata only; it is not proof bytes have
been read or verified. The private actor cannot write bank218 during
query or touch the legacy parser/cache/sector buffers.

| Result word offset (candidate RAM3230..3246) | Meaning |
|---:|---|
| 0 | Status published last; zero while pending |
| 1 | New token only on OPEN |
| 2 | Matched directory index only on matching STEP |
| 3..11 | Exact nine-word packed name only on matching STEP |
| 12..16 | LBA, sector count, byte length low/high, file checksum only on matching STEP |

Statuses 1 OK, 2 END, 3 SCAN, 4 BAD_MASK, 5 BAD_HANDLE, 6 NO_MOUNT,
7 FULL, 8 EXHAUSTED, 9 BAD_REQUEST, 10 CORRUPT. All result words
are cleared on entry/revocation; nonmatching/status-only calls never
leak an old name or extent. The reader writes only private result and
working words. It never writes raw parser RAM44 or RAM110..114.
A failed bus operation holds the CPU fail-stop rather than returning a
partial status. A real immutable-media provider and independent
reset/owner proof are still needed before an application-visible
interface can offer the same guarantees.

## Allocation, reset, and compatibility

The source-only candidate reuses all of DOS1c/d1's reserved working
words, slots, bank218 and common-gate scratch. Header snapshot is
RAM3203..3207, result RAM3230..3246, request RAM3300..3324, high-water
RAM3340, mounted/count RAM3341..3342, four slots RAM3390..3517.
No new physical allocation; direct bounds reviewed previously,
candidate tests assert actual read/write bounds in the reader.
Cold boot disarms lease, stage and slots and zeros high-water;
ordinary remount/lookup/header/corruption clears all tokens but
retains high-water. A production reset/session boundary must ensure
no previous caller survives a reused cold token. Global indirect
kernel RAM, DMA/HPS/monitor ownership and cold lifetime are not proven.

Common ROM 24,151 / 24,576 words, 425 free; fourth page 2,800 / 8,192
words. Candidate ROM SHA256
`bef3c7c2d58c91a097eeac286161dc7a3dc0a506d7d521ef84102547b51032cf`.
The previous DOS1d1 ROM digest remains exact, existing SDK32 and
Runtime0.39 distribution unchanged. No operational candidate released.

## Verification

- Exact native linked instruction oracle: 20 cases, 437 internal
  queries, 58 directory mount/lookup sectors, 10,453,396 instructions;
  5,920 stage writes, 4,432 protected query reads. Full 256/empty
  directories, four starting instruction pages, owner interleaving,
  OPEN/SCAN/STEP/END/CLOSE/teardown, invalid masks/op/owner, full
  slots and token exhaustion, remount/header/legacy lookup revocation,
  query during suspended mount, header/lease/count/name/CRC/extent
  corruption, stored cursor and mask bounds, lost lease during
  readback or immediately before status. All eight targeted mutations
  rejected (name, CRC, late commit, cursor, saved mask, header revoke,
  stale output, status-last).
- Same linked actual parser on identical 24 names: ordinary unarmed
  legacy lookups require 1,011,936 instructions vs protected internal
  OPEN/STEP/END 385,642 (61.89% fewer); including one mount,
  1,053,087 vs 769,121 (26.97% fewer). Directory requests 50 vs 2.
  This differs from earlier DOS1b stronger per-sector validation
  benchmark; no elapsed-time or physical DDR/SD performance claim.
- Actual synchronous CPU, transactional instruction-overlay loader and
  delayed real bank adapter/window: 11 parser + 19 reader cases,
  420 queries and 82 directory sectors; 12,126,502 retires and
  30,261,176 RTL checks, 7,152 staged writes, 11,887 total bank reads
  (4,742 query reads), 450 actual timer IRQ entry/returns. Full and
  empty media; owner/token/error/late-lease paths; missing fourth page
  fail-stop. A delayed backend read error stops the held CPU before
  any partial status and cold recovery invalidates stage, lease and
  handles. Per-query checks require exact previous selectors, D,
  bounded reads, immutable legacy buffers, zero query bank writes,
  status-last and exact private results. Quiescent parser/QUERY PC
  and initial banks are fixture placements, not production load,
  physical DDR/SD/HPS/timing or board acceptance.
- Unarmed exact temporary SDK32 native Node guest: 27 commands on
  84/256 files, 27,993,633 functional cycles, DIR/MORE, three previous
  ATX2 demos and mode switching; earlier BASIC/editor 25,740,054 and
  Writer 42,377,070 cycles, underlying disk/name cache/font unchanged.
  Candidate guard observed no private lease, stage, token or result
  arming. Actual offline Chromium headless-shell auto boot/mount,
  same directory queries, prior ATX2, MODE, guest editor, native
  Hello World and graphical counter, no external requests/page errors.
  SDK32 kit unchanged and private fixture removed.
- Previous D1 exact source/layout, prior isolated DOS1c both layouts
  (361 calls), DOS1b (364), DOS1a (1,845), 34 independent lookup
  fixtures, 10 AtlasFS tests and selector-return guard all pass. Previous D1
  real RTL fixture default rerun: 2,616,779 checks, 11 actual IRQs.

## Next gate

Do not expose private query words as an application ABI. Bind actual
trusted owner and immutable-medium lifetime to the internal service;
prove globally bounded allocations and termination/reset authority.
Then implement bounded read-only file handles, exact block/byte-size
and verified file-data checksums through actual HAL, including
cross-sector and empty data, no stale result, followed by transaction-
safe writing. The shared ROM GUI libraries and C compiler continue
as separate workstreams, with real M10 board acceptance open.
