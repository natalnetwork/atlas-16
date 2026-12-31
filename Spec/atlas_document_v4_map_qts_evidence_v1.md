# AFSM v4 analysis and missing generated QTS/BSP evidence

The earlier actual R8 Map/Fit/STA/CDC applies to its exact earlier
source, not to the opt-in v4 document shell. The previously returned
v2 document Qsys generation is compatible because the Qsys description,
all eight own IP modules and generated interface declarations are
unchanged. The v4 shell is distinct, and its actual vendor Map and
Fit remain untested.

## Exact analysis-only kit

`Tools/package_atlas_document_v4_map.py` prepares a private source-only
Quartus project. The exact owner-provided generation inventory is
reviewed first; 144 generated Qsys ports are matched to the v4 shell,
all base hard-I/O bindings and the board pin signature remain identical.
The kit contains 79 RTL files; 133 generated/reference files are pinned
by SHA-256 but are not included. The previous QMR2 generation-only
digest is unchanged. The historical default and native-AV project
source inventories are explicitly kept byte-identical: seven newer
document/reset modules are now opt-in to the v4 kit. The v4 kit adds
no new pin, electrical assignment, timing exception or physical grant;
it uses the existing 52 FPGA pin and 304 hard-HPS electrical-assignment
references, video-first, no audio PLL.

The private ZIP contains `synth.sh`. With the original owner-provided
Qsys directory **or original evidence .tar.gz**, the script copies
only manifest-pinned paths, verifies SHA-256 and runs Quartus
Analysis & Synthesis. It does not execute uploaded Tcl or shell files,
does not invoke Fitter/TimeQuest, assembler, programmer or access the
FPGA. Results are collected into one fixed archive:

```text
Atlas16-Document-v4-Map/Atlas16-Document-v4-Map-Evidence.tar.gz
```

Source and Qsys checks are repeated after Map; the evidence reader
does not admit changed sources, incomplete reporting, contradictory
exit/log/summary status or other top/revision/family/version. Any
resource figures are Map estimates only. Optional sequencer source
files, if emitted by the tool, are documented but not a full BSP.

## Missing BSP inputs

The pinned upstream U-Boot qts-filter takes the following real
generated files from the exact Quartus project and BSP. Prior
generation-only evidence still lacks twelve required project/BSP
items (QPF, QSF, six BSP members and four sequencer sources):

| Location | Required files |
| --- | --- |
| BSP | settings.bsp |
| BSP/generated | iocsr_config_cyclone5.h and .c, pinmux_config_cyclone5.c, pll_config.h |
| BSP/generated/sdram | sdram_config.h |
| project/hps_isw_handoff/one generated HPS folder | sequencer_auto.h, sequencer_defines.h, sequencer_auto_ac_init.c, sequencer_auto_inst_init.c |

The read-only collector `collect_atlas_document_qts_bsp.py` takes
explicit project/BSP directories and exact basenames:

```bash
python3 collect_atlas_document_qts_bsp.py --check \
  --project /path/to/Atlas16-Document-v4-Map \
  --bsp /path/to/actual/generated/bsp \
  --project-name atlas_document_v4_map --revision atlas_document_v4_map
```

If complete, use `--collect` instead of `--check`, from a separate
directory, to create `Atlas16-Document-QTS-BSP-Evidence.zip`.
It rejects symbolic links, unknown/extra archive entries, path traversal,
wrong Qsys and v4 shell, duplicate/ambiguous layouts, oversized or missing
files, changed hashes and false authority metadata. Only exact selected
generated inputs are copied. The archive is private: settings.bsp and
generator metadata may expose local paths and are never published.
The collector only admits a bounded complete inventory; it does not
claim generated register, PLL, pinmux, SDRAM or sequencer semantics
are correct. Do not construct missing QTS headers by filling values
from the older MiSTer BSP or the single 0x1FF F2SDRAM mask.

## Verification so far

23 invalid collector/archive variants, 10 invalid Qsys-copy inputs,
11 malformed Map evidence variants rejected. Actual owner archive
is accepted as the exact selected generation input, not a complete
BSP. Structural Icarus elaboration uses a declaration stub derived
from the actual generated 144-port Qsys top; it is not vendor
functional simulation or timing. Exact source-only ZIP entry tested
on mock Map success, failure and after-source-drift; every run
produces the expected result archive or refuses overwrite. No vendor
Map has actually been run for v4.
