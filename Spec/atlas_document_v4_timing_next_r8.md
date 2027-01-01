# Document v4: R7 result and next timing experiment

Observed exact R7 with placement seed 3 and four CPU cores; source and
Qsys manifests, retention, 172 intended pins and HPS margins verified.
Map/Fit/STA exit 0. Slow-hot setup −0.605 ns, TNS −25.298 ns;
slow-cold setup −0.029 ns, TNS −0.029 ns; hold +0.076 ns.
sys_clk Fmax 48.53 MHz hot, 49.93 MHz cold. 15,634 ALMs, 23,862
registers, 265 M10K and two DSP. 132 input paths, 324 output paths,
three unconstrained clocks remain. R6 seed 2 is the better baseline
(−0.232 ns hot, +0.117 ns cold detailed). No physical programming,
no timing signoff.

Use the actual R6 detailed paths (80/80 reported hot negatives:
file transport req_lease to sector transport, through mover bound
comparison, cancel/grant echo, CRC/readmux and CPU ALU). Investigate
the precise synchronous dependency and its fanout in
`Hardware/atlas_file_bulk_mover.sv`, `Hardware/atlas_file_hps_bulk_bridge.sv`,
`Hardware/atlas_file_guest_mmio.sv`, `Hardware/atlas_file_transport.sv`
and `Hardware/atlas_sector_transport.sv`. Keep the R6 qualified reset and
four-core compilation. No blind seed sweep, timing exception or clock
reduction. A proposed pipeline or predecoded tag must not delay the
combinational deny-on-loss/revoke/cancel edge or permit a sector or
file write after owner/epoch withdrawal. First establish exact
cycle-by-cycle acceptance, stale tag, simultaneous cancel/revoke,
old/new owner, in-flight host result and reset behaviors in actual
RTL. Any cycle increase must be explicit, measured, and not weaken
the grant/driver contract. Refit only a verified structural change.
