# DOS2cg3c2d — distinct protected DTB source candidate

The previous diagnostic boot DT deliberately did not bind the
FPGA→SDRAM bridge. This new source-only candidate derives from the
exact pinned official target kernel DTS. It declares the four actual
bridge driver nodes available and the manager available; those declarations
are NOT bridge-traffic enable commands. Automatic bridge-enable DT
properties are explicitly deleted; the patched target drivers also
reject such properties before probing. The separately owned provider
is not yet present, and no new provider/MMIO node is instantiated.

Keep the proven diagnostic reservation description (128 MiB at
0x30000000, no-map) in the new source, with an explicitly disabled owner
node until the actual generated QMR1 and independently protected
platform provider exist. Disable MiSTer framebuffer/SPI paths and
generic FPGA region in this dedicated candidate. Preserve the underlying
target board, wired Ethernet, USB, MMC and memory geometry; never invent
physical pins/addresses or a preloader handoff mask. The source marker
distinguishes this nonboot-qualified profile from the old diagnostic
profile. The existing diagnostic boot media stays untouched.

Acceptance: compile original and candidate through actual pinned
kernel's DTS include tree, use FDT properties and a tree comparison to
verify exact intended deltas, unique declared bridge roles, no
automatic action, no-map reservation and disabled owner/alternate
paths. Exercise mutations with separately copied DTB files. This is
not an SD image, a new U-Boot, loaded kernel, preloader proof, physical
reset/bridge state, or permission to access DDR.

## Compiled result

`Tools/prepare_atlas_protected_dtb.py` verifies the three original
DTS/include hashes, compiles baseline and candidate using the actual
pinned kernel DTS source and DTC built with the ARM target kernel.
It compares every compiled node and property (raw bytes) with the
expected exact deltas. The kernel DT compiler emitted nonfatal
preexisting source warnings; no unexpected extra candidate change
was accepted. The actual candidate DTB is 20,490 bytes, SHA-256
`f491f2189c211de3af58f8c24a3e7361d1f042648fea5cca90d78b8d2bbac3e3`.
Baseline DTB SHA-256
`1e9655be4a7eb48d87030467810d77277b645d5fcb1c0118d0650caa2a074d1a`.
Four bridges and manager declared okay, no automatic bridge-enable
property, no-map reservation and disabled owner, alternate paths
disabled, all other node/property bytes unchanged. The actual DTC
output was verified with fdtget; 14 independently mutated compiled
DTBs (including auto-enable and auto-disable, reservation, active
owner, alternate region/SPI/framebuffer, missing marker and memory
geometry) were rejected. No bootable image or device operation.

```sh
python3 Tools/prepare_atlas_protected_dtb.py atlas-protected-source \
  atlas-protected-dtb --cc gcc \
  --dtc atlas-protected-build/scripts/dtc/dtc --fdtget fdtget
python3 Tools/test_prepare_atlas_protected_dtb.py atlas-protected-dtb \
  --fdtget fdtget --fdtput fdtput
```

The previous diagnostic boot profile and its existing SD remain
unchanged. The next prerequisites are independently reviewed early
boot port isolation and handoff, the actual dedicated board provider
with coordinated reset, sticky independent loss/drain/watchdog,
exact generated QMR1 and fitted RBF, then physical acceptance.
