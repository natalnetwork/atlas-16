# Atlas-16 Classic Runtime 0.1

First standalone browser simulator for Classic Hack. Download and open
`Atlas-16-Classic-Runtime-0.1.html` in a modern desktop browser, locally or
offline. No server, dependencies, install, telemetry or network requests.
The only external hyperlink is to the reference source revision.

## Try it

1. The original Atlas screen/keyboard demo is preassembled. Click **Start**:
   the ROM writes all 8192 screen words, then mirrors the current key code in
   RAM[0] and word SCREEN. Click the screen to focus, or hold one of the
   onscreen keys.
2. **21 + 21** demo, **100 Schritte**, RAM[0] = 42 (0x002A).
3. Open own .asm/.hack/.bin file. Binary format is 16-bit big-endian words,
   matching `hackasm.py --bin`. In the editable source area enter .asm or
   .hack, then **Assemblieren / ROM laden**. Export the loaded .hack or source.
4. Step, run/pause, change speed, click a ROM line or set numeric breakpoint.
   Inspect A, D, PC, KBD, current instruction, RAM and screen. Numeric entries
   accept decimal or 0xHEX.
5. CPU-reset zeroes A/D/PC and restarts instruction counter, retains RAM,
   screen and current keyboard. Cold start also clears RAM/screen/keyboard.
   Load an image clears memory for reproducibility.

## Semantics / limits

- Classic 15-bit ROM and data address, 16-bit A/D/ALU, signed jump flags,
  old A for both M destination and jump target; all 64 raw ALU controls.
- RAM 0x0000..0x3FFF, screen 0x4000..0x5FFF, KBD 0x6000 (RO).
  Classic reserved 0x6001..0x7FFF read 0/write ignored, as in Atlas RTL.
  LSB then higher bits are displayed left-to-right. Default white on black
  matches Stage A; display inversion is purely visual.
- One simulator step = one retired instruction, not a physical clock cycle.
  Program continues through native self-loop, or simulator stops on PC
  outside loaded image. Invalid instruction prefixes are diagnosed, not
  synthesized. RAM initialized zero, not a hardware power-on claim.
- Classic symbol table only. Hack+ memory bank, SDRAM, sound, graphics
  extension, sprites, OS, actual bus contention and FPGA timing not modeled.
  The current screenshot is not a test of any physical FPGA.

## Reproduce checks

```sh
python3 Software/simulator/build.py --check
python3 Software/simulator/test_runtime.py
```

Uses Python and Node for development tests; the user HTML does not require
either. Tests compare against existing independent oracle's 41,155 instruction
vectors and 1,800 assembled words, check parsing/errors/reset/MMIO, run three
original demos, and exercise UI event handlers with a DOM fixture. Full browser
visual QA was not performed in the execution environment. Rebuild with
`python3 Software/simulator/build.py` after modifying template or assembler tables.

# Atlas-16 OS Runtime 0.2 (functional, optional)

Open **Atlas-16-OS-Runtime-0.2.html** locally in a modern desktop browser.
It is a standalone file with the exact native 9,385-word shell-dir ROM,
an original demo AtlasFS image, and a functional Hack/Hack+ CPU model.
No host-side interpretation of shell commands. Start in Hack+, then
type MOUNT, TYPE A.TXT, DIR, MORE, HELP. The command field feeds actual
guest keyboard samples and Enter; the screen can also take direct
keyboard input. Classic mode retains a working console but reports
storage unavailable. Load a bounded sector-aligned image from the file
picker; changing image resets the guest. The selected image is copied
for read-only access. No network, host execution or media writes.

The core implements bank windows/protection, monochrome framebuffer,
functional timer/precise nonnested IRQ, and read-only indexed sector
transport. It deliberately omits physical bus contention, DDR/HDMI
timing, color/sprites/audio, HPS boot and other unmodeled devices.
Two nominal timer clocks per retired instruction and a short fixed
synthetic sector delay are **instruction-model assumptions**, not
board timing measurements. Speed is simulation instructions/second.

Reproduce:
    python3 Software/simulator/build_plus.py --check
    python3 Software/simulator/test_plus_core.py
    node Software/simulator/test_plus_dom.cjs

