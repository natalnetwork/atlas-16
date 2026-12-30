# ERR1 — typed diagnostics, actual shell inventory and native BASIC pilot

The catalogue is the first shared diagnostic source, not a renumbering
of existing status words or public SYS services. It is an offline
reference and an **opt-in** native BASIC error-message candidate.
Normal SDK32 and the previous DOS1f0/DOS1f1 candidates remain unchanged.
No physical FPGA/SD/HPS actions or timing measurements.

## Diagnostic contract

A bare integer is not an error code. It belongs to a specific producer,
known profile and lifecycle observation. For example, 8 means native
BASIC divide-by-zero, ATX3 wrong mode, a sector invalid request or
AtlasFS directory-validated success. The shell's own outcome 11 can
mean missing TYPE, RUN, RUNGUI, BASIC, FONT or SETUP argument, an
invalid filename, or invalid DIR mask. Outcome 55 can be monitor help
or a usage error; 18 distinguishes a truly empty directory and no
matches; 16 distinguishes final and more-pages. A pending status is
not success, and cancel is not an internal crash.

Each row in [the catalogue](atlas_error_catalog_v1.json) has a stable
short diagnostic identifier, domain, raw status, semantic tag,
classification (info/pending/error/busy/cancelled), certainty,
human-readable problem, recovery action, and data-validity statement.
The 178 rows include 106 errors, 46 information outcomes, 14 pending,
11 busy and one cancel across 15 domains: shell, BASIC, ATX3 event and
loader, text and GUI renderer, font, sector, AtlasFS, presentation,
FILL, private directory/file fixture, legacy HPS loader and protected
NE2000 host result. Each domain refers to its specific current
contract; e.g. HPSLOAD is the existing legacy C loader, not the ATO2
transport; NET concerns protected bus results, not every NIC packet
status. Uncatalogued domains/versions, fail-stop, kernel traps,
compiler messages and further HPS/SD results must be inventoried in
a later stage. No claim that all errors are already covered.

```mermaid
flowchart TD
 A["Trusted producer + raw result + phase"] --> B["Known domain/profile and exact context?"]
 B -->|Yes| C["Stable code, reason, action, data state"]
 B -->|No| D["SYS-000: unknown; no success claim"]
 C --> E["Short native response / optional detail"]
 D --> E
```

The [offline translator](../Tools/atlas_error_catalog.py) accepts
only bounded numerical context and catalogued phrases. A BASIC source
line 0 means no verified line, not line 0 of a program. Optional
developer view adds only domain, raw number, approved ROM page and PC,
not path, filenames, guest text, IP addresses, tokens, credentials or
arbitrary RAM. Unknown or stale status yields SYS-000 with no successful
result inferred. A missing detailed cause remains honestly uncertain.
An uncertain acknowledged write or RUN must not be blindly repeated;
data may be partially changed, so recovery is a separate verified step.

The catalogue is data, not a permission provider. A trusted caller
must establish completion/phase and freshness, particularly a shell
command's completed response. The Python fixture accepts an explicitly
supplied observation; it is not itself a hardware proof. Do not simply
poll RAM188 while arbitrary guest execution is active. The original
isolated ATX3 event code uses such RAM for temporary UI arguments;
the combined build relocates its event work. Unknown shell quarantine
or a fault before response cannot be converted into a fabricated
success using the prior status. ATX3 or HPS selector uncertainty
is not guaranteed rollback.

## Exact native shell inventory

For the pinned four-page DOS1f0 ROM the test enumerates every direct
literal `@188; M=D` status writer, maps its actual ROM page and PC
to an explicit reviewed tag and verifies the value source. There are
72 of these writes and a separate read; the HELP writer uses D=1.
This is a proof of the pinned direct write sites, not of all possible
indirect memory writes or another ROM. [Baseline site map](atlas_error_shell_sites_v1.json)
and [ERR1 candidate site map](atlas_error_shell_sites_basic_candidate_v1.json)
require their own independent SHA-256 pin; the raw site sets are
identical. The translator will reject the candidate under the
baseline pin, and vice versa.

The [actual shell trace](../Software/simulator/capture_err1_shell.cjs)
runs 37 real native commands on the original exact SDK32 disk and
compares cycles, final display digest and published state with and
without a passive observer. It observes one exact status write per
completed event and resolves the duplicate 11/55/18 status types
(example no-match, invalid mask and missing TYPE/RUN/FONT/BASIC
argument). BASIC error 74 is refined only when the newly committed
BASIC fields 9990..9993 contain a known terminal error, zero result
and output counts, and bounded source line; otherwise SH-074 stays
an unspecified BASIC error. Unrecognized evidence cannot turn
a failure into an info/pending/success report.
Fixed [capture mapping and cycle ledger](atlas_error_mapped_cycles_v1.json).
Eleven schema mutations rejected; invalid phase, duplicate catalog
IDs, wrong ROM pin/site/raw/line, stale or false successful BASIC
detail, arbitrary text, unknown code and cross-domain collision tested.

## Native BASIC cold path pilot

