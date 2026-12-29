# AtlasDOS: independent directory-search kernel (DOS1a)

**Status:** isolated native Hack routine, independently checked against the
unchanged shell semantics and actual CPU RTL. Not yet linked into AtlasOS,
not a public SYS service or a BASIC keyword. No new ROM image, physical
address assignment, storage access, writing or FPGA qualification.

GEMDOS historically provided a directory search iterator (fsfirst/fsnext).
AtlasDOS adopts the useful concept, with independent per-application state
rather than the original 68000 DTA/ABI. This first layer returns **names and
directory indices only**: the existing validated name cache stores nine
words per entry, not file sizes. The separate [DOS1b metadata candidate](atlas_dos_metadata_native_v1.md) now checks the size word pair and extent in a co-resident parser fixture; the public OS binding remains open. The index is private to the kernel,
not a user-supplied sector or persistent file identifier.

## Semantics

- OPEN takes an explicit 1–20-character ASCII mask. Same mask grammar and
  matching as the [existing DIR mask shell](atlas_dir_glob_v1.md), including
  case folding, * and ?, and the extensionless trailing .* exception.
  A valid mask with no match still obtains a handle.
- Four concurrent iterator slots, global monotonically increasing 16-bit
  tokens 1..65535. Zero is never valid. No wrap or recycling on close,
  remount or app termination; exhausted tokens leave OPEN blocked until
  a cold system boot with no surviving clients. Per-token owner verified.
  The owner identity is assigned by the trusted future app dispatcher,
  not accepted as a caller-chosen application argument.
- STEP inspects at most one cached name and advances exactly once.
  A matching entry returns OK and the packed canonical name.
  A nonmatch returns SCAN (internal cooperative continuation), no result.
  END means exhaustion, idempotent until CLOSE. A future public
  FIND_NEXT internally continues SCAN across scheduler steps and yields
  OK/END; no unbounded single event execution.
- CLOSE releases only the exact owner/token. Owner termination invalidates
  all the owner's handles; other owners unaffected. A new fully validated
  mount or unmount invalidates all handles, retaining the high-water mark.
  Before refreshing or invalidating the shared name cache, the future
  dispatcher must unmount/revoke; do not retain handles over cache
  replacement even if the sector source is nominally unchanged.
- Requests cannot specify arbitrary cache or result pointers. Directory
  data is consumed only from the fixed trusted validated snapshot. Existing
  parser validation is a precondition. Invalid count/entry length fail
  closed and revoke the mount; the optimized decoder also checks the high
  byte's non-ASCII sign bit. This is not a replacement for validation of
  a raw AtlasFS image. No device I/O, no disk mutations, no shell DIR
  mask, pagination cursor or bitmap writes.
- On failure/SCAN/END, all response data except status is zero.
  Failed OPEN/STEP/CLOSE cannot disclose another owner's record or advance
  its cursor. No new guest-accessible SYS number until native dispatcher,
  memory/ROM budget and app capability rules are verified.

## Test-only kernel placement

No production allocation is made by these addresses; the generator
will need relocation before linking.

| Word range | Meaning |
|---|---|
| 32..56 | Request: op, trusted owner, handle, trusted count, mask length, up to 20 ASCII words |
| 59..70 | Status, newly opened handle (OPEN only), match index, length and eight packed name words |
| 72..74 | Retained high-water token, mounted flag, verified entry count |
| 75..120 | Private working pointers, character scratch and decoded name/mask (never shared with shell) |
| 256..383 | Four 32-word records: token, owner, cursor, 21-word NUL-terminated mask and unused padding |
| 6912..9215 | Existing validated name cache (256 × 9 words, read-only) |

Request op 1 OPEN, 2 STEP, 3 CLOSE; 4 trusted owner-termination, 5
trusted mount publication (count 0..256 only), 6 trusted unmount.
The isolated entry/return trampoline is not the eventual guest ABI.
Only the privileged OS dispatcher may invoke 4..6. It must also serialize
calls and hand off from a verified mount and no active parser. An
untrusted app may not access low RAM nor pass arbitrary owner/count.

| Private status | Meaning |
|---:|---|
| 1 | OK |
| 2 | END |
| 3 | SCAN, private continuation |
| 4 | BAD_MASK |
| 5 | BAD_HANDLE |
| 6 | NO_MOUNT |
| 7 | FULL |
| 8 | EXHAUSTED |
| 9 | BAD_REQUEST |
| 10 | CORRUPT (mount revoked) |

No claim that these are final public API return numbers.

## Performance experiment

The native matcher predicate is the previously proven shell logic,
relocated to independent scratch. Within the new kernel, the high byte of
a packed ASCII word was initially extracted by repeated subtraction.
The optimized version directly tests the seven high-byte bit masks and
adds their respective weights; at most seven fixed bit tests instead
of a character-dependent loop. No new ALU instruction required.

Both versions ran the **same 1,845 calls** on actual CPU RTL, with
identical independently specified response words and immutable cache:
6,529,286 vs 1,752,222 retired instructions (73.16% fewer; about 3.73×
instruction-count speedup); ROM 673 vs 731 words (+58). This measurement
is for the isolated iterator workload, not whole OS or FPGA elapsed time.
Build option `fast_decode=False` is comparison only.

```sh
python3 Tools/test_atlas_dos_find.py
python3 Tools/test_atlas_dos_find_rtl.py --baseline
python3 Tools/test_atlas_dos_find_rtl.py
```

Actual native parser-produced cache and rejected corrupt directory paths
also exercised in the instruction-level fixture; synthetic cache vectors
cover full 256 entries, interleaved owners, independent masks, capacity,
token wrap exhaustion, mount and owner revocation, invalid masks,
empty and repeated END. Hardware fixture rejects any unintended reads/
writes outside private placement or read-only cache.

Next: bind the verified isolated DOS1b lifecycle/metadata path to the
actual banked guest ROM, allocate disjoint private state,
define versioned request/return slots and capability/handle policy
for ATX3, test app termination and aborted events. File open/read/close
and byte-size discovery must precede public file-service release;
native writable AtlasFS revision and transactional recovery separate.
