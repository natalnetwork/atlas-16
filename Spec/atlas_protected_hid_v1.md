# Protected native keyboard and mouse ingress (source-only)

The first physical AtlasOS ROM720 shell accepted VERSION from KEY1. The board test had no HPS or USB, intentionally. The full DE10-Nano HPS Linux supports evdev keyboards/mice; the old `input_daemon.c` writes raw legacy mailbox words and is **not** authorized by the protected boot/transport design. Current KIO v1 resource map covers ATB2, AFSM, AFSB, AFGE, ADW1 only; no protected HID operation. Never use raw `/dev/mem` or permit arbitrary mailbox offsets as a shortcut.

## New independent pieces

- `atlas_keyboard_input.c`: typed Hack key projection from one explicitly selected evdev keyboard. ASCII US layout, arrows, function keys, terminal controls. Most recent held supported key, both shift keys, Caps state, no autorepeat reordering. On initial snapshot suppress existing held keys until release; on `SYN_DROPPED` release guest key, discard interval, require a fresh `EVIOCGKEY` and LED snapshot, suppress held keys rather than replay. Neutral disconnect; callback failure terminal. Caller must independently revoke protected transport on ambiguity; no repeated HID write. Does not read real hardware.
- `atlas_linux_keyboard.c`: explicit `/dev/input/eventN` only, nonblocking read, `O_NOFOLLOW`, character-device major 13, actual keyboard/LED capability validation. Initial drain and state snapshot, bounded read, resync, close. No automatic discovery, global grab, logging or raw MMIO. Only selected device on the eventual target, not a physical host test. Caps LED capability is required for this first profile; later support keyboards without LED via explicit policy.
- `atlas_hid_gate.sv`: typed key/mouse samples with shared trusted authority and no address pass-through. Key accepts 0/tab, printable ASCII and Hack special codes 128–152 only, high bits zero. Native mouse sample uses existing 0xA6 packed convention: 854×480 source coordinate bounds and atomic connected/buttons; rejects simultaneous requests and invalid sample. Asynchronous assertion on authority loss, three-cycle synchronous release, neutral state and no stale sample after revoke. This is not wired to the protected board yet. RTL test 271 checks including lose/regain within a clock and no write during qualification. Host and Cortex-A9 QEMU typed keyboard/explicit path tests 86+13 = 99 identical checks per architecture, no physical input accessed.

## Integration design before next full board fit

The existing AFSM 128-byte aperture has reserved words 23–31. Prefer a versioned AFSM v5 input extension in this already verified device boundary, rather than a sixth raw legacy mailbox mapping. Freeze v4 semantics when feature off; explicitly expose HID capability/version, typed key/sample writes and status/sequence/fault, reject unknown writes and invalid byte enables, do not alias command/loader or owner-control words. Authority must be actual authenticated protected configuration epoch, positive ROM trusted/RUN/board ready/continuity, and independent kernel exclusive session; not guest-provided or caller-provided identity. Input and filesystem owner lifecycle remain distinct. Any epoch loss, loader/CPU hold, clock/reset loss, kernel revoke or transport error neutralizes input. Use existing keyboard/mouse outputs in hps_mailbox only via explicit typed signals; no injection on legacy host address bus. Existing native 854 coordinate interface maps to 1280×720; do not convert twice. Update version-specific kernel aperture/word/direction whitelist and exact profile review, add actual C protected transport callback, test real ROM receives HELLO and cursor motion with I2C/DDR traffic plus lost/replayed requests; protect other AFSM commands from HID. No Qsys base-address change needed if v5 is proven inside current reserved words, still new source/bitstream/profile validation. Actual HPS boot and USB test remain explicitly open.

## AFSM5 implementation and source profile (2027-01-01)

Opt-in `DOCUMENT_HID=1` requires document, lifetime and continuity support. The
AFSM address and channel count remain unchanged. The new QMR3,3,5,5,0
profile explicitly binds the five existing apertures and AFSM v5; QMR2
remains an independent v4 profile. No automatic fallback across profiles.

| Word (32-bit) | Direction | Meaning |
|---|---|---|
| 23 | R | capability 0x35444948 (HID5) |
| 24 | R | ready, fault, staged, mouse-valid bits 0–3 |
| 25 | W | stage one initialized key code |
| 26 | W | stage atomic native mouse sample |
| 27 | W | commit: 24-bit sequence in bits 31–8, operation 1=key or 2=mouse |
| 28/29 | R | next/last accepted sequence |
| 30 | R | result: 0 initial/staged, 1 accepted, 2 denied, 3 malformed, 4 authority lost |

