# DOS2cg3c1 — protected manager load and exact-image witness

## Scope and plan

The prior boot anchor independently minted event identity but accepted
kernel provider image observations. The new implementation gives that
anchor exclusive ownership of the exact Cyclone V configuration manager
and makes the load itself the only way to advance from ASSERTED to
CONFIGURED. This is a kernel source candidate, not an actual load or
hardware approval; the reset/bridge/continuity/drain provider and target
board evidence still do not exist.

1. Test a one-shot, size/SHA-256-pinned raw image policy, using disposable
   bytes with a fake manager; invalid bounds, mismatched digest, loss
   of completion or state, post-write changed bytes and repeated loads
   must all fail. Never publish a digest on failure. Use actual SHA-256
   in tests and mutation checks.
2. Kernel: acquire the exact SoCFPGA OF manager and its exclusive mutex
   in the same dedicated kernel worker that will load and retire it.
   Require a nonzero, four-byte-aligned pinned size <=16 MiB and pinned
   digest from the independently reviewed fitted profile. Copy bytes to
   bounded private kernel buffer before hashing/loading. No firmware path,
   partial configuration, external-config flag, caller MMIO, or user ioctl.
   Call the real FPGA Manager API once on that buffer and require actual
   hardware operating state; rehash the same private buffer afterwards.
   A failed effect is never retried. Hold manager reference and
   mutex until the same worker retires the event after safe withdrawal.
3. Before programming, kernel anchor checks current ticket/ASSERTED phase
   and re-observes reset/isolation/drain. Only its new protected program
   API advances CONFIGURED when the managed load succeeded. The raw board
   provider has no image flag or digest authority; the anchor adds these
   from the audited loader's immutable digest and real state callback.
   All subsequent live observations still require independent continuity.
4. Test portable policy via strict C/UBSan and executable mutants; build
   actual FPGA API usage as generic kernel objects for x86 and ARM
   (without linking/booting a complete kernel); preserve the old source
   tests and fail closed for absent FPGA/OF configuration. No real device.

Linux dependencies: upstream [v5.15 FPGA Manager core](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/fpga-mgr.c),
[SoCFPGA manager](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/socfpga.c),
and [bridge core](https://github.com/torvalds/linux/blob/v5.15/drivers/fpga/fpga-bridge.c).
The manager mutex protects cooperative Linux callers, not external
JTAG, arbitrary physical access, driver unbind or power/reset glitches.
A separate independent, sticky board continuity/drain/fail-safe witness
remains mandatory. The target board must block alternate paths and use
a stable, qualified device tree and kernel. The manager's operating
state is additional evidence, not a byte-for-byte FPGA readback;
provenance comes from the exact exclusive load of the pinned bytes and
continued exclusive ownership. A lost worker/manager may require a
qualified cold boot; do not unlock another thread's mutex.

## Implemented source and acceptance

The anchor now validates the same QMR1 device before acquiring the
specific `altr,socfpga-fpga-mgr` node. It requires a dedicated kernel
thread, exact raw-image length, a built-in FPGA framework and the
built-in Cyclone V manager in the target Kconfig. It holds the manager
mutex/reference until that same worker proves withdrawal and retires.
No other phase-advance API can select CONFIGURED. The protected
`atlas_kio_kernel_program` first checks the active ticket and actual
ASSERTED evidence, hashes a private aligned, bounded buffer, rechecks
reset/isolation/drain immediately before the single manager load and
again afterwards, checks real hardware operating state twice around a
second hash, then permits CONFIGURED. Allocate image info before the
pre-effect guard; no arbitrary filename or load options. Raw witness
merging rejects a provider's fabricated IMAGE bit or any nonzero image
digest, including before binding/at retirement. On any failure, the
image and event become permanently fenced through the existing
independent emergency callback. Further live samples test actual
manager state as well as all board witnesses. An unavailable manager
framework or loadable module fails closed.

Independent host verification links the real portable boot-lifetime
and image gates to real SHA-256 and a fake manager; 253 image checks,
20 executable image-policy faults rejected, 780 lifetime checks and
28 executable lifetime faults rejected. The coupled model blocks
a direct configured stage without actual load, forged image authority,
loss of drain after the fake write, loss of operating state and loss of
continuity. Generic Linux 6.12.117 ARM and x86 compile actual FPGA API
objects using an isolated copied Kbuild with feature macros explicitly
enabled (manager framework not present in the stock generic config);
symbol checks establish real manager load/lock/unlock/get references.
Generic inert module builds pass separately. This is **not** linking,
booting or running the target SoCFPGA kernel, nor bytes read back from
physical FPGA. The actual board provider must still own bridge/reset
and all I/O resources, prevent alternate configuration paths, and
provide independent fail-safe/continuity/drain. The fitted RBF and
generated QMR1 are not yet qualified. No hardware was touched.
