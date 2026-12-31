# DOS2h–j: durable boot/intent, native C regular-image backend

**Scope:** tested Linux local POSIX regular-image service compatible with
the AtlasFS v1 GenerationStore. In this candidate the file codec, directory
search, complete new image construction, persistent publication, journal
and RPC actually execute as C on PC and ARMv7 Cortex-A9 QEMU. The ARM
test process does not forward file operations to Python. Python provisions
synthetic initial volumes and independently compares results. The
stdio test fixture is **not** a production daemon, boot image, public
SYS, assigned physical bridge, FAT32 implementation or live SD/USB grant.
No actual board or physical media were modified.

## Why the transaction needs durable evidence

Volatile protection against duplicate COMMIT and stale owner is necessary
but insufficient after process or system reset. A service that starts over
with the same epoch could accept a previous request. A crash after updating
CURRENT but before returning its receipt is not a failed write just because
the reply is missing.

The design retains the immutable generation store and introduces a
separate lifetime-locked epoch/intent journal in its own trusted private
directory (configured by the future HPS supervisor). There is deliberately
no user/guest-selected path. It must not be re-provisioned when the marker
is missing or corrupted. All operations use cooperative locks. Trusted
deployment must bind one journal directory to exactly one configured
store and one supervisor; these source candidates do not enforce security
against arbitrary privileged local processes or whole-directory rollback.

```mermaid
flowchart TD
 A["Boot: exclusive journal lock"] --> B["Increment durable epoch"]
 B --> C["Independent mount and owner BIND"]
 C --> D["Persist prior and write intent"]
 D --> E["Write and verify new image"]
 E --> F["Durably note exact proposed receipt"]
 F --> G["Replace CURRENT once and sync"]
 G --> H["Independent observed receipt"]
 H --> I["Persist resolution"]
 I --> J["Native reply and verified transport drain"]
 J --> K["Clear intent; fresh bind separately"]
```

## Durable epoch and intent marker (DOS2h)

`Software/tools/atlas_file_journal.{h,c}` owns a **separate** Linux
0700 directory and the exclusive `EPOCH.LCK` flock for the whole
controller lifetime. Fresh initialization demands an empty directory.
Existing open requires the lock and canonical marker. No silent repair
or reinitialization. The marker is fixed 440 bytes, explicitly encoded
little endian rather than dumping a host struct:

| Byte offsets | Meaning |
|---|---|
| 0..7 | AEJ1, version, phase, classified outcome, replace flag |
| 8..23 | current boot epoch, monotonic journal serial |
| 24..47 | initiating boot, lease, owner, reserved, intended length |
| 48..95 | expected file SHA-256, canonical file name |
| 96..197 | exact prior generation receipt |
| 198..299 | exact proposed receipt, or all zero before known |
| 300..401 | independently observed exact receipt after reconciliation |
| 402..407 | zero reserved |
| 408..439 | SHA-256 of bytes 0..407 |

Each 102-byte receipt contains generation (8), sector count (4), image
name (58, including terminator), image SHA-256 (32). Legitimate disk
generation 0 is not an absent receipt. Boot and lease are nonzero;
boot/serial cannot wrap. Marker checksum detects corruption, not
cryptographic authority against a privileged modifier.

The journal states are CLEAR (no intent, epoch and serial retained),
PENDING (write may or may not have changed CURRENT), RESOLVED (exact
prior or proposed observed independently). Any other current generation
is **manual reconciliation required**: preserve the entire intent;
never synthesize a proposed receipt from a filename or retry a save.
A previous RESOLVED marker cannot be released against a different
current receipt. A separate verified drain is mandatory, even after
the guest has called RELEASE. A lost result with unknown candidate
and changed volume remains fenced. Only trusted recovery can establish
prior/proposed visibility. If a candidate receipt equals the prior
(no-op), the visibility classifier is PRIOR.

Each update: create exclusive regular 0600 temp, write, fsync, independent
readback, recheck old marker, atomic replace, directory fsync, reopen
and byte-verify. On any failure poison the current service; never
attempt rollback after rename. On existing reopen a regular owned
known temp is removed only after validating the durable marker under
the lock. Never follow a symlink, open a FIFO/device, or restore a temp.
An interrupted first initialization cannot silently restart at epoch 1
in the same directory. Checkpoint hooks are trusted test-only
instrumentation. Reopen durably increments the boot even if PENDING.
A volatile RPC core can be claimed only once per opened boot
(including after controller destruction).