The FPGA gate only exposes input after independent board and ROM RUN
authority plus continuity, with neutral keyboard/mouse on loss. HID has no
file owner/lease creation authority. The direct typed guest mux disables
legacy mailbox keyboard/mouse writes in this profile. A malformed command
or subcycle permit loss fences input and clears the staged request. C
client never retries uncertain operations; if a result is ambiguous it
revokes the protected transport. GPIO, USB discovery and raw MMIO are not
included in this protocol.

Verified independent and combined logical results: gate 271, standalone
MMIO 58, AFSM5 integration 68 + 72 (malformed input does not affect owner),
v4 integration 52 and existing v4/v3/v1 regression/mutation checks. Actual
C-to-RTL command client passed 28 checks, 7 injected faults; portable
kernel dispatch passed 80 v4 and 36 v5 checks, 5 prior mutations rejected.
Four changed kernel objects built against pinned Cyclone V ARM Linux
5.15.1 sources. Generic synthesis has 657 cells, 16 asynchronous FF groups,
no latches or combinational SCC; this is not device utilization or timing.
No kernel image linkage, physical boot or input device was tested.

The source-only Document45-HID candidate preserves the exact 45 MHz ROM,
Qsys source and pixel PLL. Fit packaging is intentionally gated on fresh
actual vendor-generated Qsys and 45 MHz system PLL evidence, not old 50 MHz
evidence or a modified SDC alone. Source delta/structural elaboration with
old port declarations passed; native full-ROM guest key readback remains
a separate test. Physical input still requires a qualified bitstream,
target kernel, exclusive trusted session, typed host loader/driver, and
actual evdev keyboard/mouse service; no physical access authorized.

### Native CPU input readback

A distinct short guest fixture loads one 32,768-word page via the real
overlay store, independently verifies the words, releases the simulated
CPU and reads mapped keyboard and pointer registers using actual Hack+
instructions at the 45 MHz/720p configuration. With actual typed MMIO
and gate, it passed 40 checks: keyboard, X/Y, buttons, atomic metadata,
legacy mailbox injection ignored, key release, authority loss and
refused replay. This fixture deliberately does not claim AFSM authorization
or the complete authenticated 90,112-word OS image. The combined full-ROM
run exceeded its first 600-second simulation budget, without a result;
a second run allows more time and pauses pixel activity only while the
CPU is held, resuming the real ratio before native execution.

Relative evdev pointer projection: selected character device `/dev/input/eventN`
only, actual input major and relative X/Y plus left/right capabilities required,
nonblocking bounded reads, no scan or grab. Native 854×480 clamping, atomic
coordinates/buttons on SYN_REPORT, no pre-held button replay, disconnected
neutral sample on SYN_DROPPED, discard stale input and require fresh button
snapshot, neutral disconnect. Wheel, acceleration and absolute touch mapping
are deliberately deferred. PC and Cortex-A9 QEMU results identical: 37
projection and 13 path validation cases; actual physical device not accessed.

### Exact OS boot test: memory and real frame handoff

The first longer combined run wrote/read back every one of the 90,112
words and accepted the correct SHA and RUN, then stopped at 2,945
retirements. The independent direct-overlay diagnostic reproduced the
identical retirement count: PC 0x0219, instruction 0xea88 (M=0), guest
address 0x7000, physical bank word 0, write, one terminal bank error.
The test top used the default explicitly unavailable RAM backend, unlike
the candidate board's USE_HPS_DDR=1. It is an actual missing simulation
prerequisite, not a keyboard rejection. Keep this failure as a negative
control. Do not remove the CPU bank fail-closed behavior.

The corrected test uses the real DDR client bridge, guard, backend and
arbiter with an independent simulation-only sparse 128MiB aperture,
full tags, zero initial values, masked writes and variable delayed
responses. It rejects address aliases/out-of-window access. The peer
test verifies 11 reads (including hash collisions, reset, last valid
line) and rejects an out-of-aperture write. The full boot needs more than
two million simulated cycles because it clears and reads back 8,192
bank words, then waits for actual VGA commit and two distinct post-ACK
VBlank events. The observed PC/return changes from 0x2468 (VGA status)
via 0x2480 to 0x248a (IRQ pending), followed by exit from the polling
loop after the second VBlank. Retain the actual independent pixel clock;
the 5,000,000-cycle test limit is a simulation deadline, not a hardware
or OS speed guarantee. No production RTL, ROM, or physical DDR was changed.

