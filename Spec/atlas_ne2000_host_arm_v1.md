# M6n2d15e — reproducible Cortex-A9 host library and actual RTL co-simulation

This is the production **source-level host library**, not an installed HPS
driver or an authorization source. Hardware target: DE10-Nano's ARM Cortex-A9
HPS; see the project's [board manual](../Doc/DE10-Nano_User_manual.pdf).
No new NIC registers, physical addresses, Ethernet traffic, or bitstream.

## Build and verify

The explicit archive manifest in
[build_atlas_ne2000_host_archive.py](../Tools/build_atlas_ne2000_host_archive.py)
contains all ten C translation units: host driver, packet runner, lane
service, frame service, offline loop, bus guard, authority observer,
authority monitor, bulk service and Linux lifetime allocator. No fixture
main or test transport is included. The build selects an explicit compiler
and archiver. ARM target uses Cortex-A9, VFP/NEON and hard-float. Each
resulting object must be an ARM ELF32 little-endian EABI5 relocatable.
Deterministic archive mode and exact member order are checked; the new
output is created without replacing another file. The archive is
linkable C code, not a standalone executable or a boot image.

```sh
python3 Tools/build_atlas_ne2000_host_archive.py \
  --target armv7 --cc arm-linux-gnueabihf-gcc \
  --ar arm-linux-gnueabihf-ar --output /tmp/libatlas-ne2000-armv7.a
python3 Tools/test_atlas_ne2000_bulk_cosim.py \
  --cc arm-linux-gnueabihf-gcc --qemu-arm qemu-arm \
  --archive /tmp/libatlas-ne2000-armv7.a
```

The same build accepts `--target native --cc gcc --ar ar`. The co-sim
runner links the entire archive into **both** a typed bulk fixture and
the Linux ledger fixture, rather than silently building another set
of sources. The runner rejects absent archives and the combination
of a prebuilt uninstrumented archive and source sanitizer coverage.
It uses the actual existing authorized NIC RTL with independent host
and NIC simulated clocks, no NIC software model in its place.

```mermaid
flowchart TD
 S["10 production C modules"] --> B["ARMv7 hard-float objects"]
 B --> A["Deterministic static library"]
 A --> C["Typed C fixture in QEMU Cortex-A9"]
 A --> L["ARM ledger fixture in QEMU"]
 L -->|Allocated lifetime| R["Actual authorized NIC RTL"]
 C <-->|Typed fixture pipes| R
 P["Physical HPS provider and kernel: still open"] -.-> R
```

The shared [test target selector](../Tools/ne2000_host_test_target.py)
requires actual ELF32 little-endian ARM EABI5 hard-float executables,
valid program-header table, at least one load segment and no
PT_DYNAMIC/PT_INTERP. It uses QEMU user-mode explicitly with
`-cpu cortex-a9`; no implicit native fallback. The test binary includes
its own C library (static link); this removes dependency on a particular
target dynamic loader, not dependency on a compatible target Linux
kernel. Local sanitizer runs remain separate from static QEMU runs.

## Verification

Tool versions: Debian GCC 14.2.0 (14.2.0-19cross1), binutils 2.44-3,
ARMhf glibc 2.41-11cross1, QEMU user 10.0.13, Icarus Verilog 12.0.
Two separate ARM archive builds were byte-identical, SHA256
`fb223044689843f47e1e84294e5516a8508af018db528983556a7dd28ea4ff58`.
All ten object attributes report ARMv7 and VFP register arguments
(`readelf -A`). The library has no test main, socket or process-launch
dependency; Linux file syscalls are scoped to the existing ledger.
The wrong target build produced no archive and trying to reuse an
output filename preserved the existing file.

- Explicit ARM static fixture target: 17 checks, actual static ARM
  executable runs; 13 incompatible actual/mutated ELF artifacts rejected
  before execution, including native/dynamic ELF, malformed headers,
  soft-float and interpreter. A separate CLI negative rejects simultaneous
  QEMU/static and native sanitizer modes.
- ARM bulk unit: 35,063 checks, 15 injected faults, 14 semantic mutants
  rejected. ARM Linux lifetime unit: 225 checks, 24 concurrent allocations,
  process death at three commit boundaries, nine mutants rejected.
- On actual NIC RTL, six direct-source ARM co-sim ratios and independently
  six whole-archive ARM ratios (5:7, 7:5, 3:19, 17:3, 5:5, 11:13)
  each give **1,788,974 RTL / 167,268 C checks** with identical actual
  transaction counts and six independent ledger-reserved cold lifetimes.
  Per six-ratio suite: twelve real RX frames, thirty TX frames and exact
  accepted offer/held peek/consume; wrong high tag, revoked held reply,
  actual owner cancellation and fresh lease without old replay.
- Native full-archive ratio 5:7, both native unit/mutation suites, native
  ASan/UBSan unit suites and source co-sim at 5:7 passed. Icarus retains
  its existing nonfatal constant-select warning from RX plan.
- All 97 timing preflight Tcl mock fixtures pass (89 reject).
  No new synthesis, Quartus/TimeQuest timing or board test.

```sh
python3 Tools/test_ne2000_host_test_target.py --cc arm-linux-gnueabihf-gcc --qemu-arm qemu-arm
python3 Tools/test_atlas_ne2000_bulk_service.py --cc arm-linux-gnueabihf-gcc --qemu-arm qemu-arm --mutations
python3 Tools/test_atlas_ne2000_lifetime.py --cc arm-linux-gnueabihf-gcc --qemu-arm qemu-arm --mutations
python3 Tools/test_ne2000_authorized_constraints.py
```

## Remaining physical integration

QEMU user-mode executes the actual ARM instructions and forwards Linux
syscalls to the host; it does not emulate the DE10-Nano's actual HPS
peripherals, MMIO, physical clocks, firmware or reset wiring. The next
hardware-integration step must supply a protected bounded typed provider
with hardware-qualified edge acceptance, independently proven raw NIC
and grant peer transitions, true owner drain, a real nonrollback
board-bound lifetime source, and reviewed physical HPS endpoint/privilege
mapping. Verify the actual board kernel ABI (including time64/stat
fallback), routed CDC timing, Quartus fit and actual HPS/ETH0 separately.
No deployment or physical completion follows from this archive.
