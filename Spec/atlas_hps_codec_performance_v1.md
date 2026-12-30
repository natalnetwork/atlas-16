# HPS-PERF1 — protected NE2000 pure RAM wire codec

The C host driver currently loops once per bit in put_bits/get_bits.
All callers operate on private ordinary uint32_t arrays after checked
transport callbacks, not memory-mapped device registers. Optimize only
the bit packing/extraction; transport transaction count, authority,
ordering, ABI, reserved and invalid-data checks must not change.
Exact previous source SHA256
`61506bed14ceacfc84579952072b9692d82e20f5c598875c9bdec0bdbb4d7de4`.

Candidate: use a bounded word-window of one to three words. First
variant consumed one word-bounded chunk per iteration; the final
variant uses explicit conditional second/third word access with
compile-time field offsets. Width is 1..64, and the complete extent is
fixed by typed definitions. Mask the entire value only for widths
below 64. The first shift is 0..31, the second is 1..32, and any
executed third shift is below 64 (width > first+32). Access only the
required words; keep little-endian bit numbering independent of host
byte-order. No arbitrary pointer casts, unaligned widened accesses,
SIMD or speculative MMIO. Public typed API requires valid naturally
aligned non-overlapping input/output objects as before. No changes
to caller-visible structures, validation, or transport callbacks.

Compare actual -O2 Cortex-A9 hard-float compiler output and reproducible
one-instruction-per-TB QEMU trace through each public codec call on
same input, independent oracle and bounded arrays. This counts guest
instruction-unit entries, NOT physical CPU cycles, bus latency or
system throughput. Record static disassembly/size separately. Keep
portable C, do not add handwritten ARM/NEON unless it offers a
demonstrable improvement over optimized C. Native ASan/UBSan, real
ARM/QEMU differentiators, existing driver checks and actual host/RTL
integration validate unchanged behavior. Pair actual outputs, all
reserved/padding bits, invalid status, null pointers, exact arrays,
canaries, high/low tokens/session, random vectors.

## Evidence and optimization decision

GCC 14.2.0-19, Cortex-A9 hard-float Thumb-2, -O2. QEMU 10.0.13,
one guest instruction per translation block, no chaining, marker
interval includes public function call and all callees but excludes
marker instructions. The trace count is translated guest instruction
units, not PMU retired instructions, physical clocks or whole
driver latency.

| Codec | Bitwise baseline | Chunk-loop experiment | Final unrolled C |
|---|---:|---:|---:|
| Packet encode | 3,456 | 168 | 54 |
| Request decode | 2,782 | 164 | 38 |
| Response decode | 2,936 | 213 | 46 |
| Admin key decode | 3,500 | 264 | 39 |
| Admin reply decode | 6,997–6,999 | 337 | 62 |

Four independent input patterns (zero, all-one field bits, seeded
random, alternating bits), identical full results verified, and five
invalid cases. On the final pair, invalid-path trace units are
unchanged or lower. Across the 20 valid pairs the sum is 78,686
to 956 traced units. Static ELF symbol sizes for the five public
codecs plus separately emitted generic helpers total 2,166 bytes
before and 586 bytes after. Actual disassembly uses shifted ORR,
LSL/LSR, UBFX and normal bounded LDR/STR; no explicit handwritten
assembler is justified here, because optimized portable C already
generates compact ARMv7 code. No new symbol or public ABI.

[Machine-readable final ARM pairs](atlas_hps_codec_arm_pairs_v1.json).
Baseline SHA above, final SHA
`a624932c777f2a58734ec0d012ee4b0667e649a2527a4b2c72c150135b9a0cc4`.
The intermediate chunk-loop experiment is an engineering comparison,
not the selected build. The final reproducible profiler compares
the original GitHub development commit to the current source
and checks a 50% or greater reduction in valid marker-delimited
trace units, bounded invalid-path regression, exact outputs.
A deliberately unchanged candidate fails this gate (RED).

The independent oracle verifies 2,064,506 comparisons on native
ASan/UBSan and both actual ARM builds, exact-sized heap arrays,
both 4-byte alignment offsets, individually set bits, all four
admin result values, randomized valid/invalid words, reserved bits,
nulls, source immutability and output canaries. Seven focused
mutations rejected. Native LSan cannot run in the sandbox; leak
detection disabled, ASan and UBSan active. Existing 8,770 protected
host wire/relative driver checks pass on native sanitized and ARM.

The standalone pure-memory benchmark builds two static ARM binaries
and runs an exact digest smoke test on each of five operations under
QEMU. Later board-side elapsed-time comparisons may be performed
without opening any FPGA MMIO, socket, device or privileged
operation; physical Cortex-A9 PMU cycle/instruction counts can be
collected with permitted perf support, not inferred from QEMU.

```sh
python Tools/profile_atlas_ne2000_codec.py \
  --cc arm-linux-gnueabihf-gcc-14 --nm arm-linux-gnueabihf-nm \
  --objdump arm-linux-gnueabihf-objdump --qemu-arm qemu-arm \
  --report /tmp/codec-profile.json --benchmark-output /tmp/codec-bench
python Tools/test_atlas_ne2000_codec_mutations.py
```

Actual ARM archive driver co-sim uses existing typed transport,
same validated fields and simulated peer. No live HPS or ETH0,
no guessed physical privilege/provider binding. The physical
measurement and HPS Linux integration/acceptance remain open.

## Pinned regression budget

[Budget](atlas_hps_codec_arm_budget_v1.json) records the exact final
25 cases, result/status and maximum traced guest instruction-unit
count for this pinned GCC/QEMU/flags/measurement domain. Re-run
the profiler with `--budget Spec/atlas_hps_codec_arm_budget_v1.json`;
any increased count, case/result drift or incompatible timing domain,
compiler, QEMU or flags rejects the run. Tested ten negative budget
cases and a byte-identical fresh ledger. A different toolchain requires
an explicitly reviewed rebaseline, not a silently widened budget.
This is the HPS-codec budget; the resident ROM's synchronous RTL
and eventual physical cycles use separate domains.

[Selected actual ARM disassembly](atlas_hps_codec_arm_disassembly_v1.txt)
contains only the project codec symbols/helpers from the pinned
baseline and optimized binaries, reproducible by adding
`--disassembly-report Spec/atlas_hps_codec_arm_disassembly_v1.txt`
to the profile command. No third-party library code included.
The full ARM archive is deterministic across two builds; adapter,
default real NIC, observed protected lease service and six-clock-ratio
authorized bulk C/RTL regressions passed.
The tagged maximum-frame static ARM/RTL stress also passed 6,781,028 checks, including actual RX/FCS, maximum TX snapshot and exact prior bus counters.
