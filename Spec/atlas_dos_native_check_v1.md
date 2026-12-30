# AtlasDOS DOS1f4a: one-use native publication preflight

This separately pinned four-bank functional-runtime candidate extends
DOS1f3 without enabling any native reader, file or physical authority.
The words “checked” and “published” are deliberately not synonyms.
The ordinary DOS1f3 image and its exact stage-only proof are unchanged.

## State and provenance

1. The trusted host explicitly calls `armNextNativeCheck(pin)` with
   the current **identity** of a verified immutable-media pin. A copied
   object, stale pin or check receipt cannot arm it. This additionally
   arms the existing DOS1f2 mount and retains a private single-use
   request. Plain `armNextVerifiedMount(pin)` remains stage-only.
2. Actual shell MOUNT, header, directory sectors, entry by entry native
   capture/readback and native verification execute as in DOS1f3.
   RAM3254=2 and RAM3521=3 denote staging only. The bounded metadata
   oracle independently compares the entire occupied bank218.
3. Only a genuinely completed shell response, after RAM187 increments
   and state=1 but before the unchanged KEY_POLL body, can consume the
   request. Current media identity, SHA, generation, header, count,
   mount receipt and occupied bank must match. Host sets marker3
   **last**; it never writes ready, count or protected bank data.
   An ordinary response without marker3 skips the banked gate.
4. The actual native gate (event9) checks the current/saved four-word
   generation, marker3, state3, live/saved header and validated count,
   successful shell completion, quiescent HAL and absent app/file
   owner. It exclusively reads each of the 16 words per occupied
   record, with protected bank218 selection and verified restoration.
   It recomputes the CRC32 over all 14 metadata/extent words, saved
   generation and record index; CRC is not authenticating on its own.
5. Native code consumes marker3 by writing marker4, then commits
   state4 as the **last** write. These values are *not* legacy valid1
   or ready2; RAM3341/3342 remain zero. A repeated boundary cannot
   repeat the check. The host observes actual decoded C-instruction
   effective reads in order, typed exact marker/state store sites,
   bank selection and count; it then independently compares the
   entire occupied bank and actual returned selector/metadata. A
   forced PC/convincing RAM result without these events cannot
   substitute for native completion.
6. Only a distinct immutable `currentVerifiedNativeCheck()` host
   receipt is exposed. It is not a guest lease or publication token
   for another check. Lookup, remount, reset, retired/replaced media,
   changed lease, metadata or retained bytes revoke it. An invalid
   replacement attempted before reset is refused by the existing HAL
   contract, not treated as an actually performed media change.

The candidate trusts its pinned functional host, not arbitrary
external code that can mutate its execution engine. The synchronous
RTL test independently verifies the native gate with fixture-supplied
provider request, actual native parser and real bank handshakes;
it does not implement a physical provider. No cryptographic security
claim is made for CRC, native raw RAM or real board isolation. Public
SYS calls, native reader publication and physical HPS/storage/writes
remain separate work. There is deliberately no path to marker1/state2
in this candidate.

## Budget and verified evidence

| Entries | Extra cold MOUNT guest retires vs stage-only | Check bank reads |
|---:|---:|---:|
| 0 | 578 | 0 |
| 5 | 68,638 | 80 |
| 84 | 1,145,484 | 1,344 |
| 256 | 3,500,572 | 4,096 |

No extra disk sector and no extra bank write; identical visible
MOUNT/LOOKUP text. Standard unarmed boot unchanged; completed
ordinary MOUNT and LOOKUP each add six guest retirements in the
aligned shell test. The hot KEY_POLL body is unchanged. Paired
unarmed Writer workload 42,811,426 → 42,810,966 retires, and BASIC
25,934,736 → 25,934,745; do not infer a real acceleration from
functional event-alignment differences. These are isolated candidate
budgets, not physical clocks or a new SDK. The normal response overhead
must be explicitly weighed before combining with the production ROM.

Common 24,271/24,576 words (+35), bank3 8,025/8,192 words (+503);
pages0/1 each one relocated common-gate operand, page2 unchanged.
The private gate has very little remaining bank3 space. Moving cold
code into other banks in the eight-bank profile is a separate task.

Actual functional native tests: 345 records, 5,520 stage writes and
stage readbacks plus 5,520 independent check reads; four paired
images including empty/full, separate ordinary unarmed and stage-only
paths, forged pin, replay, reset, lookup, malformed media, invalid
replacement, actual native CRC failure, CRC-valid retained-bank
corruption before return, forced return with no native read/store
retirements, and marker change on an ordinary stage. The pinned
host compares exact independent Python metadata/CRC records.

Synchronous CPU/store/adapter RTL: 12 parser cases, 16 check gates,
544 protected preflight reads, 2,893,401 retirements and 5,748,563
checks; 2,208 bank writes (only staging), 2,745 total reads, 18 actual
IRQs and missing-page fail-stop. Both selectors restored; actual
private live-owner query denied from state4/marker4 with no bank access.
Previous DOS1f3 exact RTL and functional ledger remain unchanged.
Two compiling mutants (native CRC comparisons skipped and host retained
record comparison skipped) are rejected. Actual offline Chromium
verified the real shell MOUNT/check, lookup, unarmed remount and old
CPU retirement after reset with no network or page errors.

## Reproduce

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_dos_native_stage_candidate.py SDK32.zip FreeSans.ttf /tmp/stage
python Tools/package_atlas_dos_native_check_candidate.py SDK32.zip FreeSans.ttf /tmp/check
python Tools/test_atlas_mount_metadata.py /tmp/stage/APPS32.IMG /tmp/stage/ALT.IMG /tmp/vectors
python Tools/test_atlas_native_stage_vectors.py /tmp/vectors
node Software/simulator/test_dos1f4_native_check.cjs /tmp/stage/candidate.html /tmp/check/candidate.html /tmp/vectors
python Tools/test_atlas_dos_native_check_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_dos_native_check_mutations.py /tmp/stage/candidate.html /tmp/check/candidate.html /tmp/vectors
python Software/simulator/test_dos1f4_native_check_browser.py /tmp/check/candidate.html /tmp/vectors --chromium /path/to/chromium
python Tools/test_atlas_dos_native_check_regressions.py /tmp/stage/candidate.html /tmp/check/candidate.html /tmp/stage/APPS32.IMG
```

[Exact logical cycle ledger](atlas_dos_native_check_cycles_v1.json).
Native image SHA-256 `12a5a8a7abf1ebc3211256ecd8cd349a77cb3a0a007b866f5e5a97957ce6aab1`.
Pinned functional HTML SHA-256
`6663457e7a810129672bd02ee4fcb8e17f503f367725b2bbbd35d2ff781c15cd`.

DOS1f4b must separately reserve live publication state, bind the
fresh host/provider proof to a private native publication transition,
verify actual owner-stamped QUERY and FILE read paths, and revoke them
on lifecycle or corrupted readback. The stage and preflight evidence
must not be treated as already authorizing native reads. Persistent
transactions and FAT32/HPS integration remain open.
