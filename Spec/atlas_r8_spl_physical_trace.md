# R8 actual isolated boot — early SPL trace R2

The first physical isolated image was written to the expressly authorized
spare SD and compared byte-for-byte. Its cold-start UART output consists
of four occurrences of `U-Boot SPL 2017.03 (Dec 31 2026 - 00:00:00)`.
No `Trying to boot from MMC1`, main U-Boot, bridge readback or Linux
marker appears. The existing strict reviewer correctly refuses it. Four
banners are consistent with retries, but neither the exact reset origin
nor an SDRAM, watchdog or MMC fault has been proven.

In the pinned SPL source and actual ARM object, the console banner is
followed by SDRAM MMR setup, calibration and size checking, before final
bridge assertion and return to the next SPL stage. The original build
contains the explicit failure messages but none were received. The R2
trace inserts short UART messages after the existing console setup and
around those operations. Every inserted line can be removed to obtain
byte-identical original source; all existing register actions and gates
remain unchanged. The trace records the last completed marker, not a
proof of cause, and adds UART timing overhead.

The actual ARM build and protected-source verifier passed. The generated
SFP was checked for four equal copies and valid headers/CRCs. Only the
first 262,144 bytes of the A2 firmware area are replaced in the original
image; the original second-stage U-Boot, all partition metadata, FAT,
Linux and DTB bytes are identical. Five mutated SFPs fail the shape
checks. The resulting image is 70,254,592 bytes, SHA-256
`fd220d424869fe8ba5fcbc507787cd914a012dedb10240061d8533975913a6ba`.
No FPGA bitstream is present. This is a diagnostic-only image; the
physical test remains open. No device admission or bridge release may
follow from markers alone.

## R2 physical result and R3 handoff trace

Twenty complete captured R2 attempts each reached all twelve markers,
including the return from PHY calibration, RAM-size comparison, final
bridge assertion, and `BOARD INIT RETURN`. None reached the ordinary
MMC boot announcement. A control cold start of the known-good MiSTer
card on the same DE10-Nano and UART reached U-Boot, reported 1 GiB DRAM,
and booted Linux. These observations do not qualify the Atlas image,
but shift the diagnostic focus past SPL board initialization.

Actual ARM disassembly shows `_main` next calls `spl_relocate_stack_gd`,
changes stack/global-data pointers, clears BSS and enters `board_init_r`.
R3 adds bounded UART-only markers before/after the GD copy and driver
model fixup, after stack relocation and BSS clearing, then around
`board_init_r`, `spl_init` and boot ordering. The raw marker routine
uses only existing UART0 LSR and transmit byte accesses, no global-data
or driver model, with bounded polls. R3 also reports the actual
SDRAM size value; R2 did not report its numeric value. Source reverse
comparison, actual ARM build/disassembly and resulting media checks
passed. The R3 image retains the original image everywhere except four
SPL copies; SHA-256 `9a43bab9a26156ee9f6a4d5974e6a294a90c15064159e1ae65bf9c3b9e3f8ab7`.
Physical R3 result remains outstanding; no FPGA image or admission.

## R3 physical result and R4 SPL init trace

A separately authorized 16-GB SD reproduced the failure. All twenty
complete analyzed R3 attempts explicitly reported 1,073,741,824 bytes
and reached handoff marker 21 (`SPL_INIT BEGIN`), but not marker 22.
Global-data copy, DM pointer fixup, DDR stack switch, BSS clear and
`board_init_r` were reached. SD capacity is not the demonstrated cause;
no MMC boot message was seen, so neither the MMC path nor the main
U-Boot image was yet reached.

R4 observes the specific `spl_common_init` FDT and DM paths, including
pointer/expected FDT magic and return values using the bounded existing
UART0 marker routine. Direct FDT magic is read only if the pointer is
the expected linked BSS-end location. The ELF and appended DTB were
also statically inspected: the generated padding positions the FDT
magic exactly at `__bss_end` in the R3 artifact. This does not prove
its runtime value. No FDT or DM control-flow change in R4. The actual
ARM build and existing pinned verifier passed, along with reversible
source-marker differences and strict preservation of all media bytes
outside the four SPL copies. R4 image SHA-256
`bf19301220377b376ed8a52384f688db3c79d3f57b0fde18a521691baa400ea0`.
Physical R4 result open. No FPGA image or device admission.

## R4 physical localization, R5 correction and real isolated boot

R4's twenty complete physical traces reached valid FDT magic
`d00dfeed`, FDT setup return 0, root bind return 0 and root probe
return 0. They stopped at `PLATDATA BEGIN`. In the actual linked R4
SPL map the `.u_boot_list_2_driver_info_1` and `_3` zero-length
sentinels both have address `0xffffc264`. No driver-info entry exists.
The disassembled GCC 14.2 code nonetheless enters the loop before
checking the end. The next linked object at that address is the DOS
partition driver, of a different type. The actual original main
U-Boot also had equal driver-info boundaries and the same missing
entry guard. Pointer subtraction of the separately declared zero-sized
C objects does not express the linked array's runtime identity.

R5 uses opaque integer section boundaries, rejects reversed or
mis-sized ranges and checks `pos < end` before reading any entry.
The actual linked ARM disassemblies in both stages retain the
pre-dereference branch for empty/reversed ranges; the SPL and main
maps still show equal start/end. Seven host fixture cases compiled the
actual patched source with mock bind calls (empty, reversed, mis-sized,
nonempty and existing error semantics). Only both bootloader stages
change within the A2 partition, the actual kernel/DTB, FAT and MBR
remain byte-identical. Actual ARM isolation verifier and SFP CRCs pass.
R5 image SHA-256
`bc4a336149392fc3fe8839bb7747d94fc7b63f667d39bac03c0de1d56fc35b10`.

Real 16-GB test card: the same previously verified A2 partition was
updated and read back, the FAT/MBR bytes compared unchanged. On the
user-performed cold start R5 reached `PLATDATA RETURN=00000000`, all
remaining FDT/DM and SPL handoff markers, `Trying to boot from MMC1`,
main U-Boot, two exact isolation readbacks (bridge bits 7, ports 0,
handoff 7/1/0x1ff), pinned image/DTB validation, Linux 5.15.1 and
`Atlas16 isolation-only userspace; no device admission.` The captured
20,279-byte UART prefix through that terminal marker passed the
strict reviewer with zero issues, one SPL and two matching readbacks.
The UART log supports the observed cold-start sequence, not independent
proof of physical power removal or future provider/bridge accessibility.
No Atlas FPGA image was loaded; no actual device admission, DDR owner
or full RC1 release is authorized. The post-kernel driver registration
is not evidence that a bridge was opened. Next gate must independently
observe the kernel-owned isolated state before qualified activation.
