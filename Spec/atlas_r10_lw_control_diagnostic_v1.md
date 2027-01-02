# R10 proposed restricted LW bridge-control diagnostic

R9 established a live reset-held GP status channel, not full
provider readiness. The existing full R8 bridge transition policy
continues to require all ten independent facts, including actual
LW and DDR drain. Five file-quiescence bits are false in the R9
held profile. We do not translate that observed profile into a
full drain grant.

The next experimental milestone is a one-shot **control plane
only** diagnostic: leave every FPGA-to-DDR, full HPS-to-FPGA and
FPGA-to-HPS bridge disabled. Under an independently qualified
exclusive boot worker, permit exactly one LW bridge open and one
close, with no access to any address behind it. No ROM data,
CSR, provider, guest, framebuffer, DMA test or arbitrary MMIO.
Observe exact isolated scope and independent prerequisites before
the first GP epoch, open once, observe LW-only scope and two new
GP epochs, close once, and observe isolated scope and another
fresh epoch. Every GP callback is surrounded by independent
scope/fact observations. No retry or emergency reset after loss;
fence admission and keep ownership until a separately qualified
safe retirement.

The callback supplies eight independently qualified facts:
exclusive owner, exact image, protected pinned boot, exact fitted
map, no access to/interoperation with any LW aperture, cold empty
LW (not generic file quiescence), no alternate master able to
access the aperture, and a fail-stop hold. These are not supplied
by userspace or derived solely from the observed GP bits. The
kernel adapter and a separately reviewed diagnostic boot profile
must establish them before any real effect. The fixture supplies
synthetic observations; no claim that the actual target presently
satisfies these prerequisites.

## Verified portable policy

`Tools/test_atlas_lw_diag.py`: 795 x86 and emulated Cortex-A9
groups, identical output SHA-256
`1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4`.
195 independent scope/fact observations, 188 GP checks and 12
GP request writes in the normal run; exactly two *simulated*
bridge effects. Every individual observation and GP check fails
closed when injected; missing facts, unexpected scope, state
loss, stale/failed/unexpected effect and changed held profile
all refuse, no second effect upon uncertain first effect,
no repeat from any terminal state. Six independently compiling
weaknesses rejected. Original full R8 bridge transition fixture
passed unchanged. R9 physical image and its source remain
unchanged. No real bridge or aperture action, no target boot
candidate, no M10 or RC1 release.

## Separate restricted DTB and source-only target adapter

The exact R9 DTB (SHA-256
42d81b1cd74482d2c9a7f44e3009346ea3348c00c30b8006d3c997b271c78209)
supplies a separate candidate metadata tree. The existing manager,
all four bridge nodes, HPS clocks/resets, UART0, watchdog, reserved
memory and disabled provider node are unchanged. Disable optional
Linux nodes including both working MMC and Ethernet interfaces,
the AMBA DMA controller subtree, USB, GPIO, I2C, UART1, ECC and
LED nodes, leaving only the necessary control/boot infrastructure.
This intentionally leaves the boot loader free to read its pinned
kernel/DTB from SD before Linux starts. It does not prove that
an alternate physical master is idle or incapable of issuing any
transaction. All original nodes/properties compared, except the exact
15 status changes and an isolated diagnostic marker; original FDT
memory-reservation table preserved (0x0, 4 KiB). The candidate
digest is 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2.
Twelve mutated trees rejected, including reenabled provider and
DMA/USB/Ethernet/MMC, bridge auto-release, altered memory reservation,
unexpected resource and changed boot arguments.

The source-only kernel adapter requires an explicit opt-in
`CONFIG_ATLAS16_R10_LW_CONTROL_DIAG` (not currently linked by Kconfig).
It checks the exact fitted R9 image digest/size, same-thread owned
manager and bridge handles, pinned handoff, boot marker, compiled
restrictions and disabled nodes at every observation. Six external
independent prerequisites remain mandatory; the caller providing
these facts does not yet exist. No raw fabric aperture access.
The only bridge effects are `fpga_bridge_enable(owner->bridge[0])`
and `fpga_bridge_disable(owner->bridge[0])` on the exact observed
LW bridge, using the existing driver. On any uncertainty both
manager and bridge hold flags remain asserted; their ordinary
release and full transition APIs refuse until separately qualified
retirement. No automatic reset, close or retry after failure.

Actual ARM objects were compiled with the pinned 5.15.1 R9 kernel
configuration headers and cross compiler; the separate opt-in
object has exactly one direct call reference to each bridge
operation using the zero-offset bridge pointer, hard GP functions,
and no ioremap, readl/writel, firmware load or provider calls.
Default build without the opt-in compiled an inert object with
no bridge or GP effect references. This is an object-only build,
not a linked kernel, an actual boot authorization, a qualified
no-other-master fact or a physical transition. Full previous R9
image and its source stage remain preserved. The same 795-group
portable diagnostic and six compiling mutations passed after
the target-source changes.
