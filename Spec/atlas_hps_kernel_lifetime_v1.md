# DOS2cg3b — boot-owned configuration lifetime gate

The QMR1 map and the existing protected transport have two distinct
trust boundaries: resource identity and physical configuration/reset
provenance. This increment removes the ability of a kernel registration
callback to choose the receipt fields. It does NOT supply the missing
DE10-Nano platform controller or imply that a real reset took place.

## Design

A single static kernel boot anchor is built into the kernel (boolean
Kconfig; loadable module build is compile-only and cannot claim a
lifetime). A freshly generated 128-bit random boot identity lives for
the whole kernel boot; a nonwrapping 64-bit event number is consumed
at each exclusive claim, including aborted claims. A separate random
128-bit session ID is minted per claim. None is provided by userspace
or the board provider. Identity is not just process ID, module load
time or AFSM's resettable nonce. Failure to obtain entropy denies
activation. The anchor must not be reinitialized on driver unbind.

The trusted board provider owns a manager/bridge/reset/resource lease
and supplies independent bounded observations, not receipt fields.
The core has the following ordered stages:

| Stage | Required independently observed conditions |
| --- | --- |
| Claim | exclusive provider token, expected image/map pins; no receipt |
| Assert | exclusive, exact map, continuity, both domains held in reset, bridges isolated, all old masters drained |
| Configure | same safe reset state plus independently verified actual loaded image SHA-256 |
| Release | exclusive, exact map/image, continuity, both resets released, bridges and independent watchdog live, virgin AFSM |
| Bind | a second fresh live observation, then one char-device registration for this event |
| Observe | same required live witnesses; freshness can disappear once, never return |
| Fence | irrevocably end event, invoke independent emergency revoke once |
| Retire | no bound node; independently witnessed reset, isolation and pre-reset drain; only then release provider and permit a new claim |

The provider must retain ownership across all observations and bounded
register accesses. Continuity means an independently latched unexpected
reset or reconfiguration/loss of ownership cannot be hidden by a
subsequent restored hardware value. Virgin means actual AFSM v3
coordinated domain evidence; the transport still performs its existing
two exact AFSM/ATB2 reads. A reset does not prove drainage: retirement
must preserve a real pre-reset drain/isolation witness, or remain
blocked until a new qualified cold boot. A false or uncertain witness
must be returned as failure, not inferred from requested settings.
No user control over these observations exists.

The kernel adapter serializes claim/stage/sample/register I/O/fence
under one mutex. The existing per-device lock nests outside the anchor
lock; provider callbacks must not re-enter either. A failed operation
is never replayed. A stale event/ticket cannot affect a newer
generation even if its provider address is reused. A live registered
device must be removed and its anchor fenced/detached before another
claim, and callbacks/owner module are held until retirement. No user
address, map choice, raw reset or arbitrary configuration ioctl.

## Implementation and verification plan

1. Write failing native host tests for two consecutive events, stale
   ticket, one-time bind, out-of-order/failed evidence, no premature
   receipt, fresh resurrection, image/map mismatch, lost transfer and
   sole emergency revoke, blocked retirement and counter exhaustion.
2. Implement portable lifetime state plus provider callback interface
   in `Software/driver/atlas_hps_lifetime_core.{h,c}`. Test exact
   receipt compatibility with the actual protected transport core.
3. Implement built-in-only kernel anchor in
   `atlas_hps_lifetime_kernel.c`; use kernel entropy and serialized
   API; require its bound ticket in `atlas_kio_chrdev_register`
   instead of provider-minted pins and receipt. Preserve nofault copy,
   file ownership, exact QMR1 and no auto registration.
4. Run C tests and executable mutants with UBSan, existing transport
   and map tests, generic ARM/x86 builds including built-in object
   branch, and verify no userspace ABI or RTL modifications. Document
   remaining target controller and test constraints.

The next increment must implement the actual exclusive manager load
and reset/bridge/readback provider using the reviewed generated
hardware, independent continuity/drain authority and a bounded
watchdog/revoke path. It must not be replaced by a fixture, ordinary
file hash, sysfs state string, user-issued commands, or generic module
build. Physical DE10-Nano and actual target kernel/STA/CDC are open.

## Concrete next platform integration

Before implementing any actual manager/reset driver, use the exact
target Linux kernel sources and the generated board profile. The
upstream [Linux v5.15 FPGA Manager core](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/fpga-mgr.c)
uses an owner-thread mutex for the exclusive manager lock; the
[bridge core](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/fpga-bridge.c)
also takes an exclusive mutex on bridge acquisition. A dedicated
long-lived kernel configuration worker should acquire and release
these locks on the same thread. An arbitrary ioctl thread must not
unlock them. Ordinary state strings are not evidence of which image
was loaded. The
[Cyclone V SoCFPGA driver](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/socfpga.c)
has real configuration-completion and operating-state checks; the
provider must exclusively load an immutable aligned, size- and
SHA-256-pinned full raw RBF buffer through that manager, check actual
hardware state (not only cached framework state), tie this load to
the current reset ticket, and refuse alternate configuration access.
The manager lock alone cannot prove absence of JTAG or uncoordinated
reset; actual independent loss latching and pre-reset drain remain
separate. No generated bitstream, reset or flash access was performed
by this increment.

DOS2cg3c1 implements the first part of this next step:
[exact pinned manager load and witness](atlas_hps_pinned_image_v1.md).
The kernel registration now requires the actual manager node, expected
raw image length and actual manager ownership by a dedicated worker.
BOARD evidence no longer supplies the image flag/digest; only the
kernel-owned, exactly hashed full manager load can advance CONFIGURED.
Actual bridge, reset, watchdog, resource ownership and independent
continuity/drain still require a separately qualified provider.
