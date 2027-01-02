# Atlas BASIC batch compiler 0.7 offline test kit

Reproducible ZIP from the exact 0.6 archive
`69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad`.
Output: `Atlas-BASIC-Compiler-0.7-Testkit.zip`, 222,784 bytes,
SHA-256 `b3318ed93a602ac3482524acf10f22dc584da7596dee2f9a3b5bcd8fdb8c6a89`.

Build: `python3 Tools/package_atlas_basic_compiler07.py BASIC06.zip BASIC07.zip`.
The original 91 AtlasFS disk entries remain byte-identical; only
BCARRAY.ATX and BCARRERR.ATX are added, for 93 files. The original
0.38 HTML runtime code and ROM remain byte-identical; only the
embedded disk changes. Updated crosscompiler source and German
start guide included, together with two source examples, the
array specification and the actual CPU cycle ledger. The kit
uses PC Python to compile; no native compiler or FPGA programming.

Verified deterministic archive; altered base SHA rejected, existing
output refused without modification. The 0.6 kit can still be
rebuilt byte-exactly. The exact packaged HTML CPU classes, ROM and
filesystem were exercised via Node in an isolated context using
real guest console commands, not a mock ATX executor.

| Program | Status | Result | Output bytes | VM steps |
|---|---:|---:|---:|---:|
| BCHELLO | 1 | 42 | 14 | 34 |
| BCCOUNT | 1 | 42 | 11 | 635 |
| BCDIV | 1 | 42 | 7 | 3498 |
| BCMOD | 1 | 42 | 11 | 3599 |
| BCFOR | 1 | 5 | 23 | 514 |
| BCZERO | 3 | 0 | 0 | 0 |
| BCSTEP0 | 3 | 0 | 0 | 0 |
| BCARRAY | 1 | 55 | 31 | 3311 |
| BCARRERR | 3 | 0 | 0 | 0 |
| WELT (fresh array CLI example) | 1 | 42 | 9 | 596 |

WELT.BAS was compiled with the included CLI into 248 ATX
instructions, copied to a separate image, mounted and run with
exact output 10,30,50. Original and copied disk bytes unchanged,
no unmodeled accesses. Successful recovery after BCARRERR in
the same guest. 29,401,239 runtime CPU steps across the test.
Reproduce:
`python3 Tools/test_basic_compiler07_core.py BASIC07.zip`.

The optional real Chrome test
`Software/simulator/test_basic_compiler07_browser.py` is ready
for execution with an installed browser. The available desktop
was offline and the cloud Chromium executable was absent;
no DOM/click/rendering qualification for 0.7 is claimed yet.
Prior 0.6 real Chrome acceptance remains independent.
