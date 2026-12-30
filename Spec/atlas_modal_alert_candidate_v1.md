# AES1a — shared native modal alert service (isolated candidate)

Goal: the first general OS-owned modal message service, usable later by
AtlasEdit, Writer, file manager and language bindings without copying UI
code into each application. The existing native frame format already supports
LABEL and BUTTON, so the first milestone lowers the message to that exact
format rather than allocating a public SYS or inventing a second renderer.
There is no app privilege, shell hook, new ROM/SDK or hardware allocation yet.
An alert replaces the display with a bounded alert surface; no overlay or
multitasking is claimed. Existing application state remains owned by the caller.

## Isolated contract

All quantities are unsigned words unless noted. Serialized trusted native
caller; there are no app pointers, arbitrary banks, device writes or reads of
untrusted RAM outside the fixed input. RAM allocation is fixture-only.

| RAM | Name |
|---|---|
| 32–36 | Operation, style, generation, event value, message line count |
| 37–40 | Length of each of four fixed lines |
| 41–120 | Four 20-word character slots, ASCII 32–126 |
| 121 | Last operation status |
| 122–125 | Phase, last generation, result, committed style |
| 126–139 | Private scratch |
| 512–875 | Native ATX3 frame staging (used descriptors/payload only) |

Cold initialization by a trusted boot caller zeros 122–125. OPEN requires
phase closed, request generation/value zero, style 1 (OK) or 2 (OK/Cancel),
1–4 nonempty lines, each length 1–20; remaining lengths zero. All used
characters are validated before any frame write. Unused slot bytes are
ignored; no string sentinel. Tokens increase from 1 to 32767, never wrap
within a boot. Exhaustion requires controlled reboot, not token reuse.
Successful OPEN writes a new fixed-layout GUI frame, commits style/token,
then sets phase staged. OPEN failure preserves the previous frame and state.

- 1 OPEN → staged (phase 1), result 0.
- 2 ACK_VISIBLE → visible (2), only with current generation and value 0.
  The *trusted caller* must have real successful display-presentation ACK;
  the standalone service does not authenticate a display receipt itself.
- 3 KEY and 4 ACTION only in phase 2 and current generation. Enter (10,
  13, 128) or Escape (27, 140) dismisses OK-only, cancels two-button alert.
  For action, exact trusted release ID 28673 means OK and 28674 Cancel
  (only style 2); other inputs ignored. No application event delivery.
  A resolved result (1 OK, 2 Cancel) changes phase to result pending (3).
- 5 ACK_RESTORED → closed, current generation and value 0; trusted caller
  must prove prior scene restored. Clear result/style, retain generation.
- 6 ABORT_STAGED → closed, current generation, value 0, phase 1 only. Caller
  must know no presentation occurred. Unknown presentation is not abortable.

Status 1 accepted, 2 invalid request, 3 invalid phase, 4 stale generation,
5 ignored input, 6 token exhausted. Validation priority: unknown op before
anything; OPEN phase then request then exhaustion; other ops phase then token
then value. Reject/no-op changes no state or frame. Result remains until a
successful restoration. A repeated key, stale click or forged old action cannot
dismiss the next dialog. Only trusted input dispatcher can vouch for a real
press/release; this is not an untrusted app security boundary by itself.

Frame header follows native ATX3; title at (68,64), message rows at
(68,130+40*i), existing shared BUTTONs at y=320,h=50,w=220. OK-only x=317;
two-button x=184/450. Labels OK [Enter], OK, Cancel [Enter] identify the
safe default. No viewport, raw bitmap or direct framebuffer programming.
The caller invokes the native installer for only the used spans to a private inactive alert destination,
protects the previous app state, invokes existing native renderer, and after
acknowledged restoration re-arms input. The isolated bank transport and receipt are implemented below; actual shell
ownership binding and linked ROM allocation are future steps. The test fixture
connects the installed frame to the existing renderer without pretending
that the app ABI is already released.

## Acceptance plan

1. Independent typed-frame and lifecycle oracle; every request and entire
   frame stage compared with actual Hack machine instructions, canary access
   checks, directed invalid/wrap, stale/duplicate events and seeded scenarios.
2. Synchronous actual Hack+ CPU RTL memory fixture with same independent
   vectors, guarded read/write, exact state/frame; mutations to validation,
   event/default, phase and generation must fail.
3. Native GUI font/renderer consumes the emitted frame and compares every
   RGB332 pixel with independent raster (no host DOM rendering). Record
   native routine and render instructions separately, no physical timing claim.

### Native stage-install extension (test profile)

`AES_ALERT_INSTALL` uses staged phase and exact generation in RAM34. It
requires existing active application frame selector RAM2806 (0 or 1), and
writes only the other frame bank (210/211) via the existing bank window.
No committed state selector or display/front token is changed. It copies just
the two used spans, verifies them word-for-word through the protected
selector, restores the original selector and returns status RAM141: 1 exact
copy/restore, 2 invalid stage, 3 copy/selector fault with confirmed restore,
4 restoration uncertain (quarantine). Scratch 142–150. A partial inactive
copy never becomes authorized; caller must preserve old app frame, avoid
concurrent bank users and not dispatch app events while the modal owns the
inactive frame. Actual transport error may fail-stop before native return;
no physical DDR or bus-timeout promise is made. Existing full frame validator
is still required before rendering. No claim of cryptographic authenticity.

