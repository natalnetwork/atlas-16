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
