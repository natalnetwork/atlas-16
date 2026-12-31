# Atlas16 document QTS/BSP evidence collector

**Goal:** Obtain the missing generated HPS handoff and BSP inputs without
accessing an attached board, running vendor Tcl or publishing private files.

**Approach:** User selects their actual generated Quartus project and BSP
roots; a read-only bounded check lists exact requested input names. Only
complete evidence matching the document AFSM v4 source pins may be packaged.
Private archive canonical members include Qsys, SOPC metadata, v4 top, QPF/QSF,
settings.bsp, five generated BSP files and four HPS sequencer sources. Review
will statically validate inventory and exact digests; it does not treat the
archive as a boot authorization or infer generated QTS values. No symlink,
paths outside selected roots, programming image or source execution.

- [x] Define fixture and negative tests; verify missing feature.
- [x] Implement collector/check and archive validator, exact source pins.
- [x] Test actual prior incomplete generation as missing evidence, reject
  fixtures for wrong source, bad files, symlinks, duplicate/extra archive
  entries, altered hashes, oversized files and missing generated settings.
- [x] Build portable private check kit; document limitations and the actual
  user-facing command. Do not claim generated BSP/board proof.
