# FAT32 same-device writable transition — prototype contract

## Status and experimental boundary

This is a **synthetic-system-VM experiment and an internal observation
primitive**, not a production writable-media admission API. The only
code performing a writable transition is the disposable guest PID1
fixture, limited to its own generated `/dev/vda` raw file and fixed empty
`/volume` directory. The production ARM diagnostic CLI remains strictly
read-only. No real SD/USB device, physical HPS, FPGA programming,
arbitrary mountpoint or native guest grant is involved.

Two system experiments on Cortex-A9 Linux 6.12.117-armmp:
1. Exclusive scope and full offline check; detached superblock RO and
   mount RO. FSPICK_EMPTY_PATH -> fsconfig RW of the same superblock
   retains per-mount RO. Independently read primary FAT32 dirty bit
   (byte 65, bit 0), same mount ID; attempted file creation rejected by
   EROFS. Reconfigure same superblock RO, dirty bit clears, close and
   full offline check. Every raw image byte unchanged.
2. Same initial staged transition, original whole-disk inventory and
   namespace pinned from before mount, explicit same mount ID attached
   RO through descriptor-based move_mount. New transitional scope
   primitive observes exactly one expected RO mount with RW superblock,
   rejects aliases, sibling mounts, propagation, changed inventory and
   unsafe flags. Normal writable admission refuses it while RO. Explicit
   fixture-only mount_setattr clears the mount RO flag, verifies same
   mount ID and retains nodev/nosuid/noexec. Existing guarded exchange
   creates ATLAS.TXT, reads both it and unchanged KEEP.TXT, flushes,
   closes and ordinarily unmounts. Fresh exclusive offline checker
   succeeds; independent host mtools confirms exact directory and bytes.
   Only the synthetic raw file is changed.

The ARM target candidate has linked sys_fspick/sys_move_mount/
sys_mount_setattr and legacy fat_remount/fat_set_state, not a physical
execution proof. Its pinned 5.15.1 `fat_set_state` is void: a boot-sector
read problem can log and return, and the result of sync_dirty_buffer
is not propagated into mount success. Therefore **a successful syscall
is insufficient to qualify the dirty mark**. The production transition
must independently witness the actual boot-sector state and geometry
before allowing any data write. The target initramfs remains inactive.

## Proposed production admission sequence (not implemented)

| Stage | Required evidence | Exposed capability |
|---|---|---|
| A – deny | Dedicated trusted single-owner namespace, independently designated exact block device, no mounts/holders/slaves/swap, exact diskseq/geometry, exclusive readonly full check | none |
| B – detached RO | Transfer to exact pinned detached superblock and per-mount RO, separate complete offline checker, same original inventory and node | bounded trusted list/read only |
| C – staged RW superblock | Separate explicit trusted administrator decision, original pre-mount scope still live; FSPICK on exact mount root, reconfigure RW, per-mount RO and protective flags remain; independently observe expected FAT dirty bit, original geometry/identity; competing exclusive claim remains denied | none (fence read snapshot handles if ownership consumed) |
| D – attached RO | Move exact mount by descriptor into independently pinned empty directory in same private namespace; verify exact path, mount ID/ino, whole-disk inventory from A, per-mount RO and superblock RW, no competing aliases; compare original node/diskseq again | none |
| E – enable | Clear only mount RO; independently verify flags and complete original inventory (transition from D, not a newly invented identity), same mount and node/diskseq; scoped full-device receipt; no guest controls | explicit bounded exchange only |
| F – revoke/eject | Stop new requests; verify/flush existing transactional writes; controlled ordinary unmount retaining original namespace and inventory; fresh exact exclusive offline full check if media still present, inspect any uncertain result | none |

Stages C–E must consume rather than duplicate the RO capability.
Splitting transitions does not establish atomicity against another
privileged raw writer: product requires one isolated trusted owner and
no alternative writer/path, not merely a successful mount syscall.
Pre-mount inventory must survive until post-attach comparison and
the later writable guard; the new attached-RO observation does not
mint an admission or release ticket. During C–E, independently read
raw boot geometry and dirty-state witnesses; do not treat a dirty
volume as clean. The pinned target source updates the primary state
field, so the primary/backup dirty-state asymmetry must be explicitly
understood; no new application writes until all other allowed state
and identity checks pass. On any failure after a possible RW transition,
stop and fence, no automatic retry/recovery, no lazy unmount. If a
controlled RO rollback is attempted it must retain provable same-device
identity and independently verify the cleanup; otherwise report unknown
state and retain evidence for manual inspection.

