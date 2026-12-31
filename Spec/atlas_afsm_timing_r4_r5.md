# AFSM R4 result and placement-only R5 candidate

The reviewed Quartus Prime Lite 25.1 R4 fit is complete. It retains
the 50 MHz clock target and the exact fixed constraints:
- Hot slow corner (100 °C) setup: -0.101 ns, TNS -1.355 ns.
  R3 hot setup was -0.612 ns, TNS -91.941 ns.
- Cold slow corner targeted worst setup +0.132 ns; same-domain sys_clk
  Fmax 50.33 MHz cold, 49.75 MHz hot. Minimum reported hold +0.076 ns.
- 13,605 ALMs, 19,424 registers, 265 RAM blocks, 2 DSP blocks.
  All 172 expected pins matched; zero negative HPS DDR interface margins.
- 28 negative targeted hot paths: 27 from the mailbox saved_addr[0]
  to sector transport host_seen bitmap bits, one from saved_data[15]
  to a RAM input register. Not yet timing closure.
- Three unconstrained clocks remain, with 35 unconstrained input ports
  (19,767 paths) and 39 output ports (327 paths). Detailed independent
  CDC/IO analysis is still mandatory.

R5 preserves the exact R4 RTL, generated Qsys manifests, QSF assignments
other than one Fitter placement Seed, SDC, pins, and clocks. The actual
R4 report gives initial placement seed 1. R5 appends only
`set_global_assignment -name SEED 2` and reruns the same Map/Fit/STA
flow with complete fresh evidence, hoping to improve placement without
changing the logic, frequency or timing exceptions. It does not claim
improvement before actual R5 evidence. The reviewer binds exact manifests
and independently verifies the actual Fitter report's Seed 2.

This is a non-programming test profile. The package checksum and
byte-for-byte diff, shell syntax and source checksums are verified.
Tests reject R4 result files with either their original manifest or
a substituted R5 manifest when the actual fit report still says Seed 1.
No physical operation is authorized until actual nonnegative complete
timing, independent clock-domain/pin/IO constraints and driver review.

## Actual R5 result (2026-12-31)

The returned complete R5 evidence matches the exact Seed 2 input
manifest. Quartus completed the fit and reported nonnegative setup,
hold and targeted paths at both reviewed corners:

| Metric | R5 |
|---|---:|
| Hot slow setup slack | +0.365 ns |
| Cold targeted worst setup slack | +0.413 ns |
| Worst reported hold slack | +0.076 ns |
| sys_clk Fmax (cold/hot) | 51.05 / 50.93 MHz |
| ALMs / available | 13,582 / 41,910 |
| Registers / RAM blocks / DSP blocks | 19,425 / 265 / 2 |
| Expected pin assignments | 172 matched |
| Negative HPS DDR interface margins | 0 |

This closes the reported 50 MHz timing checks, not physical acceptance.
Three unconstrained clocks, 35 input ports (19,766 paths), and 39
output ports (324 paths) require independent review. The exact
R5-bound read-only CDC inventory package checks input and report
identity and obtains detailed TimeQuest evidence without fitting,
assembling or programming. Board release remains blocked until that
review and the driver access gate are complete. No exception was added
and no clock was lowered to obtain the R5 result.

## Independent R5 CDC reports and R6 reset candidate

The exact R5 source manifest and all prior reports were rechecked.
Quartus had appended only its version metadata to the QSF: the submitted
post-fit QSF was byte-for-byte the original plus a newline and
`set_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"`.
The revised read-only verifier requires the original manifest and the
exact observed hash; other changes and substitutions are rejected.

The subsequent CDC archive contained complete unconstrained, setup/hold
clock-transfer and four metastability reports. The log exited 3 only
after those reports because Standard/Lite 25.1 does not support
`get_register_info -is_synchronizer`. Thus the register inventory was
incomplete; no overall CDC success is claimed. For subsequent runs use
`get_register_info -type` for register inventory; chain membership comes
from actual metastability reports, not from invented register types.

The setup and hold inventories agree: 3 unconstrained clocks (the two
HPS I2C clocks and HPS USB CLKOUT), 35 input ports, 19,766 input paths,
39 output ports and 324 output paths. KEY0 alone accounts for 19,637
input paths, notably 4,268 into the authenticated file link, 3,558 into
sprites, 2,834 into the overlay loader and 2,555 into instruction overlay.
It drives the board wrapper directly and reaches the raw combinational
system-reset path. All four reports detect 1,108 possible chains (1,105
from KEY0, two from HPS reset logic, one from SW0); 1,071 have two
registers, five have three, 32 have four. All are automatic detections,
not confirmed independent CDC chains. No design MTBF was calculated;
shortest reported available settling time 20.668 ns at hot slow corner.
A reset-driven register cascade is not proof of a data synchronizer.
No blanket timing exception or global forced synchronizer assignment is
appropriate. See Altera's [Standard Edition design recommendations:
force identification of synchronization registers](https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/force-the-identification-of-synchronization-registers?contentId=P3OZQDuuMGqhph_2qBxDhw).

