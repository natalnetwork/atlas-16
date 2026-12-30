# CODE1 — hardware/software codesign review, 2026-12-30

Decision criterion: elapsed time to the same correct, usable result,
including submission, operand transfer, bank/memory/bus waits, result
readback, interrupt or polling, plus resource pressure and deadlines.
The board offers three domains, four execution mechanisms:

| Domain | Appropriate work |
|---|---|
| FPGA configurable logic | Pixel scanout, audio rate generation, IRQ/timer, Blitter, DMA, bounded repeated bit arithmetic and small hot numeric primitives |
| HPS fixed hardware | DDR3 controller, Ethernet MAC, SD/MMC, ARM VFP/NEON |
| Software on Hack+ | OS logic/ownership, policy, widgets, interpreters, app code, error semantics; short or rarely used routines |
| Software on ARM HPS | filesystem/transaction service, TCP/IP/FTP policy, batched math and pure-memory codecs; use existing hard controllers and VFP rather than recreating them |

This is a research comparison, **not an integrated hardware feature
or a new memory map**. Never move a security/authority check merely
because its inner CRC is accelerated. Keep Hack ISA and classic-mode
MMIO isolation unchanged; a future peripheral must have checked
ownership, capability fallback, bounded timeout, reset/drain,
interrupt/arbitration and independent regression.

## 1. Find the actual hot spot first

The earlier DOS owner-publication fixture performed 1,344 extra
protected reads (84 records × 16 words). We rebuilt the exact pinned
IR2 cold-message/file-proof candidate and compared against the exact
prior app-proof build. The ROM region page 4 PC 25073..25170
(98 words) was byte-for-byte identical to the relocated native
CRC routine. Counted actual retired instruction addresses while the
event11 CRC executed, checked all 336 captured 19-word inputs with
the independent bit oracle and executed the same original routine
on the classic Hack instruction oracle.

| Actual app launch | Extra retirements | In actual CRC region | Other delta |
|---|---:|---:|---:|
| Counter GUI | 1,146,516 | 1,099,390 | 47,126 |
| Counter text | 1,146,459 | 1,099,390 | 47,069 |
| Writer GUI | 1,146,516 | 1,099,390 | 47,126 |
| Counter GUI, injected IRQ | 1,146,528 | 1,099,390 | 47,138 |

CRC is **95.89% of the measured extra guest retirements for this
particular owner grant**. The remaining delta includes actual record
copies, setup, protection/owner checks, interrupt/background change;
it is not eliminable merely by accelerating CRC. The first grant is
cold, not every file read or every UI frame. Exact visible text, media
sector counts, staging writes and IRQ balance preserved. See
[paired real owner trace](atlas_codesign_native_owner_crc_v1.json).
Pure baseline arithmetic (512 inputs per operation, including zero and
signed limits) and 372 isolated CRC inputs are in
[functional baselines](atlas_codesign_baselines_v1.json).

## 2. Compare the whole isolated native routine with hardware

Actual existing Hack CPU, synchronous instruction fetch (two edges per
retired instruction), local RAM read/write intents and configurable,
explicit wait edges, no HPS or external DDR traffic. Each alternative
performs its complete test-register transfer and result readback, not
just the hardware core. CRC compares same prefilled 19-word input
buffer to returned high/low words (excludes caller copy, bank switches
and authority checks equally). Integer arithmetic uses same dispatch,
operands and result/error boundary (excludes expression parsing and
stack replacement equally). Test MMIO addresses are **not a production
assignment**. Wait profiles 0, 1, 3 are stress assumptions, not measured
board latencies. One modeled local memory access can hold for the
specified number of clocks, I/O waits overlap core busy where possible.

| Median logical clocks | Native, waits 0/1/3 | Test FPGA, waits 0/1/3 |
|---|---|---|
| CRC 19 words, serial 1 bit/clock | 25,888 / 30,801.5 / 40,628.5 | 453 / 535 / 701 |
| CRC 19 words, 16 bits/clock | 25,888 / 30,801.5 / 40,628.5 | 452 / 535 / 701 |
| 16-bit multiply | 612 / 745 / 1,011 | 52 / 61 / 79 |
| Signed divide / MOD | 1,128 / 1,342 / 1,770 | 69 / 77 / 93 |
| Divide/mod zero (error8) | 44 / 48 / 56 | 56 / 64 / 80 |

