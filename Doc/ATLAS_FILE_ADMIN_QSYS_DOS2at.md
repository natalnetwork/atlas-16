# DOS2at — Full ATB2 clock crossing and Qsys generation evidence

The actual pinned full system test now completes the complete ROM
transfer through the actual overlay host/device CDC (unrelated HPS
and SYSTEM simulation clocks), with the actual AFSM conduit and
board authority. 90,112 words were written and 90,112 reread;
180,228 typed operations, 4,522,778 checks, 128 actual guest
retirements after the held readback/trust/RUN transition.
The original separate device-side tests with correct and inconsistent
images remain unchanged. No physical board or vendor Qsys simulation
is claimed; both master streams are logical testbench stimuli.

A new generated inventory reviewer extends the original file-window
reviewer without dropping the existing AFSB, AFGE, ATB and DDR checks.
The AFSM candidate must have the exact 128-byte relative LW mapping,
only the expected HPS/ARM mirror map, no overlap, width and direction
contract, no alternate Avalon master, device reset export, actual
named interconnect connections and correct reset/clock topology.
The QIP is parsed as data only, and the original source inventory is
independently regenerated. Eight canonical custom RTL sources must
match the generated submodule copies. Unknown references, aliases,
extra/missing components or unsupported serialization fail closed.
Even a successful review is a structural/inventory result, not a
proof of electrical timing, full vendor interconnect semantics,
protected root permission, physical hardware or media durability.

Reproducible **source-only** archive:
`python Tools/package_atlas_file_admin_qsys.py Atlas16-AFSM-Qsys.zip`.

On the user's Quartus 25.1 Linux machine, unzip in a fresh directory
and run only `bash generate.sh`. This calls the existing Platform
Designer HDL generator and collects the source and produced files
into `Atlas16-AFSM-Qsys-Evidence.tar.gz` even upon a generator error.
No USB Blaster, DE10-Nano, SD card, fit, programming, root privilege
or MMIO is required. Upload the archive for independent review.
The script refuses a prior generation, checks the source hashes,
does not follow symlinks, and never invokes the Quartus fitter or
programmer. The archive is intentionally not a board release.

On a trusted extracted source root from that archive, a developer
can run `python Tools/review_full_file_qsys.py --admin path/to/source`.
This evaluates no Tcl. Quartus-generated source is still untrusted
data and must not be used to program hardware solely because the
review passes.

Evidence: full synthetic AFSM inventory 14 independent defects
rejected; prior independent file review 15 and full prior inventory
21 defects rejected. Source-only archive verified deterministic,
synthetic success and failure collection, hash drift and overwrite
denied. Actual vendor generation remains outstanding. The earlier
attempt to simulate all ATB transactions was stopped at a 240-second
host timeout; the longer run completed in about 298 seconds using
Verilator 5.032.
