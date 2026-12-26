# Atlas OS — cold bootstrap (M5a, ABI draft 1)

This code runs on the **guest Hack CPU**, not on the ARM HPS. It is the
first kernel scaffold, not yet a shell, filesystem, GUI, scheduler or a
complete Nand2Tetris OS. Classic fallback deliberately uses only the
original SCREEN and RAM after probing a disabled MMIO register. The
identical ROM can be installed in either hardware mode.

## Reproduce

From repository root, using Python 3 and the existing Hack assembler:

    python3 Tools/build_atlas_os_boot.py build/atlas-os

Outputs: readable assembly, standard ASCII binary `atlas_boot.hack`,
16-bit hex for simulators, and the expected 8192-word screen image.
The assembler rejects implicit RAM variables to prevent ABI collisions.

The integration regression is:

    python3 Tools/test_atlas_os_boot.py

Use Icarus Verilog 12 or later and its matching vvp. The testbench loads
the real generated ROM through the HPS mailbox while the core is held;
the HPS-DDR native 256-bit line model is synthetic, not a physical board.

## Draft memory ABI (word addresses, 16-bit words)

| Address / region | Meaning |
| --- | --- |
| 0..4 | SP, LCL, ARG, THIS, THAT; SP starts at 256 |
| 5..10 | Scratch / unspecified after boot |
| 11..15 | Bootstrap scratch; zero after success |
| 16 | Boot state: 0 initializing, 0x1601 Hack+ ready, 0x1602 Classic fallback ready, 0x16FF bootstrap failure |
| 17 | ABI version = 1 |
| 18 | Storage armed snapshot, 0/1; no sectors accessed |
| 19 | Reserved, zero at successful completion |
| 20..255 | Kernel workspace, cleared on cold start |
| 256..4095 | Downstream stack reservation, contents unspecified |
| 4096..16383 | Downstream application/heap reservation, contents untouched |
| 0x4000..0x5FFF | Classic monochrome screen, 512×256 |
| external 0..8191 | Hack+ monochrome screen, 512×256; accessed through banks 0/1 |
| bank register | 0 and not write-protected when boot completes |

IRQ global enable and mask stay zero; pending bits are acknowledged once
during initialization. New asynchronous events may become pending while
masked. No vectors, ISR ABI, or interrupt-driven kernel services are
installed yet. The initial storage observation is **not** a mounted
filesystem or evidence of usable media.

The bootstrap clears only its workspace and selected framebuffer; it
draws an original monochrome ATLAS16 banner. Each cleared or drawn word
is read back, with a failure latch on mismatch. This is a startup
sanity check, not a complete physical RAM diagnostic: transport errors
returning zero may be indistinguishable from expected zero data, and
the OS writes only the first 16 KiB of external memory. True physical
DDR ownership and full-window verification remain host-side gates.

**Cold boot only** (board resets scanout to monochrome, base 0 and
default palette). Loading this ROM into a running guest with changed
scanout mode is not covered. The physical board requires the reviewed
HPS/DDR boot guard and verified memory reservation before release of
the CPU. Do not treat successful simulation as permission to write
physical HPS DDR.

## Verification checkpoint

M5a (2026-12-26): `python3 Tools/test_atlas_os_boot.py` exited 0 with
**75,209 checks** on Icarus Verilog 12.0. The identical 1,485-ROM-word
program loaded and booted in Classic (203,732 simulated system cycles)
and Hack+ (393,974 cycles with synthetic guarded DDR), using the 25 MHz
falling-edge video phase. Every one of the 8,192 active and inactive
framebuffer words was inspected in both modes, as were ABI markers,
workspace, segment pointers, untouched application sentinel words,
IRQ state, and bank restoration. A dropped native write at address 0
produced 0x16FF rather than ready (4,497 cycles). These cycle counts
measure the simulation fixture, not physical boot time.

## Optional M5b guest HAL services profile (draft)

Build with:

    python3 Tools/build_atlas_os_boot.py --services build/atlas-kernel
    python3 Tools/test_atlas_os_boot.py --services

Without the flag, the original M5a ROM remains unchanged. The services
image starts the cooperative poll loop only after the successful
bootstrap; failure still enters the safe idle loop.

| Word | Meaning (services image only) |
| --- | --- |
| 20 | HAL state: 0 not initialized, 1 Classic keyboard only, 2 Hack+ timer and keyboard |
| 21, 22 | Low/high 16-bit words of the 32-bit serviced timer-event counter |
| 23 | Current sampled keyboard word; 0 means no key |
| 24 | Changed nonzero keyboard samples, modulo 65536 |
| 25 | Last nonzero keyboard sample |
| 26 | Private foreground polling scratch |

The timer ISR is non-nested, uses IRQ source 2 only, and writes its
vector before enabling. It increments the low word and carries to the
high word; its only ordinary RAM writes are to words 21 and 22. It
acknowledges the timer status and controller and returns using the
hardware context-restore command. A reader can snapshot the 32-bit
counter with high/low/high reads and retry on changed high word. All
other IRQ sources stay masked. With a 50 MHz system clock and reload
49,999, subsequent expiries are one millisecond apart; the initial
expiry occurs after the hardware's reset count of 65,535 clocks.
These are **serviced events**, not a timekeeping guarantee under
arbitrary IRQ masking or prolonged service; sticky events can coalesce.
No preemptive scheduler or general ISR dispatch framework yet.

The keyboard register exposes the current held key, not a queued
stream. A held key produces no repeats; a release followed by the
same key, or direct replacement by another nonzero key, increments
the count. Samples may be missed if the foreground is not polling;
this does not replace a buffered input API, full keyboard mapping,
or the eventual CLI.

Classic has no timer/IRQ support and never enables the extended
hardware. Both modes use the same keyboard polling code.

M5b verification: the original bootstrap with the new service assertions
failed at "guest services initialized" (RED, exit 1). With the optional
1,563-word service ROM, the actual HPS-loaded CPU and timer passed
75,523 checks (GREEN, exit 0), including Classic isolation, held-key
suppression, release/repress, direct replacement, actual timer interrupt
entry and return twice, 16-bit-to-32-bit carry, continued foreground
input, and failure preventing initialization. The carry test starts
from a bench-seeded low word of 0xFFFF; it does not pretend to have
waited 65,536 interrupts. No physical keyboard, timer or DDR was tested.

Default ROM remained byte-identical; the expanded default regression also passed 75,210 checks.
