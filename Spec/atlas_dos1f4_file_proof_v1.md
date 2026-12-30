# DOS1f4b2c — independent exact private file payload witness

Status: isolated opt-in trusted functional-host fixture, not a new
SDK, native public file ABI, persistent writer, or hardware release.
The physical instruction image is unchanged from ROMBANK9i:
`c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40`.
Exact candidate HTML SHA-256:
`544e10abfe2db133b88084c58fa7c4134fa8f989e0c915ee48ffdc169bd378aa`.

## Why checksum and readback alone are insufficient

The existing private native staging checks the selected protected
record's CRC, metadata, extent, sum16, zero padding, and compares
the staged bank219 with the HAL buffer. If one payload word increases
by one and another decreases by one, the 16-bit sum stays unchanged.
The native comparator also succeeds if it reads back the same changed
HAL buffer. The actual preceding ROMBANK9i fixture demonstrates this:
two changed words in the drained HAL buffer of LETTER.TXT gave native
status 1, and FETCH returned 25925 rather than 25924. This is a
real guest execution of the previous isolated private gate, not a
claim about an exposed public API.

The new host witness uses the original immutable provider bytes,
not a checksum of the potentially corrupted stage, as an independent
comparison for each word.

## Opt-in interface and exact event contract

- `armNextNativeFileProof(ownerReceipt, filename)` requires the exact
  current owner-grant object (not an equal copy or null), live owner,
  canonical name, selected checked STEP ticket (owner, token, index),
  exact directory result, idle HAL and free file slot. It constructs
  a bounded immutable expectation from the provider snapshot and
  independently verified records; maximum 4096 bytes/eight sectors.
  Empty file must have zero LBA, extent and checksum. Duplicate name,
  malformed metadata, invalid length or nonzero padding are rejected.
  No guest word is written by arming. This is not a public file call.
- Actual common FILE entry consumes the arm; exact native protected
  bank218 record read (16 words) and FILE_MATCH_DONE must precede
  a staged read. Query/ticket replacement during this explicit
  transaction is not permitted. Every sector request and hardware
  READ strobe must target its independent expected LBA; the provider
  token and returned 256-word line must match. Exact index strobes,
  decoded STORAGE_DATA reads and actual local buffer stores are
  witnessed in order.
- Native DATA_WORD and STORE must read the local buffer and write the
  exact expected word to the unprotected bank219 at its proper offset.
  Both local buffer and protected bank reads in DATA_READBACK must
  agree with the independent expected word and equality result.
  Extra, skipped, duplicate or wrong-index accesses fail. Require
  all counters and the retained stage to match, then the actual six
  commit store retirements, with OUT status 1 last. Restore selectors
  and drain HAL; only the real common return retirement, with exact
  committed metadata and data, creates a frozen private receipt.
- `currentVerifiedNativeFileProof()` and identity check require
  live owner/mode/provider/lease, exact whole stage, handle, length,
  retained header and free gate/HAL. No receipt during pending scan
  or a private gate call. Actual FETCH also witnesses the protected
  read and exact result/valid-byte/status stores; bounds and wrong
  handles retain prior error behavior. Correct CLOSE discards the
  receipt; reopening requires a fresh arm and new handle. Reset,
  retire, owner exit/mode change/loss or observed corruption destroys
  authority. Same-mode events preserve the current proof if intact.

The host does not provide FILE output or copy file bytes to guest
RAM. On witness failure the existing nativeDrop() revokes host
evidence and clears the native private lease marker outside BASIC.
An already issued HAL transaction is drained by the native path;
no host abort or premature state publication. In three deliberately
forced final-state/return fault cases the native status 1 may still
retire, but no host receipt can be obtained, the marker is revoked,
and a subsequent native FETCH cannot return success/data. This
distinction is essential: the old native status word alone is not
a qualified public result. The host witness cannot be used as evidence
that the physical FPGA independently authenticates payload bytes.
A native/physical policy and a safe public interface still require
separate engineering and tests. No arbitrary privileged-tamper
security boundary claimed.

## Reproduction and tests

`Tools/package_atlas_dos_file_proof_candidate.py SDK32 FONT OUT`
rebuilds the prior pinned chain, then patches only the exact approved
host by matching known labels, instructions and hook anchors. ROM
and all default prior profiles remain byte-identical.
`Tools/test_atlas_native_file_proof_vectors.py APPS32.IMG VECTOR_DIR`
adds independent Python-codec bounded data cases to the previous
vector directory; rerun `Tools/test_atlas_native_stage_vectors.py`.
File fixture pin:
`036a1a62bfc302162810453c1f44383ef1e1f4300c18b51f3dbda6b5878d32ca`
(91 actual SDK32 directory entries).

Run `node Software/simulator/test_dos1f4_file_proof.cjs OLD_HTML
NEW_HTML VECTOR_DIR`; fixed ledger
`atlas_dos1f4_file_proof_cycles_v1.json`.
Eight actual paired loads of 0, 1, 36 (twice), 511, 512, 513,
and 4096 bytes; 5,705 payload bytes, 15 sectors/3,840 staged
words incl padding and 2,854 FETCH words. All returned successful
payload words checked individually against the independent disk,
including odd final byte. Every positive non-injected actual
guest cycle count equal; one forced timer IRQ accounts for exactly
12 extra guest instructions. No additional ROM words, no additional
guest instructions for normal execution; host witness itself
performs extra comparison work, not a physical timing measurement.
35 additional scenarios include baseline counterexample, lifecycle
and positive same-mode retention, oversize and 12 independent
expectation rejection cases; see ledger for exact classification.
False tickets, record tamper, wrong LBA, changed HAL word, same-sum
and padding substitutions, skipped/dropped/changed writes,
missing/duplicate/changed readback, late tamper and forged return,
lease loss while pending, reset/retire, live fetch corruption and
stale data, wrong handle/EOF and close/reopen all covered. Prior
cold/hot shell and Writer and private owner functional fixed ledgers
remain exact. No physical or canonical browser DOM claim.

## Next: native public read/write and failure policy (not implemented)

Before public SYS/file services, qualify native/HPS trust and actual
data transfer, then implement controlled writes and directory updates.
Tests must include bounded retry and timeout, invalid/protected LBA,
write protection, persistent readback/flush/reopen, device error
before/after commit, power loss and restart, failed update preserving
the original file where feasible, and exact error outcome (unchanged,
partial, or unknown). Distinguish temporary I/O error, a confirmed
unusable logical sector/cluster, an inaccessible or read-only range,
and the internal SD controller's physical bad-block management.
FAT32 bad-cluster marking/allocation avoidance is a proposed separate
HPS exchange feature, not a currently implemented native FAT driver.
Never mark a transient failure as a permanent defect. All destructive
fault experiments use synthetic images, not the board's live media.