### Serialized host service

The source-only protected session now joins the exact ATB2 ROM loader,
same exclusive KIO/AFSM5 manager, qualified HID endpoint, bounded selected
source callbacks and monotonic heartbeat. It checks at most 200 ms
between heartbeat requests while servicing events; a clock regression,
more than 1,000 ms elapsed, lost response or source failure is terminal.
Read-only not-ready observations are bounded; submitted writes are
never retried. Shutdown closes sources, neutralizes the guest, requests
manager withdrawal and independently requests terminal continuity
revocation. The successful result means withdrawal was requested, not
that physical drain was measured. It acquires no file owner or media.
The Linux adapter accepts explicitly selected keyboard and optional
distinct relative pointer event nodes only; no scanning, automatic
reopening, raw transport, storage access, or global input grab.
Ten lifecycle cases and ten selection cases passed on PC with UBSan
and emulated Cortex-A9, using only synthetic ioctl/source fixtures.

### Physical boot marker isolation (AFSM5 45 MHz only)

The earlier ROM incorrectly consumed the browser-only auto-boot marker at
RAM14463. An independent native-instruction oracle that rejects reads of
uninitialized RAM identified it; the four-state RTL trace independently
confirmed page 0 PC 0x73f2, instruction 0xfc10 (D=M), A=0x387f and M=xxxx.
The following M=0 clears the marker but cannot undo the unknown D.
At PC 0x73f7 the conditional jump propagates X into PC. On hardware a
stale marker could also trigger an unintended mount on reset. Never
assume RAM power-up zeros or initialize the test to hide the failure.

The exact physical AFSM5 ROM changes only physical word 29682 (logical
PC 0x73f2), 0xfc10 -> 0xea90 (D=0). The next M=0 still clears the marker,
then the existing comparison selects TEXT and keyboard polling. The
emulator and non-HID profiles are unchanged. Physical boot configuration
from a verified storage service remains to be implemented; no arbitrary
RAM magic may grant it. The pre-HID 45 MHz SHA-256
32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9 is
not the new AFSM5 boot pin. The new exact SHA-256 is
7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43.
Source-delta verification accepts the exact old input and rejects wrong
images. The independent Hack-instruction test rejects the original
uninitialized read, then confirms seven cold/stale marker cases with
the corrected one-word image, including a stale valid magic number,
and three invalid source images. Hardware fixed authority and host
compile-time document witness use the explicit new HID profile pin only;
v4/50 MHz and pre-HID 45 MHz pins remain separate. The actual C/ADW1
witness test has 58 checks across 26 fault classes, including rejecting
the previous same-clock ROM. Existing 45 MHz clock delta test and
source-only shell elaboration with 144 old Qsys declarations pass.
The delivered Qsys generation source and PLL requirements are unchanged;
fit/source package must be regenerated with the new ROM authority.
Actual long corrected full-ROM simulations are running; no physical
release or native OS key-input claim until measured.

Corrected exact RTL direct-overlay boot now passes on a real simulated
45 MHz Hack+ core with independent native 720p pixel clock and guarded
sparse DDR peer: all 90,112 corrected words written and verified, first
actual KBD read of typed A at retirement 995,254, 16,532 bank requests,
8,266 bank writes, zero bank fault/errors, 8 explicit checks. This is
direct-store diagnostic authorization, not the full ATB2/AFSM authority
path or physical device. The combined full authenticated test and a
separate actual VERSION command test are still executing.

### Corrected complete integration accepted in RTL (source only)

The full corrected AFSM5/ATB2/actual-core fixture passed 5,322,485
assertions, all 180,228 exact typed loader commands, 995,079 guest
retirements and a native typed keyboard read. It checked the native
pointer sample, old raw input writes ignored, typed neutral release,
manager/owner policy and terminal continuity revoke. The separate prior
same-clock ROM passed internal upload/readback but was rejected by the
new authority: 180,228 typed commands, 5,322,448 checks, zero native
retirements and zero keyboard reads. This is the actual tested pin
rejection, not just elaboration.

In a separate direct-overlay exact-image test the actual native shell
received A, release, Backspace, seven VERSION letters and Enter via the
typed HID MMIO. It completed the VERSION response in its actual text
shadow, exactly "ATLAS OS 0.1": 65 checks, 1,047,472 retirements, 16,532
bank requests, 8,266 bank writes and no bank error. No browser shell
substitute. The test read the text shadow, not pixels on a physical
monitor. Both full and direct tests use real simulated RTL with synthetic
guarded DDR, distinct 45 MHz and native pixel clocks. Qsys CDC/vendor
generated PLL, actual fit/TimeQuest, protected target kernel and physical
USB are still separate acceptance gates. The dedicated native HDL test
does not authorize any physical access.