The existing 16-round signed integer division truncates toward zero,
wraps the quotient to 16 bits (including -32768/-1), and the remainder
follows the dividend's sign. Both candidates preserve this exact
semantics; divide-zero error path is slower in the device fixture,
so retain a quick software zero check in a future integration.

At a **hypothetical** verified 50 MHz, the zero-wait median maps to
517.76 → 9.06 microseconds for CRC (57.15×), 12.24 → 1.04 microseconds
for multiply (11.77×), 22.56 → 1.38 microseconds for divide/MOD
(16.35×). These are conversions of logical cycles, not measured
DE10-Nano latency. Using the exact owner CRC retirements, 2 clocks
per instruction and 84 × 453 modeled candidate clocks, the CRC-only
work would drop from 43.976 ms to 0.761 ms in that no-wait scenario.
That is an estimate for the isolated replacement, not a measured
full app speedup. It does not remove any of the other ~47k
retirements, host or storage delays. Measure actual end-to-end before
changing defaults.

The 16-bit-wide CRC datapath barely saves anything: the slow CPU
needs most of its time to load, write and loop over the words, so
the serial device completes each word behind those instructions
except a single final hold in the no-wait fixture. Serial is the
preferred first candidate. Source CRC core 98 → 28 instructions and
combined integer helper 149 → 32 incl dispatch in this isolated
comparison; not a claim about final ROM occupancy. A software/table
CRC can remain fallback if accelerator absent, and a table approach
should only replace current code if same semantics and space verified.
Do not start a dedicated HPS request for every 16-bit multiplication;
a batched HPS job may still win if bridge and copy costs amortize.

[CRC cycle pairs](atlas_codesign_crc_experiment_v1.json):
32 inputs × nine configurations = 288 native/candidate cases.
[Integer cycle pairs](atlas_codesign_integer_experiment_v1.json):
1,536 inputs × six configurations = 9,216 native/candidate cases.
Each result and return/error compared to independent oracle; native
retirements additionally checked against Hack oracle, memory access
bounded, exact device input and complete response sequence verified.
Initial inert-device RED failed correctly. Four runnable semantic
mutants denied per datapath (CRC wrong poly both modes, seed and
round count; integer wrong multiply, quotient, sign and rounds).
Neither testbench supplies a new production peripheral.

## 3. Resource budget: actual primitive mapping, not Quartus fit

