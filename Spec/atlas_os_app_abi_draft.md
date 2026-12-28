# AtlasOS interactive applications — ATX3 proposal and executable reference

Status: first host-side executable reference, **not yet a native
Hack+ interpreter or released guest ABI**. ATX1/ATX2 and their
validated bounded batch execution remain unchanged. The existing
ATX2 API publishes output only at HALT and is not an event loop.
An interactive application needs persistent private state, explicit
event boundaries and a transactional frame before returning control
to the OS. This independent profile establishes that contract.
Native guest implementation, compiler language bindings, file
writing, window manager and physical board acceptance follow.

## Three equal application profiles

| Profile | Manifest flags | Start policy |
|---|---:|---|
| TEXT | 1 | text entry only |
| GUI | 2 | graphics entry only |
| BOTH | 3 | separate text and graphics entry, same app instance |

A developer may supply one or both entry points. AtlasOS can
select the preferred mode from the current display and manifest,
or accept an explicit user mode. An unsupported explicit mode is
refused, not silently substituted. For BOTH the owner may switch
modes while preserving all app-local memory and variables;
it dispatches a MODE event into the other entry. Both frontends
call shared application logic. For TEXT/GUI-only apps a mode
switch is rejected with state and presented frame unchanged.
The application sees the logical mode, not physical video
registers. A future OS window manager owns clipping, focus,
window geometry/compositing, text surfaces, and semantic widget
actions. An app cannot acquire arbitrary native memory, I/O or
the host OS. The initial reference has one active document/app,
not a multitasking or overlapping-window implementation.

## Executable layout (draft)

Little-endian 16-bit words, max 4096 bytes; exact 24-byte header:
`<4s10H`: magic ATX3, version=3, header=24, code count (1..1018),
profile flags (1/2/3), TEXT entry, GUI entry (unused=0xffff),
app memory words (1..2048), per-event step budget (1..32767),
two reserved zero words. Exact size 24+4*code count. Each code
word pair is 16-bit opcode and operand. All instructions,
including unreachable ones, are validated. Entry and jump target
are instruction indices; absent entry is never callable.
No new physical CPU opcode; the eventual OS interprets this
separate application format. ATX1/2 loaders reject ATX3.

Reuse ATX opcodes 1..16 and SYS18, excluding their original batch
HALT0/PUTC17 semantics. Arithmetic 16-bit modulo, signed LT.
New MLOAD19 (address -> word), MSTORE20 (address value ->),
YIELD21 (requires empty temporary stack, atomically commit
persistent state/frame and return OS control). New op operands
zero. Stack max64, 64 persistent locals, private zero-initialized
app memory, no dynamic host access. Each event starts at selected
entry with empty stack; positive bounded instruction budget.
On any format, stack, bounds, event, UI or budget fault preserve
prior committed mode, locals, memory and immutable UI frame.
No partial state/output publishing. Initial START event only
on first launch; subsequent KEY, ACTION and MODE are distinct.
No file/network/host call or raw RAM/MMIO address exposed.

## Interactive service namespace (draft)

| SYS operand | Name | Argument(s) and effect |
|---:|---|---|
| 32 | EVENT_KIND | -> 0 START, 1 KEY, 2 ACTION, 3 MODE |
| 33 | EVENT_VALUE | -> bounded key/action, 0 otherwise |
| 34 | DISPLAY_MODE | -> TEXT=1/GUI=2 |
| 35 | UI_BEGIN | open new empty bounded frame |
| 36 | UI_LABEL | x y addr len -> copied immutable ASCII label |
| 37 | UI_TEXT_VIEW | x y width height addr len caret -> copied multiline text + caret |
| 38 | UI_BUTTON | x y width height action addr len -> GUI widget with nonzero unique action |
| 39 | UI_PRESENT | seal frame; publish only at successful YIELD |

All text memory references are app-local word indices containing
ASCII byte values, printable 32..126 and LF allowed for text
view; labels/buttons printable only. No raw address. Coordinate
bounds 106×34 text cells, 854×480 GUI logical pixels, half-open
rectangles; no clipping here (invalid geometry faults). Max
32 UI items, text view max1024 characters, label/button max80.
Frame is copied into immutable host oracle structures at YIELD.
Actions from GUI only, action was present in the last published
frame; no invented IDs. Start/Mode use 0 event value. Keys:
printable ASCII, LF=10, Backspace=8, LEFT=256 RIGHT=257
HOME=258 END=259 DELETE=260. This first reference uses document
Home/End, not line-relative movement. GUI widgets currently
labels/text view/buttons; future native window API may add
menus, scrolling, focus, selection and other widgets. Underlying
hardware/OS features and app profile availability are separate.