The core test boots both native ROM modes, drives real guest keyboard
commands, checks exact console words, bank protection, timer IRQ
save/return, indexed storage validity, cancellation/bounds and no
media writes. Deterministic DOM smoke runs the same ROM through the
HTML UI. The older Classic ROM/runtime was rechecked: 41,155 CPU
vectors, 1,800 assembler words, three demos and UI fixture passed.
A real-browser Playwright test is included as test_plus_ui.cjs;
Chromium's executable was missing in the development environment
(the installed wrapper had no binary), so real browser QA remains
unconfirmed. Run with a local Playwright Chromium or set
ATLAS_CHROMIUM to a working executable.

## Native OS Runtime 0.3 (ATX1)

`python3 Software/simulator/build_plus.py --run` generates
Atlas-16-OS-Runtime-0.3.html. The shell's real guest firmware invokes
the native ATX1 interpreter only after AtlasFS checksum verification.
Demo commands MOUNT, RUN HELLO.ATX, RUN COUNT.ATX print original
text and a countdown via the guest console. Invalid RUN A.TXT
reports ATX FORMAT; TYPE still displays the original text. The
ATX sidebar displays the guest's published HALT result, not a JS
emulated shell. `node Software/simulator/test_plus_run_dom.cjs`
tests exact embedded scripts/ROM/image with deterministic DOM,
both modes, success/fault pixels and timer. Version 0.2 is unchanged,
and the default builder still generates it. No actual browser,
board, physical timing, color or sound proof in this profile.

### Text Runtime 0.5.1 fullscreen preview
Open the downloaded self-contained HTML in Firefox/Chrome, not a
small embedded preview. The Vollbild button requests browser fullscreen
and keeps 1× or larger integer physical pixel scale (including DPR),
with scrolling rather than font downscaling if the viewport is too small.
If fullscreen is denied by an iframe, it expands the panel locally.
Escape exits fallback/fullscreen. Same exact native text ROM as 0.5;
no FPGA timing or device changes. Rebuild with build_text854.py --fullscreen.
Real Chromium 1920×1080 passed 1708×960 at 2× and native boot.

### Monitor Runtime 0.6 (offline)

Open [Atlas-16-OS-Runtime-0.6-Monitor.html](Atlas-16-OS-Runtime-0.6-Monitor.html)
in a desktop browser and click Start. The keyboard sends genuine
guest input to the embedded monitor ROM; JavaScript does not assemble
or disassemble monitor commands. Try:

    ASM D=M+1;JGT
    DISASM FDD1
    PUT @42
    PUT D=A
    LIST 1
    LEN
    CLR

The sidebar displays the count from actual guest RAM. The buffer
is volatile and not executable, and no host filesystem writes occur.
Mounting the read-only demo and running API.ATX still works. Use
Vollbild for integer physical pixel scaling. The older 0.5 and
0.5.1 HTML files remain byte-identical.

    python3 Software/simulator/build_text854.py --monitor --check
    python3 Software/simulator/test_monitor_browser.py --chromium /path/to/chromium

This models native text, Hack+/HAL and read-only AtlasFS only; no
hardware graphic mode, sound, physical HDMI/DDR or timing guarantee.

### Symbol Runtime 0.7 with .hack export

Open [Atlas-16-OS-Runtime-0.7-Symbols.html](Atlas-16-OS-Runtime-0.7-Symbols.html)
offline. This is a separate optional named-label guest ROM. Example:

    PUT @EXIT
    LIST 0
    PUT 0;JMP
    LABEL EXIT
    LIST 0

The first LIST reports UNRESOLVED LABEL, the second prints @2.
Use **.hack exportieren** to download the two actual machine words
as a conventional 16-bit ASCII binary file. The export is disabled
while any reference is unresolved or the buffer is empty/corrupt.
No guest writes or host code execution occur on export. This is
browser file exchange, not a physical AtlasFS write.

    python3 Software/simulator/build_text854.py --monitor-symbols --check
    node Software/simulator/test_monitor_export.cjs
    python3 Software/simulator/test_monitor_symbols_browser.py --chromium /path/to/chromium

Existing 0.5, 0.5.1 and 0.6 HTML files remain unchanged.

### Exchange Runtime 0.8: explicit .hack import/export

