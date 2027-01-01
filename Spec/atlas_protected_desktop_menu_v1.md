# Protected Document desktop: explicit first menu experiment

This is a source-only successor experiment on the exact Document v4 ROM
(e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7).
It is not the physical 45 MHz ROM, is not a new ATB2 authority pin, and
must not be deployed.

The existing PC simulator's independent AES1d direct launch profile and
the Document file-service profile have mutually exclusive page and RAM
ownership. The latter currently contains the earlier desktop with an
Escape/X text exit and automatic TEXT transitions for legacy launches.
Simply setting both compiler flags is explicitly rejected by the linker.

The first proof concerns the interactive Desktop's explicit text exit:

* The visible Text mode menu at native logical x=344..453, y=0..25 is the
  previous event-1 hit mechanism's new geometry; the old X is not drawn
  and no longer hit-tests. A deliberate press/release in the same region
  calls the previous confirmed MODE TEXT path. Drag-out cancels.
* Escape in the two desktop-scope keyboard paths is ignored. No change
  in an application context.
* In this experiment only, the two unimplemented Terminal actions do
  not falsely exit to TEXT; a modal error is still pending.
* All protected scene stage entry/return/owner/IRQ checks retain the
  existing code, including the fixed caller. The static scene changes
  through the already audited table generator; neither the renderer's
  algorithms nor the shared file/Writer staging ownership has changed.
* This slice does not yet satisfy the user's all-app/direct-return
  requirement. Actual graphical alerts for failed launches, safe app
  preflight from GRAPHICS, legitimate native direct app start/return,
  Files, and selectable persistent native boot require further work.

Current common ROM 24,451/24,576 words (125 remaining). Page capacity
must be budgeted independently; overlay space does not automatically
increase common address space. The next steps should reserve checked
phase-local scratch, relocate cold dialog/launch routines only, and
prove the full real protected ROM state including owner/CRC semantics
and no TEXT mode write except deliberate exit (or an explicitly selected
dual frontend). Never weaken an existing guard or replace file authority
with an emulator-only shortcut. Re-run the exact protected ROM witnesses
and full physical timing/input/scanout acceptance before any promotion.

## Reproduction

Run `PYTHONPATH=Tools:Software/tools python Tools/test_atlas_protected_desktop_menu.py`
using the exact prior FreeSans font version. `--old` reproduces the
baseline failure. The candidate builds only with the explicit
`protected_desktop_menu_font` on the exact Document writer-wire profile.
No change to the default linked image or physical ROM pins.
