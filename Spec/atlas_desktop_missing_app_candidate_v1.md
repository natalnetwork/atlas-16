# ROMBANK9j / AES1c — native desktop launch errors

Explicit eight-page linked PC test candidate, not an SDK release, Quartus fit,
production ABI or permission to write a disk. Prior AES1b is unchanged unless
both optional source transformations are selected. The new flow uses native
ROM and the existing verified file read, graphics drivers and mouse state
machine; the browser supplies input and models the machine, not dialog logic.

## Cold data relocation

The old desktop run-table staging body had 2,726 straight-line literal
instructions, 1,143 unique fixed writes and a bounded clear of RAM4096–5435.
Move the clear, literal writes and initial reader pointer to instruction page 6.
The hot table renderer, clipping, fill and glyph routines remain common. The
common entry tests exclusive foreground ownership, selector 0–3, no active
BASIC, private file owner, modal, pending storage or blit, and timer-only IRQ
(or interrupts disabled). BUSY=3 shares RAM3523–3526 with the existing DOS and
cold-message gates only while idle. Bank 6 repeats the guard before staging.
The common return validates BUSY and bank, restores/rereads the original
selector, clears scratch, resumes `GFX_RUN_NEXT`; denial before entry does not
write staging. Invalid post-entry state stops rather than continuing.

| Linked image | Common ROM words | Free common words | Page 6 | Page 7 |
|---|---:|---:|---:|---:|
| AES1b | 24,555 | 21 | 4 | 4 |
| ROMBANK9j | 21,960 | 2,616 | 2,809 | 4 |
| AES1c | 22,736 | 1,840 | 2,809 | 4,436 |

Reclaimed 2,595 common words before the feature, and 1,819 net versus AES1b.
The exact old 2,483 ordered RAM writes are independently derived by executing
the old binary in `hack_ref`, then compared write-by-write in the real
synchronous CPU/overlay RTL. 20 rows, 585,312 assertions, 120,812 retirements,
241,624 logical clocks; all four saved selectors, 4 actual timer returns,
10 pre-entry denials and 2 post-entry injected denials. Old stage 14,794
retirements, new 14,989 without interrupt (+195; once per desktop redraw).
With timer, 15,015. No physical timing claim.

## Launcher and dialog

- Terminal menu/icon (IDs 7/9) was an explicit TEXT-mode shortcut. It is now
  a placeholder alert `Terminal / Not available yet.` rather than a false
  claim a named executable was queried. Explicit Esc/X and `MODE TEXT`
  retain their previous behavior; Files still opens actual DIR in TEXT.
- Editor, Writer and Calculator now mount and load the verified font if
  needed, and perform their ordinary bounded `RUNGUI` filename lookup and
  verified data read while the desktop remains visible. The same verified
  staging bytes are then reused after confirmed TEXT ACK for the ordinary
  ATX3 loader; no redundant lookup, no unverified host path or write. On
  successful read, require status12, bounded size/header and valid pending
  origin before mode switching. The regular deeper ATX3 validation still
  runs afterward. Its later errors and any actual mode-ACK failure are not
  claimed to be covered by this preliminary desktop dialog.
- Native output status9 for the app read maps to `Application not found.`;
  storage/mount/font/read/checksum or simple header error maps to `Could not
  read or load.`. Check actual run mode as well as status before diagnosing
  absence. The header-error branch does not depend on a stale status9.
  Fixed bounded English text is in ROM. No host preflight or external service.
- Native desktop-only modal state RAM14104–14109 (phase/app/reason/original
  front/key armed/reserved); boot clears it. Page7 holds eight fixed, native
  rectangle/text sequences; BUSY=4 serializes entry/return via the same
  exclusive gate scratch. Uses pinned FreeSans masks, independent of mounted
  font for diagnostics. Static scene is rebuilt on inactive graphics surface,
  modal chrome is drawn on that surface and the actual `GFX_NATIVE_PRESENT`
  routine must acknowledge visibility before input. Restore by drawing old
  desktop to the other surface and presenting; exact old pixel contents and
  original front selector proven. This first safe implementation redraws
  the desktop; dirty rectangle/retained-surface optimization is future work.
