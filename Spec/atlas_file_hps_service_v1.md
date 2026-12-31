# DOS2ah: privileged HPS/Linux regular-image service composition

## Trust boundary

`atlas_file_hps_service` owns the internal private journal, both
independently pinned directory witnesses, guarded regular-image store,
AFSB relative link, AFGE grant and durable supervisor. The caller
provides ordered relative hardware IO and independently qualified
board boot/lease/owner callbacks; neither is guest input. No physical
address, /dev/mem mapping, block device, mount/eject, FAT32 or user
data is touched by the test. The on-target board adapter and boot
authentication are still separate requirements.

Two distinct administrator-configured directories are required (no
same directory, parent/child, alias or symlink traversal). The
internal journal must be provisioned on durable internal storage,
not the removable volume; same filesystem in the disposable host
tests is not evidence this condition holds on the board. The journal
now has a guarded FD entry; its exact internal root is pinned and
checked before durable state transitions and every checkpoint.
Missing journal cannot be silently created unless the administrator
explicitly selects first-use initialization of an empty directory.
Opening is passive with respect to the hardware. Startup drain on
both ports is mandatory, even after a clean previous boot.

## State and accepted edges

NEW -> explicit finish (drain) -> IDLE -> bind -> ACTIVE. Bind uses
the actual independently inspected immutable current-generation
receipt from the guarded backend; no receipt supplied by the
requesting guest. The caller verifies the exact board ingress and
receipt at both ports. Every non-SNAPSHOT GO, enabling STOP=0,
grant ACK and each group of 16 frame words are guarded by both
original root witnesses and both independently supplied identity
callbacks. STOP=1, control status, drain SNAP/ACK and CLEAR remain
available when storage disappears. The real board still must revoke
on loss independently: a userspace check cannot make a CDC acceptance
edge atomic with a Linux filesystem event. Post-command liveness
checks and no replay remain mandatory.

After an uncertain command, only explicit verified drain may move
DIRTY to IDLE or PENDING. Recovery requires verified AFSB and AFGE
quiet (the prior grant implementation could report NEEDS_RECOVERY
despite failed AFGE drain; now this returns FAULT). Explicit recovery
observes the old or proposed generation without replay; a second
recovery cannot implicitly release the durable intent. Separate
finish releases it only with both interfaces independently checked.
The host can explicitly close with a retained pending journal after
both drains, but that is not proof of physical eject. Abandon is
process teardown only, never safe-eject qualification. Missing path
or mount identity is sticky and requires explicit new admission.

## Evidence

The actual pinned DOS2aa ROM (`9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`),
real synchronous CPU, retired-write witness, AFSB/AFGE RTL and actual
C service are used in native simulation. Board boot/lease and root
configuration remain trusted test-fixture data.

- Startup drain, old/wrong boot and lease, independently changed
  generation, volume and internal journal replacement, lost grant
  GO/ACK. Neither replacement path nor old image is modified by
  these fault cases.
- Complete 515-byte native BEGIN/two CHUNK/COMMIT/RELEASE, five exact
  wire exchanges, 1,013,783 retires, 1,029,720 independent witness
  checks; exact wire rows and retirements equal DOS2ad.
- Corrupt COMMIT reply, failed AFGE STOP blocks recovery and retained
  close, then actual double drain and exact proposed receipt recovery.
  1,032,244 retires, 1,044,990 independent witness checks; exact
  wire rows/retirements match DOS2ad.
- Mount lost during response staging after durable commit: zero
  PUBLISH GO after loss; no successful reply. Original image updated
  once, replacement path untouched, journal retained, explicit new
  service boot re-admits original synthetic directory and observes
  exact proposed receipt before release. No blind write replay.
- Four guarded-journal cases (normal, loss before/after marker
  replacement, wrong FD), eight service configuration/lifecycle
  admission checks and five compiled negative mutations (no directory
  separation, startup bypass, wire guard omission, AFGE drain omission,
  journal checkpoint guard omission). Prior journal, durable and store
  regressions retained.

This composes privileged host logic, actual native and RTL test paths;
no target ARM/Linux daemon, board register allocation, mounted FAT32,
actual SD/USB or safe hardware eject is qualified. Native polling
continues; top timer-qualified wait remains separate.

The prior 10 native HPS grant admission/fault cases and the six-frame
actual bulk-link regression also passed with unchanged bytes.
