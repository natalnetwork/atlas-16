# ARDP native IDE provider — SDK32 functional simulator

This checkpoint qualifies the local JavaScript provider against the exact
SDK 0.32 / Runtime 0.38 guest CPU/ROM, editor, PC crosscompiler and native
preview. It is **not a network service or a real FPGA connection**.

Reproduce with the exact unpacked SDK zip and repository source:

```sh
node Software/simulator/test_atlas_ardp_adapter.cjs Atlas16-Desktop-Runtime-0.38.html APPS32.IMG
```

HTML SHA-256: `90749a4037bdc62a7be8fc3ee37c46a1f069380d8c727a54feaf7109cf690fbb`.
Disk SHA-256: `3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51`.
The harness verifies these pins before executing only the actual
functional CPU/IDE/export/AtlasFS code and the exact embedded compiler
and APP preview sources. It runs offline in Node; no DOM event or
browser focus test is claimed.

Actual checks:
- independent direct guest keyboard/command sequence and adapter both
  boot, mount, font-load and open CYCLE.BAS in exactly 8,455,304 guest
  CPU cycles with identical committed source/frame;
- compile opened CYCLE.BAS with the shipped browser crosscompiler,
  compare SHA-256 to separately implemented Python compiler, then run
  the real native APP preview guest and read the text frame: 58;
- close, NEW ARDPTEST.BAS, enter source through the real editor keyboard
  including automatic indentation, compare compiler output, and run
  real native APP preview: 42;
- verify the SDK media hash and bytes unchanged; zero unmodeled reads
  or writes in the primary guest; reject out-of-fixture paths.

The native provider accepts only explicit local IDE methods and a
restricted fixture file set, with bounded typing and execution. It
does not expose raw memory, arbitrary shell commands, production files,
network access or physical media. Compile is **host crosscompiler**,
not a native Atlas BASIC compiler; run is real functional guest
execution. The ARDP wire/session bridge to this provider and actual
hardware-provider qualification are separate next steps.

## Local ARDP terminal integration

The bounded Python ARDP dispatcher now starts a dedicated local Node
worker only with the caller's explicit `--enable-test-session`.
The worker validates the exact HTML and image and only receives typed
IDE methods through private pipes. It advertises no physical or arbitrary
file commands; the fixture remains immutable. EOF, timeout or an
uncertain worker reply terminates the worker; no operation is replayed.
A compile error is definitive (`COMPILER_REJECTED`), not a lost reply.
There is no socket, network listener or SSH setup in this checkpoint.

For example, with the unpacked SDK32 files:

```bash
python Software/tools/atlas_ardp_terminal.py Atlas16-Desktop-Runtime-0.38.html APPS32.IMG --enable-test-session <<'REQUESTS'
{"v":1,"seq":1,"cmd":"capabilities","args":{}}
{"v":1,"seq":2,"cmd":"editor.open","args":{"name":"CYCLE.BAS"}}
{"v":1,"seq":3,"cmd":"editor.snapshot","args":{}}
{"v":1,"seq":4,"cmd":"editor.compile","args":{}}
{"v":1,"seq":5,"cmd":"editor.run","args":{}}
{"v":1,"seq":6,"cmd":"editor.close","args":{}}
REQUESTS
```

The terminal emits one JSON receipt per request with provider identity
`simulator-sdk32` and generation 1. The test exercises default-off
with nonexistent paths, unsupported shell, traversal, sequence replay,
native open/compile/run (58), new/typed source/compile/run (42), and an
invalid APP compilation followed by successful close. The earlier 16
offline protocol tests and direct guest-cycle equivalence pass again.
The command set is purely local: no FPGA access, screenshot pixels,
graphical pointer or signal-trace streaming is qualified yet.

### Bounded actual functional guest trace

`trace.arm` takes `{"target":"editor"|"preview","budget":1..64,"pc":0..32767}`
(the PC is optional). The following real native operation captures only
executed instructions after the optional PC trigger. `trace.read`
returns an observational copy without stepping the CPU: before/after
PC, A/D, retired-cycle counter and actual instruction/data-bank state;
returned executed instruction; up to eight actually invoked bus
read/write callbacks per event with explicit truncation flag. No
additional memory read is introduced. Provider identity and generation
are repeated; a pending trigger is explicitly empty, not synthesized.
A new arm replaces the prior observation. No trace recorder is allocated
in normal operation. Source-language compiler flags and physical
FPGA signal FIFO/transport remain separate features.

Example commands after enabling the local terminal session:
```json
{"v":1,"seq":1,"cmd":"trace.arm","args":{"target":"preview","budget":8,"pc":20339}}
{"v":1,"seq":2,"cmd":"editor.open","args":{"name":"CYCLE.BAS"}}
{"v":1,"seq":3,"cmd":"editor.run","args":{}}
{"v":1,"seq":4,"cmd":"trace.read","args":{}}
```

Tests confirm actual preview trigger at the pinned render PC 20339,
the eight-event bounded receipt, no fabricated events before a trigger,
rejected budget 65, and 16 editor events equal in PC, instruction and
before/after CPU state to the independently stepped actual SDK32
guest. Opening the editor still consumes the same 8,455,304 guest
cycles, with observed bus callbacks and identical committed document.
The existing 1,280-check visual CPU trace suite, 16 command reference
tests and full terminal IDE case pass. Traces are explicitly functional
simulator observations, not physical FPGA signals or hardware timing.

### Offline signal-lab receipt viewer

`Tools/build_ardp_trace_viewer.py` produces a standalone HTML file from
a validated JSON ARDP receipt. The included demonstration receipt
`Software/simulator/ardp_trace_cycle_fixture.json` was captured from the
actual native CYCLE.BAS preview at PC 20339: 32 executed instructions
and eight recorded bus operations. Open the HTML in a browser to step,
scrub or play through the before/after PC, registers and observed bus
accesses. Other SDK32 receipts can be loaded from a local JSON file
(max 64 KiB), not fetched from the network. The viewer never executes
the trace or invents unrecorded intermediate signals.

```sh
node Software/simulator/test_ardp_trace_viewer.cjs Software/simulator/ardp_trace_cycle_fixture.json
python Tools/build_ardp_trace_viewer.py Software/simulator/ardp_trace_cycle_fixture.json /tmp/Atlas16-ARDP-Signal-Labor.html
```

The actual receipt validator rejects nine malformed/nonfunctional
trace variants; DOM fixture checks navigation and actual register/bus
render fields. No browser rendering/physical FPGA acceptance was
performed in this environment. The viewer is a functional observation
of the guest, not a synthesized NAND-level hardware trace.