Remaining gates: production opaque state machine owning the exact
detached object, both independent pre/post scope proofs (including
post-enable comparison and write/eject lifetime), partial failure and
power-cut tests, target SoCFPGA kernel boot/entropy and protected
HPS transport, then separately designated disposable physical medium.
Do not enable writable media on the board yet.

## DOS2aj2z — independent four-sector witness and detached stage candidate

The new internal `atlas_vfat_transition_witness` pins the exact bytes of four
logical sectors from a validated clean FAT32 baseline: primary, backup,
and first sector of each FAT. A staged check only accepts the primary boot
byte 65 == 1, all other bytes identical to baseline; explicit rollback only
accepts byte 65 == 0 and the same exact baseline. `AVFH_TRANSITION_MATCH` is
not a clean classification or a mount permission. On any mismatch/read
fault the witness is poisoned; no subsequent success can erase the failure.
The 512/4096-byte sector test flips every individual bit of every observed
byte (except that one required dirty bit), checks missing/wrong dirty state,
I/O faults, invalid state and already dirty/hard-error baseline. 147,482 cases.

The opt-in *detached* `atlas_vfat_staged_rw` candidate implements step C,
retaining the original RO object, whole-disk scope, exact block node,
disk sequence, size, mount ID/root inode and namespace. Old RO ownership
is consumed and fenced before the attempt. A separate O_RDONLY|O_DIRECT
FD for the exact pinned inode uses sector-aligned reads with identity
checks on both sides, no buffered fallback in userspace. Each observation
is bracketed by the original live scope and mount check. The candidate
uses FSPICK_EMPTY_PATH on that mount, never a new RW mount. It has no
attachment, application write, descriptor export or release operations.
Before a possible reconfigure, failure is REFUSED; after it, UNCERTAIN.
Explicit rollback only from still-verified READY; exact clean witness is
not a substitute for fresh offline fsck after close. A direct read may
wait for pending kernel cache writeback; actual physical durability and
controller behavior remain unverified. Target ABI source and linked
O_DIRECT read path were inspected, not booted. The ARM VM verified success,
pre-reconfigure EIO refusal, post-reconfigure EIO uncertainty, and loss of
per-mount RO witness after success. No retry or automatic rollback. In the
negative tests final VM teardown happened to clean the disposable image;
this is not a production cleanup guarantee.

The candidate is enabled only with `ATLAS_VFAT_ENABLE_STAGED_CANDIDATE`;
**the separately built read-only diagnostic CLI omits these symbols**
(checked with readelf), and no target init or physical service activates it.
The normal read-only CLI passes twenty malformed invocation tests and five
ARM-system cases after recompilation with the new pure witness code.

The same original pre-mount disk receipt can now be checked at step E
by `atlas_vfat_unmounted_scope_observe_attached_rw` (only after successful
attached RO with the same mount/path, complete original inventory and
namespace). Monotonic RO -> RW, sticky on identity/flags/aliases/holders/
swap/propagation changes. In the **synthetic fixture only**, independently
confirm all four original sectors before and after the final enable,
then original inventory after write/flush, exact expected files and
independent checker. 125 synthetic scope cases, including 57 new.
Production target-directory capability, attachment/enable and controlled
revoke/eject remain separate unfinished steps; no data write authority.
Full result: `atlas_vfat_staged_transition_results_v1.json`.

## DOS2aj3a — original empty target and controlled attached-RO rollback

The opt-in candidate now implements D (not E). The trusted internal target is
fixed at `/run/atlas16/exchange`; no guest path or new mountpoint selection is
accepted. An independently supplied CLOEXEC directory FD must match the
canonical target, with root and every ancestor pinned using non-following
O_PATH descriptors, identical dev/inode/mount ID, root ownership and no
group/world write permission. Target must be empty and share its parent's
mount ID, so a pre-existing mount/bind is rejected. Namespace must remain
private; every changed/unsafe observation is sticky. The generic initramfs
root actually starts mode 01777 and was **correctly refused**; only the
synthetic VM fixture set its own root 0755 to exercise the permitted case.
A dedicated target rootfs must establish permissions deliberately, never
change a live administrator's root partition opportunistically.

