# AtlasOS 0.1: standalone native ROM cold-start test

The first hardware boot test is intentionally a small separate
DE10-Nano project. It should answer one question without depending
on external SDRAM, HPS DDR or an installed Linux image:
does the real Hack CPU fetch and execute the initialized AtlasOS
program, render the native monochrome console, accept a key event
and execute shell commands?

This is the Classic-safe test vehicle, not the finished Hack+
system. A 6,960-word native `--shell` build is placed in the
32,768-word instruction memory using the literal synthesis filename
`rom_test.hex`, padded with zero words. The HPS ROM write port
is tied off. The actual synchronous `hack_cpu` (IRQ disabled),
`hack_ram` (Classic mode) and `vga_ctrl_a` render the true Screen
RAM. The 25 MHz forwarded-inverted HDMI clock and I2C init use the
same verified pin map/logic as the earlier video diagnostic.
No HPS, SDRAM, GPIO, USB or storage ports exist in the top-level
entity.

The demonstration input is **KEY1, not a USB keyboard**. SW0
selects HELP (0) or VERSION (1). After debouncing, a sequencer
translates a button press into genuine Hack keycodes. It observes
committed CPU writes to the native keyboard event counter (RAM24),
last key (RAM23), shell consumed count (RAM156), console request
and state and command completion counter (RAM187). Each key is
held until the guest acknowledges it and then released before the
next. The sequencer cannot write guest RAM or manufacture its
output. No IRQ, external memory or storage operation occurs.
Boot-ready observes actual RAM16=0x1602; failure 0x16ff. Video
remains black until the bootloader clears and verifies the Screen.

The complete 11,512-word `--shell-run` ROM remains the full
Hack+ runtime target. It already executes VERSION, MOUNT and
RUN in the functional model on a virtual AtlasFS disk (no claim
of corresponding physical host services). The standalone
Classic shell test intentionally lists just HELP and VERSION.
The 854×480 graphical target and desktop are independent later
work.

## Evidence and build

- `python3 Tools/test_atlas_rom_diag.py`: exact ROM build
  independent of host loading. Dirty initial Screen/workspace;
  native cold start, actual banner/console words, HELP and
  VERSION using 13 genuine key events, 3,154,798 checks,
  946,626 retired instructions, full 640×480 raster and
  131,072 image pixels, reset and cold boot again.
- Board wrapper (same actual top, shortened debounce for
  simulation): 2,134,103 checks, exactly two debounced presses,
  31 I2C writes to an ACK sink, held key does not repeat,
  expected native HELP/VERSION, 25MHz reference-falling-edge
  divider and inverse forwarded clock. No physical HDMI claim.
- `python3 Tools/test_atlas_rom_fit_audit.py`: ten synthetic
  report-gate cases, not a physical fit.
- `python3 Tools/package_atlas_rom_diag.py NEW_ZIP`: produces a
  standalone 18-entry package, deterministic initialized ROM,
  exact source and relative paths, no programming file. Compile
  using Quartus Lite on the actual owner PC and return
  `output_files_ROM` ZIP. Audit actual map/fit/asm/STA/pins via
  `python3 Tools/audit_atlas_rom_fit.py REPORT.zip`, plus
  manual ignored assignments, unconstrained paths, memory init,
  CDC and HDMI timing review. No FPGA programming authorization
  follows merely from the synthetic tests. Leave original and
  854/480p pending physical builds and SD images unchanged.

## Data exchange requirement (user priority)

For V1.0, a normal FAT32 exchange directory on the SD card should
also be accessible across the local network from Windows and
Linux. The HPS Linux owns the standard filesystem and offers
file/sector access to the 16-bit guest; AtlasOS should not need
a native ext4 or FAT implementation. Start with a read-only
AtlasFS volume snapshot of an ordinary shared host folder,
using the existing validated read-only HPS sector service after
physical mailbox/boot qualification. Do not mount live host
filesystem bytes as if they were AtlasFS, and do not write raw
SD sectors or replace an image during a guest mount. A real
bidirectional file bridge/export requires a guest write API,
consistency and explicit ownership, not a claim that the
current immutable AtlasFS supports native writes. Network
transport shares the same exchange folder, not two divergent
file collections. Avoid unauthenticated network access; no
sharing or service has been configured by this change.