- `GFX_DESKTOP_INPUT_POLL` handles real coherent mouse snapshots, not DOM
  dialogs. Private half-open OK bounds x=[367,487), y=[260,295); press and
  release in same region, drag or stale/skipped sample disarms. Fresh key-up
  then Enter/Escape closes; no underlying icon activation. Mode remains
  GRAPHICS. Cursor is hidden during transition, rearmed at restore; current
  mouse sample drives its position. A graphics command or uncertain ACK
  fail-stops with existing quarantine; no blind mode switch.

## Acceptance and measured budget

10 actual functional launcher alerts: Terminal menu and icon, all three
missing apps, repeat, invalid volume, corrupted app payload, valid filesystem
with malformed program after preceding missing-file status. Pixel comparison
against independently rasterized 854×480 desktop and dialog, genuine input,
zero TEXT mode writes during these alerts, read-only media unchanged.
3 injected overlay draw / mode acknowledgement / restore failures
quarantined. 5 executable machine-code mutants rejected. Three existing
apps start and return to same desktop; F2 help still passes the full positive,
fault and denied contexts. 23 AES1b actual linked stage/abort RTL rows and
681,634 assertions again; live verified private owner denied F2 before select,
all owner counts preserved; eight old file-boundary proofs have 0 delta except
12 extra retirements for the deliberately injected IRQ.

| Paired ordinary path | AES1b | AES1c | Delta guest retirements |
|---|---:|---:|---:|
| DESKTOP | 1596002 | 1595994 | -8 |
| Editor icon launch | 4079654 | 4079651 | -3 |
| Writer icon launch | 1912357 | 1912343 | -14 |
| Calc icon launch | 1430536 | 1431044 | +508 |
| Editor close | 1378428 | 1378946 | +518 |
| VERSION | 329376 | 329382 | +6 |
| MOUNT | 891724 | 891730 | +6 |
| FONT | 2003535 | 2003547 | +12 |
| DIR *.BAS | 1111663 | 1111669 | +6 |
| RUNGUI Counter launch | 2003452 | 2003419 | -33 |

Measured functional guest retires, not physical clocks. Reusing the pre-mode
verified bytes instead of doing a second lookup avoided a measured ~587k
extra guest retires per icon launch in the exploratory double-lookup variant.
Opening Terminal alert takes ~1.47M guest retires; restore ~1.26M, including full
redraw and modeled handshakes. Optimize retained display later, not by
removing visibility checks. [Exact measured ledger](atlas_desktop_missing_app_cycles_v1.json).

Actual offline Chromium browser exercised Terminal icon/menu, Enter/mouse,
installed Calc and return, missing Editor on a valid alternate test disk,
no external network or JavaScript error. [Native screen capture](../Doc/figures/atlas-alert-desktop-aes1c.png).

### Reproduce

Use SDK32 ZIP and exact FreeSans as in AES1b. Commands from repo root:

```sh
export PYTHONPATH=Tools:Software/tools
python Tools/package_atlas_dos_file_proof_candidate.py SDK32.zip FreeSans.ttf /tmp/base
python Tools/package_atlas_modal_alert_candidate.py /tmp/base FreeSans.ttf /tmp/aes1b
python Tools/package_atlas_desktop_scene_candidate.py /tmp/aes1b FreeSans.ttf /tmp/scene
python Tools/package_atlas_desktop_scene_candidate.py /tmp/scene FreeSans.ttf /tmp/aes1c --alert
python Tools/build_atlas_desktop_missing_oracle.py FreeSans.ttf /tmp/scene/APPS32.IMG /tmp/vec
node Software/simulator/test_desktop_missing_app.cjs /tmp/aes1c /tmp/vec/missing-apps.img /tmp/vec/bad-volume.img /tmp/vec/corrupt-app.img /tmp/vec/malformed-app.img /tmp/alerts.json /tmp/vec/oracle.json
node Software/simulator/test_desktop_scene_banked.cjs /tmp/aes1b /tmp/aes1c /tmp/pair.json
python Tools/test_atlas_desktop_scene_banked_rtl.py /tmp/aes1b /tmp/aes1c --out /tmp/rtl.json
python Tools/test_atlas_desktop_missing_mutations.py /tmp/aes1c /tmp/vec
python Software/simulator/test_desktop_missing_browser.py /tmp/aes1c/candidate.html /tmp/vec/missing-apps.img --chromium /path/to/chromium --screenshot /tmp/terminal.png
python Tools/package_atlas_desktop_missing_preview.py /tmp/aes1c /tmp/vec/missing-apps.img /tmp/terminal.png /tmp/Atlas16-Desktop-AES1c-Preview.zip
```
