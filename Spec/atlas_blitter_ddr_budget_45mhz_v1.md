# Atlas16 native full-surface FILL: clock-budget experiment at 45 MHz

The native logical RGB332 surface is 854×480 (427 16-bit words per row,
204,960 words / 409,920 bytes); the display scans 1280×720 using the
independent pixel clock. Refreshing a displayed frame is not the same
as repainting every source pixel each refresh. This tests the real native
blitter, five-port round-robin arbiter, DDR client bridge, guard and
backend, with a bounded independent synthetic line peer. Every logical
write and actual accepted Avalon line address, byte mask and contents
is checked against the expected ordered 16-bit FILL, plus read burst
framing, completion, drain and single terminal interrupt.

| Synthetic competing traffic | Complete FILL clocks | At 45 MHz, model ms | Independent read words |
|---|---:|---:|---:|
| None | 1,708,002 | 37.956 | 0 |
| Saturated 32-word reads | 11,158,939 | 247.976 | 6,558,752 |
| 32-word request every 117 clocks | 2,854,805 | 63.440 | 780,832 |
| Native row sizes, one command every 111 clocks | 3,111,504 | 69.145 | 854,982 |

All four cases passed exactly 204,960 logical and actual DDR writes.
The two periodic competitors approximate the mean demand of a 60 Hz
854×480 source (12,297,600 words/s); the last preserves 13 full 32-word
bursts plus the 11-word tail per source row and slightly exceeds the
403,200 native command/s mean at 45 MHz. It is not a real raster
deadline test and does not model actual PVT, memory arbitration or
board latency. The saturated competitor is deliberately much more
aggressive than mean scanout demand; a bounded round-robin grant is
not an absolute latency guarantee. Its measured fill time even exceeds
the ideal two-clock equivalent of the earlier 5.24-million-retirement
ROM fill-timeout path. That is a reason to preserve the timeout and
quarantine semantics, not to assert an actual guest timeout in this
standalone experiment.

Approximate modeled full fills/s: 26.35 without competition, 14.46
with the row-burst mean load, 4.03 with saturation. Native 60 Hz
display scanout therefore does not imply 60 complete source-buffer
repaints/s. Use back buffers, rectangles, dirty regions and partial
updates. The first cold-clear experiment already observes the actual
full desktop's initial background FILL progressing under real native
scanout, but the complete desktop is not yet qualified.

Future measured optimization candidate: combine consecutive same-line
16-bit FILL writes into bounded 256-bit line transactions, only within
the exact surface and with preserved byte enables, order, error,
revocation and fairness semantics. This is a hypothesis, not a measured
speedup or a change to the RC1 hardware. Stability and actual fit
take priority.

Reproduce:

```sh
python3 Tools/test_atlas_blitter_ddr_budget.py --iverilog-root IVERILOG_ROOT
```

[Measured ledger](atlas_blitter_ddr_budget_45mhz_v1.json).

## Simulation fixture speed, not hardware performance

The independent sparse test DDR peer now uses per-slot generation tags
instead of modifying a 262,144-bit occupancy vector on every write.
A reset changes the generation once and invalidates every old line;
unknown metadata cannot yield a hit. A differential test uses the
exact prior pinned peer, checks 8,120 completed synthetic commands,
4,080 readbacks, 21 reset epochs (including interrupted pending reads)
and 18,806 sampled comparisons, including deliberate address hash
collisions. All four full-fill cycle counts and read/write totals above
are bit-for-bit unchanged after the fixture-only optimization; in a
same-host no-load run, simulator wall time changed 30.665→28.160 s.
This is not a hardware or guest speedup.

```sh
git show 931d24fb9974fcda2f63b2ef867d2bee378b183d:Hardware/tb_ddr_peer_sparse_model.sv > old-peer.sv
python3 Tools/test_atlas_sparse_ddr_peer.py --iverilog-root IVERILOG_ROOT --reference old-peer.sv
```

The test validates the exact previous source SHA before compiling the
reference under a separate module name.
