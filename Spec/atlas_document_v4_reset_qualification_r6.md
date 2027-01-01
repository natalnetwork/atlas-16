# Document v4 R4 targeted timing, R5 placement and R6 reset qualification

Actual R4 seed 2 targeted report integrity passed, all 35 operations
complete. Four PVT corners evaluated. Slow/hot `sys_clk` worst setup
−0.488 ns and 14 of 80 inspected paths negative; slow/cold worst +0.066
ns, both fast corners positive, all inspected hold nonnegative. 18
continuity-guard registers and one marker detected; all 16 marker
setup/hold/recovery/removal report groups nonnegative. Raw asynchronous
pulse width is not yet physically qualified. Exact actual summary:
`atlas_document_v4_timing_observed_r4.json`.

The worst path is from overlay `written_words[12]` through the loader
phase / exact image and CPU reset qualification, management access, the
native file grant and live witness, and the witness-window poison/response
logic to the HPS file ADW Avalon read translator `av_readdata_pre[26]`.
Reported data delay 19.797 ns and skew −0.521 ns; 4 negative endpoints
in this family. The other 10 negative endpoints derive from the extended
mailbox saved address through the protected service to sector RAM data
or native document pending ID; worst −0.075 ns in that family. The
actual fail-closed authorization and revocation path must not be hidden
with a timing exception or a speculative authorization register. Given
the small aggregate violation (TNS −1.808 ns), R5 changes only the seed
from 2 to 3, preserving the exact R4 RTL, pins, Qsys, SDC and clocks.
Actual R5 vendor evidence is required.

## Independent reset-distribution finding

The R4 unconstrained report contains 22,361 input and 327 output paths
in each setup and hold analysis. The strict parser verifies both complete
path tables and summary counts, refuses duplicate/missing records, and
identifies 22,232 paths from raw `KEY[0]` (99.42%). Three clocks remain
unconstrained: HPS I2C0/1 SCLK and HPS USB CLKOUT. 35 input and 39 output
ports; none of these are waived by the present work. The exact counts are
in `atlas_document_v4_ucp_observed_r4.json`. This new document-board shell
retained eleven raw KEY references, despite the previously qualified
three-stage board reset module already being included in its source set.

R6 is a distinct board-only experiment from the selected exact R4/R5
fit: `prepare_file_document_qualified_reset_board.py` instantiates existing
`atlas_board_key_reset` once and replaces every downstream raw key use
by its qualified output. The only raw reference is the asynchronous
preset input of the existing three-stage chain. Assertion is immediate
in RTL (no clock edge needed); release after the third clean CLOCK_50
edge; a bounce restarts the full release delay. Qsys reset, PLL/input
qualifiers, CPU key with client hold and the continuity external-loss
signal all retain their previous other terms. Continuity external loss
is asserted through asynchronous preset/Q output, so a held or sampled
reset never acts as proof of continuing authority; a pulse is stretched
through the release chain and sticky loss remains irreversible until FPGA
reconfiguration. Minimum physical pulse width, recovery/removal, actual
routing, reset chain recognition and external board reset still require
vendor and hardware evidence. No global false paths, changes to clock,
SDC, pins, Qsys or other RTL. Existing legacy render remains unchanged for
reproduction of R1-R5.

Tests: exact top-level port signature, five unsafe bypass/rewire defects
refused; standalone reset qualifier 172 tests, continuity guard 31 tests,
combined qualifier/sticky-loss 99 tests including 19 sub-clock pulses and
no rearm. Exact R4-sourced R6 package test verifies all 133 Qsys source
hashes, actual generated interface declaration stub elaboration, source
delta whitelist and unchanged QSF/SDC/pins/seed. Actual R5 seed 3 reduced the most negative setup slack to −0.279 ns,
but added a second failing corner (−0.201 ns) and increased aggregate
negative TNS magnitude to 8.159 ns from R4’s 1.808 ns. R4 is therefore
selected as the more localized baseline; R6 retains R4 seed 2 and has
been prepared from the exact R4 fit/detail and Qsys evidence. R6 vendor
results remain pending. No
assembler, programmer, storage or physical access authorized.

Actual R6 successful structural fit and detail review: raw KEY0 reaches
exactly three qualifier hold bits, and no other unconstrained register
destinations. Total input paths 132 (−99.41% from R4), output paths 328.
The 80 reported slow-hot setup paths all originate in
`atlas_file_transport:req_lease` and terminate at the sector transport
(75 sector control/seen endpoints, 5 RAM data endpoints). Example
worst path: 19.655 ns data delay, −0.232 ns slack, through exact
mover bound comparison → cancel → grant echo → CRC/read mux → CPU ALU
→ sector RAM data. Cold setup +0.117 ns, all reported holds and
continuity marker groups nonnegative. Hot pulse report zero violations
but raw asynchronous loss minimum width remains unqualified. MTBF
not calculated (no specified synchronizers); raw reset qualifier is
recognized as a candidate, not qualified by MTBF. Remaining three HPS
unconstrained clocks and 35 input/39 output ports not waived.

R7 tests one placement-only variable: R6 seed 2 to 3, 4 compiler cores
unchanged per explicit user preference. No RTL, pin, Qsys or constraints
change; actual R6 detailed evidence and QSF lineage verified. If this
does not close timing, analyze the long same-cycle authority/readback
path with a cycle-accurate deny-on-loss invariant before changing logic.
