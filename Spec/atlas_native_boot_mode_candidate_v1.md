# BOOTMODE1 — native boot selection from ATLAS.CONF

Explicit PC-only eight-page linked candidate. AES1d remains reproducible and
unchanged when this profile is not selected. No physical HPS/SD boot release,
new hardware MMIO, write authority, or settings GUI. User requested boot
TEXT/DESKTOP preference and settings dialog toward project end.

## Two boot inputs, one native mode decision

The existing PC-only adapter handles disk selection and AUTO_MOUNT,
previously only sending marker 23130 into RAM14463. It may now read an external
`ATLAS.CONF` with `DEFAULT_PARTITION=APPS32.IMG`, `AUTO_MOUNT=0/1`, and optional
`BOOT_MODE=TEXT/DESKTOP` (default TEXT); a single `BOOT_MODE` line uses the
bundled disk and automount by default. Previous two-key configuration remains
valid. A missing matching disk for automount uses safe text; a deliberate
no-automount DESKTOP can present static graphics without a mounted disk.
The adapter supplies a coldboot preference, never writes the display mode:
marker 23130 = automount with TEXT preference, 23131 = automount with DESKTOP
preference, 23132 = DESKTOP without automount, 0/unknown = text/manual. Marker
is consumed by actual ROM. Corrected the Demo disk selection bookkeeping:
selecting the bundled image resets its tracked filename and explicit flag.

After verified native automount, the ROM searches the actual AtlasFS volume
for `ATLAS.CONF`, using existing checked lookup and checksummed file reader.
In this first native dialect the file contains exactly one ASCII line:

```ini
BOOT_MODE=DESKTOP
```

or `BOOT_MODE=TEXT`. No line ending, LF, and CRLF are accepted. Length, exact
key/value and zero padding are verified; duplicate keys, unsupported values,
embedded NUL, extra lines and oversized/empty files are rejected. The native
file is independent of the external adapter's partition selection: it lives
inside the selected disk. If present and valid it overrides the external
preference. Missing native file preserves explicit external preference
(default TEXT); invalid/unreadable contents force TEXT with native message
`ATLAS.CONF INVALID` (status78, candidate) or `ATLAS.CONF READ ERROR` (79).
An automount failure returns the ordinary native storage error and safe text.
A missing font does not block the built-in desktop from starting if DESKTOP
was proved; later applications require their regular font prerequisite.

The native parser consumes verified file words at 4096 only after status12;
never examines past the verified length. Pending launch values5/7/8 represent
boot mount/config/font; shell file selector9 is the private config read;
RAM14109 and 14105 hold temporary preference/notice during boot, before desktop
modal/app lifetime, and are cleared on all normal/error exits. The existing
native `SHELL_DESKTOP` presents the graphical frame; no user command, fake
browser dialog, or unverified executable. The ordinary boot reset may still
start with the hardware's text source while mounting; do not claim a
power-on no-splash physical FPGA guarantee. PC native boot path only.

## Verification

- 22 actual complete native linked guest boot cases on read-only synthetic
  AtlasFS images. Both modes in all three accepted newline variants; invalid,
  empty, duplicate, lower-case, NUL, oversized, absent, bad payload checksum,
  missing font in each mode, bad volume, explicit adapter desktop, native
  text/invalid override of adapter desktop, manual desktop/text. Exact
  resulting MODE register trace: no MODE=0 during this decision; only one
  MODE=1 for successful desktop start. Native error text verified. Disk bytes
  immutable. Available resources mount/load as expected. Actual selected
  desktop matches the existing pixel oracle in browser tests.
- Actual synchronous CPU and IR2 instruction store execute the native parser
  against verified staging fixtures: 58 cases, 275,639 assertions, 4,570
  retirements, 9,140 modeled clocks, 28 precise timer returns, 308 bounded
  reads, all original page selectors, wrong phase/status failstop before
  file reads. No physical DDR/SD claim. 3 runnable instruction mutants
  rejected (key prefix, requested mode ignored, unsafe malformed fallback).
- Actual offline Chromium tested native desktop image from cold boot,
  external one-line ATLAS.CONF selection, native text override, invalid text
  fallback, external manual desktop and legacy two-key config; no browser
  errors or external network. Extracted ZIP verified; identical desktop
  screenshot to AES1d. Adapter selects preference only, never mode MMIO.
- 24 ordinary direct desktop actions, prior 14 alerts and three injected
  graphics failures, F2 help and native owner/file tests all repeated.
  20 exact native scene RTL rows (582488 checks), 23 previous modal RTL
  rows (681634 checks). No new physical sign-off.

| Boot path | Functional guest retirements |
|---|---:|
| Manual TEXT, no automount | 194129 |
| Missing ATLAS.CONF, automount + font, TEXT | 2978452 |
| Valid native TEXT, automount + font | 3078989 |
| Valid native DESKTOP, automount + font + scene | 4387667 |
| Manual DESKTOP without automount | 1509726 |

One additional verified lookup at boot is the intentional cost; no double
lookup for app launch and ordinary paths remain near unchanged. Common
ROM 23730/24576 = 846 free (AES1d 23005, +725). Boot parsing and response
strings are cold routines suitable for future bank relocation; page6/7
capacity remains. These are functional instruction counts, not hardware
latencies. [Exact measured ledger](atlas_native_boot_mode_cycles_v1.json).

### Reproduce

```sh
export PYTHONPATH=Tools:Software/tools
python Tools/package_atlas_boot_mode_candidate.py /tmp/aes1d FreeSans.ttf /tmp/boot
python Tools/build_atlas_boot_mode_vectors.py /tmp/boot/APPS32.IMG /tmp/bootvec
node Software/simulator/test_atlas_native_boot_mode.cjs /tmp/boot /tmp/bootvec /tmp/boot.json
python Tools/test_atlas_boot_mode_native_rtl.py /tmp/boot --out /tmp/boot-rtl.json
python Tools/test_atlas_boot_mode_mutations.py /tmp/boot /tmp/bootvec
python Software/simulator/test_atlas_native_boot_browser.py /tmp/boot/candidate.html /tmp/bootvec /tmp/drvec/oracle.json --chromium /path/to/chromium --screenshot /tmp/desktop.png --report /tmp/browser.json
python Tools/package_atlas_boot_mode_preview.py /tmp/boot /tmp/bootvec /tmp/desktop.png /tmp/Atlas16-BootMode-Preview.zip
```
