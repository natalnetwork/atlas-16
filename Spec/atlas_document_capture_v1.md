# DOS2ay — immutable live-document capture reference (host only)

The earlier private SYS43/SAVE/STREAM candidates require a precomputed
expected SHA-256. A newly edited document does not have a known digest
at build time. The existing FWR service intentionally rechecks the
expected digest before a serialized update and keeps its uncertain
commit/recovery contract. Do not remove that check.

This small HPS-side C reference captures an exact sequence of bytes in
private memory, computes its SHA-256, and returns bounded copies of the
**same sealed bytes** for use with the existing FWR framing. It has no
guest-callable opcodes, hardware bus mapping, file handles, persistent
storage, mount, device access, or authority to write media.

## Owner, receipt, and token scope

- A trusted serialized service creates an opaque capture object with its
  independently verified current ingress tuple (durable boot, lease,
  owner) and exact current receipt (generation, sector count, canonical
  image name and SHA-256). The object checks the canonical receipt form
  but cannot establish that the receipt is current on its own.
- Every operation receives the independently authenticated *current*
  ingress and actual current receipt. A change to any identity or
  receipt field revokes the object, clears captured bytes and digest,
  and makes subsequent requests fail even if the old tuple is presented
  again. These fields must not be constructed by decoding guest packets.
- One active snapshot at a time: the opaque object owns its own
  monotonically increasing nonzero 64-bit ticket; it must not be reused
  across different service objects as a global capability. Exhaustion
  fails closed. BEGIN cannot replace an existing snapshot.
- Captures are sequential from offset zero, length 0..4,194,304 bytes;
  individual appends carry 1..512 bytes. Duplicate, skipped, oversized
  and overflowing appends are rejected. The caller's source is copied;
  no borrowed pointer is retained.
- SEAL is possible only when the exact declared length is captured.
  It computes the digest of the private bytes using OpenSSL EVP SHA-256;
  a hash fault permanently revokes the object. Repeat SEAL of the same
  ticket returns the same metadata. No append is permitted after seal.
- READ returns copies of 1..512 bytes from the sealed snapshot at a
  validated offset; no mutable internal address is returned. Error paths
  do not expose partial bytes or partial digest metadata. Release clears
  the owned snapshot and invalidates its ticket; explicit revoke is
  terminal. Logical cleanup uses OpenSSL_cleanse; no physical remanence
  guarantee is implied.
- The API is intended for a serialized trusted service, not simultaneous
  arbitrary callers or a public authorization boundary. Independent
  native source-document consistency (freeze/version or immutable
  source pages before capture) is still needed: copying bytes does not
  automatically prevent reading a mixed edit across two source versions.

## Integration and performance limits

The tested ordinary FWR transaction used the capture metadata to supply
the BEGIN length and expected SHA-256, read back its **same** sealed
bytes into CHUNKs, and committed through the existing independent C FWR
server and a synthetic regular-image backend. A trusted receipt change
after that commit invalidates the old capture. No change to existing FWR
admission, rehash, COMMIT, uncertain reply, release, or recovery. A
hash is an integrity value, not authorization.

For the bounded maximum, 8,192 capture chunks and 8,192 copied-out read
chunks cover 4 MiB; an additional hash pass reads the captured 4 MiB.
The private snapshot costs at most 4 MiB plus small state. FWR's own
separate staged bytes can require another 4 MiB during handoff. This
deliberate reference uses more host memory to preserve isolation; native
or DMA integration may avoid unnecessary copy stages only after
equivalence, ownership, cancellation and cycle/bus measurements. No
additional guest or FPGA cycles have been installed; these are function
calls/bytes, not measured physical HPS CPU clocks. The actual choice
between FPGA SHA streaming and the HPS depends on where bytes reside.

## Reproduction and checked scope

- `python Tools/test_atlas_document_capture.py`: 16,450 typed checks,
  4 MiB independently hashed and read back, mutated input/output cannot
  change the sealed source, actual FWR synthetic 515-byte SAVE, exact
  resulting image, old receipt/owner/lease mismatch fails closed.
- Eleven independently compiled faulty implementations rejected by the
  same tests; separate linker-injected allocation and digest failures
  leave no partially visible result nor ability to reuse revoked state.
- `python Tools/test_atlas_document_capture_cross.py --arm-root PATH`:
  actual host library and static Cortex-A9 QEMU user-mode test for empty,
  515-byte and 4 MiB cases, exact independent Python hashlib digest and
  byte readback. The static OpenSSL link gives standard glibc resolver/
  loader warnings, but pure memory test runs; this is not physical HPS
  timing, daemon or networking qualification.
- All 15 existing FWR RPC regression test groups pass.

Next: bind the capture object to the real protected native owner,
transaction and immutable document-version source; build the capture
route without exposing a raw guest pointer or allowing it to mint
ingress, validate against independent data and service cycles. The
existing public filesystem and actual native Writer remain open.
