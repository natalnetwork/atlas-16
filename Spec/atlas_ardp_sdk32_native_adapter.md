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
