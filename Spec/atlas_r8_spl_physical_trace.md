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