Device 5CSEBA6U23I7: 110,000 equivalent LEs, 41,910 ALMs, 557 M10K
blocks, 112 variable-precision DSP blocks and six FPGA PLLs.
ALMs include LUT and register resources and cannot be equated to
LEs or a count of individual LUT primitives.
[Altera device resource table](https://docs.altera.com/r/docs/683694/current/cyclone-v-device-overview/maximum-resources?tocId=32E3H1dcT_yEFeUwEsjLZQ);
[Terasic board specification](https://www.terasic.com.tw/cgi-bin/page/archive.pl?CategoryNo=234&Language=English&No=1046&PartNo=2).
Prior actual M3h5g full-fit 22% ALM / 18% memory bits, setup timing
failed; current eight-page ROM, integrated display/audio/DOS/network
candidate has no complete new Quartus/Fitter/TimeQuest report.
Target at least 25% spare ALMs as planning headroom, not a formal
device limit; separate memory/DSP/PLL/routing report and margins.

Yosys 0.52, Debian 0.52-2, actual Cyclone-V
`synth_intel_alm -family cyclonev -noiopad -noclkbuf` mapping of the
**isolated arithmetic datapaths**, not physical ALM packing. No bus
adapter, driver, MMIO decoder, clock crossings, placement or timing
specified. MISTRAL_NOT nodes are separate logical inversions and
cannot be added to actual ALM count.

| Datapath | ALUT cells including arith | FF cells | Other cells |
|---|---:|---:|---|
| Serial CRC | 62 | 53 | 32 NOT, no DSP/M10K |
| Parallel CRC | 73 | 32 | 32 NOT, no DSP/M10K |
| Combined integer | 257 | 88 | 1 MISTRAL_MUL18X18, no M10K |

The 18×18 multiplier primitive is a mapping, not the packed DSP-block
allocation. Actual zero-delay mapped netlists replayed all candidate
cases: 192 CRC and 4,608 integer, with exact same result and complete
clock rows as source RTL. No Quartus ALM/fMAX claim.
[CRC mapped evidence](atlas_codesign_crc_mapped_v1.json),
[integer mapped evidence](atlas_codesign_integer_mapped_v1.json).

## 4. FPU: inspect before committing hardware

IEEE binary32 is a genuine floating-point type: two 16-bit words,
24-bit significand precision including the implicit bit (~7 decimal
digits). Define bit order, rounding, integer conversion, overflow,
NaN, infinity, signed zeros and subnormals; maintain existing signed
integer behavior in BASIC/C/Python. Standard arithmetic and elementary
function approximation are different contracts. Do not equate
approximation error with clock speed. Negative radicand only permits
real odd integer roots; zero, n=0, domains and precision near 1/0
need explicit tests. Prefer reference results with a high-precision
oracle including error in ulps (units in last place). For positive
x, nth-root can be implemented with ln, division and exp, but rounding
intermediate to binary32 is not guaranteed correctly rounded overall.

Vendor comparison below is **historical reference design only**:
Altera `ALTERA_FP_FUNCTIONS` 2014 data on **different Cyclone V GX**
(5CGXFC7D6F31C7), no Atlas bus, no license/25.1 support or timing
assumption. Values are from their standalone core table (not our
synthesis). Times are core latency extrapolated to 50 MHz, without
command/register/return latency.

| binary32 func | Core clocks | ALMs | M10K | DSP | At 50 MHz, ns |
|---|---:|---:|---:|---:|---:|
| Add/Sub | 12 | 509 | 0 | 0 | 240 |
| Multiply | 6 | 159 | 0 | 1 | 120 |
| Divide | 20 | 466 | 5 | 4 | 400 |
| sqrt | 8 | 126 | 3 | 2 | 160 |
| cube root | 10 | 131 | 6 | 2 | 200 |
| ln | 22 | 482 | 4 | 3 | 440 |
| exp | 17 | 698 | 0 | 2 | 340 |
| pow | 62 | 1,778 | 11 | 14 | 1,240 |

Six distinct example arithmetic/transcendental cores add to
2,440 ALMs, 12 M10K and 12 DSP (add/sub, mul, div, sqrt, ln, exp;
excludes cube root and pow). That's nominally about 5.8%, 2.2% and
10.7% of the DE10-Nano resources for those separate standalone examples,
**not** a projected fitter result for Atlas. A shared iterative
design can trade latency for area; a deeply pipelined one only pays
if the workload supplies it. Do not assume these cores are available,
IEEE compliant in all exceptional cases, or appropriate for the
free edition without checking. [Altera guide, table pp. 18-5–18-6](https://cdrdv2-public.intel.com/705229/ug-altfp-mfug-15.0-683750-705229.pdf#page=134).
For log/exp/trig an independent hyperbolic/rotation CORDIC, fixed
internal working precision or polynomial/LUT can be compared;
[CORDIC log reference](https://docs.amd.com/r/en-US/ug958-vivado-sysgen-ref/CORDIC-LOG).

The existing DE10-Nano HPS has an ARM Cortex-A9 hard FPU at a nominal
800 MHz ([board description](https://www.intel.com/content/www/us/en/developer/topic-technology/edge-5g/hardware/fpga-de10-nano.html)).
ARM's FPU TRM (DDI 0408G table 2-1) gives single-precision
add 4, mul 5, div 15 and sqrt 17 latency clocks. At the nominal
clock these translate to 5, 6.25, 18.75 and 21.25 ns at the FPU
itself. Log, exp and arbitrary roots require software algorithms;
those times are not known. ARM bus requests from Hack+, Linux
scheduling, transfer and both direction handshakes may dominate.
[ARM FPU TRM](https://documentation-service.arm.com/static/5f037bddcafe527e86f5c293#page=18).
Use HPS-side batched VFP/libm as the first comparison baseline,
then compare local FPGA FPU (vendor/reference or original RTL)
and native software with identical bit patterns/defined accuracy,
scalar and vector transfers, and measured end-to-end guest service.
Do not promise a full FPU release or treat the data as a direct
FPGA–ARM throughput benchmark.

## 5. Decision and next measurement

1. **CRC first**: reproduce the exact full owner path with a
   separately qualified local engine and fallback, preserving all
   metadata and owner verification and return/error/IRQ semantics.
   Benchmark end-to-end including bus and compare model and actual
   fit. Serial first because parallel no material benefit in
   measured workload. Do not weaken existing proof.
2. **Integer datapath next**: keep classic ALU/ISA, use an optional
   local service only when hardware capability and verified IRQ/
   timeout contract exist. Test integration in BASIC (hot expressions)
   and C/Python common API; profile rate/ROM and compare scratch.
3. **FPU feasibility**: use HPS fixed FPU for a bounded batched
   comparison before allocating new fabric; test binary32 arithmetic,
   logarithms/roots and actual numerical semantics. FPGA only if
   whole system latency and footprint warrant it. No language
   default type change before specification and tests.
4. **Graphics:** preserve FPGA Blitter and scanout. Prior Writer
   reuse and dirty region ledgers show overhead avoided by not
   issuing redundant drawing at all, so retain GUI policy and glyph
   selection in ROM, use Blitter for real bulk operations. Continue
   measured redraw/scroll and output-deadline profiling.
5. **Sound, IRQ and timer:** keep hardware rate/state machines, ROM
   controls and service events. HPS DDR, MAC and SD hardware stay
   hardware; filesystem safety, network/FTP protocol, scheduling
   and diagnostics stay software. Optimized HPS C codec measured
   78,686 → 956 QEMU trace units over 20 pairs; this is a reason
   to optimize software before spending more fabric.
6. Revisit at every major change and before 1.0 freeze. Need
   complete Quartus fit/TimeQuest, real DDR contention/deadline,
   physical 720p/audio/network and safe board comparison. Measure
   complete latency including queueing, clock domains and errors,
   energy/cost if relevant, not just speed per operation.

## Reproduction

```sh
# Exact SDK32 and FreeSans candidate builds per DOS1f4b2b/2c docs.
PYTHONPATH=Software/tools python Tools/package_atlas_dos_app_proof_candidate.py "$SDK" "$FONT" "$D/base"
PYTHONPATH=Software/tools python Tools/package_atlas_dos_file_proof_candidate.py "$SDK" "$FONT" "$D/candidate"
PYTHONPATH=Software/tools python Tools/test_atlas_mount_metadata.py "$D/candidate/APPS32.IMG" "$D/candidate/ALT.IMG" "$D/vectors"
PYTHONPATH=Software/tools python Tools/test_atlas_native_app_proof_vectors.py "$D/candidate/APPS32.IMG" "$D/vectors"
python Tools/test_atlas_native_stage_vectors.py "$D/vectors"
PYTHONPATH=Software/tools python Tools/profile_atlas_codesign_native_crc.py "$D/base" "$D/candidate" "$D/vectors" --report "$D/owner.json"
python Tools/profile_atlas_codesign_baselines.py > "$D/baselines.json"
PYTHONPATH=Software/tools python Tools/test_atlas_codesign_crc.py --iverilog-root "$IV" --report "$D/crc.json"
PYTHONPATH=Software/tools python Tools/test_atlas_codesign_crc.py --iverilog-root "$IV" --mutations
PYTHONPATH=Software/tools python Tools/test_atlas_codesign_integer.py --iverilog-root "$IV" --report "$D/integer.json"
PYTHONPATH=Software/tools python Tools/test_atlas_codesign_integer.py --iverilog-root "$IV" --mutations
PYTHONPATH=Software/tools python Tools/profile_atlas_codesign_crc_resources.py --iverilog-root "$IV" --yosys-root "$YOSYS" --cycles "$D/crc.json" --report "$D/crc-mapped.json"
PYTHONPATH=Software/tools python Tools/profile_atlas_codesign_integer_resources.py --iverilog-root "$IV" --yosys-root "$YOSYS" --cycles "$D/integer.json" --report "$D/integer-mapped.json"
```
IV is Icarus Verilog 12.0 Debian package extracted usr directory;
YOSYS is the extracted usr directory of Debian Yosys/ABC 0.52-2
(their matching Cyclone V simulation libraries are used).
