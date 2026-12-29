# DOS1d1: native directory parser staging through a checked ROM return gate

**Status:** source-only, opt-in four-page offline candidate. No released
OS image, public SYS dispatch, physical RAM/ROM allocation, board access,
real immutable-media lease or actual storage writes.

## Contract

The exact SDK32/Runtime 0.39 source remains the default. The separate
`atlas_dos_snapshot_integration.build` transformation adds six fixed hooks
to the existing common directory parser and an opt-in fourth ROM page.
No canonical directory checks are replaced; the current nine-word name
cache, raw status codes, normal file lookup and public shell commands remain.

| Hook / event | Candidate action | Existing parser effect |
|---|---|---|
| FS_HEADER_BEGIN | revoke private stage immediately | existing header request |
| DIR_INIT, after cache initialization | revoke; optional fixture lease capture if not lookup | original directory scan |
| after validated entry increment | if building, validate same lease/index, write/verify one exact metadata record | decrement remaining entries |
| after final sum, extent and cache-count validation | if building, check exact staged count and lease; private READY | original status 8 or lookup result |
| DIR_FAIL | revoke | original error code, invalidate normal cache/header |
| LOOKUP_BEGIN | revoke before revalidation | existing full directory lookup |

The linked candidate uses the previously verified DOS1c 16-word record
construction, CRC-32 and bank-window write-protected readback. The
private state is 0 (unavailable), 1 (staging) or 2 (complete); the
private count is zero on revocation. A failed stage or missing/changed
lease disables the candidate, but cannot change the legacy parser status
or turn a parser error into a successful mount. A failed bank bus
operation or an inconsistent selector is fail-stop, not an ordinary
successful legacy return. The stage is never read by any app; readiness
is only a test assertion and is not an immutable real-world authority.

The common call/return gate is not a general indirect call. Each fixed
hook saves D, checks existing gate and bank-operation BUSY, captures the
current instruction page (0..3), records a fixed event ID and enters the
existing checked far-gate to page3. The fourth-page entry also validates
BUSY and exact page. When the routine finishes, a common gate validates
the saved page/event, restores the exact page and reads it back before
dispatching to the fixed corresponding continuation (not a caller-
provided address). It restores D and clears event, page and D scratch.
A is clobbered, as for the original direct branch. Common fault paths
invalidate the private state/count and stop. A data-bank selector
mismatch in a capture traps instead of returning with foreign ownership.
The actual ISR is common and does not change either selector or scratch;
its IRQ entry/return restores A, D and continuation.

The common region is 23,908 / 24,576 words (668 free), page3 contains 549
words including guard. The original source candidate's three-page
ROM digest is exactly unchanged when the opt-in parameters are absent.
The candidate physical byte digest is
`8d6428ae7f3a23a86bbc743aac2519a1ac3d89bcf99a9ee785dbd6583a9ab880`
(no released artifact).

## Candidate allocation and trust boundary

The previous proposed bank218 and relocated DOS1c work area remain
unchanged. Six additional local words 3521..3526 are a source-only
candidate, checked for direct literal collisions in the generated
SDK source: 3521 state, 3522 staged count, 3523 saved D, 3524 saved
instruction page, 3525 fixed event, 3526 gate BUSY. They lie inside
the proposed kernel reservation below the 3840 sector buffer, not
a finalized privilege map. Cold bootstrap explicitly disables the
stage, zeros the test-only lease and clears both BUSY words. Current
physical boot does not provision this lease; CPU reset/HPS/DMA ownership
and indirect write restrictions need separate integration proof.
The old bank and PC-restore fixtures are not a physical reset policy.

An emulator-only extension permits one exact verified common selector
return-write PC in addition to the prior generated gate ranges; it does
not widen the gate scratch range or permit overlay/IRQ writes. Normal
default runtime callers need no extra argument.

## Verification

- Exact old Runtime 0.39 digest reproduced; 13 functional native parser
  scenarios, 36 directory sectors, 4,596,605 instructions (full 256
  entries and empty directory included); 4,560 writes / 4,553 readbacks.
  All four previous pages, ordinary lookup and header restart, malformed
  directory, checksum error, no/zero/changed lease, actual record readback
  alteration and lease change during readback. Three fail-stop probes
  (busy, invalid selector, selector write ignored), five targeted
  ordering/selector mutations rejected.
- Actual synchronous CPU, instruction-overlay RTL and actual data-bank
  bridge/window with delayed backend: 11 fixture cases, 25 sector reads,
  1,273,580 retires, 2,616,779 checks; 1,104 writes / 1,097 readbacks;
  11 actual timer IRQ entry/returns through common handler and actual
  4-page loader/readback. Missing fourth page fails closed, cold boot
  disarms stale stage and lease. Test host places initial parser PC
  and banks at a quiescent boundary; it never replaces parser or gate
  instructions. No physical timing or actual hardware boot claim.
- Exact SDK32 temporary fixture with the candidate ROM and withheld
  lease: actual native runtime in Node completed 27 shell commands
  including 84/256-entry DIR glob/MORE, three previous ATX2 demos and
  mode switching (27,991,431 functional cycles). Existing native
  BASIC/editor and Writer paths passed (25,738,005 and 42,373,492
  cycles respectively), original disk bytes, name cache and font
  preserved. Actual offline Chromium headless-shell also passed automatic
  boot/mount, DIR/MORE on both media images, the earlier ATX2 demos, MODE,
  guest editor, native Hello World and graphical counter preview; no
  external requests or page errors. No new public SDK was packaged.
  Full-board acceptance remains a separate gate.

## Next gate

Bind the DOS1a iterator and DOS1c read/extent validation to page3
using a trusted internal dispatcher, always verifying current
immutable lease and stage state, exact count, bounds and record CRC
before exposing a result. Invalidate all handles on header, refresh,
failure, lost ownership or lease; keep monotonic handle generations.
No public SYS export until actual caller/owner termination, immutable
provider, dynamic kernel RAM and bank ownership proof, real file-data
read/CRC and full SDK acceptance. Do not copy fixture lease values into
physical boot code.


DOS1d2 now links the actual native owner iterator and protected record
read through a fixed fixture-only QUERY entry. See
[the integrated private reader](atlas_dos_snapshot_reader_v1.md).
The real owner/lease provider and app/data-file API remain open.
