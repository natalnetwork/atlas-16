# DOS2az — native frozen-document serialization candidate

The existing host-only `atlas_document_capture` reference accepts bounded
copies of an already immutable document. The actual native Writer 0.1
stores one ASCII character per VM heap word, length in local 0, caret in
local 1; the two committed app-state banks are swapped on successful
YIELD. An FWR byte stream must preserve one complete document version,
not collect arbitrary chunks from successive edits.

## Isolated native code contract and outstanding boundaries

`Software/os/native_document_snapshot_candidate.asm` is an isolated
assembled Hack routine, **not linked to the active DOS2aa ROM or current
AFSM Quartus candidate**. No new physical address or guest SYS is
assigned. It uses the actual ATX3 local work layout (length 256, caret
257, byte-valued characters 320..1343) and existing owner, mode and state
control words. The fixture supplies a *trusted* freeze marker 3732 and
nonzero 32-bit version 3733..3734, neither of which is currently an
admitted runtime provider. A future serialized native caller must own
that marker and monotonically issue versions without reuse or wrap,
bind the copied local work state to the actual committed state bank,
serialize edits/teardown/DMA, and provide exact verified app identity.
A filename or GUI presentation does not prove executable identity.

The fixture's snapshot storage uses 5500..6011 (512 words): the
existing foreground staging range, **not a production reservation**.
It is outside the present file request/response/payload ranges and
static desktop scene span, but global phase/indirect access proof is
required before allocation; the former loader/monitor/BASIC staging
must not coexist. Metadata 3738..3744 is marker, length, owner,
version low/high, mode, state bank; 3745..3752 private scratch.

- A nonzero existing marker denies replacement, leaves the entire
  earlier snapshot/metadata intact and returns busy indication 3752=2.
  The marker alone grants neither read nor write permission.
- Otherwise invalidate metadata and zero the entire destination, then
  check the source freeze, nonzero version, current/authorized
  owner/high-water match, current/authorized mode, valid bank, loaded
  app, successful event and key-wait phase. No raw guest pointer.
- Validate length 0..1024, caret 0..length. Accept only LF or printable
  ASCII 32..126, without trimming or converting LF. Pack two characters
  per little-endian word. Odd last-byte padding and all unused words
  are zero. No partial data is published by a marker.
- Recheck freeze, both version words, owner and high-water, authorized
  mode, bank, app and event/phase, and length after the final byte.
  A detected change or malformed byte clears the entire snapshot and
  metadata. Publish marker 1 only after complete successful copy and
  checks. The immutable copy stays independent of later source edits.
- Physical/source confidentiality depends on an independently enforced
  exclusive source and destination; passing the final comparisons alone
  cannot detect a malicious version ABA or unreported writes. The
  actual native scheduler freeze, ownership revocation/scrub, exact
  source-bank restore, protected consumption by authenticated HPS
  capture and FWR receipt binding are the next tasks. This routine
  neither saves a file nor creates a grant or file transaction.

## Verification and cost

`python Tools/test_atlas_native_document_snapshot.py --verilator PATH`
executes all 84 cases in the actual synchronous-fetch Hack CPU RTL,
including 0/1/odd/even/full 1024-character documents, invalid bounds,
36 invalid-byte locations, mid-copy owner/mode/bank/source-version/
freeze/length/phase loss, busy snapshot retention and two actual Writer
reference bytecode edit sequences (TEXT and GUI; these states are supplied
as test fixtures, not a fully integrated native Writer run). Every one of
43,008 packed words is independently compared, including zero padding,
source mutation after snapshot and bounded addresses. 3,911,272 simulated
CPU cycles, 1,955,636 retires; 427,013 guarded data reads, 280,810 writes.
Five independently compiled mutations (skip current version, owner,
source bank, busy protection, or alter odd padding) fail executable RTL
assertions. Existing host capture/FWR reference: 16,450 checks pass.

Register-only doubling of the validated high byte reduced the maximum
full-document path by 2,048 retires versus memory-backed doubling, on
the identical 77-case earlier fixture set. Added busy protection costs
four guest instructions on normal entry. Final isolated code 414 words,
maximum success 54,417 retires (108,834 cycles on two-cycle CPU; about
2.177 ms at 50 MHz assuming zero waits, **not physical elapsed time**).
No added instructions on the existing ROM profile or new FPGA logic.