Tests: 12 native C unittest groups, 35 child process cuts (seven
checkpoints for each of boot/intent/proposal/resolution/release), four
more first-initialization process cuts, seven simulated I/O failures,
corrupt/missing/link/nonregular marker, lock conflict, exact serial
and boot exhaustion, stale receipt/boot and exact actual generation
recovery. Process termination demonstrates old/new marker visibility
and fail-closed restart on a running Linux filesystem, **not an
actual power-loss test of flash or filesystem barriers**.

## Durable RPC adapter (DOS2i)

`atlas_file_durable.{h,c}` retains the DOS2c C frame protocol and
serializes one active independently authenticated ingress. It rejects
stale boot, stale/used lease, missing recovery/drain and concurrent
active binding. A failed BIND consumes the monotonic lease. Explicit
trusted revoke suppresses guest exchanges immediately, even before
the controller can prove transport drain.

The backing save callback receives a host-only proposal sink. It
**must** persist the actual independently verified proposed receipt
before replacing CURRENT; failure of this sink prohibits publication.
The adapter persists the full prior+intent before invoking save.
A changed COMMITTED result without an exact note is rejected as
UNKNOWN; the adapter cannot undo a broken trusted backing callback.
The independent backing inspect must confirm the typed result before
the journal resolves and the original C core can report success. The
C core independently checks successful completion again. No-op uses
unchanged prior receipt. Guest RELEASE alone cannot clear the durable
record or admit a fresh owner. A failed sync/receipt verification
cannot produce a successful write reply.

After durable recovery of a previously unknown result, the actual
volatile C core is revoked and reconciled; if it cannot retire its
unknown evidence (e.g. no proposed receipt reached it), it is not
recreated under the same boot. A fresh durably allocated epoch is
required for the new RPC. New bind checks the exact new receipt.

14 tests with the original Python callback oracle, actual GenerationStore
pre-pointer proposal sink and six child cuts spanning intent before
save, before/after CURRENT replacement, dirsync, final verification and
after response (lost ACK). No-op, failed admission, fault while saving
proposal or durable resolution, unrelated observation, duplicate COMMIT,
unknown recovery and one core per boot tested.

## Native C AtlasFS regular-image provider (DOS2j)

`atlas_file_store.{h,c}` implements the v1 CURRENT marker and canonical
AtlasFS flat image codec independently in C. It opens only an already
provisioned owned 0700 store directory and the same .atlas-lock
as the original Python GenerationStore. Linux O_PATH pins regular file
identity before opening I/O; no device/FIFO/symlink, no multiply named
generation, no writable published image. Marker exact canonical JSON
with decimal overflow checks, strict name, full receipt and digest.
Every image sector is read, SHA-256 compared and canonical layout
validated: 2..32767 sectors, max 256 ordered unique directory records,
contiguous extents, exact lengths, name encoding, padding and checksums.
The original generation is not overwritten or removed.

Save is at most one file, explicit replace, max 4 MiB payload. Build
an independent canonical copy, validate it and compare each file
against old-or-requested byte contents; no-op returns exact prior
receipt. Preflight confirmed blocked read/write LBAs before
publication; these are trusted supplied logical flags, not a physical
bad-sector diagnosis. Up to 1..8 configured attempts per sector for
EINTR/EAGAIN/EIO/ETIMEDOUT; report actual last attempts, errno, LBA and
affected file when the validated layout is known. Nontransient
write protection and no space fail immediately. Actual readback
from independent regular file descriptor, fsync, seal mode 0400,
exclusive atomic generation rename, directory fsync/reopen, then
separate verified pointer staging. Revalidate exact prior, candidate
and staged pointer before calling the proposal sink. After its success,
mark attempted and replace CURRENT only once, fsync directory and
independently reopen/validate current bytes. No rollback or duplicate
commit after uncertainty. New generation orphan if interrupted is
retained and not made CURRENT by guesswork.

Size bounds: full old, candidate, independent reread at most
3 × 32767 × 512 bytes (about 48 MiB) plus bounded catalog and
the RPC stage up to 4 MiB. This is a conservative memory inventory,
not measured process RSS or a physical HPS budget guarantee.
Random generation/stage names use bounded nonblocking getrandom;
lack of entropy fails closed before pointer publication. POSIX calls
such as fsync can block below the application; real device timeout,
media removal and power-cut guarantee require physical/driver tests.
Neither C generation provider nor journal formats apply to FAT32.

