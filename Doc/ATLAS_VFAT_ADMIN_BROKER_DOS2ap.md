# DOS2ap — Isolated administrator broker and native release lease

This source candidate joins the previous whole-disk scope/unmount code
to the **actual** C native file service. A separate privileged, dedicated
HPS process can create its own isolated mount namespace and hold a
native file-service release lease throughout the whole external-release
operation. There is still no board daemon, generated physical Qsys,
physical MMIO authorization, actual vfat/USB acceptance or guest eject
command. All namespace/mount-propagation/unmount syscalls in the tests
are wrapped. No operation on actual media was executed.

## Native service exclusivity

The C service creates an opaque process-local release lease only after
the actual release gate confirms idle, no active session, clear durable
journal, intact internal roots and two coherent AFSB+AFGE STOP/drain
observations. After installation the gate is checked again. Only one
lease can exist. A new bind or normal finish/close cannot run during it.
The lease owns no guest data and cannot be supplied by a guest.

Every lease check uses the real gate. Observed loss is sticky even if
the later physical readback recovers. At the end, a verified external
result is necessary but not sufficient: the native gate must still
pass. Any false/ambiguous result removes the lease and fences future
native binds/release attempts from that service boot. Only an explicit
teardown with the previously defined real drain/recovery rules can
close it. The journal and data are retained. Abandon invalidates any
remaining opaque lease rather than treating teardown as release proof.

## Administrator-owned namespace

The broker is a separate module, not a guest or arbitrary host callback.
It is for a dedicated root process, before any file service or media
admission. It requires uid/euid 0, the same user namespace as PID 1,
one actual task, and pinned nsfs identity. It makes exactly one
`unshare(CLONE_NEWNS)` attempt, verifies a distinct new namespace
against the original pinned one, and only then makes its propagation
private with `mount(NULL, "/", NULL, MS_REC|MS_PRIVATE, NULL)`. This
syscall changes propagation, not a filesystem attachment. Failure or
uncertainty after the attempt requires process termination; there is
no return to the original namespace or implicit second attempt.

The same complete bounded procfs mountinfo parser independently
verifies the private propagation profile at each guard check, no
shared/master/propagate_from records or unsupported optional fields.
The broker pins both namespace identities, requires the same process,
one task, uid/user namespace and new mount namespace. Actual root-owned
nonsymlink mountpoint ancestors and live vfat evidence are still
independently checked by the normal unmount adapter.

The composition is:

1. Acquire exclusive native release lease (no new native session).
2. Capture original whole block-disk scope through live admitted vfat.
3. Check actual native lease and isolated namespace before and after
   controlled external exchange flush/close. Consume original mount
   and exchange handles only on qualified preparation.
4. Instantiate a private stack guard bound to this broker, exact
   release ticket and actual native release lease. The implementation
   of `atlas_vfat_admin_guard_held` checks this identity, namespace,
   one-task/root role and actual native lease. It is not a caller
   boolean or test provider.
5. The previous adapter makes one ordinary nofollow unmount attempt,
   only with all original guards. Even a successful system call
   requires fresh whole-disk absence in this namespace and continued
   native authority. End the exclusive lease with one more actual gate.
6. No successful result is physical-removal authorization. Uncertain
   preparation, unmount or final lease causes fencing; never retry the
   old lease or unmount attempt automatically.

Before the external preparation, a rejected sibling/scope can return
control to the native service only if the independent namespace and
native gate remain qualified. After preparation or any unmount attempt,
a failure requires explicit inspection and new admission/process.

## Limitations

This isolation assumes a trusted root administrator and dedicated
process (no other privileged actor intentionally joins/mutates its
namespace, no exported namespace or raw-device descriptors, no fork
while active). It cannot demonstrate exclusivity of physical USB,
other host namespaces, controller flush or raw handles. The actual
hardware-side independent durable management/owner provider, vendor
Qsys generation, true HPS register mapping and real mount admission
are separate, still open. No privileged production launcher or
automatic device power-off is delivered.

Linux references:
[unshare](https://man7.org/linux/man-pages/man2/unshare.2.html),
[mount namespaces](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html),
[mount propagation](https://man7.org/linux/man-pages/man2/mount.2.html).

## Verification

- 17 actual privileged-broker composition groups: six namespace
  admission/refusal groups, 11 integration groups on the real C native
  service and full pinned ROM/CPU RTL with disposable regular-image
  data and synthetic external kernel namespace/sysfs/procfs. Successful
  ordinary unmount stub, sibling refusal, active native service,
  filesystem flush failure, EBUSY, EINTR, sibling after call, changed
  namespace, native drain loss both after and immediately before call,
  and propagation change during flush. No native grant/transport writes
  during the release and no data generation changed. Unshare, propagation
  and unmount calls were always wrapped; no actual device accessed.
- Four native release-lease groups: clean exclusive hold, sticky loss
  and fenced rebind, final-gate loss, second initial-gate loss. Earlier
  seven actual native service cases, startup wire count 1,106 with two
  grant GO, and eight configuration cases retained.
- Earlier 31 release-parser, nine release-lifecycle, 26 scope, 17
  unmount-adapter groups and seven exact ARM QEMU adapter results pass.
  All new production C translation units compile for ARMv7 Cortex-A9
  using GCC 14.2. These compile checks are not a physical HPS test.
- Fourteen compiling bad service/broker variants rejected: lease bypass, loss,
  non-private namespace, unauthorized unmount and failed outcome;
  see test_atlas_vfat_admin_broker_mutations.py.

Reproduce with Python 3, OpenSSL development headers, Icarus Verilog
12 and the pinned FreeSans font:

```sh
python3 Tools/test_atlas_file_hps_service.py --font /path/FreeSans.ttf \
  --iverilog-root /path/iverilog/usr
python3 Tools/test_atlas_vfat_admin_broker.py --font /path/FreeSans.ttf \
  --iverilog-root /path/iverilog/usr
python3 Tools/test_atlas_vfat_admin_broker_mutations.py --font /path/FreeSans.ttf \
  --iverilog-root /path/iverilog/usr
```
