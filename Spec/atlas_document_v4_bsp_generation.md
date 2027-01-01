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
