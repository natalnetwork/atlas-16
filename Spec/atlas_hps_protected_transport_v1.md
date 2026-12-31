# DOS2cg1: protected HPS transport policy, source-only

## Goal and boundary

The existing AFSM-v3/ABR1/native document composition needs a kernel-owned
exclusive Linux lifetime. Do not expose `/dev/mem`, writable mmap, a user
reset counter, physical addresses, or arbitrary bus offsets. The actual
Quartus-generated document map, configured image identity, board reset
control and driver integration are still unqualified. This increment is
an independently testable, allocation-free C policy/dispatch core for a
future Linux platform driver; it is not itself a loaded kernel module.
The privileged backend is an explicit test fixture until the platform
can supply all of its obligations.

## Design decision

Use one narrowly scoped, exclusive character-device session for the
trusted supervisor process, with a fixed-width Linux ioctl ABI. Relative
32-bit words are restricted to the exact access directions of ATB2,
AFSM-v3, AFSB/WNS1, AFGE and ADW1. No user pointer or caller-provided
physical address/counter is part of the UAPI. FPGA state machines and the
existing serialized typed clients remain responsible for protocol order
and command semantics; this is a second, narrower resource boundary, not
an alternative to the durable journal or the independent AFSM guard.
A kernel wrapper must check protected device ownership and caller
credentials for every ioctl, including inherited/passed file descriptors,
serialize under its lifecycle mutex, use ordered full-width readl/writel
on only claimed exact-map resources, and provide bounded access/error
handling. Never use an unbounded bus read if a missing clock could hang
it. Emergency revoke must operate independently of that bus and of user
space; watchdog/bridge isolation remains fallback. No user reset ioctl.

The independently protected snapshot must establish exclusive lifecycle,
exact loaded bitstream and reviewed generated map, current kernel boot,
coordinated reset event, nonzero session identifier, healthy bridges and
watchdog, and the still-virgin reset proof when requested. A file named
`menu.rbf`, PID scan or boot ID alone cannot prove these. Initial open
requires two complete exact AFSM virgin reads (version 3, initial sequence,
held/drained/no owner/fault, both nonce domains fresh) and ATB2 identities,
bracketed by two independent same-receipt snapshots. After opening, the
receipt must remain byte-identical across every access, with all required
flags still set. Freshness may go false but must never become true again.
Any ambiguous I/O or changed protected lifetime fences the lease permanently
and requests independent revocation once. Invalid caller input, wrong
file token and unsupported ports are rejected before touching the device.
A normal close also revokes; it is NOT proof of drained/committed media.
The kernel may create a new core only after actual coordinated reset and
new protected session under exclusive control. The journal additionally
rejects stale/reused events across process lifetimes.

## Implementation plan

1. Specify fixed-width UAPI and kernel-portable policy, named
   `Software/driver/atlas_hps_transport_uapi.h` and
   `atlas_hps_transport_core.{h,c}`. Use actual relative register maps;
   capability/profile pins in protected backend, no physical mapping.
2. Test-first C harness enumerates every relative word and direction,
   plus incorrect version/pins, dirty AFSM, wrong token, no repeated
   open, reserved bytes, malformed commands, receipt theft, expiry/revoke,
   mid-operation lifetime change, lost read/write/ack and sticky loss.
   Compile with strict host warnings and sanitizers; compile mutants to
   demonstrate actual negative-path coverage.
3. After the core passes, implement a small userspace client over a
   supplied ioctl transport and verify that the existing AFSM/ABR1
   adapter can consume the receipt and exact relative word callbacks.
   Do not expose an actual device pathname until the kernel driver and
   generated map are separately qualified.
4. Future target: kernel platform wrapper, independent protected reset
   primitive and configured image receipt, exclusive resource registration,
   credential enforcement, actual generated map & fit/STA/CDC review,
   then physical test. Not part of this source-only acceptance.

## DOS2cg2: exact Linux character-device wrapper and clients

`atlas_hps_transport_chrdev.c` supplies the actual Linux `miscdevice`
open/ioctl/release/removal integration. Registration is kernel-only,
requires a separately qualified provider and its authorization callback,
and does not take place in module init. The node is mode 0600; the
provider must define the dedicated service credential/policy, and initial
user namespace plus the pinned `struct file`, TGID and credential are
checked on every operation. Foreign inherited/passed descriptors cannot
transmit anything. Losing the actual owner's credential/provider policy
permanently fences the session. Closing or unregistering requests one
independent revoke even before the first open. Open-file references
keep the wrapper alive across removal; provider context is not accessed
after unregister returns. No mmap/read/write/seek/reset handlers.

The small fixed-size ioctl buffers use kernel `copy_from_user_nofault` /
`copy_to_user_nofault`, avoiding a user-triggered page-in under the
lifecycle mutex. The client must initialize/prefault these buffers. Bad
input copy issues no device operation; a failed output copy after even
a seemingly read-only operation can have advanced AFSB's data cursor,
so the lease is permanently fenced without repeat. `compat_ptr_ioctl`
uses the same fixed structures; word/receipt/control sizes are 32/128/16
bytes and the command encodings are statically checked in the core for
both x86 and ARM compilation. See [Linux ioctl interface guidance](https://www.kernel.org/doc/html/v6.9/driver-api/ioctl.html),
[Linux misc-device contract](https://docs.kernel.org/driver-api/misc_devices.html),
and the [v5.15 nofault user-copy source](https://github.com/torvalds/linux/blob/v5.15/mm/maccess.c).

The host client `Software/tools/atlas_hps_device_client.c` wraps an
already authenticated exclusive transport (the supplied FD callback
makes one ioctl call, never retries). It validates the initial fresh
receipt against the expected boot, image and map, remembers the exact
receipt, validates every relative response, and permanently fences on
ambiguity or malformed/changed reply. It supplies explicit existing
AFSM, ABR1 platform, AFSB/AFGE and ADW1 callbacks; live storage and exact
code witnesses must be separately supplied. The independent physical
provider is still required: a caller cannot choose reset counter, session,
or manufacture live authority from a staged identity. The Python ATB2
loader uses a narrow `KioRegisterBus` over the same C client; this avoids
Python automatic EINTR retry of effectful ioctls. No actual device
pathname is opened automatically. The C client must outlive the
service/AFSM bridge and the process owns its FD through final close.

Tests use actual ATB2/ATO2 capability/typed RTL, actual independent AFSM
v3/board authority, and pinned native CPU + three relative device ports
through the real protected C dispatcher and user client. The fixture
mirrors only observed AFSM owner/lease and raw drain/freshness; its
platform reset event, kernel boot, exact configured image/map and emergency
backend are explicit synthetic test stimuli. The generic Linux module
build and ARM cross-build do not qualify the actual DE10-Nano kernel.
The current native save uses thousands of relative words and protected
observations. The per-call kernel overhead needs measurement on the
Cortex-A9. A later bounded typed batch for frame I/O (never arbitrary
physical address ranges) may reduce syscall overhead, after unchanged
error/identity/ordering semantics and real board statistics are verified.
