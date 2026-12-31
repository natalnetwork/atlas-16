# AES2b — programmable window bounds and native drag capture

Opt-in successor to AES2a; old source, old browser preview and full SDK are
not altered. This is a private isolated native fixture, not a released
language ABI or a linked AtlasOS desktop. Programmatic Window properties:
Closable=1, Maximizable=2, Movable=4, Resizable=8. Four 16-word rows, one
active; words14/15 now MinWidth/MinHeight. Work area unchanged x=[0,854),
y=[26,454). MinWidth 72..854 and MinHeight 48..428; creation requires
legal current geometry meeting both. SET_MIN (operation8) validates
both and the saved normal rect; cannot implicitly resize, even maximized.
Identical minima are accepted no-op; actual change increments revision.
All flag/property/geometry operations retain owner/handle/revision checks.

Request words32..40 retain the former meanings. The isolated fixture adds
62/63 for requested minima (CREATE and SET_MIN) and 110 for 14-bit
pointer-sample sequence. These are fixture addresses only. Programmatic
SET_RECT7 is normal/created only: dimensions may change only with Resizable,
origin may change only with Movable, except the origin changes naturally
on a resize that preserves the opposing edge. All coordinates validated,
then compare new dimensions to stored minima. Successful SET_RECT still
increments revision as before. Maximizing/restoring is governed separately
by Maximizable, as it was in AES2a.

## Drag state and policy

Separate capture state at 64..79: active, handle, owner, revision, kind
(1 move; edge flag mask 2 left/4 right/8 top/16 bottom), start x/y,
original x/y/w/h, preview x/y/w/h, last sequence. All words zero when
inactive. The trusted pointer dispatcher gives operations
9 BEGIN, 10 UPDATE, 11 RELEASE, 12 CANCEL, with matching handle/owner/revision.
Coordinates are bounded physical logical samples x0..853,y0..479,
sequence 0..16383 inclusive; UPDATE/RELEASE must be exactly +1 modulo
16384. CANCEL is explicit (e.g. Esc, pointer cancellation/disconnection)
and requires matching receipt but no sample. Capture is exclusive: normal
mutating operations (including click/close, property change and create)
are refused until release/cancel, while GET remains read-only. Foreign owner/handle requests never change an existing capture. Stale revision, missing matching descriptor, corrupted active flag, original geometry/kind/start sample, skipped sequence, invalid coordinate or loss of active/normal state clears the matching capture and rejects, with no row mutation.

BEGIN requires active normal Window and revision below exhaustion, inside
the committed half-open rectangle. The 5-pixel exterior frame of a normal Resizable window selects edges/corners first, including the exterior top-right corner. Interior titlebar close/max controls have priority over moving; the remaining non-button 24-pixel titleband can move when Movable. A maximized or non-resizable window keeps the full titlebar control region. A miss/disabled action returns ignored.
Initial preview equals original geometry. A separate committed row and
preview are critical: UPDATE recomputes from original pointer/rectangle,
never cumulatively. Move clamps x to [0,854-w], y to [26,454-h].
On each resize axis the opposing edge stays fixed, clamped to workarea
and requested minimum. For example left clamps to [0,right-minwidth],
right clamps to [left+minwidth,854]. This avoids accumulating rounding
or drift. Maximize is not implemented through drag; a maximized Window
must restore first.

BEGIN/UPDATE return success event3 (preview, row unchanged). RELEASE
recomputes preview from final sample, commits current AND normal geometry
exactly once and increments revision if different; success event2
(redraw). Explicit CANCEL clears capture, returns success event4 and
leaves original geometry. Rejection never changes object table or global
active/handle. All capture fields are cleared when inactive. The native
core checks logical sample sequence but relies on trusted input dispatcher
for physical button-down/connection truth; browser test fixture supplies
these events. Two read-only native probes: op13 returns candidate title control action (1 close, 2 maximize/restore without changing state); op14 returns event16+drag kind for cursor choice. Both require the current revision, no capture. The fixture confirms the same action and revision on down/up before actual CLICK, and uses op14 for hover shape. No file persistence, background multitasking or raw input authority granted.

## Verification plan
1. Independent typed model with red test before source transformation:
   create flags/minima, programmatic geometry policy, revisions, all eight
   resize directions, clamped extremes, edge/control priority, capture
   cancel/stale/sequence wrap, no mutation on UPDATE, active and min limits.
2. Actual native Hack instructions and synchronous CPU/RAM fixture against
   same oracle, guarded read/write; executable mutations; old AES2a regression.
3. Native checked preview outline (distinct from committed window chrome),
   actual offline browser controls for configurable minima, drag/resize
   corners and programmatic geometry; screenshot actual guest pixels.
   Full app linkage, retained redraw, and physical board remain separate.

## Realized and measured

The native extension is generated from digest-pinned AES2a source by
`Tools/atlas_aes_window_drag.py`; the original core/chrome files and SDK
are unchanged. `atlas_aes_window_drag_chrome.py` extends the flag/minimum
guard and adds native outline with exact live snapshot, capture identity,
minimum, original and opposite-edge-anchor validation. The rectangle is
drawn with four native FILL operations (actual Blitter jobs may be fewer
for odd edge words); failure after a partial fill is not presented.
The PC fixture intentionally clears/redraws the back surface for each
changed outline. It consumes all forwarded native samples, but if the
projected rectangle exactly matches the already presented outline (e.g.
clamped at minimum), it makes no frame swap or redraw. For that tested
case the guest needed only 674 instructions; the prior changing move
preview required 131076 (including chrome, background and native PRESENT).
This comparison is two different operations, not a physical speed claim.
Retained/dirty-region acceleration is future work after safe app linkage.

Core 2526 ROM words, chrome 970, outline 575; full offline test ROM 5944
including existing graphics drivers. Current combined common free 1206;
this is explicitly not linked there. Actual 3296 independent native
cases, 1959125 guest retirements, max UPDATE752 and RELEASE1065 guest
retirements; actual synchronous CPU/ROM/RAM fixture 3242199 assertions,
1965717 retires including dispatch, 3931434 modeled clocks, 5420
object/global writes, 28688 capture writes, max2134 modeled clocks.
Nine compiling core mutants and three compiling outline mutants rejected.
Native outline two complete pixel-oracle backframes, twelve pre-draw
denials with zero blits (incl. stale capture and opposite-edge/unused
axis corruption), one partial failure. 52 actual offline Chromium
states, including all eight directions, min properties, programmatic
geometry/change denial, native hover cursor, controlled title button
probe, Esc cancel, max/restore and close/new handles. All actual
framebuffer words exact, all native MODE requests graphics-only, zero
unmodeled I/O and network/JS errors. Direct and extracted archive exact
JSON and screenshots. No FPGA, native application integration or public
language ABI claim. See [exact ledger](atlas_aes_window_drag_cycles_v1.json).

### Reproduce
```sh
export PYTHONPATH=Tools:Software/tools
python Tools/test_atlas_aes_window_drag.py
python Tools/test_atlas_aes_window_drag_rtl.py --out /tmp/rtl.json
python Tools/test_atlas_aes_window_drag_mutations.py
python Tools/test_atlas_aes_window_drag_chrome.py --font FreeSans.ttf
python Tools/test_atlas_aes_window_drag_chrome_mutations.py FreeSans.ttf
python Tools/package_atlas_aes_window_drag_preview.py FreeSans.ttf /tmp/drag.html --listing /tmp/Window.asm
python Software/simulator/test_atlas_aes_window_drag_browser.py /tmp/drag.html --font FreeSans.ttf --chromium /path/to/chromium
```
