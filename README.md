# Atlas16

Atlas16 is an enhanced Hack (Nand2Tetris) computer on FPGA, with a
native operating system and an educational, gate-to-system development
path. The Classic CPU profile preserves the original Hack architecture;
Hack+ adds memory banking, graphics, sound, interrupts and peripherals.

## Start here

- [System textbook (illustrated PDF, German)](Doc/Atlas16-Lehrbuch.pdf)
- [Atlas BASIC – beginner textbook, language and system reference (German PDF)](Doc/AtlasBASIC-Handbuch.pdf) · [tested example source files](Doc/basic_examples)
- [Atlas C – independent beginner textbook (0.3, German PDF)](Doc/AtlasC-Handbuch.pdf) · [language specification](Spec/atlas_c_03.md)
- [Current engineering status](STATUS.md) · [Roadmap](ROADMAP.md) · [Test evidence](TEST_REPORT.md)
- [Architecture](ARCHITECTURE.md) · [Memory and register map](MEMORY_MAP.md)
- [AtlasOS ROM and commands](Software/os/README.md)
- [BASIC, AtlasPython and Atlas C host SDK](Software/sdk/README.md)
- [Offline text-mode Runtime 0.5.1](Software/simulator/Atlas-16-OS-Runtime-0.5.1.html)
  (download HTML and open locally; functional simulation, not real FPGA timing)
- [Desktop reference and experimental native demo](Spec/atlas_desktop_demo_01.md)

## Development snapshot

The physical DE10-Nano/HPS DDR3 128 MiB reservation has passed a
four-pattern diagnostic; that does not certify the complete native
board image. At the current logical milestone, actual Hack+ RTL and a
guarded synthetic DDR model run AtlasOS MOUNT, TYPE, RUN, DIR, MODE
and the staged graphics API with the trusted timer IRQ. The native
graphics glyph primitive and locally generated proportional FreeSans
masks have real core/DDR oracle tests.

![AtlasOS desktop reference at 1280×720](Doc/figures/atlas-desktop-reference-720p.png)

The image is a calculated reference to the new native desktop draw
program. The optional desktop shell profile supports DESKTOP/Esc in the
assembled instruction oracle; full desktop RTL verification and
physical board timing are separate acceptance gates. Menus and icons
are display-only in this initial milestone.

See the test report for exact results and blockers. No release of a
physical programming image is implied by a simulation pass. The
normal Classic and older experimental ROM profiles remain separate.
