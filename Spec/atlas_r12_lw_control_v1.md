# R12 supervised LW control-plane experiment (development fixture)

R11 physically observed CPU1 held in reset and CoreSight ETR
idle, along with all earlier peripheral reset and GP checks.
This is not a full alternate-master or LW-drain grant.

## Prevent and independently observe absence of fabric mappings

The [Cyclone V HPS address map](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/register-address-map-for-cyclone-v-hps)
places full HPS2FPGA slave addresses at 0xc0000000–0xfbffffff
and lightweight slave addresses at 0xff200000–0xff3fffff.
These are distinct from the HPS bridge control and FPGA manager
registers. The R12 diagnostic kernel denies *all* mapping requests
overlapping either aperture, including partial, overflowing and
out-of-range intervals. The guard is an explicit build opt-in,
sticky on first denial, never reset in a boot.

Source-pinned ARM short-descriptor kernel insertion sites:
dynamic ioremap PFN before static-map reuse and section mapping;
generic vmap of physical range; initial/static/late create_mapping;
fixmap including early mapping; early_ioremap admission;
remap_pfn_range_notrack and individual user PFN insertion.
The exact single-core configuration excludes LPAE, HIGHMEM,
PCI, VFIO, UIO, XEN, transparent huge pages, devmem, modules,
and debug early UART mappings. The pinned bootloader source
does not use any fabric window. No claim of general Linux
sandboxing or protection from malicious privileged software.

The independent ARMv7 page-table walker checks TTBCR=0 and
the actual TTBR0 16 KiB table identity against init_mm;
requires one CPU and a kernel worker using init_mm. It examines
all 4096 L1 entries; for coarse tables it reads 256 L2 hardware
descriptors only from validated kernel RAM. Sections, including
PXN, small and large pages are decoded; supersections refused.
No physical fabric reads or writes. The mapping guard is checked
before and after the walk; CP15 table identity must remain exact.
A failure denies rather than inventing an empty mapping result.

16,415 pure span cases pass identically on x86 and emulated A9,
six compiled mutations rejected. 303,700 ARM short-descriptor
test cases pass identically, five compiled mutations rejected.
Actual five ARM mapping objects and the walker object compile.
The passive R12 kernel is linked: 7,374,320 bytes, SHA-256
7b4b88d05d9a18f0357cdad0cb6f05c8f14642dc25accb40b58f2d253961febf.
No LW effect caller, physical page-table observation open.

## Per-boot operator scope and trusted handoff

A real control-only test requires the supervising operator to
remove external debug access (USB-Blaster/JTAG disconnected),
fully power-cycle the board and authorize the particular run.
The kernel cannot measure physical cable disconnection. A
UART challenge is the operator's explicit statement for that
one boot only, not a password, cryptographic attestation or
unconditional hardware proof. Do not accept a previous UART
log, a default marker or the test fixture challenge as permission.
The final test image needs a distinct per-image challenge and
separate operator authorization, with observed fresh boot.

The source-only U-Boot adapter checks the exact pinned images,
the completed final MMC shutdown and an isolated CPU1/bridge
readback, then accepts only the 16-character challenge followed
by CR or LF within a bounded 60 seconds. No command shell,
memory commands or media operations. The adapter rechecks
isolation and fills an initially all-zero 32-byte receipt in
a preallocated FDT property in RAM. A bad byte, absent token,
expiry, malformed receipt or missing witness fails closed.
The fixture's source and compiled objects do not grant
permission to boot or enable a bridge.

299 portable receipt/token cases pass on x86/A9, seven compiling
mutations rejected. Two actual ARM U-Boot objects compile;
bounded input and RAM-only FDT receipt linkage checked.
The exact R12 fixture DTB modifies only the diagnostic marker
and zeroed receipt placeholder; three mutations rejected.
No user-accessible general-purpose serial shell.

## Independent one-shot authority and lifetime

Runtime authority must independently qualify pinned boot chain,
fitted map/RBF identity, live mapping guard and page-table walk,
operator cold-cycle and DAP-disconnected attestations, the
same-boot powered preconfiguration and reset-held bridge path,
stable peripheral resets, CPU1 held, ETR disabled/drained,
and actual same-worker fault hold. An immutable receipt is
bound to the current attempt. Any missing or changed observation
sticks; no retry or authority reset. Only the existing GP/LW
one-shot can call the two exact bridge-control operations.
The kernel worker must park indefinitely if ownership is held
after uncertainty; ordinary release is forbidden.

Pure authority fixture: 89 cases equal on x86/A9, nine compiling
mutations refused. Actual ARM source-only six-object integration
compiled; the R12 branch uses the one-shot's fresh GP epoch,
not the earlier R9 GP observer, checks the actual scopes and
retains both references on uncertainty. The default adapter is
inert. All full HPS-to-FPGA, FPGA-to-HPS and FPGA-DDR effects
remain prohibited; no peripheral provider or guest admission.

All R12 candidates remain unqualified for hardware until
separate supervised operator scope and approval.

## Linked offline fixture (2027-01-02)

The actual pinned ARM kernel and SPL/U-Boot build completed.
Fixture zImage 7,376,424 bytes, SHA-256
`81d33d648896d4f93b86116ac4481ca108773fb4f04eb8689014dfdcac03536d`;
DTB 21,109 bytes, SHA-256
`e925fbb56228fc824607f29cba5727538b6d45cc17d66a0cddfba1194c1dbbc6`.
SFP 463,661 bytes, SHA-256
`969a2e29023082d359142415c7fb951f93bcfadaee141e8cd891b7573337295d`.
The existing one-shot GP/LW regression (795 groups) and GP epoch
regression (104 groups) passed on x86 and emulated Cortex-A9;
all twelve compiling mutations were rejected. The profile is
R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT. The fixture challenge is
not a physical operator receipt. No SD image, hardware boot,
bridge transition or payload transaction was performed.

The subsequent regular-file packaging check passed: 70,254,592-byte
fixture, SHA-256 `c5332078a4154f0d42b8ea2463dcce04c79c201c1795f443c28c62626f406648`.
Four identical SPL copies, exact kernel/DTB FAT readback, fsck
exit 0, six image-structure and all metadata mutations refused.
Filename requires NOT-FOR-BOOT; no media accessed.
