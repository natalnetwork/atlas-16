# Atlas16

Atlas16 is an enhanced Hack (Nand2Tetris) computer on FPGA, with a
native operating system and an educational, gate-to-system development
path. The Classic CPU profile preserves the original Hack architecture;
Hack+ adds memory banking, graphics, sound, interrupts and peripherals.

## Start here — choose the correct development profile

These are separate workflows. The PC emulator is **not** a programming
file for a DE10-Nano. The latest runnable development archives have
been delivered separately; the checked-in source and documentation
are linked below. Do not confuse the historical 0.5.1 runtime with the
current SDK 0.32 runtime 0.38.

| What to try | Current entry point | First action |
|---|---|---|
| BASIC and AtlasOS desktop (PC) | SDK 0.32, Runtime 0.38 | Extract the SDK archive, open `Atlas16-Desktop-Runtime-0.38.html`, click Start. APPS32.IMG and ATLAS.FNT load automatically; no manual MOUNT. |
| Atlas C console programs (PC) | Atlas C 0.5 R2 (M11c), Runtime 0.38 with C05 default | Extract the R2 kit, open `START-ATLAS-C.html`, click Start and enter `RUN CHELLO.ATX`. |
| FPGA 1.0 acceptance | Separate M10 Qsys source-review kit | Review/generate Platform Designer sources and then qualify synthesis, fitter and actual TimeQuest; physical combined board tests remain pending. No emulator ZIP can be flashed. |

**First BASIC program:** at the console enter `NEW WELT.BAS`, type:

```basic
PRINT "Hello World"
EXIT 0
```

Click **BASIC testen**; expected output is Hello World and BASIC OK 0.
Optional Runtime 0.39 DIR-only update: `DIR *.BAS`, `DIR W*.*`, `DIR TEST?.C` and `MORE`; the original SDK32 disk remains unchanged. See the [native mask contract](Spec/atlas_dir_glob_v1.md).
For the desktop enter `DESKTOP`; the Editor, Writer, Calc and Terminal
launchers are functional in the current emulator. Exporting/saving an
edited IMG is a separate exercise. See the
[SDK 0.32 acceptance checklist](Doc/Atlas16-Emulator-Testcheckliste-SDK32.md).

**First Atlas C program:** the precompiled CHELLO.ATX prints
Hello Atlas16! and returns 0. `RUN CMATH.ATX` exercises modular multiplication and bit shifts. `RUN CDIV.ATX` prints Gruppen: 14 / Rest: 2. The C 0.5 host crosscompiler produces
ATX2 executable files using the existing console services SYS1–4, not
a new ROM or a full ANSI C compiler. A custom program can be compiled
on the PC and copied into a fresh AtlasFS image. Follow the
[C textbook](Doc/AtlasC-Handbuch.pdf) and [language specification](Spec/atlas_c_05.md).

**Hardware:** see the [separate release gates](Doc/Atlas16-Release-Gates-SDK32.md)
before any board operation. Source-review kit generation is not a
successful board fit, and a logical simulation is not physical timing
acceptance.

## Books and source reference

- [System textbook (illustrated PDF, German)](Doc/Atlas16-Lehrbuch.pdf)
- [Atlas BASIC – beginner textbook, language and system reference (German PDF)](Doc/AtlasBASIC-Handbuch.pdf) · [tested example source files](Doc/basic_examples)
- [Atlas C – independent beginner textbook (0.5, German PDF)](Doc/AtlasC-Handbuch.pdf) · [language specification](Spec/atlas_c_05.md)
- [Atlas16 Resource Designer and widget audit](Spec/atlas_resource_designer_v1.md) — offline PC prototype, optional AtlasEdit companion; current BASIC APP subset only.
- [Current engineering status](STATUS.md) · [Roadmap](ROADMAP.md) · [Test evidence](TEST_REPORT.md)
- [Architecture](ARCHITECTURE.md) · [Memory and register map](MEMORY_MAP.md)
- [AtlasOS ROM and commands](Software/os/README.md)
- [BASIC, AtlasPython and Atlas C host SDK](Software/sdk/README.md)
- [Historical text-mode Runtime 0.5.1](Software/simulator/Atlas-16-OS-Runtime-0.5.1.html)
  (older functional simulation; not the SDK 0.32 entry point)
- [Historical desktop reference and experimental native demo](Spec/atlas_desktop_demo_01.md)

## Development snapshot

The physical DE10-Nano/HPS DDR3 128 MiB reservation has passed a
four-pattern diagnostic; that does not certify the complete native
board image. At the current logical milestone, actual Hack+ RTL and a
guarded synthetic DDR model run AtlasOS MOUNT, TYPE, RUN, DIR, MODE
and the staged graphics API with the trusted timer IRQ. The native
graphics glyph primitive and locally generated proportional FreeSans
masks have real core/DDR oracle tests.

![AtlasOS desktop reference at 1280×720](Doc/figures/atlas-desktop-reference-720p.png)

The image is a historical calculated reference to the early native desktop
draw program, not a screenshot of the current SDK. Runtime 0.38 supports
actual desktop launchers; complete physical board timing and acceptance
are separate gates.

See the test report for exact results and blockers. No release of a
physical programming image is implied by a simulation pass. The
normal Classic and older experimental ROM profiles remain separate.
