# Document v4 R2: vendor handoff and BSP generation gate

Status: planning only; no complete fitted handoff or generated BSP is yet
accepted. No programming, boot-media write or physical configuration.

The Cyclone V flow requires the hardware-generated handoff followed by
BSP conversion and U-Boot QTS extraction. The hardware handoff is tied to
HPS pin multiplexing, clocks, bridge configuration and DDR settings; it
must correspond to the actual compiled project. The tool named
`bsp-create-settings` is the documented conversion entry for SoC EDS
20.1. The old separate `bsp-generate-files` workflow is deprecated in
that guide; do not assume Quartus Lite contains the correct SoC EDS tool.

Primary references:

- [Altera SoC EDS 20.1: Cyclone V flow](https://docs.altera.com/r/docs/683187/20.1/altera-soc-fpga-embedded-development-suite-soc-eds-user-guide/cyclone-v-soc-and-arria-v-soc-flow?contentId=GRF6UQ_fihO~IkESJShvqA)
- [Altera SoC EDS 20.1: BSP CLI](https://docs.altera.com/r/docs/683187/20.1/altera-soc-fpga-embedded-development-suite-soc-eds-user-guide/bsp-generator-command-line-interface?contentId=iVLlFzlNeeQK8BSW0ITzqA)
- [Altera SoC EDS 20.1: bsp-create-settings options](https://docs.altera.com/r/docs/683187/20.1/altera-soc-fpga-embedded-development-suite-soc-eds-user-guide/bsp-create-settings?contentId=CxBkB0iYq0lgfSW6eOuZxQ)

## Next after reviewing real Fitter evidence

1. Keep the successful Map/Fit folder and its complete Qsys project and
   reports. Verify exact source and generated Qsys manifests again; no
   generated/configuration file substitutes from an older project.
2. Inventory `hps_isw_handoff` in that fitted directory (including
   the generated HPS entity subdirectory). Check that the actual vendor
   output is present, complete, and tied to the exact project/settings.
3. Check `command -v bsp-create-settings` in the installed Altera SoC
   EDS embedded command shell. If absent, report the missing tool; do
   not execute an unverified download, guess a version or use stale BSP.
4. After the exact HPS handoff and appropriate installed vendor tool are
   independently qualified, generate into a new empty directory outside
   the fitted source tree. The documented CLI form is:

   ```sh
   bsp-create-settings --type spl \
     --preloader-settings-dir "$qualified_handoff" \
     --settings "$new_bsp/settings.bsp" \
     --bsp-dir "$new_bsp"
   ```

   `$qualified_handoff` and `$new_bsp` refer to administrator-selected,
   verified project paths, not placeholders to run blindly. Generation
   only, not compilation of a boot image or programming.
5. Use `Tools/collect_atlas_document_qts_bsp.py --check` first with the
   exact project root and newly generated BSP root, then `--collect` if
   the inventory is complete. Send only the private bounded evidence
   archive for review. Actual pinmux, IOCSR, PLL and full DDR sequencer
   configuration must be checked before invoking the pinned U-Boot
   `qts-filter` conversion or building a boot candidate. Neither a single
   bridge mask nor a successful compilation can replace that evidence.

The actual 25.1std Lite + installed SoC EDS compatibility is **unknown**.
Do not treat the documented 20.1 command alone as qualification of
that newer combination.

## Targeted post-fit timing collection

After successful exact real Fit/STA evidence, `package_atlas_document_v4_timing.py`
can bind a read-only detailed report kit to the returned combined report
and exact fitted project. It includes the source/Qsys and all existing
Fitter report hashes, and emits pre/post integrity evidence. The Tcl
collects unconstrained paths, clock transfers, register inventory,
metastability reports, full system setup/hold paths, global pulse-width
reports and setup/hold/recovery/removal paths to the fitted continuity
marker at all four previously observed PVT corners. It marks failed or
missing exact endpoint discovery explicitly. This does not certify
minimum asynchronous raw-loss pulse duration or an external CDC boundary;
those require independent endpoint and electrical/functional evidence.
The report collector uses the vendor-supported setup/hold/recovery/removal
analysis categories, see [Quartus Standard Timing Analyzer report command](https://docs.altera.com/r/docs/683068/18.1/quartus-prime-standard-edition-user-guide-timing-analyzer/report-timing-command?contentId=qmZPcAvf_M08_YiBmjk6vw).

The Tcl orchestration passed a mock four-corner sequence (35 report
operations) and injected report error; package generation passed an exact
synthetic fitted evidence gate. The actual vendor command execution and
result review are still outstanding. Preserve the fitted project directory.

### Exact fitted R2 handoff preflight

`package_atlas_document_v4_handoff_preflight.py` now creates a private
read-only inventory kit from the independently accepted actual combined
R2 Map/Fit/STA report and exact Map source kit. The same full local
source/Qsys/report-hash verifier is required before and after the
inventory. It checks project-root and nested Qsys `hps_isw_handoff`
locations without selecting ambiguous roots, and packages only bounded
regular generated C/header/XML/bin/Tcl data with a canonical exact
manifest. No symlink, arbitrary directory or vendor script execution;
non-handoff file types are omitted. `command -v` equivalent checks only
whether the BSP tool is discoverable, not whether its version is correct.
Missing handoff is an explicit finding. Five inventory tests cover absent,
present, ambiguous, linked and changed source states; package built
against the actual R2 fit evidence, not executed on the owner's project
yet. Neither the inventory nor a tool presence qualifies BSP or boot.

## 25.1 Standard reference flow update (2027-01-01)

The preceding 20.1 BSP command is historical, not the current default.
The [Altera 25.1 Cyclone V GSRD guide](https://altera-fpga.github.io/rel-25.1/embedded-designs/cyclone-v/sx/soc/gsrd/ug-gsrd-cve-soc/#running-cv-bsp-generator-to-process-handoff-files)
describes a separate Python converter in vendor U-Boot, with Python 2
as the documented interpreter. The guide pins vendor U-Boot commit
`35abb4f1cedc94b17b8771b39b66ff4047fe35d1`, branch `socfpga_v2025.07`.
The [pinned generator source](https://github.com/altera-fpga/u-boot-socfpga/blob/35abb4f1cedc94b17b8771b39b66ff4047fe35d1/arch/arm/mach-socfpga/cv_bsp_generator/cv_bsp_generator.py)
and its `emif.py`, `hps.py`, `iocsr.py` modules require two XML files,
four sequencer C/header files, and exactly one HIOF. Absence of a legacy
`bsp-create-settings` command therefore does not establish that a 25.1
converter cannot be used. The pinned script prints an error for missing
or multiple HIOF files rather than reliably failing by exit status;
independent input and output checks remain mandatory.

The R2 actual postcheck found neither handoff location. The existing Qsys
archive contains pre-generation XML but no final handoff folder; neither
pre-XML nor a reference-board handoff is an acceptable substitute. Actual
R2/R3 flow has run Map/Fit/STA, not Assembler. The [Cyclone V HPS TRM](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/configuring-hps-i/o-scan-chains)
associates generation of HPS IO configuration data with the assembly stage;
whether the exact Atlas16 25.1 Lite project produces all handoff files at
that stage remains to be verified. First preserve the exact fitted evidence
and inventory the original generation directory; after timing acceptance,
a separate Assembler-only build may be considered. It must not program
hardware or write any boot medium.

The bounded handoff collector now preserves `.hiof` files, and
`atlas_cv25_handoff_requirements.py` checks the exact HPS entity inventory
against the six named converter inputs and a single HIOF. This is readiness
for **converter review**, not firmware, BSP, or physical authorization.
Five scenarios cover absent/single/multiple HIOF and absent/misplaced XML;
previous five exact-project read-only inventory tests remain green.

### Exact R3 preliminary-to-final source audit

The received actual Qsys generation archive matches all 133 entries in the
exact delivered R3 nested Map kit. It contains 230 named HPS configuration
rows (including 13 nested peripheral configuration rows), 179 named EMIF
rows, and all four preliminary sequencer source files. This is a verified
**preliminary** baseline, not completed Assembler output. The new
`Tools/atlas_cv25_handoff_xml.py` binds the comparison to those exact input
hashes and five R3 project/source pins. It admits only the original QSF or
the exact previously observed form of the version metadata append applied
to the R3 QSF; other changes require independent review.

For an independently collected final inventory, the checker compares every
named XML setting and attribute, including the bridge masks, clock/PLL,
peripheral pin selection and DDR controller/sequencer settings. Formatting
and attribute order are irrelevant; missing, additional or changed settings
are reported by key, duplicate/malformed XML and external entity/DTD content
are rejected. All four final sequencer C/header files are compared by exact
byte hash against their preliminary counterparts. A difference is a review
finding, not automatically a vendor defect; neither a matching result nor
an available HIOF proves electrical, timing, board or boot safety. HIOF
semantics and actual generated converter results require separate checks.
No vendor-generated source or private report is redistributed.

The 18 test groups use the returned real preliminary source and explicitly
synthetic final inventory, including changed bridge mask, memory PLL,
missing/extra/duplicate settings, changed or absent sequencer source,
wrong project binding, altered source/Qsys/archive, XML declaration refusal,
and formatting invariance. The original inventory tests and actual R2
postcheck fixture still pass. No vendor converter execution or actual
final HPS handoff is claimed.

R4 is placement-only from R2, not the R3 experimental pipeline. The same
preliminary audit now recognizes the exact delivered R4 kit and verifies
identical Qsys/XML/sequencer hashes with R4-specific source pins; a handoff
from an unrelated fitted source remains refused.

### Private pinned converter toolchain preflight

The exact nine Python source files of Altera's GSRD-pinned U-Boot
`cv_bsp_generator` directory at commit
`35abb4f1cedc94b17b8771b39b66ff4047fe35d1` were retrieved from the
[official source tree](https://github.com/altera-fpga/u-boot-socfpga/tree/35abb4f1cedc94b17b8771b39b66ff4047fe35d1/arch/arm/mach-socfpga/cv_bsp_generator)
and independently matched each Git blob SHA-1 and size. SHA-256 pins
and filenames are recorded in `atlas_cv25_converter_preflight_v1.json`.
The Python 2.7.18 interpreter (required by the vendor 25.1 guide) was
obtained as three official Debian bullseye packages, verified against
Debian's published package SHA-256, then extracted into a temporary
workspace without installation. It is an offline conversion toolchain,
not a production dependency; Python 2 is end-of-life.

`Tools/verify_atlas_cv25_converter.py` copies only the nine exact pinned
source files into a new temporary directory and extracts only the exact
three interpreter packages. With a clean environment it invokes
`--version` and `--help` only. Both succeed (`cv_bsp_generator.py 1.0`,
`Python 2.7.18`), no unexpected files are written; modified source, extra
module, linked source and incorrect runtime package all rejected. No
vendor conversion, fake HIOF, real handoff, U-Boot build, FPGA or storage
access was attempted. This means the old missing vendor BSP tool on the
owner's Quartus installation is no longer itself a conversion-environment
blocker. Actual HIOF/structured handoff, output verification and board
qualification are still open. Vendor source and runtime binaries are not
redistributed in the repository.
