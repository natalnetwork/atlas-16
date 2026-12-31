# DOS2au: bounded document SHA-256 stream, hardware/software experiment

This is an isolated source candidate, not an installed coprocessor. AtlasDOS
SYS43 currently requires an expected SHA-256 in the 56-byte BEGIN descriptor;
the existing 515-byte guest SAVE fixture embeds a host-precomputed digest.
A document edited on Atlas needs an exact digest of the *current* immutable
byte sequence. The existing pinned ROM loader uses an independent
`atlas_sha256_block` engine. Reuse its mathematical implementation in a
separate experimental instance, not its security-sensitive transport state.

## Interface and failure rules

All inputs and outputs are in one synchronous clock domain. Reset is
synchronous active high; cancel takes precedence over any other command.
There is no bus address, DMA, CPU stall, memory ownership, or trust decision.

- BEGIN is a one-edge pulse permitted in idle, valid-digest, or failed state.
  Length is an unsigned 23-bit byte count, inclusive 0..4,194,304. Begin
  clears previous state and loads the SHA-256 IV.
- In RECEIVE, ready indicates that a word can be accepted on the next rising
  edge. Word valid and all fields remain stable until ready/valid transfer.
  Data order is low byte first, then high byte. Keep=11 accepts two bytes if
  at least two remain; keep=01 accepts the final odd byte only, and ignores
  the high byte. Keep 00/10, overlength, or extra accepted data are faults.
- FINISH is an exclusive one-edge pulse issued when the controller would be
  ready for a word, after exactly the declared bytes. Ready is suppressed
  while BEGIN or FINISH is asserted. An early FINISH, FINISH while compressing,
  overlapping command/data, or BEGIN during active operation causes a sticky
  failure. A source may hold a word valid during normal compression
  backpressure; the controller does not consume it before ready.
- Standard 0x80 marker, zero-fill, and 64-bit **big-endian bit length** are
  appended locally. Up to two final blocks; exact multiple of 64 bytes needs
  an additional block. The compressor takes the network-order 512-bit block
  and previous 256-bit chain, then performs 64 clocked rounds.
- A digest is visible only in DONE. All other states output zero; no partial
  chaining value leaks through the output. DONE is retained until next
  begin/cancel/reset. Fault clears working data, resets compression and
  retains error until explicit new begin/cancel/reset. This is a functional
  logical scrub, not a physical side-channel or remanence guarantee.
- This is not a MAC, signature, authorization, or proof of media durability.

The 32 fixed 16-bit slots use a five-bit slot decoder and two local byte
enables, instead of variable wide shifts. During filling/padding the selected
slot changes; on full block the compressor owns a stable concatenation.
The block is erased once consumed. Final odd data cannot cross a block
boundary because only 01 can close an odd-length message.

## Quantified design tradeoff (no physical timing claim)

Unstalled source: one 16-bit word/clock while ready; 32 receive edges plus
66 handoff/compression edges per complete ordinary 64-byte block. Actual
benchmarks from BEGIN through digest_valid:

| Bytes | System edges | Conditional at 50 MHz |
|---:|---:|---:|
| 4,096 | 6,404 | 128.08 us |
| 4,194,304 | 6,422,660 | 128.4532 ms |

At 50 MHz this is about 32.65 MB/s for the long input, before external memory
wait, interconnect arbitration, setup, software overhead, and writes. The
current system has no dedicated data-hash routing. These are isolated RTL
clocks, not guest instructions, measured Fmax or HPS cycles.

Yosys 0.52 Cyclone-V mapped primitive estimates, no actual ALM packing:
existing compressor alone 2,525 ALUT primitives / 1,292 FF / one M10K;
initial variable-index stream 5,279 / 2,123 / one M10K; fixed-slot stream
3,428 / 2,123 / one M10K. Fixed slots reduce ALUT primitives by 35.1% with
identical observed cycles. These counts cannot be added to previously
reported Quartus ALM counts as if they were the same unit. The indexed
baseline is preserved as a reproducible reverse patch (not a production
alternative).

Existing HPS AtlasFS uses OpenSSL `EVP_Digest` in C; it remains unchanged.
`Tools/benchmark_atlas_sha256_evp.c` uses that API with the same deterministic
4 KiB/4 MiB byte streams (seed 83). It is a nonprivileged pure-memory
benchmark permitting a future actual ARM comparison. At an illustrative
800 MHz HPS frequency, the long-stream FPGA break-even ignoring all data
movement is about 24.5 HPS clocks per byte; actual HPS frequency and measured
software speed, input copies and setup/interrupt costs must be included.
If the data already resides in HPS userspace, a second trip across an FPGA
bridge may be a net loss. If the bytes reside in FPGA-owned RAM, a direct
bounded read master may save many Hack+ instructions. No allocation decision
before system-level measurements and fit/timing evidence.

## Reproduction and integration gate

`python Tools/test_atlas_sha256_stream.py --verilator PATH` (Verilator 5.032),
`python Tools/test_atlas_sha256_stream_mutations.py --verilator PATH`,
`python Tools/profile_atlas_sha256_stream.py --yosys-root PATH --iverilog-root PATH --report report.json`.
Mapped primitive tests use Icarus 12 without timing annotation. The stock
Yosys M10K simulation model's dynamic range expressions are not legal
constant slices in Icarus; and its active-low write-enable expression does
not match Yosys's own 40-bit-positive-true techmap. The first syntactically
normalized model failed the empty-message test; the temporary model is
corrected to use precisely the bundled techmap polarity, and a separate
no-BRAM map validates without that behavioral model. No tool/library files
are modified in place; vendor Quartus models are not tested here.

Next: bind any candidate digest to an immutable, owner-authorized live
buffer and exact lease/generation, protect the source against replacement
between hash and file writes, compare service-level cycles and memory costs
to HPS and guest software. Do not expose an unauthenticated raw pointer or
digest MMIO. Retain the prior data-hash validation and pinned ROM loader
independent. Only then consider making the dynamic native SAVE descriptor
available. No production MMIO/ABI/ROM/top change or physical board
permission has been made by DOS2au.

The actual C benchmark was also statically cross-compiled for Cortex-A9
hard-float using GCC 14.2 and Debian ARM OpenSSL 3.5.9, with static zlib/zstd,
and executed with QEMU ARM 10.0.13. Both 4 KiB and 4 MiB hashes exactly
matched PC EVP and Python hashlib. Cross test:
`python Tools/test_atlas_sha256_evp_cross.py --arm-root PATH --report report.json`.
Static libcrypto emitted normal linker warnings about unused dlopen and
network-related library functions; the hash-only fixture executed
successfully. No physical deployment, real HPS time or advantage claimed.
