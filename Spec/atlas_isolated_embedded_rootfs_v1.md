# Isolated embedded ARM userspace candidate (DOS2cg3c2f2a)

This is the next source/build step after the deliberately halted SPL/U-Boot
candidate. It is not an Atlas16 disk image and is not authorized to boot
or touch the FPGA. The existing target kernel profile and the bootloader
remain unchanged.

## Why this step

An externally editable root filesystem or kernel command line would make
a correct FPGA reset/continuity contract insufficient: early userspace
could start a different program or load a different FPGA image.
For a first diagnostic we therefore embed the exact initramfs in the
kernel. The full product root filesystem and its privileged provider
will be developed separately.

The tiny ARM EABI5 executable has eight instructions. It writes one
fixed message to inherited file descriptor 1 using Linux system call 4,
then loops around Linux system call 29 (pause). It never opens a device,
mounts a filesystem, creates a process, loads a driver, requests
networking, reprograms the FPGA, or reboots. Its text is read/execute,
not writeable, at 0x10000 with a non-executable stack. The exact
instruction words and constant are validated during build. This
particular code is ARM userspace, not Hack+ ROM assembler.

The deterministic newc archive contains just:
- `/dev`, mode 0755, root-owned.
- `/dev/console`, character device 5:1, mode 0600, root-owned. The
  kernel opens this console and attaches its first three descriptors;
  the userspace executable uses inherited stdout only.
- `/init`, regular ELF32 ARM executable, mode 0500, root-owned.

The archive is 5,120 bytes, the executable is 4,604 bytes. Two
separate assembler/linker runs yield identical bytes. Linker maximum
page size is 4096 bytes; no unnecessary 64-KiB alignment hole. No
external library, BusyBox, shell, startup script, external file or
kernel module is included.

## Kernel build contract

In the *separate* diagnostic kernel build, force the exact command
line `console=ttyS0,115200n8 rdinit=/init panic=0`, hostname Atlas16,
enable built-in initramfs and `CONFIG_INITRAMFS_FORCE`, disable
external bootconfig, script execution and automatic devtmpfs mount.
Keep the existing protected transport config requirements. Verify
eight upstream source hashes against the pinned archive: ARM ATAG/DT
command-line paths, initramfs loader, Linux init startup and Kbuild
archive embedding source.

The pinned Linux source overrides both DT bootargs and ATAG command
line with the compiled text and skips loading an external initramfs
when CONFIG_INITRAMFS_FORCE is set. Verification must compare the
Kbuild input with the actual bytes referenced by the linked vmlinux
symbols `__initramfs_start` and `__initramfs_size`. The external
initramfs is ignored by policy; this does not authenticate the DTB
or boot firmware.

The regular Linux fallback when /init is missing or cannot execute is
not modified yet. Internal archive unpack errors panic, but a separate
fail-closed source change will be needed to prohibit the remaining
root-device and alternative init paths even under unexpected failure.
This kernel still contains HPS drivers; absence of userspace device
access does not prove that the *kernel* cannot initialize a peripheral.
Exact DTB, complete generated SDRAM/QTS handoff, bridge ownership,
reset/drain, firmware image, physical cold boot and fit are still open.
Do not flash this diagnostic artifact or interpret it as a product OS.

## Verified source/build result

26 malformed archive/ELF/config/access-window cases, eight
modified pinned-source cases and four actual altered linked or
compressed artifacts were rejected. Final complete target kernel
linked with hostname Atlas16, 7,178,112 bytes; archive appears once
at raw Image byte 15,159,568, and LZ4 payload once at zImage byte
26,492. Legacy LZ4 magic and trailing original-image size were
checked; independently decompressing the payload before that
size word reproduces the exact Image. All digests are recorded in
Spec/atlas_isolated_embedded_kernel_build_v1.json. No boot.
