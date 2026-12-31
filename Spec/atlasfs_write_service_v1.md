# DOS2b staged AtlasDOS file write service — host reference

Priority is reliable filesystem, before new GUI/office features. The
existing DOS2a tested POSIX generation store is the only persistent
writer. This step qualifies a bounded HPS-shaped request lifecycle,
not an FPGA mailbox, actual ARM daemon, FAT32 writer or native SYS API.

- Trusted host admission binds one verified owner and exact current
  immutable generation. Opaque in-process grant identity stands for
  later verified native owner/epoch/lease receipt, never authorization
  from an arbitrary guest-supplied number. One grant, one staged file
  transaction. Owner must explicitly choose replacement.
- BEGIN names one existing-format AtlasFS name, exact byte length
  (0..4 MiB in this first bounded profile), SHA-256 and replace policy.
  WRITE is sequential offset and 1..512 bytes, immutable copy; only
  exact retransmission of the most recently accepted chunk is idempotent.
  A stale/wrong owner or ID, gap, overlap, oversized or noncanonical
  request fails without mutation. Deadline for idle precommit stage.
- COMMIT only after complete length and exact SHA-256. One invocation
  of GenerationStore.update with old pinned receipt; no blind retries.
  Explicit terminal status is latched for repeated COMMIT, no second
  physical write. Backend UNCHANGED vs UNKNOWN, file/LBA/phase/attempts
  and errno preserved. On UNKNOWN, no new authority; trusted read-only
  reconcile accepts exact proposed, prior or other generation identity,
  never retries or represents a merely visible commit as durable.
- A successful new generation is not the current guest mount; old
  snapshot remains immutable and separate. After explicit release and
  verified fresh bind, the new receipt can be used. Abort/revoke/idle
  expiry before commit discards staging and cannot publish media.
  No deletion of old generations or raw media access.
- Next: connect native request/receipt mailbox and actual ARM HPS
  provider, atomic remount with revoked old owners; explicit read/write
  and safe eject for Linux-managed FAT32 USB mass storage with separate
  FAT semantics. DOS2a needs POSIX-hardlink/fsync directory support and
  cannot be claimed as FAT32 transaction layer.
- Writer ODT, ODS and database depend on secure read/write and exchange.
  Preserve existing WOPEN/TXT and read-only mounts.

## Implemented and verified
`Software/tools/atlasfs_write_service.py` is a private Python reference
over the actual DOS2a POSIX GenerationStore. No hardware/native authority
has been granted. A serial in-process lock prevents concurrent commit
replay; the complete 4 MiB test uses 8,192 real 512-byte chunks and two
concurrent COMMIT calls, one store transaction. Monotonic idle timer,
trusted expiry polling, passive status, exact last-chunk ACK and readable
bounded error summaries. A duplicate upload ACK does not renew expiry.
If the backend suddenly fails after commit entry, the outcome remains
UNKNOWN and manual inspection is required when no exact proposed
receipt is available. Revoked uncertain owners cannot reuse authority.
Read-only reconciliation classifies prior/proposed/other separately;
the original terminal UNKNOWN receipt is immutable.

A real C read-only disk-image provider opened the old image before
the actual staged write, then read every old/new/old byte and rejected
writes. 16 service test groups, 10 executable service mutants rejected;
21 prior generation groups and 10 v1 codec groups passed. No persistent
service session ledger survives a process exit yet; transport restart
must revoke all previous guest authority and obtain a fresh trusted
boot epoch (never infer authority from a reused numeric token).
File creation/replacement only, no guest delete/rename/format.
