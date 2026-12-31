# DOS2bc — fixed native snapshot to private HPS capture and FWR

The DOS2bb actual native CPU/bank simulation produces packed document
words in a fixed bounded staging slot. DOS2ay provides a private HPS
capture object and independent FWR transaction verifies expected SHA-256
on commit. DOS2bc connects these interfaces through a **private typed
provider contract**. The C module does not map a device, authorize a
mount, read a real SD/USB drive or expose a new guest syscall. Provider
callbacks still have to be implemented with independently authenticated
actual native admission and a non-reusable version/exclusive lifetime.

## Admission and exact transfer

`atlas_native_doc_ingest_open` pins the independently verified boot,
lease and owner, exact current generation receipt (including its name,
sector count and SHA), expected Writer executable digest and immutable
provider callbacks. The expected digest must come from trusted
configuration, and the provider must observe the actually authenticated
loaded image; a filename, a digest asserted by guest bytes or a visually
matching frame does not establish identity. The current native version
must be nonzero and strictly newer than the session's high-water mark;
the actual native provider owns nonreuse across sessions. Opening a new
host object must not be used to circumvent that provider guarantee.

A ready record binds the current owner, active TEXT/GUI mode, committed
bank, source snapshot metadata, valid marker, frozen flag and exclusive
storage lease. Idle cleaned metadata is incomplete, not a document.
A malformed record, loss of grant, stale receipt or image mismatch
revokes the host ingest object. No caller-supplied raw guest address is
used. `read_words` requests only offsets 0 and 256, each 256 16-bit words,
in a single fixed slot. Each fill begins with invalid FFFF sentinels so
partially unfilled callbacks cannot leak old stack data or an older
block even if they return a false success. Every block is followed by
an independent full record recheck; identity, marker, version, mode,
length, bank, freeze and exclusive flags must match the initial record.
ASCII LF/32..126 and zero padding, including the high byte of an odd
length, are validated over all 1024 bytes. No guest or host-native address
is accepted by the adapter. Version ABA that the provider fails to report
remains outside the contract; actual native exclusion is mandatory.

The adapter copies the canonical length into the existing private
capture and seals SHA-256. It rechecks current record after hashing,
then calls version-bound source release. Only an independently observed
cleaned source record (same authenticated context, version, active mode
and bank, retired owner/mode/bank/length, marker/freeze/exclusive off,
verified scrub on) permits the detached immutable host capture and seal
to reach the caller. A failed transfer or release leaves caller outputs
unchanged, revokes the host object and never blindly retries/releases
uncertain native state; the trusted supervisor must quarantine/recover
it. Receipt/owner is checked again by the existing capture API at use.
The detached capture may represent an earlier edit by design; later
edits cannot change the sealed data. FWR's BEGIN/CHUNK/COMMIT and
receipt/reconciliation rules are unchanged. Callback implementation must
serialize calls and cannot reenter the service or close a live session.

## Verification

Generate exact DUT output using the DOS2bb native fixture:

```
python Tools/test_atlas_native_document_commit.py --iverilog-root PATH \
  --cold --dump /tmp/atlas-native-snapshot.txt
python Tools/test_atlas_native_doc_ingest.py --native-dump /tmp/atlas-native-snapshot.txt
python Tools/test_atlas_native_doc_ingest_mutations.py --native-dump /tmp/atlas-native-snapshot.txt
```

The testbench writes the actual committed snapshot metadata and 512
packed words **only after independent oracle checks**. 22 ordinary
native Writer events remain retirement-identical; ten captures and one
injected fail-stop, 5,120 exact packed words. The pin for these tests is
the actual unseeded Writer 0.1 ATX3 generator image, not the current SDK
Writer version. Native dump SHA-256
`e3d5c3f97232291b51ca41a73890d0237d68a7ad0837fa0bfcde46c76fb4ac3d`.
The C test feeds all ten DUT outputs into the new adapter with a
synthetic trusted-provider fixture, checks independent Python SHA and
exact bytes, transfers the final sealed document through real existing
C FWR BEGIN/CHUNK/COMMIT/RELEASE to a synthetic regular-volume image,
and verifies the exact new image bytes. 114 typed results; 29 fault
variants (identity/receipt/lock/version/metadata, source read including
partial false success, uncertain release, canonical ASCII/padding),
1024-byte boundary and replay denial. Eight independently compiled
mutations rejected. Existing capture 16,450 checks and 15 FWR test groups
pass unchanged. The adapter runs two fixed 512-byte reads, five bounded
coherent record inspections and a single source release per successful
capture, plus up to two 512-byte host appends and one SHA pass. No normal
Atlas CPU event instructions or FPGA design changes. Host C execution,
RTL simulation and physical HPS/SD timing are strictly distinct.

## Remaining integration gate

No actual CPU-local slot is allocated by DOS2bc. Source metadata
3732..3755 overlaps the modal phase, and 5500..6011 is general loader/
BASIC staging. The actual native save dispatcher must establish a cold,
exclusive lifetime (or separately protected allocation) through source
capture and verified release, and must independently bind executable
identity/version to the HPS supervisor. Production boot, R4 timing/CDC,
physical register routing and USB/FAT32 acceptance remain outstanding.
