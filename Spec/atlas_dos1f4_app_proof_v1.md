# DOS1f4b2a — exact application payload and owner proof

## Scope and pins

Explicit **test-only host** candidate derived from DOS1f4b1-PHASE.
It is not a native read grant, OS file API, application signature,
physical protection, persistent write path or new SDK. The immutable
media image is pinned by the trusted functional host; the proof binds
one selected file, its actual verified native load and first owner
publication to that exact image. It does not certify malicious code
as safe. The old mount / metadata / checked-recheck receipts are not
application proofs. All candidate ROM bytes and native ABI are
unchanged: common 24,473/24,576 words, eight physical banks, 51 gates.

| artifact | SHA-256 |
|---|---|
| DOS1f4b1-PHASE predecessor HTML | `e8a375318d0b14c2c55474bf5795e2208401cd43419b742b43d89b68183bd6a6` |
| DOS1f4b2a HTML | `abbf1bb02c17689e701842786b946a31dd5fc466613cc7ea4ddc2cc8600f4135` |
| unchanged native instruction store | `f6e76086742f64822763d40c78453e34891d0e61bd0fa7edb32bafea37466a39` |
| independent boundary/corrupt test media | `c82125cbe78fd7fc9490a2e790b13657918f11557234a7fb1c3db3f7731c58de` |

## Trusted host interface and trace

`armNextNativeApplicationProof(checkedMountReceipt, filename, mode)`
requires the precise current checked MOUNT receipt, one explicit
canonical uppercase name and mode `TEXT` or `GUI`, no existing arm,
and the existing idle safe state. An unrelated command or completion,
wrong filename/mode, copied receipt, reset/retire/media verification or
replacement, BASIC phase or other revocation cannot reuse the arm.
The ordinary checked LOOKUP arm remains available separately; arming
an application does not even recheck TYPE/BASIC or a different app.
The application trace may survive *only* its actual decoded native
command=4 transition, which invalidates the old lookup receipt. No live
lease marker is preserved. The trace holds only private immutable
expected data, never a guest-selected raw pointer.

`Software/simulator/atlas_native_app_proof.js` independently selects
the exact verified directory record (length/name words and five result
words); validates sector extent, 28–4096-byte ATX3 format, exact
byte count, sum16 and canonical zero padding; and validates version,
entry bounds, instruction operands, memory size and budget. It reads
only that file's bounded extent from the provider's immutable copy.
The guest still performs all of its native verification and execution.

```mermaid
flowchart TD
 A["Explicit checked MOUNT + name/mode"] --> B["Real LOOKUP recheck; old receipt revoked"]
 B --> C["Exact sector request and immutable bytes"]
 C --> D["Native reads, staged stores, checksum and status12"]
 D --> E["Native ATX3 validation and exact code copy"]
 E --> F["Native owner issue; first render state14"]
 F --> G["Host-only current application proof"]
```

All relevant PCs are derived from the exact pinned linked label map;
no old ROM hook offsets are inferred at runtime from guest input.
The following independent ordered evidence is checked in the decoded
C-instruction observer (effective address, operand/output, store intent
and actual PC) and actual provider completion:

| boundary | required evidence |
|---|---|
| `SHELL_TYPE_LOOKUP` +25/+29 | real command=4, then state6; only this transition detaches old recheck safely |
| `FILE_READ_BEGIN` +3 | actual size clear, idle verified extent |
| `FILE_SUBMIT` +9, `SECTOR_CHECK_DEVICE` +40 | exact ordinal native READ request and actual HAL READ strobe, LBA and no unrelated transfer |
| provider completion | same immutable generation/token; all 256 words exactly match independent sector including pad |
| `FILE_WORD` +2, `FILE_STORE_WORD` +4 | every staged word actually read and stored in order RAM4096+i, including zero padding |
| `FILE_FINAL` +1/+5/+7 | actual remaining byte and sum comparisons, exact staged data |
| `FILE_SUCCESS` +3/+7 | true byte length then status12, all prior reads/stores complete |
| `SHELL_RUN_START`, `SHELL_APP_BEGIN`, `ATX3_LOAD` | ordered native entry and unchanged staged payload |
| `ATX3_CHECK_NEXT` +6/+12, `ATX3_CHECK_DONE` +1 | actual opcode/operand reads and count decrements for each validated instruction |
| `ATX3_VALIDATED`, `ATX3_COPY` +6/+9 | actual complete validation; exact copy of only the unpadded image |
| `ATX3_OK` +1, `SHELL_APP_LOADED` +8 | actual loader OK and launch-arm stores |
| `SHELL_APP_START_MODE` +7 | actual launch-arm consumption with requested mode and no active owner |
| `DOS_OWNER_ISSUE_DONE` -3/-1 | actual monotonic HIGH and ACTIVE writes; no owner wrap |
| `SHELL_APP_RENDER_OK` +3, continuation | actual first state14 store and restored IRQ continuation, valid live owner and requested mode |