`BASIC ERROR 8 LINE 3` becomes `BAS-008 DIVIDE BY ZERO LINE 3`.
The actual ROM, not JavaScript, generates this response. The compact
generator [atlas_error_basic_rom.py](../Tools/atlas_error_basic_rom.py)
pins the exact predecessor and source region; only the existing
SB_ERROR path is replaced. It dispatches on preflighted raw status
2..11 to a fixed local jump table (two words per entry); invalid status
becomes SYS-000 BASIC ERROR. A nonpositive or >256 source line is
rendered as '?' rather than an invented location. Shared prefix and
suffix reduce code size; ordinary BASIC output, raw status 74, BASIC
detail fields and validated error semantics remain unchanged.
Message width is bounded to 31 characters plus existing LF/prompt
and terminator in RAM192..232. No new scratch or SYS, no dynamic
format strings, no external memory access. No extra work on normal
paths. Only the short readable reason and location are on the
native screen; longer recovery and data-state explanations currently
live in the reference catalogue and handbook. A future cold native
detail/help service needs a protected fresh diagnostic record and
space allocation, preferably in the planned qualified eight-bank ROM.

| Result | Native short message (example line) |
|---|---|
| 2 | BAS-002 SYNTAX LINE 2 |
| 3 | BAS-003 NUMBER RANGE LINE 3 |
| 4 | BAS-004 UNDEFINED VAR LINE 2 |
| 5 | BAS-005 STACK FULL LINE 1 |
| 6 | BAS-006 CAPACITY LINE 4 |
| 7 | BAS-007 BUDGET LIMIT LINE 1 |
| 8 | BAS-008 DIVIDE BY ZERO LINE 3 |
| 9 | BAS-009 FOR STEP ZERO LINE 2 |
| 10 | BAS-010 BAD BOUNDS LINE 3 |
| 11 | BAS-011 INPUT CANCEL LINE 2 |

BASIC batch errors still withhold the result and all buffered PRINT
output; interactive prompts/echo already displayed cannot be
retroactively hidden. The original SDK image remains read-only.

Candidate ROM SHA256
`84a26a5f3e74311fe486938018dc7a90de147d9802b945a9b9b7906a2ec02ad3`.
Common 24236/24576 unchanged (340 free), page1 6621 → 7256
(+635, 936 free), pages0/2/3 5591/3523/7528 unchanged, four pages and
45 gates/69 sites unchanged. First unshared implementation took
+901 words; sharing static prefix/suffix reclaimed 266 words at modest
extra formatting work. Native formatter max 807 functional retires
with no IRQ, 821 actual synchronous retires with IRQ, 1642 clocks.
Versioned bounds 900 direct and 1700/830 logical RTL.

216 direct actual linked native queue cases (all error statuses,
unknown/signed/out-of-range status; line 0 and boundary 256,
out-of-range and overflow); 5 compiling targeted semantic mutants
rejected. Actual synchronous CPU and four-page verified overlay
loader, local RAM fixture, 40 baseline and 432 candidate cases
(253113 and 658153 checks) including genuine timer entry and return;
all normal error cases paired, queue and tail exact, raw status and
inputs unchanged, no external I/O. For divide-by-zero line 256:
2144→1494 logical clocks, 1072→747 retires, or with timer IRQ
2172→1522 and 1086→761. These counts exclude console output and
program execution. [Fixed RTL ledger](atlas_error_basic_rtl_v1.json).

Actual paired functional runtime: 15 fresh-boot command scenarios.
Six normal paths (MOUNT, DIR, RUN, FONT and two BASIC successes)
exact 8255176 guest instructions on both builds and identical final
state/display. Nine error/cancel events retain precisely identical
pre-format computation, error/line, zero returned result and count.
Combined formatter retires 7380→4819; combined full events
12503451→12514757 (+0.0904%) because the output text is longer.
No false speedup claim and no physical timing inference.
[Fixed native cycle ledger](atlas_error_basic_cycles_v1.json).
Real offline Chromium verifies actual shell DIVZERO and DIVDEMO
and actual second-guest Editor diagnostic, source/disk unchanged
and no external traffic or page errors.

## Reproduction and follow-up

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/err1-base --dos-cleanup
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/err1-native --dos-cleanup --basic-errors
node Software/simulator/capture_err1_shell.cjs /tmp/err1-base/candidate.html /tmp/err1-base/labels.json /tmp/err1-base/APPS32.IMG /tmp/err1-capture.json
python Tools/test_atlas_error_catalog.py /tmp/err1-base /tmp/err1-capture.json
python Tools/test_atlas_error_basic_rom.py FreeSans.ttf
python Tools/test_atlas_error_basic_rom_rtl.py FreeSans.ttf --iverilog-root /path/iverilog/usr
node Software/simulator/test_err1_basic_native.cjs /tmp/err1-base/candidate.html /tmp/err1-base/labels.json /tmp/err1-native/candidate.html /tmp/err1-native/labels.json /tmp/err1-base/APPS32.IMG /tmp/err1-cycles.json
python Software/simulator/test_err1_basic_browser.py /tmp/err1-native/candidate.html --chromium /path/chromium-headless-shell
```

Next ERR2: create an explicit native diagnostic receipt for completed
failure/uncertain terminal paths (including quarantine/fail-stop
without inventing a normal return), no stale status across commands
and app lifecycle. Then route shell/FS/GUI/loader/OS-call errors and
optional longer text through a cold, checked bank routine, preserving
hot cycle baselines and no arbitrary trace or MMIO. The native
BASIC candidate must be reconciled with the latest immutable-media
provider and independent acceptance checklist before a new SDK release.