The opt-in renderer adapter uses RAM140=1 only in a staged GUI alert fixture;
0 selects ordinary renderer. It renders a fixed titlebar, panel frame, and
background using the same private fill primitive, then existing labels and
buttons. Only after entire frame validation; draw error leaves front and ready
token unchanged. The renderer does not supply the actual presentation ACK.
This is not yet a production shell gate, ownership allocation or public API.

Receipt binding: RAM151/152 contain exact installed generation/target bank;
clear on every attempt, set only after protected byte-for-byte readback and
verified selector restoration. Status 1 is written last. Cold boot clears
receipt state as well as lifecycle. The chrome gate checks marker 1, staged
phase, status 1, current generation and the exact selected frame bank. A
stale receipt cannot authorize the next generation. The original renderer
source/production ROM remain unmodified; no claimed production allocation.

## Measured acceptance (AES1a)

- Independent semantic/frame oracle against 814 actual assembled ROM words:
  1,111 calls, 234,353 guest retirements, max OPEN 3,674, max other 312.
  Synchronous actual Hack+ CPU, ROM and local RAM: 858,202 assertions,
  236,575 retires including dispatch, 473,150 logical clocks; max OPEN
  7,352 clocks, max other call 628 clocks including dispatch. At hypothetical
  50 MHz, 147.04 µs worst tested OPEN, **not** screen-update latency.
- Installer 245 words, actual synchronous CPU + existing CPU-bank bridge
  + protected bank window + delayed behavioral memory: 38 cases (six
  successful, eight denied before transfer, 24 fail-stop on delayed
  write/read response errors, including possible accepted write before error).
  465,702 checks, 187,844 retires, 413,538 logical clocks. 2,518 writes,
  1,262 reads; only exact inactive-frame spans and WP readback, original
  selector and active frame unchanged on returned success; no receipt on
  fault. No physical DDR/CDC/board/timing qualification.
- Functional actual native instructions with real shared renderer, original
  FreeSans glyph resource (SHA256 0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb)
  and guarded MMIO peer. Chrome patch 120 words. Three alerts plus plain
  comparison, exact 3 × 409,920 RGB332 pixels per variant. Three successful
  measured flows below; counts are separate, exclude real DDR waits and
  display ACK. The three extra native fills use the existing Blitter path.

| Alert | OPEN retires | Install retires | Draw retires | Blit starts | Protected readback / writes |
|---|---:|---:|---:|---:|---:|
| OK, 11 characters | 966 | 2952 | 239613 | 194 | 56 / 56 |
| OK/Cancel, two lines | 1950 | 5115 | 487897 | 409 | 101 / 101 |
| OK/Cancel, four 20-character lines | 3674 | 8091 | 846409 | 751 | 163 / 163 |

- Actual compiled COUNTER.BAS native app frame, then native modal start,
  installed stage, native fill/glyph compositor, existing PRESENT (config
  ACK, two modeled VBlank events and mode ACK), then existing coherent
  pointer state machine and app hit-test. Nine pointer samples per cycle:
  held connection, drag outside (half-open boundary), skipped snapshot
  rearm, real confirmed press/release on OK or Cancel. Two complete
  functional flows, each three PRESENTs (733 guest retirements in presentation
  routine), returning to the exact original 409,920-pixel app frame; no
  app event delivery or real file deletion. Test fixture binds the inactive
  alert index to renderer/hit-test while serialized then restores original
  app index; production shell must implement that trusted boundary and
  source-of-truth receipt/ownership/rearm. No arbitrary app call or fake
  physical ACK. The pictured `Delete this file?` is a test string only.
- Selector mismatch and corrupt stage install readback reject; stale token,
  invalid phase/marker, receipt generation/bank mismatch and injected
  blitter error deny ready. Seventeen compiling mutations rejected (nine
  core, eight installer/chrome). Test fixture ROM 4,998 words including
  original shared code and hit-test/presentation; new code total 1,179 words
  before future linker placement, not a released ROM or proof of fit.

Native screenshot: [854×480 actual test back surface](../Doc/figures/atlas-alert-native-aes1a.png).

```sh
python Tools/test_atlas_modal_alert.py
python Tools/test_atlas_modal_alert_rtl.py
python Tools/test_atlas_modal_alert_mutations.py
python Tools/test_atlas_modal_alert_install_rtl.py
python Tools/test_atlas_modal_alert_render.py --font /path/to/FreeSans.ttf --png /tmp/alert.png
python Tools/test_atlas_modal_alert_install_mutations.py --font /path/to/FreeSans.ttf
```

Pinned machine-readable cycle ledger: [atlas_modal_alert_cycles_v1.json](atlas_modal_alert_cycles_v1.json). The same alert rendered through the plain candidate path takes 238,078 / 486,362 / 844,874 guest retirements, respectively. Decoration adds exactly 1,535 guest retirements and three fill jobs per case. The ledger checks the native core and, for the exact font/Pillow/FreeType versions, functional renderer cycle counts. Physical deadline still requires measurement.