12 groups: Python exact image construction oracle, 4 MiB, boundaries
0/15/16/17/255/256 entries, zero/odd/padded files, create/replace/no-op,
blocked LBAs, transient/timeout/protection/space, exact phase errors
including ambiguous pointer attempt, corrupt marker/image and
symlink/hardlink/FIFO/writable, lock conflict, 108 independent canonical
parser cases (6 valid, 102 rejected), direct callback contract,
four abrupt child terminations in actual native save. Current generation
always checked by independent Python reader, previous generation retained.
No Python persistence callbacks in this backend.

## Full x86 and ARM Cortex-A9 QEMU verification

`Tools/atlas_file_store_process_fixture.c` uses the actual native
durable C RPC, journal and generation provider (stdio trusted fixture
replaces hardware), no Python backends. Both architectures use
the same initial image and request data; verification independently
reads each output image and the exact durable receipts. Random image
names differ across independent test stores, but exact local receipt
identity is verified and normalized generation/sector/hash/phase
semantics agree. Complete byte-identical response stream and output
image digest match, 8,252 complete frames, 4,194,304 payload bytes,
production read-only C provider pins old/new/old 4,198,912 bytes on
both, three abrupt native process cutovers plus returned UNKNOWN
and separately drained guest RELEASE, old boot and stale mount denied.

Actual isolated synchronous Hack CPU/CRC diagnostic + DOS2e RTL + full
native C store on both x86 and Cortex-A9 QEMU: 15 complete native wire
frames, 922,334 real guest retirements, 1,850,203 total simulation
clocks incl peer, 4,512 native PUT and 930 FETCH/DATA each. Deliberate
CRC-damaged actual COMMITTED reply, native process exit after pointer
replacement, CPU timeout/fence, fresh recovered boot and stale old
wire rejection. Identical replies, final image and RTL counts.
Software test fixture still preloads native AFW1 buffers and supplies
trusted ingress, not a linked AtlasOS SYS or physical bridge.

Host sanitizer: ASan/UBSan pass with leak detection disabled
(the sandbox prohibits LeakSanitizer ptrace). ARM statically linked
OpenSSL warns about dynamic-loading/name-resolution compatibility;
no deployment qualification asserted. ARMv7 Cortex-A9 GCC14 hard-float
QEMU10.0.13, not physical Cortex-A9 cycles, no actual device driver.

## Traces and reproduction

```sh
python Tools/test_atlas_file_journal.py
python Tools/test_atlas_file_durable.py
python Tools/test_atlas_file_store.py
python Tools/test_atlas_file_store_mutations.py
python Tools/test_atlas_file_store_arm.py --cc "$CC_ARM" --qemu-arm "$QEMU_ARM" --sysroot "$ARM_SYSROOT" --sanitize-host
PYTHONPATH=Software/tools python Tools/test_atlas_file_store_rtl.py --iverilog-root "$IV" --cc "$CC_ARM" --qemu-arm "$QEMU_ARM" --sysroot "$ARM_SYSROOT"
```

Any manual reconciliation of an OTHER generation remains blocked.
Next: actual protected common/banked native SYS request construction
and receipt semantics in one AtlasOS core, explicit new mount owner
and real HPS transport/supervisor boot/CDC/physical qualification. Add
directory CRUD without weakening old-generation protection, later
separate actual synthetic FAT32 USB exchange with safe removal.

## Journal diagnostics

| Code | Meaning / operator action |
|---|---|
| AJ_OK | Verified operation completed. |
| AJ_INVALID | Invalid arguments or state; inspect request. |
| AJ_BUSY | Another exclusive owner holds the journal; do not bypass. |
| AJ_IO | Host I/O failure; stop writes, inspect backing storage. |
| AJ_CORRUPT | Invalid journal record; preserve evidence, do not reinitialize. |
| AJ_EXHAUSTED | Epoch/serial exhausted; never wrap or reopen as new. |
| AJ_FENCE | Pending/uncertain service is fenced; reconcile before reuse. |
| AJ_STALE | Receipt or lease is no longer current; do not repeat blindly. |
| AJ_MANUAL | Unknown independent generation; operator reconciliation needed. |

Mutation qualification: 29 independently compiling mutations rejected
(10 journal, 9 adapter, 10 store). Exact results and SHA-256 values are
in atlasfs_native_store_tests_v1.json. Physical media and power-loss
qualification remain separate.