R6 changes the board-only wrapper by connecting raw KEY0 exclusively
to a three-stage asynchronous-assert / synchronous-release qualifier.
The same downstream reset expressions use the qualified key; CPU
client hold remains separate from the HPS reset, and the original
clock/PLL/guard logic is otherwise retained. Only the new qualifier
source and its QSF source entry are added; seed 2 and the SDC, pins,
Qsys and all other RTL remain unchanged. The reset release gains three
50 MHz edges; normal CPU cycles do not change. RTL test of the exact
new source passed 172 checks (power-on, subcycle assertion and bounce,
stopped clock, three-edge release); bypass, early two-stage release,
and synchronous-only assertion mutants all failed. The complete
candidate wrapper elaborates with missing generated Qsys modules
ignored solely for syntax. Fresh Quartus Fit/STA and independent CDC
review are required, not implied by those tests. No physical
programming or storage access.

## Actual R6 fit (2026-12-31)

The complete R6 archive is independently matched to the exact source
and generated-Qsys manifests and actual Fitter Seed 2. Compared with
R5, the only logical delta is the dedicated KEY0 qualifier above.

| Metric | R5 | R6 |
|---|---:|---:|
| Worst reported setup slack (ns) | +0.365 | +0.232 |
| Worst hold slack (ns) | +0.076 | +0.076 |
| Slow cold/hot sys_clk Fmax (MHz) | 51.05 / 50.93 | 50.59 / 50.79 |
| Logic ALMs | 13,582 | 13,643 |
| Registers | 19,425 | 20,864 |
| RAM blocks / DSPs | 265 / 2 | 265 / 2 |
| Unconstrained input paths | 19,766 | 132 |
| Unconstrained input ports | 35 | 35 |
| Unconstrained output paths | 324 | 328 |
| Unconstrained output ports | 39 | 39 |
| Unconstrained clocks | 3 | 3 |

The open input path count shrinks by 99.33%; count is a diagnostic,
not a blanket safety waiver. All reported timing rows are nonnegative,
all 172 expected pins matched, full HPS DDR interface margins contained
zero negative entries. The worst targeted cold system path is
+0.232 ns, hot +0.311 ns. Actual source-only qualification preserved
the 50 MHz target but increased the mapped register count. R6 QSF
diff was exactly the same Quartus-version metadata append as R5;
the new read-only R6 CDC package pins that observed hash. The fresh
remaining CDC/I/O reports, reviewed real synchronizers and the
privileged driver gate still precede hardware release.

## R6 CDC completed, R7 targeted MTBF analysis candidate

The exact R6 CDC archive is bound to the reviewed R6 fit and the
QSF metadata-only change. The read-only script completed successfully
with 0 errors; 41,923 unique timing netlist register nodes were returned.
The four PVT metastability reports each recognize five automatic
possible chains (down from 1,108 in R5), and report no calculated design
MTBF because none is explicitly identified. At slow hot, the shortest
chain is two registers and the minimum available settling time is
33.615 ns. All three raw KEY0 input paths end exactly at
`atlas_board_key_reset:board_key|hold[0..2]`, no raw reset path to the
rest of the design. This confirms the structural reset isolation.

The complete setup/hold unconstrained path lists agree. Classification
by external port, with exact endpoints separately retained:

| Path class | Input | Output |
|---|---:|---:|
| FPGA reset qualifier | 3 | 0 |
| FPGA mode switch | 1 | 0 |
| FPGA serial (MIDI/UART input, UART output) | 2 | 58 |
| FPGA HDMI open-drain I2C | 2 | 23 |
| FPGA indicator LEDs | 0 | 109 |
| Dedicated JTAG | 45 | 5 |
| HPS hard peripheral | 79 | 133 |
| Total | 132 | 328 |

Every reported HPS endpoint is inside the HPS system hard I/O hierarchy
or an HPS-named external peripheral port (USB paths also cross its
bidirectional data and control pins). No direct HPS peripheral-to-FPGA
logic path appears in these open I/O lists. This is classification,
not proof of physical RGMII/ULPI/SDIO timing, and does not waive the three
HPS external clocks. Vendor pin mux/board and HPS Linux peripheral
validation remain separate. The FPGA serial, switch and two I2C inputs
each reach only the intended first sampling register; actual second
stages appear in the register inventory. Some second stages were
duplicated by synthesis, and the asynchronous inputs were not all
automatically reported as synchronizer chains.

