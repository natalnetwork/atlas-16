# DOS2av: actual vendor-generated AFSM topology, analysis-only next step

The owner ran Qsys (Quartus 25.1) on the previously delivered canonical
source-only profile. The returned generation succeeded: 45 modules,
113 reported generated files. The archive was inspected and extracted
as data, not executed. The canonical source comparison passed.

The first strict review stopped at a clock/reset mismatch. The generated
top has a single combined reset controller for the overlay, both file
windows and admin mailbox. All are connected to the same synchronized
reset net. The generated shared fabric exposes only the overlay-named
reset port. Inspection of the actual fabric verified each named translator,
slave agent, response FIFO and data FIFO connects to that exact shared
clock and reset. The original reviewer had required separate port names;
the new checker allows the shared serialization only with this independent
child-HDL proof, preserving the original dedicated-port check.

The actual QIP includes a CMSIS SVD, pin-planner PPF, six named vendor
DDR Tcl files, HPS_LOCATION and partition assignments. The inventory
accepts those narrow lexical forms and hashes referenced files, without
executing Tcl or certifying their contents or electrical correctness.
All remaining constraints and true generated fabric semantics are
still independent verification requirements.

**Verified:** 136 generated Qsys top ports, 36 AXI signals, 256-bit
native DDR interface, 119 canonical QIP file references, all eight
custom RTL sources byte-identical. Relative (lightweight aperture) windows:

| Window | Relative offset | Span |
|---|---:|---:|
| AFSB | 0x40400 | 1024 B |
| AFGE | 0x40800 | 128 B |
| AFSM | 0x40880 | 128 B |

These relative offsets are not a physical MMIO mapping or authorization.
18 synthetic shared-reset and eight vendor grammar defects, plus nine
mutations of an isolated actual generated tree were rejected. Existing
14/21/15 negative-case suites passed. No vendor generated content is
published.

The separate analysis-only kit generator inventories the exact locally
generated sources, preserves all original board port/pin bindings, and
elaborates 72 Atlas source files against a stub made from the actual
136-port declaration; the generated mailbox implementation participates
as the actual separately reviewed QIP dependency. This tests source
closure, not vendor logic. The actual board pin reference checker passed
52 3.3-V FPGA pins and 120 reference hard HPS pins; the existing QSF still
contains its unchanged 304 HPS electrical assignments. No pin changes.

The private ZIP contains only project sources and hash lists, not the
owner's vendor-generated code. It copies 133 verified Qsys inputs from the
owner's existing generated directory and invokes **quartus_map only**.
No fit, bitstream, programming, actual memory/device access, or HPS driver.
First synthesis isolates the file/ROM/HPS design without 720p/audio PLLs.
Fake map exit 0 and 7 produced exact evidence; missing, altered and
symlink source blocked before invocation. The physical board is not
required for this analysis. Actual map evidence is pending.

Reproduce with the private generated source tree, never generated fixtures:
`python Tools/review_full_file_qsys.py --admin PATH`;
`python Tools/test_review_admin_actual_qsys.py PATH`;
`python Tools/package_atlas_file_admin_map.py PATH OUTPUT.zip --iverilog-root TOOL`;
`python Tools/test_atlas_file_admin_map_kit.py OUTPUT.zip PATH`.