The original opaque stage consumes the target only at the one descriptor-
based `move_mount` attempt. The very same FAT mount ID/root inode remains
RO/NOSUID/NODEV/NOEXEC. Original covered directory and all ancestors remain
pinned, visible mounted root is checked independently, and the original
whole-disk inventory and exact dirty witness are rechecked on both sides.
The stage returns `AVST_ATTACHED_RO` only then; a second attempt is refused.
No writer is exported or enabled, actual create is refused EROFS.

Explicit rollback only while still verified ATTACHED_RO: release the owned
mount FD, one ordinary unmount of the fixed path, observe original empty
covered directory again, same original disk inventory absent, direct exact
clean four-sector witness, and independently re-observe original identity.
`AVST_UNMOUNTED_ROLLBACK` is a terminal observation, NOT a media release.
A new exclusive offline fsck after close remains required. Refusal before
move leaves a cleanly controlled detached stage; uncertainty after attempted
move or unmount is fenced without retry, lazy/forced unmount or automatic
cleanup. Close releases references only; it is not an implicit unmount.
Sole trusted administrator remains required (checks do not exclude hostile
root races). Tests: fixed directory permission/hidden-file/symlink/existing
mount/ancestor/path/namespace negatives; actual attach success and EROFS;
replacement refused before move, live RO witness loss, attached ancestor
relocation restored but still fenced, actual EBUSY at ordinary unmount.
In all five transition VM cases and directory case, independent host fsck
passed and entire synthetic raw image unchanged after cleanup. For the
uncertain cases only the isolated test fixture explicitly closed the blocking
handle or restored the path and manually unmounted; no production retry.
Target linked `sys_umount`/`path_umount`, ARM syscall 52, source pin audited;
not booted. Normal read-only CLI has neither attach-target nor staged-RW
candidate symbols. Results `atlas_vfat_attached_read_only_results_v1.json`.

### Next gate E — bounded write lifetime (design only)

Before exposing a writer, explicitly clear only per-mount RO, then verify
same original covered target and mounted root/flags, original RW inventory
and exact direct dirty witness while no writes have yet occurred. Retain the
original scope for the entire exchange lifetime, not a freshly constructed
receipt. Existing `atlas_vfat_mount_guard` is the mount-specific guard used
by the exchange, intents and release paths; extend its internal candidate
composition with the original scope/target/device witness, not a replacement
that bypasses it or breaks `atlas_vfat_exchange_matches_mount`. No raw FD
or guest choice of mount is exported. Guarded operations and intent recovery
must fence immediately on loss; after deliberate file writes, compare stable
geometry and state rather than treating expected FAT allocation changes as
corruption of the pre-write four-sector snapshot. A bounded trusted service
must stop new operations, flush and resolve uncertainty before ordinary
unmount; afterwards verify original disk scope/target, then fresh exclusive
offline full checking and expected committed file bytes/metadata. Test lost
media/alias, failed and ambiguous writes, interrupted enable/unmount and
virtual power loss at exact milestones before any target boot or physical
SD/USB enable. Do not equate any current candidate with release readiness.

## DOS2aj3b — opt-in active writer with original mount guard

This **candidate only** implements step E's bounded file exchange in a
synthetic ARM system, not an actual HPS/USB admission or guest-visible API.
After explicit `mount_setattr` clears only per-mount RO, the exact original
mount/root/target, device node and disk generation, protective flags,
original whole-disk scope and exact staged four-sector dirty witness must
still match before any writer is opened. Repeated enable is refused.
The stage owns the mount and exchange, no raw FD or generic exchange handle
escapes. The additional original-scope callback is immutable from mount
admission and checked inside `atlas_vfat_mount_check`, bracketed by the
original base mount checks; the exchange still uses its existing
`atlas_vfat_mount_guard` entry point. Every existing inner exchange guard
therefore checks original scope (same target/root, no aliases, changed
inventory or unexpected access flags), not a newly invented identity.

