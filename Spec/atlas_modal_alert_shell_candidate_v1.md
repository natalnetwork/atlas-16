# AES1b — actual linked AtlasOS modal help (opt-in IR2 candidate)

The first integration uses F2 inside a **generic GUI ATX3 app** to display
OS-owned help with two fixed lines and one OK button. This is intentionally
non-destructive, not a file-delete path, and does not add a public SYS or
change the default SDK. Editor/Writer, text apps and native private file-owner
grants do not enter this profile yet. A full desktop/FPGA qualification is
separate. Logical profile is the exact current cold IR2 DOS/file proof ROM.

## Lifetime and placement

The linked candidate uses instruction page 5, with a checked entry and
common return gate. No production peripheral/register allocation. Old
code sizes/labels remain fixed where possible; only three fixed anchor
substitutions and appended common code/gates. The existing timer-only IRQ
contract remains; no scheduler/device work while modal foreground owns input.
The ordinary GUI draw path pays a small measured branch overhead only;
no-op receipt paths untouched. Existing reuse receipt is invalidated on entry,
remains invalid on return (next real app render may arm normally).

RAM3616–3839 is phase-local (also BASIC line index; GFX2c capture-only
candidate is separate and not combined). Exact old direct references
are audited; BASIC exclusive phase must be zero and its release sweep
already clears this range. All access is serialized while app owner is
paused, no pending HAL, file bank/gate/cursor/reuse or lease authority.
Cold boot initializes the control words before shell; generation retained
within this GUI lifetime, BASIC release clears it (no external generation
capability in this private help path). 3616–3736 maps old alert words
32–152; 3737–3772 is at most 36 header/descriptor words; 3773–3829 is at
most 57 payload words. Only fixed two-line OK-only source accepted, unlike
isolated AES1a's broader contract; no externally writable app entry, no
addressable pointer. 3830–3839 integration control/return scratch. Existing
active app frame and state are never overwritten; installer uses inactive
frame. Foreground briefly selects the inactive descriptor only during the
synchronous native renderer/pointer calls, restores the actual app index
before any ordinary scheduler/app path. No host authority active.

## Protocol

A real shell key sample F2 is intercepted from the existing unsupported
key tail. Preflight rejects non-generic GUI, non-ready app, any active file
or lease/gate authority, or unsafe device/IRQ context without changing app.
Save original instruction page, frame index, owner and front. Prepare and
install fixed native alert (only style1, 2 lines) using AES1a code relocated
semantically; authenticate generation/receipt, never publish directly.
One native renderer continuation invokes private panel decoration on page5
only after structural frame validation, otherwise branches to original draw.
Existing PRESENT must report success and consume the ready token, source
and frame must agree; only then acknowledge visibility. If failure is
known pre-presentation and bank/front certain, abort and preserve app;
if ambiguous, quarantine (no return to interactive app). During modal
foreground, direct key rearm consumes Enter/Escape only; coherent mouse
press/release from existing input/hit-test path only. No ordinary app event
or DOS scheduler dispatch. Old retained app frame is redrawn/presented with
chrome disabled and checked ACK. Reinitialize pointer and drain held key,
clear private ownership last and restore original page before KEY_POLL.
No external file or user data changes. Active app state/frames unchanged.

Acceptance: exact default source/ROM pin, source-map bounds, actual linked
native guest commands and F2 entry (not host PC jump), old pixels and app
state exactly restored, mouse and keyboard rearm, repeated dialog and
normal app actions, text/editor/writer/authority denial, fault quarantine,
real old command/drawing workload comparison and new common/page budget.

## Implementation and observed acceptance

The prior exact ROM SHA256 is
`c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40`;
without `modal_candidate=True` it remains unchanged. Explicit candidate
ROM `0a2d36958d9f4fa05ca81c75d2ddaed6b5fdcddadd2a0af4b27fa20ac4a01715`,
HTML `f1291e1a91343375e50807675c62e84abc28536372aad951681f7e02477f235e`.
Every old code label/host observer remains at the old PC except generated
gates and the reserved page5 label; binary comparison proves only the
five fixed anchor words plus relocated far-gate address references change
in old initialized code. New common 24,555/24,576 words (**21 free**),
page5 2,063/8,192 words; 55 gates. The 249-word common increase motivates
further cold relocation before general widget-library growth. Existing
selector logic rejects >4 except the two exact page5 gates with the private
modal marker. All data-transfer/restore and IRQ boundaries remain checked.

- Actual linked functional runtime loads the unmodified SDK32 example
  executable `COUNTER.ATX`. F2 enters native ROM only on generic GUI with
  no active authority. Proof compares all 204,960 packed words (409,920
  logical pixels), independent alert-frame oracle and exact original
  display, app state and frame, executable copy, setup/file cache,
  text shadow and disk. Two real modal cycles: Enter and confirmed
  pointer; held F2, ignored keys, drag outside and skipped mouse sequence
  cannot dismiss. Two real counter +/- clicks after restore, F1 round-trip,
  Esc close, BASIC COUNT, cleared 224-word workspace and subsequent new
  app/F2/Esc also pass. Initial open 315,833 and keyboard close 140,333
  functional guest retirements, second pointer cycle 463,362 including
  test input polling. Two cycles: 4 PRESENTs, 788 Blitter starts,
  170 exact inactive-frame writes, 1,198 guarded frame reads (including
  renderer/pointer), selectors 5,5,0,5,5,0. Display hash restored exactly.
  No physical response time claimed.