R7 keeps all R6 RTL, Qsys, SDC, pins, seed and clock formulas
byte-identical. It adds only exact first-register instance assignments
for seven reviewed FPGA chains: SW0, MIDI RX, UART RX, HDMI I2C SCL/SDA,
KEY0 release and pixel reset release. Select `FORCED IF ASYNCHRONOUS`
and protect the two sampling stages (three for the KEY0 qualifier).
This is an identification/optimization setting, not a false path or
an artificially lowered clock. The SW0 automatic third stage is a
functional mode latch, so the protected synchronizer prefix is two.
The two auto-detected generated HPS reset synchronizers are separately
vendor-owned and not overridden. See [Standard Edition, synchronizer
identification](https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/identifying-synchronizers-for-metastability-analysis)
and [Design Recommendations](https://www.intel.com/programmable/technical-pdfs/683323.pdf#page=101).
The new single-run package also collects a separate complete CDC archive
only after successful fresh map/fit/STA and targeted reports. The
archive includes exact original manifests, actual post-fit QSF and
four prior fit/STA report hashes. Independent reviewer checks both
archives, path/summary counts, register and four-corner chain inventory.
Four altered evidence fixtures (gate, exit, count, MTBF count) rejected;
QSF commands tested with Tcl stubs, exact source diff and shell syntax
checked. Actual R7 synthesis/fit and MTBF recognition must still
succeed. Neither R6 nor R7 is approved to program physical hardware.

## R8 actual fitting and explicitly identified FPGA synchronizers

R7 was nonnegative at 50 MHz but every targeted assignment was rejected
with warning 136021: the QSF parser retained the braces as literal node
characters. R8 removes exactly those 28 brace characters from the 14
assignments without changing RTL, SDC, Qsys, pins, clocks or seed. Both
actual R8 evidence archives are bound to the exact R8 kit/source manifest
and to the hashes of all four fit/STA reports. Map, Fit, STA, targeted
paths and integrated four-corner CDC analysis completed with exit 0.
All 14 metastability assignments are recognized: no warning 136021 or
ignored metastability target in Map, Fit or STA. No broad timing waiver.

| Reported metric | R7 | R8 |
|---|---:|---:|
| Worst setup slack | +0.232 ns | +0.585 ns |
| Worst hold slack | +0.076 ns | +0.076 ns |
| Same-clock sys Fmax, slow cold | 50.59 MHz | 51.66 MHz |
| Same-clock sys Fmax, slow hot | 50.79 MHz | 51.51 MHz |
| ALMs | 13,643 | 13,591 |
| Registers | 20,864 | 20,889 |
| RAM blocks | 265 | 265 |
| DSP blocks | 2 | 2 |
| Pin matches | 172 | 172 |
| Unique timing register nodes | 41,923 | 41,948 |

At all four PVT corners all seven target chains are User Specified,
exactly the intended two registers (three for KEY0), included in the
MTBF calculation; per-chain worst-case and typical MTBF reported as
Greater than 1 Billion years. Minimum modeled settling time is 34.622 ns
(slow hot); this is a statistical engineering estimate, not guaranteed
physical device lifetime. The other two chains are generated HPS reset
controllers (Automatic, three registers, not calculated). No whole-board
lifetime claim. All eight unconstrained FPGA input paths end strictly
at the identified sample/qualification registers; KEY0 still only three
paths. No unexpected direct HPS peripheral-to-FPGA endpoint observed.

| Unconstrained path category | Input | Output |
|---|---:|---:|
| Board reset qualifier | 3 | 0 |
| Mode switch synchronizer | 1 | 0 |
| Serial FPGA (MIDI/UART input, UART output) | 2 | 57 |
| HDMI open-drain I2C | 2 | 26 |
| FPGA indicator | 0 | 107 |
| Dedicated JTAG, vendor boundary | 45 | 5 |
| HPS hard peripheral, board review | 79 | 133 |
| Total | 132 | 328 |

The three unconstrained external HPS clocks remain I2C0, I2C1 and USB
CLKOUT. All 32 HPS DDR interface margins still nonnegative. Further
independent HPS hard IO, generated reset/PLL and privileged driver
review are required before physical programming/test access. The new
review tool `Tools/review_atlas_afsm_r8_sync.py` verifies exact kit,
archives, assignment warnings, exact chain register membership and
per-corner data; rejects actual R7 and seven deliberately altered
review results. No physical access authorization.