The raw witness becomes one-way active only after exact dirty pre-write
observation. At serialized boundaries of list/read/create/replace/drain,
compare both boot sectors bytewise except the expected primary dirty bit,
and the original first two reserved entries of each FAT. Allocation entries
may legitimately change during writes, including transient copy differences;
that is not a full filesystem check. The original exact prewrite witness is
not reused for active data bytes. A final clean observation is terminal.
This adds no guest CPU work; physical HPS latency remains unmeasured.
The test validates every single-bit change in invariant boot/reserved bytes
across 512/4096-byte sector profiles, mutable allocation fields, invalid
sequence, sticky loss and terminal clean state (74,010 active cases).

Existing bounded 8.3 filesystem operations retain their guarded no-replace,
flush/readback and explicit verified replacement behavior. Wrapper list/read
uses a private candidate buffer until the post-operation witness succeeds;
loss never exposes partial results. A lost or ambiguous write fences the
stage; an independent reader may later observe committed bytes but the
failed caller receives UNKNOWN rather than a false commit/retry permission.
No automatic mount, reconfigure or unmount retry; after verified stop+flush,
close exchange/mount pins and perform one ordinary unmount, then original
scope/covered target absent and exact active-clean header check. Fresh
exclusive offline fsck and independent committed data check are still
mandatory after close. File creation/replacement in this explicit test
candidate is not yet integrated with the durable internal intent ledger.

Eight Cortex-A9 system cases: actual create/replace/readback and ordinary
finish; scope alias before write (no bytes changed), alias injected after
publication+sync (UNKNOWN and no replay, exact independently observed new
file), failed direct witness immediately after enable (no writer), post-list
witness failure and mid-read alias (no data output), ordinary unmount EBUSY
without retry after successful data write, and complete 4 MiB create/readback
within cap. Independent host fsck passed each; preserved existing file and
exact new bytes/expected directory for the four deliberate-write cases;
other images unchanged. The fault fixtures explicitly cleaned up their
synthetic mounts; no uncertain production cleanup is asserted. See
`atlas_vfat_active_writer_results_v1.json`. Normal read-only CLI remains
free of opt-in staged/attach code; real target kernel/USB unbooted, physical
media untouched. Next: compose existing same-boot receipt directly from
original pre-mount inventory and durable create/replace intent ledger;
then independently qualified recovery and virtual interruption tests.

## DOS2aj3c — same original receipt, durable intent and three abrupt VM cuts

`atlas_vfat_unmounted_scope_live_wire` serializes the retained original
pre-mount whole-disk inventory, not a fresh scope after RW admission. It
requires previously observed exact attached RW, the same namespace/path/
mount/device and original bound base guard for the supplied descriptor, and
rechecks the whole inventory before returning the original canonical bytes.
Failures zero the output and fence; no new identity, mount or permission is
minted. The same canonical serialization is shared with the existing
same-boot receiver. 185 synthetic scope cases, including exact byte equality
with an independently observed equivalent legacy scope, foreign FD, missing
RW, disk generation/alias loss and released scope refusal.

The opt-in stage creates its receipt provider **only from that original
scope** and retains it alongside the standard bound mount guard. Existing
immutable durable create/replace intent functions compose the guard, original
receipt, and separately admitted internal POSIX journal. The retained record
is checked before external mutation, and the same original receipt is checked
on every inner guarded operation. The candidate wrappers retain uncertainty,
refuse replay and do not delete/reuse unresolved intent records. Actual
synthetic ARM create and replacement are verified against independently read
intent records and equivalent legacy receipt, exact bytes and host checker.
A separate injected alias after durable journal fsync but before external
create leaves the intent retained, formation of external file never starts,
state fenced and no replay. Journal must be a separate trusted internal
volume, never external FAT root. The direct create/replace wrappers remain
explicit test-only candidate entry points; future native service should use
the durable route, not a shortcut. Target physical writing remains unqualified.

### Virtual interruption evidence (not physical power-cut qualification)

