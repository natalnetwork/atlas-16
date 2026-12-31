# DOS2cg3c2b — pinned, separate target-kernel build candidate

## Objective
Compile the existing protected transport for a reproducible 32-bit
SoCFPGA Linux 5.15.1 source without trusting the old stock diagnostic
kernel. Use the official MiSTer-v5.15 source family pinned by Git commit,
not an assertion that it reproduces the older already-booted image.
Do not install, boot or flash anything. The actual bridge/reset/
continuity/drain provider and fitted image remain mandatory.

## Plan
1. Pin the exact official source archive by commit, length and SHA-256;
   validate before extracting bounded regular archive members and
   safe in-tree links into a new staging directory. Keep source and
   binaries out of this project repository.
2. Stage only the exact existing Atlas16 transport driver sources at
   an isolated in-tree directory; add its Kconfig/Makefile entries
   to the pinned source. No changes to the user's boot media.
3. Derive a dedicated configuration from the pinned MiSTer_defconfig
   with the required SoCFPGA manager/bridges/Atlas16 and common storage,
   filesystem, USB and network drivers built in. Disable raw physical
   memory access, loadable modules, alternate FPGA-region/overlay,
   UIO, kexec and debugfs for this candidate. This is a separate
   protected profile; not a compatibility guarantee for stock MiSTer.
4. Verify the actual resolved `.config`, compile the real 5.15.1 ARM
   transport and, if the available compiler/toolchain permits, the
   full standalone kernel image. Do not equate any build with a
   qualified boot; no board driver is automatically registered.

Test first: source-staging mutations, refusal to overwrite, canonical
config parser, missing/duplicate/unsafe settings, target ABI/compile
regressions. Existing historical diagnostic image is untouched.

## Actual target-source build result (source candidate only)

Official source: [MiSTer-devel/Linux-Kernel_MiSTer, pinned commit
5fcfae36975b217f6ab82b501065f3b13173ae15](https://github.com/MiSTer-devel/Linux-Kernel_MiSTer/tree/5fcfae36975b217f6ab82b501065f3b13173ae15).
The official archive is 217,259,590 bytes,
SHA-256 `fda82daa065b08bd0e43b472f4e14cb833e0e1ed54065d86dd25eaf72e107f83`.
This pins a new 5.15.1 source family build, not the existing diagnostic
booted binary. The actual ARM objects and finally the full kernel
linked and produced the separate release **5.15.1-Atlas16-protected**.
The versioned [build review](atlas_hps_protected_target_build_v1.json)
records exact sources, resolved config and image/DTB SHA-256, with
physical and boot qualification always false.

Actual toolchain: Debian GCC 14.2.0-19 cross and host, Binutils 2.44,
flex/bison/bc/m4/lz4 and fdtget. On 5.15 the kvmalloc/kvfree declarations
require linux/mm.h. The compiler option probe on this hard-float-default
cross GCC rejected plain ARMv7 without an FPU, incorrectly selecting the
older architecture fallback; explicitly using soft-float in the kernel
compiler command fixes the probe without changing the Cortex-A9 ISA.
The first full links also revealed stock wireless drivers whose global
symbols collided when former modules became built in. The dedicated
wired Ethernet candidate removes WLAN/WIRELESS/802.11 and the Xbox
wireless dongle driver (which otherwise depends on an 802.11 helper).
USB HID, mass storage, MMC, ext4, FAT/VFAT and SoCFPGA Ethernet are
verified built in. This intentionally does not promise WiFi or Xbox
wireless dongle support. A final compression-tool dependency (lz4c)
was supplied, then the verified unchanged object/config build resumed
through zImage. The old upstream/stock compiler warning classes
(including C90 declaration-after-statement in isolated GNU11 portable
cores, other old source warnings, and linker segment warnings) remain
visible; successful link is not proof of kernel boot safety.

Result: ARM EABI5 linked vmlinux; real protected manager/bridge symbols
present. zImage **7,118,072 bytes**, SHA-256
`32329d0e77e4e553525d38c1963593afdafe9bde5f60d5db6f965927a127e97e`.
Resolved config SHA-256
`b485bf0fa50b6e632596e94820e35fa2e9904158f498d443df4214b40efe3837`.
The actual compiled kernel does not have a registered qualified board
provider. Do not boot or flash this image. The separate candidate DTB
has an explicitly disabled DDR owner. No boot image/preloader update,
physical bridge commands or FPGA programming took place.

## Reproduction on a build host

Acquire the pinned archive from the official codeload URL in
`Tools/prepare_atlas_protected_kernel.py` and provide an installed ARM
Linux cross compiler, host GCC, flex, bison, m4, bc, lz4/lz4c,
make and the compiler's ordinary dependencies. Keep source and build
output directories separate and new. For example (paths are examples,
not a device or media):

```sh
python3 Tools/prepare_atlas_protected_kernel.py stage \
  mister-pinned-source.tar.gz atlas-protected-source --bridge-readback
python3 Tools/build_atlas_protected_kernel_candidate.py \
  atlas-protected-source atlas-protected-build \
  --cross-prefix arm-linux-gnueabihf- \
  --cc arm-linux-gnueabihf-gcc --hostcc gcc --jobs 8 --full
```

If only the final compression tool is missing, repair the host tool
availability and use the explicit `--resume-zimage` option on the
verified unchanged build directory, rather than overwriting it.
Hashes identify the observed build; absolute debug paths and kernel
build timestamps may differ between hosts. The procedure does not
claim bit-for-bit independent reproducibility or physical boot proof.
