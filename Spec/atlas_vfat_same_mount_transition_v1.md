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
