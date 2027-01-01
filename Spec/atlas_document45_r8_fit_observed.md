# Document45 R8-Seed3 – internal RC1 hardware baseline

The exact R8 Fit is the same RTL, SDC, pin assignment and clock profile
as R7, with only placement seed 3 instead of 2. This is not the
historical 50-MHz Document-v4 R8. The 45-MHz system and 74.242424-MHz
pixel clocks remain as they are.

Actual Map, Fit and TimeQuest exit 0. Independent reviewers bind exact
250-source manifest, fit evidence, pin table (172 matches), ROM/HID
retention and HPS DDR margin table. Worst reported Setup +0.282 ns,
Hold +0.076 ns. The same-clock system Fmax is 49.24 MHz slow cold
and 50.49 MHz slow hot; this is not an increased clock setting.

| Resource | Used | Available |
|---|---:|---:|
| ALM | 16,898 | 41,910 |
| RAM blocks | 294 | 553 |
| DSP | 2 | 112 |
| block memory bits | 2,150,064 | 5,662,720 |

| Model | Pixel setup | Hold | Recovery | Removal | Max skew slack (ns) |
|---|---:|---:|---:|---:|---:|
| slow cold | +0.364 | +0.381 | +8.186 | +1.081 | +0.056 |
| slow hot | +0.282 | +0.409 | +7.861 | +1.154 | +0.021 |
| fast cold | +4.685 | +0.166 | +10.700 | +0.472 | +1.489 |
| fast hot | +4.380 | +0.179 | +10.172 | +0.576 | +1.254 |

All 202 canonical reports passed the independent coverage reviewer,
including 26 control groups, four exact setup-only reset pins, nine
bundle groups and 18 skew summary rows per corner. The full detailed
skew report has 1,018 paths and zero violations per corner. The
minimum skew reserve is 21 ps; do not infer additional clock margin
from it. No constraint was relaxed.

R7 had 480 physical system removal rows, R8 has 472. Stripping only
the exact Fitter duplicate suffix gives the same 118 logical reset
pairs in each of all four models, as well as all 2,648 logical
bundle endpoints. R8 minimum system removal +0.568 ns, local
stage setup/hold +0.289 ns. Two endpoint mutations were rejected.
All 26 intended control synchronizers are included in four MTBF
reports with estimated worst/typical >1 billion years; six other
chains are uncomputed. Smallest reported settling 10.753 ns.

Remaining unqualified boundaries: 72 stale vendor HPS I/O aliases,
2 vendor internal DDR exceptions, three HPS unconstrained clocks,
35 input and 39 output ports, 134 input and 363 output paths
(in FPGA: 10 and 225; HPS: 79 and 133; JTAG: 45 and 5).
See [R7 I/O audit](atlas_document45_r7_hps_io_audit.md), with the
same exact HPS alias map independently confirmed at R8. No waiver
or automatic bridge access has been granted.

This is the **frozen internal hardware baseline for RC1**, NOT
proof of physical I/O, actual HPS ownership, boot or final RC1.
The next file-only Assembler step yields the actual RBF identity
and possibly the HIOF/ISW handoff, which must be independently
verified before protected boot work. No FPGA programming or
storage change is authorized by this record.
