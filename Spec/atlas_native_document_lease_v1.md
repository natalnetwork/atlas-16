# DOS2be — native cold Writer snapshot lease with verified release

The opt-in DOS2bd exact Writer identity gate now has a second explicit
`writer_capture_candidate=True` profile. The normal Atlas event path has
no new save checks or cycle overhead. After the genuine SDK image is
verified under the existing owner/phase gate, the same exclusive call
enters page5 and takes a read-only cold snapshot from committed bank
208/209 with the DOS2bb selector restore/validation. There is no guest
SYS or public SAVE command yet. The active AFSM/R4 ROM and hardware
remain unchanged. The HPS acknowledgement is **fixture-only** and is not
a physical device/authorization path.

## Lifetime, version and release

- Exact predecessor is DOS2bd ROM
  `c33598c1555e573907bc5626c81a7e6ec7259619f2bf05526d6cb17c23cd2873`.
  The existing file-service profile explicitly excludes the modal
  profile. Gate BUSY10/event22 stays live across the native snapshot,
  transfer hold and scrub. The single CPU stays within the fixed cold
  routine, not KEY_POLL or normal VM. Timer ISR is the only allowed
  enabled IRQ; verify gate, mode, owner, phase and scope before/after.
  This is phase exclusion in the linked candidate, not an independent
  production DMA/CPU-local memory permission or HPS access proof.
- Private counter 3764/3765 and its owner 3766 are native, not supplied
  by the guest. The current non-reusable owner from actual owner issue
  scopes a 32-bit increment. Version zero is never issued; low-word wrap
  carries, all-ones exhaustion stops before modifying the counter.
  Cold init clears counter/metadata; normal owner revoke clears counter
  before later *new* owner. The test shows owner 8 versions 1,2 then
  owner 9 version 1. Host durable boot/owner/lease remains part of the
  identity; no global capability from the version alone.
- Freeze 3732 and version 3733/3734 become visible only within the cold
  gate. The source bank is protected/read-only and restored before ready
  marker 3738. No normal scheduler is entered while the snapshot is
  live. Wait polls are bounded: low word 3771 carries into 3772, max
  256 × 65,536 iterations; actual physical elapsed time is not inferred.
  Pending keyboard input does not run code while holding the source.
- Fixture acknowledgment 3767=1 is published last, 3768/3769 exact
  native version, 3770 exact owner; native rechecks source marker, freeze,
  version, owner, mode and state bank plus gate and IRQ context before
  release. On mismatched/failed response or timeout, retire ready first,
  zero all 512 words then independently read them back, clear metadata,
  and fail-stop instead of reporting success. On successful verified
  scrub, clear freeze/version/ack scratch, restore overlay page6 then
  saved page, and return source-transfer status D=1, **not disk commit**.
  Readback fault leaves marker zero and freezes/quarantines source;
  actual bank bus failure retains fail-stop. A live owner-revoke attempt
  withdraws ready/active owner and stops without blindly overwriting a
  potentially still-read source. A valid but wrong executable never
  creates a version or ready marker.

Snapshot storage remains specifically phase-local: 3732..3755 overlaps
prior modal scratch; 3764..3772 counter/ack/poll is candidate-only;
5500..6011 is the general foreground staging area. No new physical or
universal reservation. This exact opt-in linked profile excludes modal
and does not return to ordinary LOAD/BASIC/VM with a live marker. Before
production, authenticate the actual host access/release path and prove
all bus masters, reset, owner-teardown and exception/recovery exclusions.

## Reproduction and measured result

Exact linked candidate SHA-256
`d2274c9a6d4cc7faabbe1429973f489a27891f7cef65b66194126542fbfffc7c`.
Common ROM 24,436/24,576 words (140 free); page5 4,130, page6 7,551
words. Original ordinary event path remains unchanged; do not infer a
hardware image or reuse the R4 authority pin with this candidate.

```
python Tools/test_atlas_native_document_lease.py --font PATH/FreeSans.ttf
python Tools/test_atlas_native_document_lease_mutations.py --font PATH/FreeSans.ttf
python Tools/test_atlas_native_document_lease_rtl.py --font PATH/FreeSans.ttf --iverilog-root PATH
python Tools/test_atlas_native_document_live_ingest.py --font PATH/FreeSans.ttf
```

- Actual linked instruction reference executes genuine SDK Writer load,
  START, owner issue, real edits, exact code proof, protected bank capture,
  hold, release/readback, second version, real owner revoke/relaunch,
  counter carry/exhaustion, cold-init scrub metadata, wrong executable,
  seven wrong-ack/context/timeout faults, scrub corruption and attempted
  live owner revoke. Six normal key/render-epilogue pairs between prior
  and candidate have identical retirements and complete bank state.
  First cold entry to ready 12,429 retirements for `Atlas16`; verified
  release 10,809, second cold entry 12,473 for `Atlas16!`. Waiting is
  excluded from these logical instruction counts. Five independently
  linked functional mutations are rejected.
- Actual synchronous CPU + fixture overlay instruction selector + real
  CPU bank bridge/window + delayed read-only backend runs the exact
  linked gate. Initial RAM/committed state from actual native model
  launch/edits; six-word entry trampoline, IRQ and host ACK fixtures.
  Four cases: success, wrong version ACK, timeout, scrub readback fault;
  174,420 simulated clocks, 87,292 retires, 60 protected external reads,
  3,584 packed/scrub word checks. No external writes or unexpected local
  writes. Not full-top physical DDR or HPS verification.
- **Live linked native model / real C ingest / real C FWR** in the same
  run: provider observes actual current gate/PC/owner/actual code digest,
  native version/source metadata and protected slot; read advances the
  actual native wait loop; release drives native ACK and verifies actual
  scrubbed/returned state. Two real edited document versions (`Atlas16`
  then `Atlas16\nLive!`), earlier sealed bytes remain unchanged; final
  actual native bytes saved via existing C FWR to a synthetic regular
  volume and exact complete image independently compared. Eleven typed
  results including post-commit stale receipt, simulated live mode loss
  causes host refusal (no ACK), native timeout/scrub/fail-stop and sticky
  host revocation. This is now one coherent *logical* transaction, not
  just a serialized dump; provider still uses model RAM and not real HPS.

## Real provider next

HPS cannot be assumed to have direct access to private CPU-local RAM.
Investigate reuse of authenticated typed AFSB transport for two fixed
snapshot blocks and a version-bound host release (or a separately
qualified narrow capture aperture); no raw guest pointer/direct
unverified `/dev/mem` access. Derive owner, exact ROM, capture role/PC,
version and release from independent trusted witnesses. Keep the actual
TimingFix R4 package pinned. Before public SAVE: implement actual native
request/file naming/receipt/status integration, physical HPS supervisor,
qualified FAT32/USB and normal/fault/boot recovery. Current R4 report
still outstanding; no new programming authority.
