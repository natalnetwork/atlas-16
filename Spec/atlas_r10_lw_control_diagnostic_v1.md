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
