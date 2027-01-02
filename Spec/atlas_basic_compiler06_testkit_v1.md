# Atlas BASIC batch compiler 0.6: offline test kit

Reproducible package `Atlas-BASIC-Compiler-0.6-Testkit.zip`:
214,519 bytes, SHA-256
`69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad`.
Create from the exact SDK32 zip (SHA-256
49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a)
using `python3 Tools/package_atlas_basic_compiler06.py SDK32.zip TESTKIT.zip`.
The archive is deterministic, refuses overwrite and retains all 84 SDK32
disk entries byte-identically. Only seven additional ATX2 examples are
added; the embedded HTML replaces the disk bytes and five label references,
not the ROM, guest implementation or compiler UI. The prior source interpreter
and APP compiler remain independently available.

The included German START-HIER.txt explains the standalone HTML, five
success cases, two transaction-fault cases, and writing/compiling a custom
source with the included Python command-line compiler and creating a disk
image copy. No device or media programming is needed.

## Tests

`python3 Tools/test_package_atlas_basic_compiler06.py SDK32.zip` verifies
the exact runtime/ROM binding, 84 preserved file entries,
seven compiled artifacts, hash manifest, deterministic archive and
exclusive creation. A full banked emulator run in an isolated Chrome
profile with all page HTTP(S) requests blocked was repeated successfully:
`python3 Software/simulator/test_basic_compiler06_browser.py TESTKIT.zip /path/to/chrome`
(requires websocket-client). Result fields below are native guest status,
exit word, output length, VM steps:

| Program | Status | Result | Bytes | Steps |
|---|---:|---:|---:|---:|
| BCHELLO | 1 | 42 | 14 | 34 |
| BCCOUNT | 1 | 42 | 11 | 635 |
| BCDIV | 1 | 42 | 7 | 3498 |
| BCMOD | 1 | 42 | 11 | 3599 |
| BCFOR | 1 | 5 | 23 | 514 |
| BCZERO | 3 | 0 | 0 | 0 |
| BCSTEP0 | 3 | 0 | 0 | 0 |
| WELT (freshly compiled) | 1 | 42 | 9 | 528 |

The new user-style WELT.BAS was compiled by the packaged CLI (231
ATX instructions), added to a fresh disk copy by packaged atlasfs,
loaded through the browser file picker and run; exact output 10, 30,
50. Both original and copied disk bytes remained constant inside
the emulator; no unmodeled reads/writes, no page errors or HTTP(S)
requests. This is PC-emulator acceptance, not physical FPGA/hardware
or on-device compiler qualification.
