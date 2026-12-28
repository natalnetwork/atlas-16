# ATX3 native isolated profile — M5-APP2a/b/c

This is a test-only guest profile using actual Hack instructions, not a
change to the shipped 31,251-word combined ROM. The approved TEXT/GUI/BOTH
contract in atlas_os_app_abi_draft.md remains the target. Native work proceeds
in stages: exact-size image validation and immutable copy; bounded
event interpreter and rollback; typed UI frame copy/validation; rendering,
input and loader integration; then file save and language bindings.
The loader does not authorize running ATX3 with the batch ATX1/2 interpreter.

## Historical M5-APP2a loader interface (superseded by relocation below)

- 44 = trusted filesystem status (12 = successful whole-file read).
- 131 = trusted actual byte count (0..4096); 4096..6143 = packed
  little-endian image supplied by the serialized filesystem owner.
- 9000 = trusted return PC; 9001 = result (0 busy, 1 validated, 2 format
  failure); 9002..9009 = private scratch. 6144..8191 = immutable validated
  image copy, only the exact length is written on success. A rejected
  load revokes status, never modifies the previous copy, and does not
  authorize reuse of it. Loader invocation and execution serialized; no
  concurrent writers to image, metadata or scratch. This is not hardware
  memory protection or cryptographic authentication.
- Entry ATX3_LOAD returns to trusted PC, does not execute any image words
  or read beyond reported length, and never accesses peripherals.
- Validate EXACT 24-byte header and exact byte size *before* checking
  instructions. Values with bit 15 set are rejected for unsigned bounded
  quantities; absent entries must be exactly FFFF. Every instruction's
  opcode and operand checked (including unreachable code); PUSH permits
  arbitrary word, branch indices < count, locals <64, SYS 32..39, other
  legal operands zero. All other encodings rejected. Copy only on success.

Acceptance: independent host decode oracle, actual assembled guest CPU
instruction execution, canary/proven memory access bounds, valid editor
images for all profiles, malformed fields, all 16-bit boundary classes,
random malformed inputs, unreachable invalid instructions, maximum image,
success/failure/recovery with no partial copy or stale valid status.

## Historical M5-APP2b — event core (empty-frame subset)

Use a separate native entry `ATX3_EVENT`. Its trusted caller initializes
RAM9105=0 (no current app) and RAM9106=0 (active state bank) on a new
successfully validated load. Caller never reloads/mutates code during events.
9100 return PC, 9101 kind START=0/KEY=1/MODE=3, 9102 requested mode 1/2,
9103 value, 9104 status, 9105 committed mode, 9106 committed state bank.
9107..9149 private scratch, 9200..9263 stack. State banks 10000..12111 and
12112..14223: 64 locals followed by 2048 private memory words (only declared
extent accessible). Call starts with fresh stack and copies live state to
inactive bank (START initializes inactive state to zero). Only a valid
empty-stack YIELD after UI_BEGIN and UI_PRESENT switches committed
bank/mode. Same-mode MODE is a no-op preserving bank; START exactly once;
KEY requires valid ASCII/LF/BS/special key; MODE requires declared profile
and value zero. No action may be invented; ACTION rejected until widgets
exist. Serialized observer reads committed state only after return.

Status 1 committed/no-op, 2 format/load absent, 3 stack, 4 PC, 5 budget,
6 memory, 7 UI, 8 mode, 9 event, 10 unsupported typed UI service.
All opcodes 1..16,18..21 execute with proper wrap and signed comparison.
SYS32..35,39 implemented; SYS36/37/38 explicitly fail with status10;
this subset cannot yet run AtlasEdit's render path and is not the final
ATX3 ABI. No display registers, filesystem writes, interrupts or native
combined ROM changes. Failed events leave both committed mode and active
bank and its contents unchanged. Next step adds immutable descriptor banks
and full UI contract, not fabricated UI success.

## Historical M5-APP2a/b measured acceptance

`python Tools/test_atx3_native_load.py` — 1,683 independently classified
images (230 accepted, 1,453 rejected), 657,057 actual Hack instructions,
max 72,658, 286-word loader. `python Tools/test_atx3_native_load_rtl.py`
runs the same fixtures through `Hardware/hack_cpu.sv` and independently
guards every data memory access, 660,423 retired instructions including
reset trampolines. No untrusted address or partial copy on fault.

`python Tools/test_atx3_native_event.py` — 310 events, 1,077,730 actual Hack
instructions. Successful state compared to the Python reference, failed
state unchanged, protected active bank, bounded temporary stack, source
file overwritten after validation to prove executable copy is used.
`python Tools/test_atx3_native_event_rtl.py` — 261 images / 310 events,
1,573,727 retired instructions including loads/trampolines, matching
exact committed local/memory words, mode and result. Isolated native code
1,367 words total (loader + event; excludes 2-word test return loop).
Not a combined ROM fit: full UI services/rendering will exceed remaining
budget absent further design. RTL uses behavioral RAM, not physical board.

## ROM-resident desktop contract (design direction)

