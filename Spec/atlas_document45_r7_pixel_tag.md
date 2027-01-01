# Document45 R7 — pixel read-address tag stage (source-only)

R6 actual Quartus setup detail, slow −40 °C: the last failing intra-pixel
path (−0.094 ns) originates at `source_x[1]~DUPLICATE`, traverses an
adder in `word_addr`, tag comparison, background/sprite composition and
RGB output register `g[7]`. The previous ten line-pool tag paths are no
longer critical. The current requested word address duplicates an
address already computed for the look-ahead RAM request one edge earlier.

Register that exact look-ahead address on the request edge. At the current
raster sample, qualify the captured value by the existing `word_needed`
guard; no extra latency is inserted into RGB, sync, sprite or word data.
Reset initializes the tag to zero; vertical blank and invalid
configuration keep the output invalid. No clock or timing-bound changes.

Structural Yosys test RED: before this change, current word_addr's
combinational fan-in contains source_x. GREEN: no such combinational
path, captured sequential boundary present. Generic RTL checks pass,
including three independent 427×16 dual-clock RAMs with no multiply,
divide, latch or SCC.

Logical regressions: independent raster 54,715,149 checks across three
frames and 2,764,800 pixels (four deliberately injected faults all
detected); real three-row pool 3,354,195 checks, 925,440 pixels and all
480 row releases; no other output deviation. Actual integrated shared
DDR/sprite regression and physical R7 fit remain pending. No FPGA
programming or physical media access is authorized by these results.
