# R8 exact assembly and generated HPS handoff (offline only)

The accepted internal 45-MHz R8-Seed3 timing scope was followed by
Assembler in a separate byte-identical copy of the real Fit database.
Map/Fit/STA and the original project were not modified. The source
manifest covered 250 entries; 271 source/Fit bindings matched before
and after; the local copy inventory reported 915 original files and
605 DB files. The updated Flow report was kept separate.

Quartus 25.1 Assembler exit 0, one warning **11713**: HPS
configuration has changed, update the Preloader. Conversion exit 0,
zero warnings, using the actual assembled SOF. The two artifacts are
private, **not qualified for programming**:

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| SOF | 7,411,067 | d01d763ab1c2f5097473839172afb31e76d4a8e00b94c5c3ff8f4a367db39246 |
| RBF | 7,007,204 | dc9f3afe2dfcb1fe830311699734a0709f2b771b807b604830dabadbc234754f |
| HIOF | 2,699 | 0b279dfea6d6dd17a72e9d33ff83bfb1be44da4df88565a7135ba851c1245e33 |

Assembler created exactly 15 real HPS handoff files, including the
single HIOF, two XML and four converter-required sequencer sources.
The independent assembly reviewer checked all 308 payload hashes,
accepted timing/source identity, Assembler and CPF reports, and
the actual 230 HPS / 179 EMIF named rows. Both final XML files
and four final sequencer sources equal the exact preliminary Qsys
bytes. Five changed evidence inputs were rejected. This does not
prove scan-chain electrical behavior or physical boot.

## Actual CV25 conversion

The previously hash-pinned Altera CV25 converter and Python 2.7
runtime were used offline, on seven exact final inputs only. It
succeeded twice and produced byte-identical four QTS headers
(DDR, PLL, pinmux, IOCSR). The original sources and inputs remained
unchanged. No generated vendor binary/source is committed.

Compared to the old isolated U-Boot candidate, 70 DDR controller
defines, all 68 PLL defines, 36 AC sequencer and 127 instruction
sequencer words are identical; the non-controller sequencer
signature differs (0x555504a0 -> 0x555504fb), and the new header
adds AFI_CLK_FREQ 401. The generated F2SDRAM declaration is 0x1ff,
not a live enable. Pinmux has five changed entries; IOCSR four
scan chains have 1, 12, 7, 29 changes respectively. Scan lengths
and array geometries match. The new QTS was used instead of the
old board reference; only the legacy C macro spelling
CFG_HPS_ -> CONFIG_HPS_ was changed on the corresponding define
lines. Every other byte including all generated values is retained.

## Linked isolation-only ARM candidate

Two clean ARM EABI5 soft-float builds with the exact normalized
R8 QTS and the existing assertion-only SPL/U-Boot policy linked
successfully. The first combined artifact is 458,373 bytes
(SHA-256 627a133e77d45bdecee8c5d0c3c97f2e2acbbbaebc47f5b21bdabec817fd942a).
The second is 458,381 bytes; path-dependent build differences
mean this is not a bit-identical artifact claim. Both have the
same resolved config digest and verified compiled reset and
SDRAM isolation operations; the only main loop calls are puts and
hang. All 14 FPGA-to-SDRAM ports remain reset by policy, with
declared nine-port mask 0x1ff and no automatic release. These are
compiled/source observations, not measured cold-boot state. No
alternate FPGA/raw-memory/CLI boot path was enabled. The current
candidate deliberately never starts Linux or loads an FPGA image.

Reproduce using the private exact fit, coverage and assembly
archives, pinned converter and runtime; inputs already qualified
by the read-only reviewer:

```sh
python Tools/atlas_document45_r8_assembly.py kit.zip fit.tar.gz coverage.tar.gz coverage-kit.zip assembly.tar.gz
python Tools/atlas_document45_r8_qts.py kit.zip fit.tar.gz coverage.tar.gz coverage-kit.zip assembly.tar.gz converter-dir python27-deb-dir new-qts
python Tools/build_atlas_document45_r8_isolation.py pinned-uboot.tar.gz new-qts new-build arm-toolroot host-toolroot
```

Next: independently pin the exact tiny isolated Linux kernel and
disabled-provider DTB into a separate read-only boot path, qualify
physical cold reset and boot on a separately selected test medium,
then qualify actual HPS provider and RBF access. No boot or device
operation occurred, and none is authorized by this evidence.