AtlasOS owns reusable desktop controls: windows, dialog boxes, menus,
buttons, scrollbars, text fields, focus, clipping, compositor and event
delivery. Applications supply typed data/handlers rather than embedding
a GUI implementation. Both TEXT and GUI profiles share the app state and
use OS services. All common desktop-control implementations must be
resident in ROM, not loaded from a per-application disk package.
Atlas BASIC/C/Python/Jack bindings should emit the same bounded ATX3
operations and call the same native ROM services; identical generated
bytecode has identical VM instruction cost. Direct interpretation of
source may incur additional interpreter cost; actual speed requires an
equivalent workload benchmark (guest cycles, API calls and framebuffer
completion), not an unsupported parity claim. Existing 32K instruction
ROM budget requires systematic measured size reduction, shared routines
and assessment of ROM-resident data placement before final integration.
This is the design direction, not a released widget API.

## Stage M5-APP2c frame layout and relocation

For full copied frames relocate isolated loader control to 144..153
(same relative offsets), event control/scratch to 160..209,
stack to 4020..4083, state banks to 8192..10303 and 10304..12415.
Source and validated copy unchanged. Frame banks A=256..4019,
B=12416..16179, each 3764 words; paired with respective state bank.
Header words count, copied string word count, text-view present flag,
mode. Then 32 descriptors of 8 words:
type (SYS36/37/38), x, y, w, h, attr (caret for view, action for
button, zero for label), relative string offset, string length.
Text payload starts at relative word 260, capacity 3504. Max legal
payload is 31×80 + 1024 = 3504, because only one view can exist.
Copy character words from speculative app state at the service
call, not on publication. Begin clears header; descriptor and
payload outside declared lengths are private scratch, never
rendered. YIELD switches both frame/state ownership together.
No partial publication; only published frame's buttons may produce
ACTION events, exact nonzero ID. Actual renderer still separate.
Addresses non-overlapping in 16K classical RAM and test-only.

Current interface: stage M5-APP2c supersedes the older addresses and
empty-frame restriction above. Trusted caller inputs/status and
state-bank selector are identical relative to relocated control base
160. Loader result at 145. Frame/state use one shared bank selector
166, committed mode 165. Result 164: 1 success/no-op, 2 format/load,
3 stack, 4 PC, 5 budget, 6 memory, 7 UI, 8 mode, 9 event. All draft
SYS32..39 now execute in native assembly, including authorized
GUI ACTION from prior committed frame. Output is typed RAM descriptors,
not direct pixels. App memory/locals and frame remain unchanged on
fault; source staging may be reclaimed after complete validation/copy.

### M5-APP2c measured acceptance
- Loader regressions: unchanged 1,683 cases, 657,057 Hack instructions
  and 660,423 real CPU RTL retires incl reset dispatch.
- Event core: 310 events, 1,091,087 Hack instructions in reference
  CPU; full UI suite: 281 more events, 13,306,187 actual Hack
  instructions, unchanged AtlasEdit TEXT/GUI/BOTH executables typed
  editing, four arrows, GUI button actions, state/mode transitions,
  read-after-copy independence, 32-item/3,504-word payload maximum,
  invalid unsigned bounds, ASCII/LF, forged action, fault rollback.
- Actual CPU RTL fixture: 300 images, **591 events**, 15,164,199
  retired instructions including loads/trampolines, exact published
  state and complete frame bank, guarded writes to inactive bank only.
- Browser native CPU simulator runs assembled Hack machine words,
  not a JavaScript ATX3 opcode implementation. Python comparison:
  1,800 seeded editor events, 99,609,219 Hack instructions,
  exact frame, error and app memory. Full Chromium browser test:
  typed text, document/caret across mode switch, generic GUI button,
  four arrows including body focus/no scroll, restricted profiles,
  PC TXT export, no external requests/errors. Host R2 HTML unchanged
  byte-for-byte; native preview is opt-in. Canvas is only presentation,
  native ROM pixel renderer, file writing and combined ROM not yet done.

Build/reproduce:
```sh
python Tools/test_atx3_native_load.py
python Tools/test_atx3_native_load_rtl.py
python Tools/test_atx3_native_event.py
python Tools/test_atx3_native_ui.py
python Tools/test_atx3_native_event_rtl.py
python Tools/test_atx3_native_js.py
python Tools/build_atlas_edit_preview.py AtlasEdit-Native-ROM-Preview.html --native
python Tools/test_atlas_edit_preview_browser.py AtlasEdit-Native-ROM-Preview.html --chromium /path/to/chromium
python Tools/report_atlas_rom_budget.py --font /path/to/FreeSans.ttf
```

### ROM and RAM integration audit
Pinned FreeSans SHA256 0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb;
actual combined ROM still 31,251 words SHA256 hex
61eec57aea55ffd5db9507fac5c4430b9ad46727ff3ebd2dc35ef53e0229c69d.
Isolated loader+full event/UI code 2,101 words; naive appending
already exceeds 32,768 by **584 words**, before renderer/launcher.
Actual measurement (not linked): combined available 1,517 words;
generated desktop scene draw block 9,325; basic shell responses
block 2,889; cursor tile upload 1,412. Prioritize eliminating
repeated literal stores/returns while preserving exact pixels and
features, consolidating generic text/glyph/rectangle routines and
separating ROM-resident data from repeated code when possible.
The isolated 16K layout overlaps existing combined shell,
console, font, filesystem and graphics scratch. Integration must
reconcile ownership, e.g. protected DDR banks for frame and
app state and serialized staging, with measured bank-switch
cost and restore protocol. No final mapping or hardware modification
approved/claimed here. Common widget code stays resident ROM.
