# Document45 R7: actual placement and four-corner timing

Diagnostic build on Quartus Prime Lite 25.1, Cyclone V DE10-Nano. The
system clock is 45 MHz, independently reported pixel clock 74.242424 MHz.
No assembly, programming, external I/O or provider qualification.

* Map, Fit and TimeQuest exit 0. Sources, 172 pins, retained ROM/HID and
  DDR margin table pass the independent evidence reviewer.
* 16,877 / 41,910 ALMs, 294 / 553 RAM blocks, 2 / 112 DSP blocks.
* Worst reported setup +0.566 ns, hold +0.076 ns across reported clocks.
  Same-clock system Fmax 49.96 MHz (slow cold), 48.99 MHz (slow hot).
  Fmax is not a substitute for multi-domain timing closure.
* 202 canonical coverage reports independently checked; 26 control cuts,
  four exact CLRN setup-only boundaries, nine bundles. Reset scope passes:
  all 480 system removal pairs retained, minimum +0.982 ns; retained
  local stage setup/hold minimum +0.248 ns.
* Sprite-cache bank 1 max skew still fails in slow corners. Register-to-
  register data routes differ substantially: xs_q[1][51] to
  captured_xs[1][51] 2.492 ns, ys_q[1][131] to captured_ys[1][131]
  0.616 ns (slow cold, observed data delay; skew also includes clock
  arrival and pessimism correction).

| model | required skew (ns) | worst slack (ns) | full report violated rows |
|---|---:|---:|---:|
| slow cold | 3.367 | -0.103 | 37 |
| slow hot | 3.367 | -0.080 | 49 |
| fast cold | 3.367 | +1.445 | 0 |
| fast hot | 3.367 | +1.205 | 0 |

The 18-entry canonical skew summary has two failed entries in each slow
corner. Counts of full-path report rows are not unique nets. The observed
failure is physical routing dispersion; neither functional simulation nor
relabeling exceptions proves the quarter-pixel skew requirement. R8 is
therefore one controlled experiment changing only placement seed 2 to 3,
with bit-exact RTL, SDC, clocks and physical pins. No relaxed requirement.
Every source file is independently bound by reconstructing the complete
R7 manifest after reversing the single seed change and packaging metadata.

After R8, repeat the original four-corner checks. Irrespective of the
result, three unconstrained clocks, 134 input and 368 output paths, 74
ignored vendor HPS constraints, MTBF and the actual HPS provider/boot
path still require independent review. No physical access authorized by
these diagnostic results.
