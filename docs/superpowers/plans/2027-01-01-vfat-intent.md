# Durable guarded vfat replacement intent (DOS2aj2d)

The existing explicit replace retains old bytes under a reserved name;
read-only observation now supports digest+size, but the caller must keep
independent old/new identities through interruption. Store a bounded
canonical immutable record on separately admitted trusted internal POSIX
storage, not on the external volume. One record per privately allocated
transaction directory; no overwrite, auto cleanup, recovery replay or
authority to modify removable media. The independent volume provider
must later prove its selected receipt; a 32-byte receipt is opaque and
not a FAT serial or mount-ID substitute. Caller cannot infer it from
untrusted contents. This slice is host-only.

1. Test creation, exact durable readback and reopen, wrong transaction or
   volume receipt, canonical names, empty file, upper bound, nonempty
   root, no symlinks/FIFOs, corrupt/truncated/altered record, guard loss,
   interrupted write/sync. Test first, observe missing API failure.
2. Canonical fixed little-endian wire record with version, transaction ID,
   volume receipt, uppercase name, old/new lengths, old/new SHA-256,
   reserved zero bytes, SHA-256 record integrity. Use directory FD guard,
   exact ownership/modes, nonblocking independent exclusive directory lock,
   exclusive new regular file, file+directory fsync and independent pinned
   read-back. Existing uncertain record remains fenced. Read-only open
   may observe but never authorizes or deletes.
3. Run all native POSIX recovery/exchange/interchange regressions and
   targeted compiled mutations. Record exact scope: no real FAT32, power
   loss, USB, guest, physical board/provider or admin operation.

## Composition next slice

The host-only replacement entry must retain the exact old and new identity
before ANY external mutation. A trusted volume observer on the exact
exchange FD supplies the independently qualified receipt (not a caller's
unchecked string). Use immutable snapshots of caller bytes for intent and
replacement. Verify the same observer at all existing gate samples during
replacement, including after the last flush. Recheck the admitted internal
root before use; no operation on missing, mismatched, existing or uncertain
ledger. A failed operation retains the record; no retry from the reader.
A separate read-only observer can reconstruct the content state from a
new exact mount/receipt, requiring matching transaction/receipt and
independently verified digest. No guest or real removable-device admission
is granted by this host-only composition.