- Four linked injected failures: installer corruption and first draw error
  abort before any PRESENT, original app and display unchanged. Mode-ACK
  corruption and restoration draw failure quarantine, no app resume,
  old app state and descriptor retained. Actual TEXT, Editor, Writer and
  private-owner busy state reject F2. Actual live verified owner grant
  rejects F2 **before** any selector write, grant remains valid; subsequent
  ordinary close and BASIC restore/sweep exact, 5,376 protected reads and
  1,344 writes unchanged. The ordinary file proof is separately paired
  across eight positive cases: 0,1,36,511,512,513,4096 bytes; exact ordered
  payload and independent grant/receipt verification. No added file-path
  retirements except explicit IRQ test (+12). No writes to real disk.
- Actual synchronous Hack+ CPU, full 8-page instruction load/verify, exact
  linked SHELL_APP_KEY, delayed protected bank window and timer IRQ: 23
  cases, 681,634 assertions, 92,884 retired operations, 206,106 logical
  clocks, 1,192 writes/852 reads, 16 precise IRQ returns. Eight page5 stage
  installations followed by explicit known pre-display abort across original
  pages 0–3 and both active frame banks; max 15,516 logical clocks stage+abort,
  not a renderer/physical benchmark. Seven rejected contexts and eight
  injected delayed transfer failures, no unauthorized receipt. Actual
  complete presentation and input tested in functional/Chromium paths rather
  than claiming full physical HDL video composition. Six runnable linked
  machine-code mutants rejected, including live authority admission,
  held keyboard, app index restoration, omitted PRESENT/old redraw and
  incorrect instruction page restoration.
- Actual offline Chromium 156 headless GUI, both directly and after extracting
  the explicit five-file test ZIP: F2 keyboard queue, Enter and actual pointer
  click, exact restored app frame, actual counter +/- after returning, Escape,
  immutable disk, no web request or JS error. No browser mockup. [Native
  browser canvas](../Doc/figures/atlas-alert-linked-aes1b.png). ZIP is a
  private test handoff, not a released SDK or `.sof`.

| Paired ordinary workload | Prior logical guest retires | New | Delta |
|---|---:|---:|---:|
| VERSION | 329376 | 329376 | 0 |
| MOUNT | 891724 | 891724 | 0 |
| FONT | 2003535 | 2003535 | 0 |
| DIR *.BAS | 1111663 | 1111663 | 0 |
| RUNGUI Counter launch | 2003448 | 2003452 | +4 |
| No-effect X event | 32631 | 32631 | 0 |
| F1 round trip | 274849 | 274840 | -9 |

Timing differences include functional polling/IRQ phase. Normal unchanged
renderer crosses only a private marker branch; no ordinary public widget
release. Next generalize the safely serialized state/receipt to real app-level
resource and dialog services, handle Editor/Writer redraw and private lease
transition deliberately, reclaim common ROM capacity and qualify physical
M10 separately. Full window compositing, file chooser, and compiler bindings
are not implied by this help test.

[Exact machine-readable cycle ledger](atlas_modal_alert_shell_cycles_v1.json).

Reproduce using the pinned SDK32 ZIP and exact FreeSans as in CODE2b:

```sh
python Tools/package_atlas_dos_file_proof_candidate.py SDK32.zip FreeSans.ttf /tmp/aes-base
python Tools/package_atlas_modal_alert_candidate.py /tmp/aes-base FreeSans.ttf /tmp/aes-candidate
python Tools/build_atlas_modal_help_oracle.py FreeSans.ttf /tmp/pixel-oracle.json
node Software/simulator/test_modal_alert_shell.cjs /tmp/aes-candidate /tmp/aes-base /tmp/pixel-oracle.json
python Tools/test_atlas_modal_alert_link_rtl.py /tmp/aes-candidate
python Software/simulator/test_modal_alert_shell_browser.py /tmp/aes-candidate/candidate.html --chromium /path/to/chromium --screenshot /tmp/help.png
python Tools/package_atlas_modal_help_preview.py /tmp/aes-candidate /tmp/help.png /tmp/Atlas16-Desktop-Help-AES1b-Preview.zip
```

The pixel oracle is generated independently with AES1a's `frame_for(1,
['F1: dual-mode view','Esc: close app'])`, `oracle(frame,font,True)` and packed
little-endian 16-bit pixel words (see tests); its expected SHA256 is
`d774e3f34232ff06c14d23fa54aa7110ca3df7dbf7f77ba6e4217f3bd7d6a61f`.
For live-owner/file regression and mutant scripts generate the same metadata,
app and stage vector directories as CODE2b plus the native file vectors.
