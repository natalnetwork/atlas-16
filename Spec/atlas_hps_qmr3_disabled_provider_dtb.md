# Source-only QMR3 resource node (AFSM5 / Document45 R7)

This is a deliberately **disabled** node, not a device driver, boot
image, provider registration, MMIO access or FPGA release. It combines
the previously independently reviewed protected DE10-Nano base DTB
with the exact generated QMR3 from the R7 fit-only source kit.

The five absolute platform resources are emitted in the order of the
actual protected driver names (not rounded to a large MMIO window).

| Resource | CPU base | Length |
|---|---:|---:|
| atb2 | 0xff240000 | 0x100 |
| afsm | 0xff240880 | 0x80 |
| afsb | 0xff240400 | 0x400 |
| afge | 0xff240800 | 0x80 |
| adw1 | 0xff240900 | 0x80 |

The exact raw map digest is
f2cf934da68678cc4a288dd62d036e274f99e86538defa7a53c00e6ea535272c.
The candidate node /atlas16-kio@ff240000 has status disabled and
a deliberately distinct candidate compatible string. It includes
the same reserved DDR memory-region phandle; the original disabled
DDR owner remains unchanged. No interrupt, arbitrary resource,
automatic bridge enable, or alternative root is introduced.

Actual DTC compiled and fdtget compared **every node/property** to
the pinned protected baseline. The only addition is the exact disabled
node. Base SHA-256
f491f2189c211de3af58f8c24a3e7361d1f042648fea5cca90d78b8d2bbac3e3;
candidate SHA-256
42d81b1cd74482d2c9a7f44e3009346ea3348c00c30b8006d3c997b271c78209.
Existing upstream DTS warnings persist. Nine mutations (including
enabling the candidate/old owner, widening aperture, wrong names/hash,
extra resource, missing reg, bridge auto-enable and changed DDR
reservation) are refused.

Independently extract the actual DTB reg/reg-names bytes into the
portable C atlas_kio_map_validate_profile contract. The exact QMR3
validated with profile 5; shifted base, wrong length and duplicate
port ID all refused. This is real compiled metadata validation,
not a kernel probe or board access.

Reproduce using existing pinned DTB and preprocessed DTS plus exact R7
source kit, pinned DTC and fdtget:
```sh
python Tools/test_atlas_qmr3_provider_dtb.py candidate.dtb candidate.pp.dts \
  Atlas16-Document45-HID-Fit-R7.zip /tmp/atlas-qmr3-disabled \
  --dtc /path/to/dtc --fdtget /path/to/fdtget
```
If the hosttools fdtget was extracted from the earlier toolchain, set
its library search path to the same extracted libfdt. No actual SD
or FPGA operations occur. Before a physical provider can be registered,
the board build must pass timing, the actual RBF/boot pin and handoff
must be pinned, and independent resource ownership, reset/drain,
continuity/watchdog and revoke must be demonstrated. Never enable this
candidate node merely because its static resource metadata validates.