In three separate Cortex-A9 system runs, attach a **synthetic** distinct 96
MiB ext4 journal drive in addition to the owned 64 MiB external FAT32 image.
Use pinned ARM kernel/module bytes and actual fsync/syncfs. The fixture emits a
marker, then pauses; host kills only its spawned QEMU process. Reboot with a
new kernel boot UUID, refuse dirty external FAT32 before any FAT mount, and
read/verify original persisted receipt and exact intent from the internal
ext4 ledger. Linux may replay the internal ext4 journal on read-only mount,
which is explicitly observed and permitted for this synthetic image; the
external raw disk remains byte-identical across the recovery run. No automatic
external recovery/replay/repair is attempted. Independent host image checks:

| Cut boundary | Exact external data after cut and recovery |
|---|---|
| After internal intent fsync, before external create | Original `KEEP.TXT` intact, no `INTENT.BIN`; only primary dirty bit differs from pre-test raw image. |
| After external publish+sync, before caller readback/commit result | Original `KEEP.TXT` and exact complete 9,000-byte `INTENT.BIN`; persistent intent retained, however no caller commit can be inferred. |
| During explicit replacement, after old-file backup rename+sync, before new publish | Old 9,000 bytes in `ATLASOLD.BAK`, new 12,000 bytes in `ATLASNEW.TMP`, target absent, original `KEEP.TXT` intact; exact old/new digests retained. |

All three dirty images remained byte-identical through recovery, and changed
boot prevents automatic same-boot identity matching. Intent is evidence, not
permission to repair. Tests cover two distinct disposable VM block images;
no physical controller behavior or target boot execution is claimed.

The exact linked target ABI now also confirms built-in ext4/JBD2/mbcache/file
locking, `fsync`, `syncfs`, `flock`, ARM `renameat2` and vfat no-replace plus
FAT/ext4 file sync paths. Target source and vmlinux pins/62 mutation checks
passed, not a physical durability guarantee. See
`atlas_vfat_original_intent_results_v1.json` and kernel ABI report.

Next step: after confirmed R8 timing evidence and remaining CDC/HPS checks,
qualify a dedicated target boot with persistent internal volume/entropy and
explicit no-replay recovery diagnostics, then bounded native service routing.
Physical USB/SD write acceptance requires separately designated disposable
media, not this VM test alone.

### DOS2aj3d — retained evidence after reset, without external authority

An administrator who independently admits the **private internal journal**
directory can use `atlas_vfat_intent_summary_guarded` after reboot even if
the previous volume receipt cannot be independently obtained. This is a
journal-only metadata observation, not `atlas_vfat_intent_inspect_guarded`
or its creation counterpart, which still require an independently matched
external volume on the same boot.

The result exposes the record profile (create or replace), canonical 8.3
filename, exact old/new lengths and expected SHA-256 values. A creation has
no old content, represented by a zero old length/digest and a distinct profile.
Neither the persisted transaction ID nor the volume receipt is exported by
this API. The internal record's hash is an integrity check, not an
authentication credential or a proof that a write completed. It is read using
the same independently pinned directory, shared nonblocking lock, bounded
read, no-atime, exact type/hash/shape validation and repeated live guards as
the original readers. Failure zeroes the entire result. No external
device/file operation, mount, repair, replay or record removal occurs.
The status description explicitly states that a readable record means
unknown external outcome, and that even absence is not evidence that no
write happened.

401 host cases cover both wire types, every individual byte of each 184-byte
record corrupted, rehashed malformed fields, truncation/extension, unsafe
links/FIFO, extra entries, invalid directory mode, locking and nine guard
loss boundaries. Exact x86/Cortex-A9 user-mode comparisons cover 9 normal
and 11 injected-fault operations, including summary metadata. Three actual
Cortex-A9 virtual abrupt-cut/reboot tests again verify the separate ext4
journal and report the create/replace filename and sizes; the dirty FAT32
medium stays byte-identical across the new boot and no replay is permitted.
The original retained receipt matches independent pre-cut evidence only;
the new observation makes no external identity claim. Six diagnostic
mutations, including unsafe success and retry claims, are rejected.
See `atlas_vfat_retained_summary_results_v1.json`.

This is a candidate library, not an installed target command. The target
boot's independently trusted internal journal admission, entropy readiness,
native service routing and physical acceptance remain separate gates.
