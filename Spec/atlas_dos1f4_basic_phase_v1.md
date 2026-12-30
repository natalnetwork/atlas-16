# DOS1f4b1-PHASE — host proof lifetime and exclusive BASIC

## Scope and pins

This explicit **test-only** IR2 candidate combines the already verified
BASIC1PHASE ownership lifetime with DOS1f4b1's immutable-media and
post-LOOKUP native check. It is not a production SDK, physical fit,
FAT32 implementation, native reader grant or public file API. RAM
marker 4 and state 4 mean a checked metadata result, never READY.
Default DOS1f4a, ROMBANK9h, DOS1f4b1, BASIC1PHASE and GFX2c builds
remain separate and reproducible. The flag `phase_isolation=True`
requires `profile=8, lookup_recheck=True`.

| artifact | SHA-256 |
|---|---|
| old DOS1f4b1 instruction store | `cd65a4241d569de5370ab63202688c6f5eb03574a6369a35e5308b429c190d66` |
| phase candidate instruction store | `f6e76086742f64822763d40c78453e34891d0e61bd0fa7edb32bafea37466a39` |
| phase candidate HTML | `e8a375318d0b14c2c55474bf5795e2208401cd43419b742b43d89b68183bd6a6` |
| 88-entry long BASIC test disk | `04d2f329404f77ab8ed86ec072ce8bcc1af92aeb529e283e91d2ca3c5df85653` |

Common 24,473/24,576 words (103 free); physical page 1 uses 7,258,
page 3 7,536, page 4 1,086. The eight-page instruction geometry,
51 checked linkage gates, inherited native file-loader ABI and
unarmed path remain. See `Tools/atlas_basic_dos_phase.py` and
`Tools/atlas_dos_native_check.py`.

## State/lifetime contract

1. On actual successful BASIC lookup/load, ordinary recheck proof has
   already been withdrawn. Unarmed, stage-only and checked-unarmed
   cases reach `BP_PHASE_ENTER` with `(STATE,COUNT,marker)=(0,0,0)`.
   Explicit checked/rechecked path reaches it with `(4,88,0)` on the
   fixture, an inert result only. It has no live lease and no reader.
2. The pinned host observation at the actual page-1 entry relinquishes
   JavaScript stage/check/lookup receipts, suspended proof, and all arms;
   rotates the immutable-media capture generation without modifying media
   bytes; and does **not** sanitize any guest lease/state words. Entry
   and terminal PCs are derived from the exact linked labels; all older
   common hook PCs and exact decoded read/store offsets are independently
   remapped, not guessed. The host tracks the phase until the retired
   native marker-clear continuation. During it, receipt/pin/arm APIs
   return no proof and the observer does not interpret reused RAM words.
3. Native guard proves idle/finished loader and HAL drain, IRQ policy,
   zero live markers/lease words 3250..3254, bank and service guards,
   file/owner/drain fields, and zero event/return scratch (3523..3526).
   Only `(0,0)` or `(4,n)` with `n` nonnegative, at most 256 and equal
   to both legacy counts RAM47/245 is admitted. Unknown state, pending
   marker, nonzero lease/event, inconsistent or out-of-range count trap
   before any destructive cleanup. Inert checked state/count are
   withdrawn first. Existing BASIC marker 9926 and saved high-water
   values/complements 9927..9932 and sweep pointer 9933 are unchanged.
4. BASIC owns its original full index, including RAM3200..3839; a
   suspended INPUT is still active, and index RAM values are **not**
   proof or authority. Host APIs preserve the raw index. Reset abandons
   the old CPU lifetime; retirement revokes host references without
   rewriting index words. Media replacement requires reset and idle.
5. Actual success, error or cancellation checks the backup and drains,
   sweeps exactly 640 words, restores the three high-water values and
   clears phase last. A later fresh verification/MOUNT and explicit
   LOOKUP recheck are required for new checked evidence; real GUI owner
   issuance follows only after lookup evidence is revoked. No marker 6,
   READY2, native QUERY/FILE authorization or persistent writes added.

