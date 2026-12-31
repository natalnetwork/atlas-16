# AES1d — direct graphical launcher and explicit Text mode menu

Explicit eight-page linked PC test candidate. Prior AES1c ROM/HTML are
source-pinned and unchanged. Not an SDK release, production API, native file
manager, complete system settings, or physical FPGA timing qualification.

## Observed failure and native correction

The exact AES1c guest was exercised at nine visible hit regions, with/without
mounted disk and font (18 runs). All five existing GUI app click paths wrote
MODE=0 followed by MODE=1 at launch, then again at close. Files menu/icon
intentionally entered text DIR. Terminal was already correct. This was native
ROM policy, not a canvas display bug.

The direct successor uses the ordinary pre-mode verified file read from AES1c,
sets trusted desktop origin, preserves hidden text-console backup, and enters
`SHELL_APP_BEGIN` without setting TEXT. The mode preflight permits already-
graphics only for exact admitted GUI origin, valid pending app ordinal, low
mode-status bits 4 and inactive desktop input. Existing ATX3 verification,
owner revoke/issue, render, PRESENT and cursor rearm remain in force. Direct
app close with known graphics mode restores the console *backup* (not display
mode) and redraws/presents the desktop. An explicitly chosen F1 app text
frontend remains a supported app operation; Escape closes that app and
restores graphics. Uncertain mode/graphics state quarantines instead of
silently dropping into a shell.

If the native deeper loader fails, revoke owner via the existing path first,
then present a name-specific graphical error (with known mode/authority).
A valid filesystem containing an ATX3 header with invalid version is tested,
not falsely diagnosed as an absent file. Unknown/pending graphics conditions
fail closed. The modal remains private; no new public system service.

The same native desktop scene generator adds visible `Text mode` at logical
x356 with half-open region x=[344,454), y=[0,26), event 11. Only this region
requests TEXT from desktop. Desktop Escape and old X location do nothing;
the old visual X was removed, bottom text updated to `Text mode: menu`.
Files is an honest native `Not available yet.` placeholder until actual
native file manager; Terminal remains placeholder. The bar is fixed actions,
not a finished dropdown menu implementation.

## ROM and stage

The same cold page6 stage and common run-table renderer are retained. The
new generated stream bounds 4666/5423 (previous 4663/5436), 1133 unique
nonzero literal writes + 1327 clear writes: 2460 ordered writes. Common
renderer only changes static bounds, including the peephole-biased upper
limit, rather than adding a second drawing pass. Independent data oracle
constructs the typed stream/glyph addresses and ordered exact write trace.
Actual synchronous CPU+IR2 store: 20 rows, 582,488 assertions, all 4 original
selectors, 4 injected timer returns, ten pre-entry denials and two post-entry
failstops. Stage 14842 retires without IRQ (prior 14989), 14868 with IRQ.
Common ROM 23005/24576 (1571 free), page6 2779, page7 4738, 57 gates. Desktop
origin uses existing private previously-reserved RAM14109 while app admitted;
0 cleared on normal desktop entry/alert close. No additional public MMIO.

## Acceptance

- Exact guest 24 rows (12 actions twice, preloaded resources or not): Editor
  button/icon, Writer button, Calc button/menu open and close with MODE=[1,1]
  only; Files/Terminal icon/menu native messagebox MODE=[1,1]; old X and
  Escape MODE=[]; only explicit Text mode menu MODE=[0] and a shell prompt.
  The actual graphics-state trace verifies no transient TEXT state in the
  first 11 actions. Original new desktop image returned pixel-identically.
- 14 graphical error/placeholder cases including prior missing apps, bad
  volume, corrupt app bytes, malformed shallow header, deeper invalid ATX3
  header and repeat. 3 injected draw/present/restore faults safely quarantine.
  Exact independent 854x480 pixel comparisons, held key/drag/sequence gap
  rejected, immutable disk. No TEXT writes during error alerts.
- Actual offline Chromium canvas exercised all 12 action paths, direct
  GUI start/close for each, dedicated Text mode menu and actual VERSION CLI
  afterward, deliberately chosen F1 app frontend TEXT→GUI→desktop. No JS or
  network errors. [Native screenshot](../Doc/figures/atlas-desktop-direct-aes1d.png).
- Previous AES1b full F2 functional/RTL stage regression again passed (23
  RTL cases, 681634 assertions), actual private owner grant protected, eight
  file proofs paired. The explicit test package is not physical hardware.

Paired launch counts (guest instructions from actual functional guest, not
physical FPGA clocks), baseline AES1c vs AES1d with preloaded resources:

| Action | Before | After | Delta |
|---|---:|---:|---:|
| Editor button | 2044963 | 2044448 | -515 |
| Writer | 1912001 | 1911990 | -11 |
| Calc button | 1430714 | 1430693 | -21 |
| Calc menu | 1430707 | 1430700 | -7 |
| Editor icon | 2044963 | 2044955 | -8 |

New menu text adds approximately 42k functional guest instructions to the
first conservative full-scene Terminal alert; retained-display optimization
remains a separate meaningful performance step. Source/measurement pins in
[exact test ledger](atlas_desktop_direct_launch_cycles_v1.json).

Next: boot mode TEXT/DESKTOP through ATLAS.CONF, safe default and actual
native boot path (no browser-only assertion); user wants the graphical
system settings dialog at the end of the project. Real Files application,
public shared menu/window widget ABI and physical top acceptance remain open.

### Reproduce
Use exact released AES1c and pinned font as in earlier specification.

```sh
export PYTHONPATH=Tools:Software/tools
python Tools/package_atlas_desktop_direct_candidate.py /tmp/aes1c FreeSans.ttf /tmp/aes1d
python Tools/build_atlas_desktop_direct_oracle.py FreeSans.ttf /tmp/aes1d/APPS32.IMG /tmp/drvec
node Software/simulator/test_desktop_direct_launch.cjs /tmp/aes1d /tmp/paths.json
node Software/simulator/test_desktop_direct_errors.cjs /tmp/aes1d /tmp/drvec/missing-apps.img /tmp/drvec/bad-volume.img /tmp/drvec/corrupt-app.img /tmp/drvec/malformed-app.img /tmp/drvec/deep-invalid-app.img /tmp/errors.json /tmp/drvec/oracle.json
python Tools/test_atlas_desktop_direct_scene_rtl.py /tmp/aes1d FreeSans.ttf --out /tmp/scene-rtl.json
python Tools/test_atlas_desktop_direct_mutations.py /tmp/aes1d
python Software/simulator/test_desktop_direct_browser.py /tmp/aes1d/candidate.html /tmp/drvec/oracle.json --chromium /path/to/chromium --screenshot /tmp/desktop.png --report /tmp/browser.json
python Tools/package_atlas_desktop_direct_preview.py /tmp/aes1d /tmp/drvec/missing-apps.img /tmp/desktop.png /tmp/Atlas16-Desktop-AES1d-Preview.zip
```