### Explicit Linux service executable (source candidate)

`atlas_hid_sessiond.c` provides an offline `--check` preflight for the
exact corrected physical ROM, strict boot/bitstream/QMR3 pin strings and
explicit event-node syntax. It reads a regular non-symlink ROM of the
exact size, hashes the actual copied bytes, refuses extra/short input, and
does not open any input or kernel transport in check mode. Default
`ATLAS_HID_TARGET_ENABLE=0` deliberately refuses `--run`. A separately
qualified target build must opt in and receive an already-authorized
exclusive read/write character descriptor (not a guessed device path);
KIO then checks the boot-bound receipt, bitstream and map pin. The service
never opens or maps raw memory, enumerates input nodes or acquires a
filesystem owner. Signals during loader/admission prevent subsequent
operations except independent revoke; a stop interrupting the idle wait
does not retry the sleep. Runtime neutral/shutdown is a terminal revoke
request, not physical drain proof.

The CLI test executes 18 offline cases for each build setting on x86
with UBSan and emulated Cortex-A9, including exact ROM, mutated/truncated/
oversized/nonregular/symlink inputs, malformed or zero pins, duplicate
or unsafe event paths, invalid inherited descriptors and disabled target.
The enabled build is compiled and tested only with a nonexistent
descriptor; no actual device or target access. No hardware-run binary
is released by this work.

## Linked protected ARM kernel candidate

The entire pinned 5.15.1 ARM kernel was successfully rebuilt and linked
with the AFSM5 driver, in isolation from the previous R7 candidate.
All source-tree differences were exactly seven driver files plus their
manifest; the resolved configuration is byte-identical to R7, including
built-in evdev, USB HID, DWC2 host and seccomp/filter. The four changed
C objects have new hashes and the final ELF contains the new profile
binding function, plus the eight required transport/resource functions.
The exact isolated initramfs was found byte-for-byte both in the linked
ELF and in the decompressed zImage payload; the no-alternative-init
policy remains unchanged.

Reproduce with a separate copy of the validated R7 source and output:
replace only the seven named files in the manifest delta with the
corresponding current Software/driver files and recalculate their
manifest hashes. Remove the copied output's source symlink and generated
Makefile only, then build with the same ARM GCC 14.2.0 toolchain,
soft-float kernel ABI, exact copied R7 configuration and four Kbuild
jobs. Run the independent reviewer:

```sh
python3 Tools/review_atlas_hid_kernel_candidate.py \
    OLD_SOURCE OLD_OUTPUT ORIGINAL_BASELINE_CONFIG NEW_SOURCE NEW_OUTPUT
python3 Tools/test_review_atlas_hid_kernel_candidate.py
python3 Tools/test_atlas_hps_continuity_policy.py --mutations
```

Source review rejects any unrelated change in the staged tree, a stale
R7 image, missing symbols, changed config or changed embedded rootfs.
35 gate cases passed. Continuity policy now independently checks all
2048 defined-range status values for each of v4 and v5, cross-profile
mismatches and unsupported profile IDs: 12,417 checks, 11 compiled
defects rejected. QMR1 and QMR2/3 resource checks and transport
regressions passed. The linked binary measurements are in
[atlas_hps_afsm5_kernel_linked_v1.json](atlas_hps_afsm5_kernel_linked_v1.json).

The build emitted 47 compiler/linker warnings; the ELF has an RWE init
load segment also present at the same address/size in R7. Both use
CONFIG_STRICT_KERNEL_RWX=y; runtime mappings have NOT been qualified.
This is a linked-only candidate, not an installed or booted kernel.
The init remains inert and registers no physical provider automatically.
There is no physical USB, filesystem, bridge, board reset, QMR3, bitstream
or target execution qualification. Do not boot or use this as a release.

## Exact-ROM desktop cold-state defect (not released)

