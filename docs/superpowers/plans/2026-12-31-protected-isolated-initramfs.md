# Atlas16 isolated embedded initramfs implementation plan

**Goal:** Pin a minimal first ARM userspace for the isolated boot-path
development without introducing a writable or mutable root filesystem.

**Architecture:** A static ARM program writes a fixed diagnostic to its
inherited console and waits forever; no shell, mount or device open.
A deterministic newc archive contains just directory, console and init.
A separate kernel candidate embeds it, forces a fixed command line and
ignores any external initrd. Keep the existing protected kernel and
nonbootable U-Boot unmodified. No physical boot or access is qualified.

- [x] Define archive and static ARM ELF validation tests, including negative
  variants; run red before implementation.
- [x] Build init ELF with a pinned local ARM assembler/linker; create and
  validate a canonical archive, reproducibly.
- [x] Verify resolved kernel configuration rejects mutable cmdline/initrd;
  build a separate full ARM kernel, compare exact embedded archive.
- [x] Document verified provenance and remaining QTS/physical blockers.