## First exchange preview implemented

`Software/tools/atlas_exchange.py` builds an immutable snapshot
from a normal flat directory, rejects unsupported/nonportable names,
collisions, nested directories, symlink/reparse entries, excessive
volume capacity, changed inputs and existing output. Validation
is performed using the existing canonical AtlasFS parser.
The export creates a new ordinary folder; never overwrite a file.
This is a user-controlled snapshot, not an atomic live FAT mount;
pause edits while generating it. Windows uses ordinary files,
uppercase canonical 1–16 ASCII names and the documented portable
Python invocation. Guest writes remain unavailable.

- `Tools/test_atlas_exchange.py`: ten unit tests including binary,
  CRLF, empty file and byte-exact round trip, capacity/collisions/
  portable filenames/unsafe input/no overwrite/corruption.
- `Tools/test_atlas_exchange_native.py`: actual full ROM functional
  model MOUNT, TYPE a PC folder text file and RUN imported ATX1
  binary with result 42; export content byte for byte.
- `Tools/test_atlas_exchange_sector_cosim.py`: real C read-only
  regular-file backend to actual ordered Avalon sector RTL:
  28,463 checks, 18,640 host reads, 2,849 ordered host writes,
  five snapshot sectors checked; attempted guest WRITE explicitly
  denied and SHA256 unchanged. No physical mailbox access.
- `Tools/package_atlas_exchange.py NEW_ZIP`: seven exact entries,
  ordinary folder, precreated snapshot, portable utilities,
  existing native browser runtime and German instructions. No
  network/share/configuration changes, no actual SD changes.

## Native full ROM preview

Current 11,512-word real guest ROM booted into functional Hack+
runtime, accepted VERSION, MOUNT and RUN HELLO.ATX, returned
0x002A. The actual 8192 framebuffer words were rendered as
a screenshot, not a fictional desktop; the vector crop is
`Doc/figures/atlasos-native-rom-screen.svg`. Fresh full top RTL
`Tools/test_atlas_os_boot.py --shell-run` passed 87,062 checks,
Classic 203,732 and Plus 416,733 guest-boot cycles, deliberate
Plus clear failure 4,504 cycles. No actual full Hack+ FPGA boot proof.

## Physical isolated ROM acceptance, 27 December 2026

Actual Quartus Lite 25.1 compilation succeeded. The fitted standalone
profile has 351 ALMs, 389 registers, 112 M10K blocks, 40 exact active
pins, and a 32768x16 initialized instruction ROM. Setup minimum
+6.557 ns, hold minimum +0.166 ns, all 40 reported timing entries
positive at four PVTs, TNS zero. Three expected clocks verified;
only the externally asynchronous KEY/SW/I2C and LED ports lack
external input/output constraints. The clk_50 recovery/removal
checks do not exist for the external KEY0 reset; the internal pixel
reset checks are mandatory. The audit now checks this exact report
topology, actual ROM geometry/MIF and external-port whitelist, not
a blanket timing exception. Fifteen synthetic report cases pass.

The user's photograph of the actual HDMI monitor showed the native
ATLAS16 banner and ATLAS> prompt after the isolated JTAG procedure.
The user then confirmed both HELP and VERSION commands worked.
This is accepted as the first standalone native ROM and interactive
command hardware milestone. No raw image or personal paths form part
of the public repository. LED states were not reported; this is not
evidence of physical USB keyboard, SD, HPS DDR full profile, audio,
network, color geometry or overall 1.0 compliance.