## Reproduction

Use the unchanged SDK32 ZIP and exact FreeSans 20120503-10 font;
Icarus 12 for synchronous RTL. Run at repository root; define `SDK`,
`FONT`, `IV` and a scratch directory `D` as appropriate.

```sh
python Tools/package_atlas_dos_lookup_recheck_candidate.py "$SDK" "$FONT" "$D/old"
python Tools/package_atlas_dos_lookup_phase_candidate.py "$SDK" "$FONT" "$D/phase"
PYTHONPATH=Software/tools python Tools/test_atlas_basic_dos_phase_media.py "$D/old/APPS32.IMG" "$D/long.img"
PYTHONPATH=Software/tools python Tools/test_atlas_mount_metadata.py "$D/old/APPS32.IMG" "$D/old/ALT.IMG" "$D/vectors"
python Tools/test_atlas_native_stage_vectors.py "$D/vectors"
node Software/simulator/test_dos1f4_basic_phase.cjs "$D/phase/candidate.html" "$D/phase/labels.json" "$D/long.img"
node Software/simulator/test_dos1f4_lookup_recheck.cjs "$D/old/candidate.html" "$D/phase/candidate.html" "$D/vectors" - --phase
python Tools/test_atlas_basic_dos_phase_rtl.py "$FONT" --iverilog-root "$IV" --host-recheck
python Tools/test_atlas_dos_lookup_phase_mutations.py "$D/phase" "$D/long.img"
```

The ledger captures all paired paths, independent protected reads,
functional tests and actual RTL. For the inherited core test, supply
an output path and compare the resulting object to `core`; analogous
paired long test returns `pairedLong`. The previous unmodified
DOS1f4b1 recheck ledger and BASIC1PHASE RTL ledger reproduced exactly.

- Actual embedded functional host: eight main cases (four entry modes,
  INPUT resume/cancel/reset/retire), eight host/drain fault injections;
  successful remount and new checked LOOKUP/owner after long BASIC.
  Inherited long BASIC success/error/resume/cancel and ten faults pass.
- 16 synchronous native CPU/store cases, 3,801,307 checks, 2,684,132
  retirements, five actual IRQs, 640-word precise sweep per release;
  six additional invalid inert-state cases denied. Four compiling
  mutants rejected. Test fixture starts at the completed native file
  context; full actual shell provenance tested independently via JS.
- 45 independent media vectors, 18 valid metadata vectors, independent
  CRC oracle; ordinary recheck results, payloads, native protected
  reads and status-last commits preserved. Twelve old recheck fault
  paths run unchanged on phase profile, no native read grant.

## Cycle and release boundary

The full 251-line paired path retains identical screen, return, cache,
font and disk, and now successfully starts the next program. It uses
2,047,872 guest retirements vs 2,032,001 (+15,871, +0.78%). Six ordinary
mount/lookup/GUI pairs retain identical observable outputs and media
reads, total increases 3,160–33,292 guest instructions (0.23–0.65%).
Explicit checked recheck adds its intentionally cold validation work;
its records/read count are unchanged (80, 1,344 and 4,096 reads in
three tested cases). Full Writer 42,811,047 → 43,013,394 (+0.47%);
full native language 25,934,747 → 26,057,635 (+0.47%). Shared scratch
isolation trades this bounded cost for preventing real next-command
fail-stop and stale authorization. Exact measured ledger is the
regression budget, not physical DE10-Nano frequency or frame time.

Next DOS1f4b2: separately validate bounded app-file proof through the
actual load/checksum and owner publication. The eventual owner-bound
reader grant and file payload validation remain distinct; do not treat
this phase guard or host-only proof as file authorization. The combined
GFX capture/repair profile still needs independent integration and
ROM capacity; physical M10/Qsys fit not claimed.