## First app: AtlasEdit

The first bytecode app has two entry points (TEXT/GUI), both
execute the same editing logic with shared 1024-character
document buffer, length and caret. Supports printable ASCII,
line break, insertion, backspace/delete, left/right, start/end.
TEXT shows DOS-like full-screen editor, GUI shows GEM-like
window and buttons; GUI button actions Home/End use the same
functions. Mode switch preserves buffer and caret. Editor
has no persistent file save yet; AtlasFS is read-only in the
current guest. The bounded document and new app API are a
host reference; the eventual native guest needs event-aware
interpreter, memory allocation, layout/render and file I/O
services before real editor release. No claim that current
Atlas C/Python/BASIC/Jack compilers already emit ATX3.

## Host reference acceptance (28 Dec 2026)

- `Tools/atlas_app.py`: independent bounded Python VM and full
  executable validation; `Tools/atlas_edit_app.py` assembles an
  actual 2,016-byte BOTH editor program plus TEXT-only and GUI-only
  variants. No hardcoded editor syscall. Both frontends and editing
  operations are bytecode using private MLOAD/MSTORE and typed UI.
- `Software/apps/atlas_app_reference.js`: independent browser
  reference VM. `Tools/test_atlas_app_js.py` compares 1,800 seeded
  events over three profiles, entire immutable frame, exact error
  and all private memory words. Python checks capacity 1024,
  insertion/deletion, cursor, mode restrictions, full image bounds
  and transactional rollback on failed dispatch.
- `Tools/build_atlas_edit_preview.py` bundles all three actual
  ATX3 images into standalone HTML, renderer in
  `Software/apps/atlas_edit_preview_template.html`. This is not
  the native 31,251-word ROM's current app runtime. Renderers use
  generic frame values, not special editor hit zones. PC TXT export
  is explicitly a host preview feature, not a guest filesystem
  write. Browser test verified same document and caret across
  modes, GUI button action, editing, restricted profiles, offline
  export and no page errors or external requests. Native
  interpreter/loader and application-service integration remain.

Build and test:
```sh
python Tools/test_atlas_app.py
python Tools/test_atlas_app_js.py
python Tools/build_atlas_edit_preview.py AtlasEdit-App-Reference.html
python Tools/test_atlas_edit_preview_browser.py AtlasEdit-App-Reference.html \
  --chromium /path/to/chromium
python Tools/atlas_edit_app.py AtlasEdit.ATX3 --profile both
```

### R2 keyboard navigation and focus

Extend the draft key table: UP=261, DOWN=262. AtlasEdit preserves
the preferred logical column over consecutive vertical movements,
clamps at shorter newline-delimited lines, and returns to the
preferred column at a later longer line. TEXT↔GUI switch preserves
this state as well. Other key movement/editing resets the
preferred-column run; top/bottom are bounded. Home/End still
document-relative. Soft wrapping is presentation only.
R2 BOTH executable is 2,528 bytes, within the same 4096-byte
file cap. The HTML reference captures editor keys at document
level (unless native editing/select control or button activation
requires them), prevents browser default scrolling, returns focus
without scrolling, and forwards all four arrows into bytecode.
If the operating system/browser chrome has focus, click the page
once; a web page cannot intercept browser address-bar key input.
Tested both modes from explicit body focus, four arrows, same
document/caret, no vertical browser scrolling, 1,800 matched
Python/JS events including UP/DOWN, independent profile checks.

### Native isolated implementation update (M5-APP2c)

The original ATX3 proposal/host examples above are now implemented by
a real assembled Hack CPU loader and interactive interpreter in a
separate experimental profile. The exact unchanged editor images run
in both modes against real CPU RTL; typed text/button descriptors and
copied characters are atomically published together with app state.
See [native isolated contract](atlas_atx3_native_isolated.md).
The browser native preview executes those Hack instructions and only
uses Canvas to present the published RAM frame. Actual on-guest pixel
rendering, integrated OS/window manager, file writing and language
bindings remain incomplete. Shared desktop-control code belongs in
ROM, not each application's executable.
