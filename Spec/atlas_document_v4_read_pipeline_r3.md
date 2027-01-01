# Document v4 R3 — protected file read timing experiment

R2 physical Fitter evidence: system setup −0.692 ns at slow/hot and
−0.669 ns at slow/cold, hold +0.076 ns. The independently checked targeted
TimeQuest evidence is recorded in `atlas_document_v4_timing_observed_r2.json`.
The original QSF hash differed only by the exact appended Quartus 25.1 Lite
version assignment; both independent checks validated the complete source,
Qsys, reports and timing archive. All 35 targeted reports were returned.
The 19 continuity-guard registers and one sticky marker have nonnegative
reported setup/hold/recovery/removal; asynchronous pulse width, the other
unconstrained IO/clock paths and physical continuity remain open.
The limiting slow/hot path crosses the mailbox saved-data, revoke/owner
validation, file service mux and CPU ALU into the CPU-seen register; slow/cold
crosses supervisor boot identity, owner comparison, service mux and ALU into
the native document witness. Neither is waived as a false path.

R3 inserts an opt-in register boundary only on pure native protected-file
MMIO reads of the bulk, CRC and echo slots. On the first eligible CPU execute
cycle the CPU is held and the fully authorized raw value is sampled; at the
retirement edge the live raw value must still match. Any change (including
revocation) holds and resamples. Read-modify-write does not expose protected
read data, direct stores remain unstalled by this feature, and the original
other profiles default to disabled. Do not select the ALU operand based on
the equality comparator: all architectural consumers must instead honor
retirement, otherwise the long live-authority cone returns. The new parameter
is legal only for the corresponding complete document service profile.

Tests: isolated RTL 24 checks plus six compiling defects rejected; exact
native ROM pinned transfer 180,228 words, 5,322,466 checks, 129 retires;
managed native Writer SAVE 1,980,993 guest clocks, 1,984 checks, 9 queries,
12,421 protected calls, 110,278 reads, 683 writes, 74,537 samples. Direct R2
Writer baseline 1,980,405 clocks; +588 (+0.02969%) is a workload-specific RTL
result. R3 combined kit retains exact R2 Qsys, pins and SDC. Stub elaboration,
source delta whitelist, artifact gate and rejection of drift pass. Physical
Quartus timing result pending. Neither timing pass nor permission to program
is claimed. R2 handoff inventory found no generated handoff files and no BSP
tool; vendor-compatible BSP generation and board release remain separate.

## Actual R3 hardware synthesis and timing outcome

Returned exact combined R3 Map/Fit/STA: 0 Map errors / 208 warnings;
0 Fitter errors / 132 warnings; 0 STA errors / 138 warnings; 172/172
intended pins, 15,618 ALMs, 22,284 registers, 1,924,128 block memory bits,
2 DSP blocks and 265 RAM blocks. Slow/cold sys_clk setup −3.166 ns
(TNS −2909.047 ns), slow/hot −2.866 ns (TNS −2795.003 ns), worst hold
+0.076 ns. Estimated same-clock Fmax 43.17/43.73 MHz. Both R2 and R3
used actual Fitter seed 1. This is a material timing regression relative
to R2 (−0.692 ns). The R3 pipeline remains a tested opt-in experiment,
not the next board baseline; no false-path constraint is introduced.
The ordinary STA summary does not identify the new complete critical path;
if needed use targeted R3 analysis rather than assume the precise cause.

R4 is a new **placement-only** run based on the exact R2 kit: append one
`set_global_assignment -name SEED 2` assignment, preserve all RTL, pins,
Qsys, SDC and clocks byte-for-byte, refresh manifest and delivery wrappers.
Both actual R2 and R3 evidence must validate before creating this package.
R4 return must prove actual Fitter seed 2 (not merely a source manifest).
This optimization does not imply timing closure or hardware approval.
