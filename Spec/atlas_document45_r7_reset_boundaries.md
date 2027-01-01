# Document45 R7 — exact asynchronous assertion boundaries

Actual R6 fit: 45 MHz system clock / 74.242424 MHz pixel clock. 172
pins matched, 16,848 ALMs, 294 RAM blocks, two DSPs, Fmax system
47.70/49.50 MHz (slow cold/hot). Pixel setup −0.094 ns, recovery
−8.130 ns, worst sprite-bundle skew margin −0.031 ns; no release.

The previous source-register-specific reset exceptions were brittle:
the synthesis/Fitter changed names and logic combinations between R5
and R6. All measured failures end at the four existing asynchronous
assertion conditioner clear pins, never at synchronous data inputs.

The read-only **actual R6 fitted-netlist** experiment removed the four
old source-register cuts and compared four approaches over all four
reported PVT corners. System-to-conditioner setup and hold were
already empty before exceptions. The selected exact source-clock to
asynchronous `clrn` pin exception adds `-setup` only. This deliberately
suppresses non-phase-related recovery checks, not removal checks.

| Experiment | System recovery pairs | System removal pairs |
|---|---:|---:|
| Unmodified R6 | 440 | 440 |
| Four old cuts removed | 480 | 480 |
| Exact destination register only | 0 | 0 |
| Exact destination pin, all analyses | 0 | 0 |
| **Exact CLRN pin, setup only** | **0** | **480** |

Original vs final: all 480 removal pairs in the no-old-cuts baseline
are byte-identical to selected candidate; worst removal +0.298 ns.
30 local pixel recovery and 30 removal pairs per corner remain
unchanged, stage-to-stage setup +9.149 ns/hold +0.269 ns minimum.
Inline read_sdc result byte-identical to independent experiment.
A separate parser verifies the exact archived measurement table.
74 ignored vendor HPS constraints remain; no new own ignored cuts.

R7 SDC requires an exact register and pixel domain, one asynchronous
edge, exact source pin ID and `clrn` suffix, one exact system clock,
before applying each setup-only cut. No blanket reset or clock-group
cut. Retains 26 control groups and nine bounded payload groups without
altering bounds. Six missing/wrong edge/pin/domain mutations fail
before any exception. Canonical detail kit has 202 report operations
and independent reset-pair inventory across all four corners, in
addition to normal bundle and same-clock reports.

R7 pixel tag source change: actual integrated shared 854/720p DDR
and sprite regression passed twice, 26,856,914 checks and 2,764,800
pixels per case (D=4 and D=14), zero misses, 1,440 releases per case,
with simultaneous CPU/Blitter/PCM/sprite load. Separate HDMI launch
fixture verifies reset assertion while receiving clock is stopped,
two-edge local release, and third edge aligned black output (418
checks). This is functional RTL evidence, not an analog metastability
measurement. Actual R7 Fitter, strict post-fit proof and physical
boot/provider/I/O acceptance remain pending. No physical release.

Additional actual 45 MHz core RTL test (not a physical board): native
core, guarded DDR model, loaded guest ROM, actual Classic and Hack+
graphics, sprite and text. Original R7 fixture: 2,457,143 checks,
28,898 native reads, 16 sprite native reads and 446,431 video beats.
The extended fixture stops the real receiving clock, changes board
reset with no pixel edges, confirms the exact two-stage conditioner
holds and then releases after two pixel edges, with video reset one
edge later. It passed 2,457,185 checks with identical read/beat counts.
The simulator warns on an existing unique-case timer initialization;
no test failure. This checks functional reset sequencing, not
metastability probability or actual fitted routing.

The independent R7 detail reviewer consumes only a source/hash-bound
actual fit and canonical detail archive. Checks exact report set (202),
all four corners, precise CLRN inventory, nonzero retained system
removal on each pin, zero system recovery/setup/hold at those
conditioners, nonzero local stage setup/hold and recovery/removal,
all nine payload setup/hold groups and 18 max-skew path summaries
per corner. It rejects missing, duplicated, negative and unverified
path groups. The parser also passes the actual R6 preflight
setup-only reset experiment table (480 retained removal pairs).
Its positive result would be **audited timing scope only**, not
complete I/O closure, MTBF proof, provider/boot qualification or
authorization to program hardware.