A deeper direct fixture test after the successful native VERSION
command types DESKTOP through actual HID MMIO and the guest HAL.
Three actual four-state RTL runs of the previously verified 45 MHz
physical pin reproduce the same failure: after 1,052,524 retired
instructions, the PC becomes unknown at the branch to 0x2b03
(DOS2T_SCENE_DENIED), with no DDR/bank error. The third run directly
observes the first unknown read at PC 0x2a87, RAM3832 (modal BUSY).
The scene-guard OR chain also reads uninitialized RAM3616, RAM3639,
RAM3531 and RAM3640–3652 (17 unknown inputs in total) before branching
at PC 0x2acd. The browser's zero-filled model hides this problem.
This is a native boot/desktop defect, not failure of the typed input
protocol or the completed kernel link. A physical full-ROM candidate
is NOT admitted while the defect is unresolved.

The exact current boot loop clears only internal RAM16–255. A separate
experimental direct-fixture image extends its bound at instruction
word 9 from 256 to 16384, leaving the following SP=256 initialization,
desktop guards, all other ROM words and every production trust pin
unchanged. This does not touch the screen, MMIO or external DDR.
An independent Hack instruction oracle with deliberately nonzero RAM
proves exactly RAM16–16383 cleared, neighbouring locations unchanged,
no screen write and original SP. Old/new clear loops retire 2,164 /
147,316 instructions; +145,152 instructions, approximately 6.45 ms at
45 MHz and ideal two clocks/instruction (not measured board latency).

The candidate SHA-256 is
`5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a`.
This experimental image is **not the admitted AFSM5 ROM**. It is
restricted to the direct test fixture. It must pass actual full
native desktop/DDR scanout, native regression and the authenticated
ATB2 exact-pin gates before replacing any release pin.

Reproduction with existing exact 180,224-byte physical input ROM:

```sh
python3 Tools/atlas_hid_coldclear_experiment.py EXACT_45_HID_ROM
python3 Tools/test_atlas_hid_pinned_boot.py --iverilog-root IVERILOG_ROOT \
  --rom EXACT_45_HID_ROM --ddr --desktop
# Experimental variant only; no physical access or trusted pin update:
python3 Tools/test_atlas_hid_pinned_boot.py --iverilog-root IVERILOG_ROOT \
  --rom EXACT_45_HID_ROM --ddr --desktop --experimental-coldclear
```

The previous exact-pinned baseline reproduction fails as described;
the new extended cold-clear variant's full RTL desktop check is still
in progress at this checkpoint.

### Isolated exact-pin admission and host regression

The experimental cold-clear image was independently tested against the
actual ATB2/AFSM5 service and full native core, by changing only the old
exact ROM SHA in a separately copied simulation board-service/TB. The
production SHA is still unchanged. The new image passed 180,228 exact
typed write/readback/control transactions and 5,322,485 checks,
1,371,111 native retirements including an actual guest keyboard read,
typed pointer sample, neutral release and owner/revoke paths. The
previous marker-only physical image passed its own transport readback
but was correctly rejected by the new experimental authority: 180,228
transactions, 5,322,448 checks and **zero** guest retirements.

The exact cold-clear pin was also used in temporary copied native
witness-client and HID-sessiond C source, not delivered target binaries.
Actual ADW1/CDC witness cosimulation passed 60 checks and 26 terminal
fault classes, including both earlier 45-MHz ROM identities. Legacy
50 MHz and marker-only 45 MHz witness regressions passed 56 and 58
checks. Offline sessiond PC UBSan/ARM Cortex-A9 comparison passed
19 cases per build setting (38), including rejection of the earlier
same-size marker-only image. Legacy 18+18 cases passed again. The
isolated source-patch helper rejects an incorrect, missing or ambiguous
old pin. No actual device/driver/provider access occurred.

Reproduction with existing build font and Icarus:

```sh
python3 Tools/test_atlas_file_document_board_services.py \
  --font FONT --iverilog-root IVERILOG_ROOT --continuity --sector-store \
  --clock-profile-hz 45000000 --hid --experimental-coldclear --case pinned
# Repeat with --case old-coldclear to prove rejection.
python3 Tools/test_atlas_native_doc_witness_client.py \
  --iverilog-root IVERILOG_ROOT --clock-hz 45000000 --hid-boot --experimental-coldclear
python3 Tools/test_atlas_hid_sessiond.py --rom EXACT_45_HID_ROM --experimental-coldclear
```

The corrected direct desktop experiment confirms the formerly failing
54 guarded reads are now defined; the first large FILL and later
drawing progress under actual modeled DDR/scanout. A 20-minute
**host simulation wall-time** limit interrupted the first long run,
not a guest timeout or physical failure. The extended rerun observes
actual raw DDR writes, blitter position and the native mode ACK,
with a separately bounded 30-million-cycle desktop check. The full
desktop presentation/pixel result remains pending at this checkpoint.
Do not promote the experimental trust pin or authorize hardware.

