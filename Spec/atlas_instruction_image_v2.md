# ATLAS-IR2: explicit offline eight-page instruction image and linker

ROMBANK9b is the offline companion to the isolated eight-page RTL in
`Spec/atlas_instruction_overlay_v2_core.md`. It does not change any
existing IR1 consumer, boot image, physical top, Qsys or guest ABI.

## Canonical format

The caller explicitly chooses profile 4 (default, ATLAS-IR1 version 1)
or profile 8 (ATLAS-IR2 version 2). The manifest cannot self-select
the profile. Even for a one-page image with identical payload and
SHA-256, the different manifest is not accepted by the other profile.
IR1's byte layout, metadata and file output are unchanged.

Each input is a nonempty little-endian 16-bit word sequence. The base
occupies exactly 32768 words after zero padding, including common
24576 words and overlay page 0. Extra pages, in supplied order, occupy
8192 words each after zero padding. Page indices are zero-based, so
extra-page metadata begins at 1. Total = 24576 + 8192 × count, where
IR2 permits 1–8 and IR1 permits 1–4 pages. A source may be shorter
than its segment but the source length and source hash are recorded.
Padding is data, not a trap-instruction guarantee.

| IR2 layout | Word address inclusive |
|---|---|
| Common | 0x00000–0x05FFF |
| Page 0 | 0x06000–0x07FFF |
| Page 1 | 0x08000–0x09FFF |
| Page 2 | 0x0A000–0x0BFFF |
| Page 3 | 0x0C000–0x0DFFF |
| Page 4 | 0x0E000–0x0FFFF |
| Page 5 | 0x10000–0x11FFF |
| Page 6 | 0x12000–0x13FFF |
| Page 7 | 0x14000–0x15FFF |

The maximum physical byte length is 180224 (176 KiB). Exactly five
pages already have a terminal word count of 0x10000; hence the
loader count, as well as the maximum physical address, needs 17 bits.
The CPU's instruction address remains 15 bits. For IR2 the existing
fields are unchanged except format/version, and these fields are added:

| Field | Exact JSON value |
|---|---:|
| format | ATLAS-IR2 |
| version | 2 |
| max_pages | 8 |
| capacity_words | 90112 |
| physical_address_bits | 17 |
| page_count_bits | 4 |
| selector_bits | 3 |

The validator reconstructs source ranges and exactly zero-padded
payload and checks source, common, padded-page and whole-image
SHA-256 values plus the exact canonical metadata. Boolean or
out-of-range count/length/index values and unknown fields are
rejected. Python's optional external digest check validates
integrity against a caller-supplied pin, but is not a signature.
The CLI requires every source digest, reads only bounded regular
files without following the final symlink and creates a new,
exclusive output directory. Digest pins must come from an
independent trustworthy source for authenticity. An IR2 manifest
remains marked physical_access_allowed=false.

Example (offline only; placeholders for already externally pinned hashes):

```sh
python Tools/atlas_instruction_image.py base.rom16le new-ir2 \
  --profile 8 --base-sha256 BASE_DIGEST \
  --page page1.rom16le --page-sha256 PAGE1_DIGEST
```

All additional --page and --page-sha256 pairs must correspond in
order. A two-page image built with profile 8 still requires an
IR2-aware consumer, even though its bytes fit in IR1.

## Segmented linking

`link(..., profile=8)` supports 1–8 distinct page source segments.
The logical entry address remains 0x6000 for each page. The common
segment holds explicit checked far-transfer gates; the linker
rejects unknown symbols, cross-page near branches, duplicate
global labels, non-symbolic segment fallthrough and capacity
overflow. Generated gates write the full page literal, read
selector back, compare with the requested page, and branch to
the common failure entry on mismatch before transferring.
The optional existing non-reentrant foreground D-preserving
scratch protocol remains unchanged (the prior failure contract
does not promise scratch cleanup). No arbitrary RAM code, stack
or privilege guarantee. No canonical fixture selector allocation.

The exact linked test image starts with D=12345, transfers to
page 7 and visits 6 down through 0. In each page the real CPU
stores incoming D and its own distinct marker, demonstrating
data and page identity preserved by the common gates. In the
test-only 7-page prefix publication the initial page-7 selector
fails; there is no overlay retirement. This intentionally tests
the hardware/linker failure path, not acceptance by an IR2 host
loader (none exists yet).

## Reproducible verification

```sh
python Tools/test_atlas_instruction_overlay_image2.py
python Tools/test_atlas_instruction_linker2.py
python Tools/test_atlas_instruction_ir2_mutations.py
python Tools/test_atlas_instruction_overlay_image.py
python Tools/test_atlas_instruction_linker.py
python Tools/test_atlas_instruction_overlay8.py
```

216 image checks / 280 rejected cases, including eight actual legacy
host-entry rejections before any attempted transport access,
four independently pinned pre-IR2 image+manifest digest pairs.
87 linker checks / 22 rejections, exact IR1 image, manifest and
label digests. Actual synchronous Hack CPU + eight-bank RTL:
516801 checks, 211 retirements and 16 distinct guest RAM stores,
all eight pages, high-page absence trapped, D preserved and
scratch cleared on success. Six compiling mutants rejected:
manifest self-selection, address-width downgrade, source pin
omission, ignored canonical padding, masked far page and removed
failure branch. Prior IR1 pack/link and wide direct tests pass.
No physical access, DDR, M10K fit or hardware programming claim.

Next: explicitly distinct wide typed loader capability and host
protocol (17-bit address/count, 4-bit pages), readback/digest
ownership, full top integration, then Quartus fit and actual board
test. Existing ATO1/ATB1 and Qsys paths are not widened by this tool.