Open [Atlas-16-OS-Runtime-0.8-Exchange.html](Atlas-16-OS-Runtime-0.8-Exchange.html)
offline. Use the sidebar to select a conventional Hack .hack file,
then **Importieren**. 1–128 canonical 16-bit ASCII lines (LF/CRLF)
are accepted; malformed, reserved or oversized inputs are rejected
as a whole before any input is sent to the guest. Import is enabled
only for an empty program and label buffer. Export unsaved work
first if needed, then explicitly type CLR; import never clears
the buffer automatically.

The browser sends one actual `PUTHEX` keyboard command per word,
waits for the guest result and verifies the staged word and zero
fixup tag. Cancel stops after the current command; any confirmed
prefix remains available for examination/export. A .hack export
is a PC file download, not a guest filesystem write or run command.
At desktop widths the canvas is a 1:1 854×480 surface; Vollbild
remains available for larger integer scaling.

    python3 Software/simulator/build_text854.py --monitor-import --check
    node Software/simulator/test_monitor_import.cjs
    python3 Software/simulator/test_monitor_import_browser.py --chromium /path/to/chromium

Previous runtimes remain reproducible and byte-identical.

## Desktop Runtime 0.9 preview (native combined guest ROM)

`build_desktop_preview.py` builds an offline HTML preview (and
reference PNG) from the actual combined compact pointer/cursor/
BEEP/monitor ROM. Pass a local licensed font; the verified
FreeSans from Debian fonts-freefont-ttf 20120503-10 has SHA256
0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb.
The exact FreeSans ROM has 31,251 words and hex-file SHA256
61eec57aea55ffd5db9507fac5c4430b9ad46727ff3ebd2dc35ef53e0229c69d,
matching the full native RTL fixture. Optional SDK02 image is
embedded just like R3; optional supplied font copyright/license
is displayed in the HTML. The general-purpose Runtime 0.8 is
unchanged.

```sh
python Software/simulator/build_desktop_preview.py --font /path/to/FreeSans.ttf \
  --font-license /path/to/font-copyright --sdk-image /path/to/SDK02.IMG \
  Atlas16-Desktop-Preview.html
python Software/simulator/test_desktop_preview_browser.py Atlas16-Desktop-Preview.html \
  --reference Atlas16-Desktop-Preview.reference.png --sdk --chromium /path/to/chromium
```

Open locally, Start, type DESKTOP. Move the pointer, click Disk
or other targets, see actual semantic event in the side panel.
Drag between targets cancels. X or Escape returns to TEXT via
the guest's mode command. Other buttons do not open applications
yet. MOUNT and native SDK RUN still work. Native 1280×720 text
uses the actual 12×21 bitmap, graphics uses 854×480 RGB332 scaled
with the real coordinate ratios. The browser test checked raw
canvas pixels against the separately generated reference raster
exactly, as well as native cursor, semantic pointer event, X/
Esc, drag cancellation, and SDK RUNs. The browser device model
is functional: simple register handshakes and nominal VBlank,
no physical DDR latency, HDMI, USB, audio waveform, Ethernet
or FPGA timing acceptance. No host execution or disk writes.

## Native App Runtime 0.10 preview

New opt-in build uses actual full ROM 31,468 words (with local
FreeSans source), FONT/RUNGUI and app-switch F1:

```sh
python Tools/build_atlas_app_disk.py --font /path/to/FreeSans.ttf APPS04.IMG
python Software/simulator/build_desktop_preview.py --apps --font /path/to/FreeSans.ttf \
  --sdk-image APPS04.IMG --font-license /path/to/font-copyright Atlas16-Native-App-Runtime-0.10.html
python Software/simulator/test_native_app_runtime_browser.py Atlas16-Native-App-Runtime-0.10.html \
  --font /path/to/FreeSans.ttf --chromium /path/to/chromium
```

Open locally, Start, MOUNT, FONT ATLAS.FNT, RUNGUI COUNTER.ATX.
Click +/-; F1 switches both modes without losing state, ESC restores
the shell. RUN EDIT.ATX starts the actual native editor. This is
a functional model of hardware and immutable disk; not physical
timing, audio waveform, Ethernet, or writeable storage. Earlier
runtime builds remain unchanged by default.
