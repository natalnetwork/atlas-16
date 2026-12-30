# AtlasFS generation transaction (DOS2a tested host contract)

This is a new **host-side, Linux/POSIX regular-image** transaction
layer around immutable AtlasFS revision 1. No in-place changes to
the v1 wire format, guest ROM, live SD media, raw block devices or
the mounted HPS provider. A generation is a complete validated
v1 image. The HPS may later mount a pinned immutable generation;
changing CURRENT does not change a previously mounted image.

A trusted local owner provisions a new private directory. Fixed
CURRENT and lock names are not supplied by an Atlas guest. Each
generation is an exclusively created regular image with a unique
name; CURRENT is a bounded canonical marker naming its generation,
SHA-256 and exact sector count. Only the marker is replaced, under
a cooperative nonblocking exclusive lock. Old generations are
retained, never overwritten/deleted by an update. A snapshot
holds an immutable exact receipt. A write requires that exact
expected current receipt, rejecting stale callers. Explicit file
names/content and replacement policy use the existing v1 codec.
Regular file and directory handles are checked; no symlink/device
I/O. Trusted directory and cooperative local writers are required;
not protection from an arbitrary privileged filesystem adversary.

Commit order:
1. Read/validate CURRENT and full prior image. Build new canonical
   complete image, reject blocked target LBA and invalid metadata.
2. Write exactly 512-byte sectors to a unique stage (bounded
   per-sector retry, including short transfers). fsync staged
   image; reopen the regular image and compare **every byte**
   independently to the candidate (not merely sum16).
3. Publish new image under a unique name, remove own stage link,
   fsync directory. Reopen/verify generation.
4. Stage and fsync canonical new CURRENT marker, readback exact.
   Recheck prior CURRENT; atomically replace it only now.
5. fsync directory; reopen CURRENT and the exact named image.
   Return committed success only then.

Before the marker replacement attempt, an error leaves the old
CURRENT unchanged by this transaction; a complete orphan may
remain. After the attempt, any error is UNKNOWN: do not auto-retry
or delete evidence; reread CURRENT and data to reconcile. The
original generation remains named and byte-identical. An identical
update need not create a new generation.

The error record carries stable kind, operation/phase, LBA when
known, attempts and errno where appropriate, and outcome
UNCHANGED (no new CURRENT published by our operation) vs UNKNOWN
(commit may already have occurred). UNCHANGED does not assert that
the old image is healthy if it already had an I/O fault. Retries
apply to bounded staged-sector reads/writes only, not whole
transactions; no permanent bad-sector mark from transient EIO.
This is not a wall-clock deadline on blocking OS calls.

Caller may provide explicitly confirmed blocked logical read/write
LBAs for this test image; no I/O to such a blocked LBA. Because v1
is packed contiguous, the candidate cannot skip a blocked LBA: fail
closed, not a fictional allocator. Underlying regular filesystem
and SD controller handle physical media allocation/defects. FAT32
bad-cluster avoidance and native writable format remain separate.
Hardware timing and real power-loss durability require physical
acceptance; tests use synthetic files and process interruption.

## Implemented error and recovery contract

`Software/tools/atlasfs_generation.py` implements this host-only
store with POSIX file descriptors and actual Linux system calls.
Published generation files have mode 0400 and are opened with the
same shared advisory locks used by the existing C sector provider.
Root and noncooperative processes can bypass Unix permissions;
the directory must be trusted, and the HPS must open generation
images read-only. Require a host filesystem supporting hardlinks,
atomic same-directory rename, and file/directory fsync. In
particular, **not an implementation on a FAT32 mount**; FAT32
exchange and its crash/cluster semantics remain separate.

Every I/O error records stable kind, phase, logical sector (when
known), attempts, OS errno, requested names, verified extent owner
when identifiable, data/metadata region, and outcome. When initial
source metadata could not be validated the affected file remains
unknown rather than guessed. EIO/timeout/short transfers retry
only on the bounded stage or read operation (1–8 attempts,
default 3); write protection and lack of space do not retry.
A verification mismatch fails closed before commit. All stage
and generated files are compared again immediately before marker
publication, and the new marker/image are verified after actual
directory fsync and reopen. A read-only recovery method can compare
the proposed and previous exact receipts on restart; errors during
reconciliation remain UNKNOWN. A known retained generation can
be read under the original exact receipt without changing CURRENT.
An identical update is a no-op.

The tested host-only PC/developer CLI supports these explicit
regular-file operations (use a new synthetic store directory on
a suitable Linux filesystem, never the active board partition):

    python Software/tools/atlasfs_generation.py init WORKVOL source.img
    python Software/tools/atlasfs_generation.py inspect WORKVOL
    python Software/tools/atlasfs_generation.py put WORKVOL --expect <token> --replace HELLO.TXT=hello.txt
    python Software/tools/atlasfs_generation.py inspect-retained WORKVOL <old-token>

The compare-and-swap token is emitted by inspect; it is not an
authentication credential or a native syscall. Invalid names,
stale token, implicit replacement, device/FIFO/symlink inputs,
and preexisting initialization root are rejected. CLI status 2
is a rejected/unchanged CURRENT transaction; status 3 UNKNOWN
requires inspection, never blind retry. An unsuccessful new
initialization may leave its new directory for inspection.

## Actual verification (logical host tests)

`python Tools/test_atlasfs_generation.py --report RESULT.json`:
21 test groups, including full 32,767-sector capacity, 256-entry
directory boundary, readback same-sum substitution, five
retry/timeout/protection/space errors, short read/write retry,
failed readback, known blocked read and write LBAs, stale receipt,
no-op, malformed metadata, locked or nonregular path, and actual
C media adapter. Ten injected pre/post-publication boundaries,
two rename-call uncertain outcomes and six separate actual
process exits exercise restart with old/new generations. Actual
file and parent sync ordering checked via syscall adapter;
precommit and during-commit generation damage distinguished,
old retained generation recoverable even if CURRENT unreadable.
Not a real power-loss test of the SD controller or FAT.

The existing production C read-only disk-image layer is held open
on the old generation while the actual transaction commits a new
one. It then reads every byte old/new/old, verifies bounds and
rejects writes. This is native C regular-file testing on the
host, not a physical HPS mailbox or guest integration.
Seven runnable implementation mutants rejected (same-sum
comparison removal, blocked write omission, precommit reread
removal, wrong commit uncertainty, file fsync/parent fsync
omission, stale receipt omission); prior v1 codec suite 10/10.
ROM and guest cycles unchanged by construction; host time is not
measured as physical hardware performance.

Next: public/native/HPS service authority, actual transaction
mailbox/driver contract, write-boundary failure integration, and
controlled remount/desktop acceptance. No physical SD or partition
configuration altered; no guest in-place WRITE enabled.