### Independent cold-clear evidence aggregation gate

`Tools/review_atlas_hid_coldclear_experiment.py` combines the exact
experimental new/old typed admission logs, real direct native desktop
log, offline paired CLI and C/RTL witness logs. It binds the historical
marker-only and candidate SHA identities, all typed write/readback and
terminal counts, verified actual VERSION output, defined scene-guard
reads and previously failing branch, and eventual acknowledged graphic
mode / actual DDR and active pixel result. Missing or contradictory
terminal evidence, a host timeout, unknown guard state or a different
pin cannot produce a positive source-pin review. It does not execute
returned logs or grant a physical provider or boot approval.

21 synthetic evidence states passed (including malformed, partial,
wrong-pin and false-success cases). The [actual partial review
snapshot](atlas_hid_coldclear_review_partial_v1.json) records the
verified positive/negative typed authority tests and host proofs,
54 defined scene-guard reads, and explicitly
`presentation_complete=false`, `ready_for_source_pin_review=false`.
The actual long desktop run continues. The historical experiment's
old base SHA is fixed independently of future production profile
changes.

### Require a complete actual native RGB frame

The source-pin evidence gate now deliberately distinguishes the
sampled, acknowledged desktop mode from a complete frame. In the
direct candidate simulation, `--frame-output NEW-FRAME.ppm` captures the
actual selected native 1280×720 RGB output across the whole 1650×750
raster after a vertical blank boundary. It counts every active DE pixel,
checks no unknown RGB/DE, counts actual native scanout misses and checks
mode remains active. Icarus binary PPM output was independently tested
with all 921,600 pixels and zero/high byte values; the full desktop
integration remains in progress.

The evidence reviewer now requires `--frame EXACT-FRAME.ppm` and the
actual terminal full-raster proof: 921,600 active pixels, zero scanout
misses, nonconstant image, validated PPM extent, artifact SHA and
independent color-count agreement. A sampled mode alone is explicitly
insufficient. 28 synthetic evidence tests passed, including missing,
truncated, changed or wrong-count frame artifact, incorrect extent,
and a simulated scanout miss. Recovered actual partial evidence remains
blocked, not a physical or production ROM qualification.

```sh
python3 Tools/test_atlas_hid_pinned_boot.py --iverilog-root IVERILOG_ROOT \
  --rom EXACT_45_HID_ROM --ddr --desktop --experimental-coldclear \
  --frame-output NEW-FRAME.ppm
# After the actual test returns and all prior auth/host logs are complete:
python3 Tools/review_atlas_hid_coldclear_experiment.py ACCEPT REJECT DESKTOP CLI WITNESS \
  --frame EXACT-FRAME.ppm
```

### Independent exact scene image, not a generic nonblack screenshot

Both exact historical marker-only and experimental cold-clear ROMs
execute the same native scene in the independent functional guest/MMIO
oracle: 1,302,245 retired instructions each, defined shell success,
front surface A, cursor disabled and all 204,960 source words equal.
The 854×480 RGB332 source image has eight colors and SHA-256
`e8b7d9100872acfb7efb62e2716c980b1b08ee2daa1cb6f54cacd965317c4ed9`.
A compact lossless source-vector fixture is included. An independent
nearest-neighbor mapping and bit replication generates the expected
1280×720 PPM:
`8c5559cc36c90c3eecc6607976f40bb15a8646d3a5d128960e1f5b7dd9195e8a`.

This is a functional scene reference, **not an actual hardware or RTL
screenshot**. The actual frame test must agree on every one of the
921,600 pixels as well as having zero scanout misses and valid extent.
The stricter evidence gate rejects even a self-consistent correctly
sized but different image (29 synthetic scenarios PASS). The exact
model scene and independent output mapping are reproducible; an
oracle self-match validates the comparison entry point, but is not
physical or actual scanout evidence.

```sh
PYTHONPATH=Tools:Software/tools python3 Tools/test_atlas_hid_coldclear_scene_oracle.py \
  --expected-frame NEW-EXPECTED.ppm
# Only with completed actual native scanout output:
PYTHONPATH=Tools:Software/tools python3 Tools/test_atlas_hid_coldclear_scene_oracle.py \
  --actual-frame EXACT-ACTUAL.ppm
```

[Functional reference ledger](atlas_coldclear_scene_oracle_v1.json).
The actual full-frame simulation still runs at this checkpoint.