The native staged payload is RAM4096..6143. Its VM image destination
is RAM14752..16383 for the first 1,632 words, then RAM2368..2783 for
the remaining at most 416 words. The helper verifies the complete
image while it is expected to be immutable, including after copy and
at actual owner/render publication. A real 4,096-byte program executes
through both destination spans. The exact independently checked
protected bank218, header, lease and legacy cache are rechecked prior
to host publication; native state4 remains inert, marker0 and live
lease words zero. No guest RAM is changed by the helper/trace.

`currentVerifiedNativeApplicationProof()` returns a frozen host-only
receipt (generation/hash, filename/mode, byte count, record count,
owner, exact event counts) only after the actual render state14 store
and checked continuation. A timer IRQ at that exact store is tolerated
only on the genuine saved continuation, and proof is unavailable until
it returns. `isVerifiedNativeApplicationProofCurrent(receipt)` checks
identity and current live context; copied receipts and old owners
cannot be used. The proof is invalidated on a subsequent non-idle
application state, altered image/metadata/owner/mode, error, phase,
reset, retirement, or loss of the immutable media generation. The
receipt is **not** a capability for any native QUERY/FILE operation.
Future native publication must independently verify a new owner-bound
transaction; it must not grant based on this data object alone.

## Acceptance and reproduction

The new host candidate has no new native code: the inherited full IR2
instruction-store bytes and measured previous phase/lookup regression
ledgers are unchanged. Actual embedded JS runtime, not a browser DOM
or FPGA board, exercises real shell commands, HAL, native file parser,
ATX3 validator, copied image and owner. Pairs compare guest output,
protected metadata reads/writes, file sector reads, **exact guest
retirements** and IRQ counts; the opt-in adds zero guest instructions.
The host verification's own runtime is not measured as a physical
processor cycle count. No host proof is produced without the explicit
separate arm. A bounded 89-record media fixture includes maximum 4096
bytes, too large, malformed header, checksum-preserving bad padding
and payload checksum corruption. See fixed machine-readable ledger.

```sh
python Tools/package_atlas_dos_app_proof_candidate.py "$SDK" "$FONT" "$D/app"
python Tools/package_atlas_dos_lookup_phase_candidate.py "$SDK" "$FONT" "$D/phase"
PYTHONPATH=Software/tools python Tools/test_atlas_mount_metadata.py "$D/phase/APPS32.IMG" "$D/phase/ALT.IMG" "$D/vectors"
PYTHONPATH=Software/tools python Tools/test_atlas_native_app_proof_vectors.py "$D/phase/APPS32.IMG" "$D/vectors"
python Tools/test_atlas_native_stage_vectors.py "$D/vectors"
node Software/simulator/test_dos1f4_app_expectation.cjs "$D/vectors"
node Software/simulator/test_dos1f4_app_proof.cjs "$D/phase/candidate.html" "$D/app/candidate.html" "$D/vectors"
python Tools/test_atlas_native_app_proof_mutations.py "$D/phase/candidate.html" "$D/app/candidate.html" "$D/vectors"
```

The negative suite includes same-checksum sector substitution, staged
and copied image mutations that still permit the actual native app to
run, decoded store tampering restored before final memory checks,
wrong LBA followed by byte substitution, forced native file-success,
checksum-branch, validator, copy, owner and render return PCs, retained
record/cache and owner mutations, stale arm/generation/lifecycle,
wrong app/mode, legacy format, BASIC/TYPE, reset, retirement and owner
exhaustion. Nine compiling semantic mutants independently rejected.

Next DOS1f4b2b: new isolated cold native gate for a separate marker6
request and owner-bound native READY publication, with actual owner and
protected metadata revalidation, measured native cycle budget, guard
negative tests and private QUERY/FILE use; no public ABI, durable writes
or production integration until independently passed. Existing 103
common words free require an explicit cold-page placement audit.

Six paired actual launch/close cases (COUNTER text/GUI, WRITER,
NUMFIELD, maximum MAXAPP and COUNTER with actual timer IRQ at first
render publication): each baseline/candidate pair is exact, total
59,014,145 guest retirements per side, 2,330 IRQ entries/returns per
side, 34 actual file READ requests/strobes/sector completions, 8,704
padded file-word stores, 8,074 opcode/operand reads, 4,037 instruction
validation count-decrements and 8,146 exact VM-image word stores.
38 further fault/lifecycle cases include 37 denials and a fresh owner
2 after closing actual owner 1. The 21 independent semantic mutations
have recomputed checksums. Forty-six independent metadata vectors (19
valid metadata) and 16 generation CRC oracle rows per image. Details:
[fixed cycle ledger](atlas_dos1f4_app_proof_cycles_v1.json).
