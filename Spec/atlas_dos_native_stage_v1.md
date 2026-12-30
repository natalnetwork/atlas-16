# AtlasDOS DOS1f3: native metadata staging without publication

This isolated four-page SDK32-derived candidate extends the DOS1f2
immutable media/verified mount model. It does **not** release a new SDK,
enable a native file-read API, grant protected bank access to apps or
authorize physical media writes.

## Authority and storage

A genuine explicitly armed mount must use the current immutable image
pin and independently validated metadata. The host writes only the
four little-endian 16-bit generation words at RAM3250–3253, then the
distinct stage-only marker 2 at RAM3254. The legacy native authorized
marker 1 is never written by this candidate. Ordinary unarmed mounts
follow their previous instruction path. No stage for invalid metadata,
wrong ownership/generation, reset, forced header or failed mount.

The native parser captures 16-word records in protected bank 218.
Words 0–13 are the canonical name/metadata and extent fields; words
14–15 hold the independent CRC32 over those 14 words, generation
words and record index. Capture state 1 is in progress; state 3 is
staged/pending, **not** ready state 2. Native code does not publish the
native mounted/count fields. The legacy private reader requires both
ready state 2 and valid marker 1. Its rejection is exercised with an
actual CPU request.

The host independently compares each native record at the real
DOS1D_AFTER_ENTRY (PC2148) after the protected selector has been
restored, then all occupied records in the staged bank before and after the
DOS1D_AFTER_VERIFY (PC2213) hook, then again at the actual shell
KEY_POLL boundary following a genuine DOS1f2 verified mount receipt.
It does not write or repair the bank; unused words above the validated entry count are not part of the proof and cannot grant access. The opaque
currentVerifiedNativeStage() object proves only candidate-local
staging. A changed record, CRC, generation, selector, current metadata,
receipt, retirement, lookup, reset or remount revokes that proof.
A native LOOKUP can still use the independently controlled DOS1f2
path; it cannot preserve the stage-only proof as publication authority.

## Fixed budgets

The standard four-page image retains 24,236 common words (340 free);
bank 3 is 7,522 words instead of 7,528 and banks 0–2 are byte identical.
Only one common relocation changes. At functional native instruction
boundaries the opt-in cold mount costs:

| Entries | Extra MOUNT guest retirements | Later ordinary LOOKUP difference |
|---:|---:|---:|
| 0 | 0 | 0 |
| 5 | 71,002 | 0 |
| 84 | 1,194,154 | 0 |
| 85 | 1,205,274 | 0 |
| 256 | 3,650,082 | 0 |

See [exact paired ledger](atlas_dos_native_stage_cycles_v1.json).
These are functional guest retirements, not physical clocks or
measured seconds; comparison includes the same boot for each side.
The default unarmed path retains exact prior traces. Further
publication or optimization must be separately budgeted.

## Verification and reproduction

Actual native functional guest/host integration: five images, 430
records, 6,880 native bank writes and 6,880 native readbacks,
five independent host receipts and exact Python-oracle words.
Independent Python CRC corpus: 18 valid images across 16 generations.
Fault injections include a transient corrupted native record restored
before completion, retained-bank tamper, actual native write/readback
fault, pre-verify corruption, lease change, malformed media, reset,
remount, transient changed lease after proof and a forced header. No guest state 2 or marker 1 allowed. Four compiling host semantic mutants rejected: omitted entry readback, omitted full-bank checks, omitted generation check and omitted LOOKUP revocation.

Actual offline Chromium verified the native stage, exact bank words, normal LOOKUP and unarmed remount revocation, then reset, no network requests or page errors. Existing paired Writer (42,811,426 guest instructions) and BASIC (25,934,736) budgets remain exact.

A separate synchronous RTL test uses the real CPU, four-page instruction
store and bank adapter with 12 cases, 26 sectors, 1,297,113 retirements,
2,652,509 checks, 1,104 writes, 1,097 readbacks, 12 actual interrupts
and missing-page fail-stop. Marker 1 is rejected by this candidate;
a private native query in pending state is denied without bank reads.

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_dos_mount_candidate.py SDK32.zip FreeSans.ttf /tmp/f3-base
python Tools/package_atlas_dos_native_stage_candidate.py SDK32.zip FreeSans.ttf /tmp/f3-stage
python Tools/test_atlas_mount_metadata.py /tmp/f3-base/APPS32.IMG /tmp/f3-base/ALT.IMG /tmp/f3-vectors
python Tools/test_atlas_native_stage_vectors.py /tmp/f3-vectors
node Software/simulator/test_native_stage.cjs
node Software/simulator/test_dos1f3_native_stage.cjs /tmp/f3-base/candidate.html /tmp/f3-stage/candidate.html /tmp/f3-vectors
python Tools/test_atlas_dos_native_stage_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_native_stage_mutations.py /tmp/f3-base/candidate.html /tmp/f3-stage/candidate.html /tmp/f3-vectors
python Software/simulator/test_dos1f3_native_stage_browser.py /tmp/f3-stage/candidate.html /tmp/f3-vectors --chromium /path/to/chromium
python Tools/test_atlas_dos_media_regressions.py /tmp/f3-base/candidate.html /tmp/f3-stage/candidate.html /tmp/f3-base/APPS32.IMG
```

Future DOS1f4 must establish a separate checked publication handshake
with a current provider proof and owned epoch, test real reader/query
access and revoke on lookup/lifecycle failure. No physical HPS/SD,
FAT32 or persistent write claim follows from this stage.
