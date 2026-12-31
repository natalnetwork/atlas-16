# AES2a — native Window object table, isolated contract

Scope: prove shared window properties and titlebar hit semantics on actual
Hack+ machine instructions. The current ATX3 app frames use absolute
full-screen coordinates, so moving/reflowing their contents and presenting
actual chrome is a later linked step. No public SYS allocation, no production
RAM assignment, no new SDK or FPGA qualification.

The OS owns four 16-word object records; only one may be visible/active.
Created but not open records are resource descriptors, not background tasks.
No minimize, z-order, scheduling or multitasking. A handle is a 16-bit
opaque monotonic token 1..32767, zero invalid. Reuse an empty slot but never
reissue a handle in a boot. A trusted shell supplies the current owner ID
(1..32767); guest code cannot choose the owner in a future API. Validate
type, handle and owner. Each window has its own nonwrapping revision for
stale events. The fixture allocates RAM32..40 request, RAM41..59 output,
RAM60 global last handle, RAM61 active handle, RAM80..99 scratch,
RAM512..575 four records. These are isolated fixture addresses, not free
combined-ROM allocations.

Record words: type1, handle, owner, flags (bit0 Closable, bit1 Maximizable),
state (1 created, 2 normal, 3 maximized), revision, x,y,w,h, normal x,y,w,h,
two zero-reserved words. A normal rectangle must lie within work area
x=0..853, y=26..453, min width72, min height48, half-open extents; max rectangle
(0,26,854,428). Saved geometry is independent and exact. No arbitrary pointer.
All values checked before persistent object mutation; zero-reserved fields
remain zero. No device writes.

Request words (op,owner,handle,flags,x,y,w,h,revision) at 32..40:
- 1 CREATE: handle zero, flags and rectangle valid, current owner checked;
  returns created descriptor and new handle/revision1. Capacity4.
- 2 OPEN: current revision, created, no other active; sets normal state
  and increments revision.
- 3 GET: valid handle and owner; returns all 16 words independent of revision.
- 4 SET_FLAGS: current revision; only bits0..1. Removing Maximizable while
  maximized is rejected until restored. Identical value is successful no-op.
- 5 CLICK: current revision, visible active window, trusted *confirmed
  release* click. x/y within titlebar (height24), controls 24×24. Close is
  rightmost if present, maximize directly left of it, or rightmost if no
  close. Close emits event1 (request; does not destroy; app may save first).
  Max toggles normal/maximized, saves/restores original rectangle,
  increments revision and emits event2 (redraw). Outside or disabled ignored.
- 6 DELETE: trusted explicit accepted close/deletion, current revision;
  clears the descriptor and active handle if necessary. Nonclosable suppresses
  the user titlebar control, not OS teardown.
- 7 SET_RECT: current revision, created or open normal; validates new
  rectangle, replaces normal/current geometry, increments revision.
  Maximized window must first restore. No hidden resize of saved rectangle.

Status1 accepted, 2 invalid op/argument, 3 phase or active conflict,
4 unknown/stale handle, owner mismatch or revision mismatch, 5 ignored
click, 6 token/revision exhaustion, 7 resource capacity. All rejected or
ignored calls leave table and global state unchanged. Status is zero while executing; rejected/no-row responses clear all result fields before status commits;
accepted non-delete operation returns handle, optional event and record
snapshot. DELETE returns success but no descriptor. Order: validate op and
owner, for CREATE validate handle/flags/rect then slot/counter; for others
find record and owner, GET succeeds without revision check, other ops compare
revision, then validate phase/args; revision exhaustion only if revision must
advance. Existing pointer protocol continues to be responsible for coherent
press and release samples; this core alone does not authenticate hardware
pointer or frame ACK.

## Plan
1. Independent Python oracle; directed boundary and random stateful tests
   against native instructions, no off-table access, exact memory snapshots.
   RED before implementing; bounded cycle budgets and functional mutations.
2. Two chrome mutants also rejected (stale snapshot and shifted icon). Actual synchronous CPU/ROM/RAM fixture, same independent vectors and
   guarded access. Exact properties, stale owner/revision, saturation.
3. Next linked milestone: audited private allocation, shared titlebar render
   path and pointer integration, app content clipping/translation without
   silently altering existing app ABI, real browser/FPGA distinction.

## Native chrome proof

The optional isolated chrome helper consumes the last accepted Window result
and compares all 16 words with the current live descriptor before touching
the back surface. The handle must be active, owner/revision valid, state
normal or maximized, geometry in the work area, and the font available.
Private fixture result100 is 0 drawn, 1 invalid snapshot, 2 failed/possibly
partial (discard back frame). Scratch101..109. All fills and glyphs are
existing native graphic routines; no app-specific HTML buttons. Buttons
are 24x24, using exact mask geometry for X, square maximize and overlapping
square restore. The title is the fixture text Window (W on tiny windows).
The chrome draws inside its window only. The caller must redraw uncovered
old areas and present only a fully completed back frame. The first
browser fixture intentionally clears the entire inactive surface to the
desktop color prior to chrome. Native PRESENT performs the existing
acknowledged swap. This is not a retained multiwindow compositor.

The work area reserves the real desktop's top and bottom 26-pixel bars:
`(0,26,854,428)`. No hidden/minimized state. The browser checkboxes are
trusted fixture calls to SET_FLAGS, not a released language/API syntax;
the browser click supplies candidate release coordinates and the actual
guest checks revision, properties, and hit region. Native physical pointer
press/release and app content translation/clipping still require linkage.

The optimized core shares a geometry-copy loop and writes only the outputs
needed. The status commits last, including empty results. On an identical
1122-call corpus, the initial implementation needed 401773 guest
retirements and 1181 words; the optimized routine 351137 retirements and
1007 words, a 12.60% aggregate reduction and 174 fewer ROM words. Five
runnable instruction mutants rejected (owner, revision, boundary, flag,
restore). Two chrome mutants also rejected (stale snapshot and shifted icon). Actual synchronous CPU/ROM/RAM fixture 1122 calls, 647441 checks,
353381 retires including dispatch, 706762 modeled clocks, 3501 object/owner
writes, max1350 clocks. These are isolated model/RTL counts, not board
measurements. The chrome fixture verifies 11 full logical back frames
(409920 pixels each), 15 pre-draw denials and two injected fill failures (early and partial).
Normal sample 111854 guest retires / 94 blits; max 119408 / 105, exact
restoration same normal. Native browser performs 10 actual transitions
including disabled properties, same geometry on restore, close and a new
nonreused handle, all framebuffer words identical to independent raster.
Direct and extracted ZIP browser tests passed (no external network, no
JS errors). Exact ledger [atlas_aes_window_cycles_v1.json](atlas_aes_window_cycles_v1.json).

### Reproduce
```sh
export PYTHONPATH=Tools:Software/tools
python Tools/test_atlas_aes_window.py
python Tools/test_atlas_aes_window_rtl.py --out /tmp/rtl.json
python Tools/test_atlas_aes_window_mutations.py
python Tools/test_atlas_aes_window_chrome.py --font FreeSans.ttf --report /tmp/chrome.json
python Tools/package_atlas_aes_window_preview.py FreeSans.ttf /tmp/window.html
python Software/simulator/test_atlas_aes_window_browser.py /tmp/window.html --font FreeSans.ttf --chromium /path/to/chromium --report /tmp/window-browser.json
```
