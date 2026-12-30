# ROM8 isolated instruction store (M10-ROMBANK9a)

## Scope and compatibility

The already approved capacity extension is implemented as an opt-in
`MAX_PAGES=8` elaboration of `Hardware/atlas_instruction_overlay.sv`.
The default remains `MAX_PAGES=4`: same external widths, same semantics,
same existing four-page images. The supported profiles are 4 and 8 only.
The CPU and existing top-level instance are unchanged; this change does
not allocate new MMIO registers or alter ATLAS-IR1, the linker, host
transport, or any delivered ROM image.

| Quantity | Four pages (default) | Eight pages (opt-in) |
|---|---:|---:|
| Common words | 24576 | 24576 |
| Words per overlay | 8192 | 8192 |
| Total physical words | 57344 | 90112 |
| Physical bytes | 114688 (112 KiB) | 180224 (176 KiB) |
| Physical bits | 917504 | 1441792 |
| Last valid physical address | 0xDFFF | 0x15FFF |
| Exact final count | 0xE000 | 0x16000 |
| Address and loader count width | 16 | 17 |
| Page count width | 3 | 4 |
| Selected page width | 2 | 3 |
| CPU PC width / instruction width | 15 / 16 | 15 / 16 |

Common code at logical PC 0x0000–0x5FFF maps directly; the
logical window 0x6000–0x7FFF maps to PC + 8192 × selected page.
All eight page indices are legal only when all eight pages have
been published. The 16-bit guest selector write is compared in full
against the profile and actual published count **before** extracting
its bank bits. IRQs still exclusively enter common ROM; a selector
write in IRQ context or from an overlay is rejected. Classic always
selects page 0. CPU reset selects page zero without revoking a
verified image. Board reset revokes the image. A physical offset
is not a new CPU-visible address.

## Loader and acceptance

The sequential loader requires exact full write and full synchronous
readback, under trusted hold, before publication. Counters and physical
addresses include the 17th bit; 0x10000 cannot alias 0x00000 and
0x16000 is a count, never an address. One-past-end writes, an aliased
next address, a mismatch even at 0x15FFF, and early commit/release
invalidate an in-progress image. Unauthorized live writes leave
the already published image intact. The same synchronous memory
read port is used for fetch and verify; no untrusted guest writes
to executable memory.

Reproduce with:
```sh
python Tools/test_atlas_instruction_overlay8.py
python Tools/test_atlas_instruction_overlay8_mutations.py
python Tools/test_atlas_instruction_overlay.py
python Tools/test_atlas_instruction_overlay_inference.py
python Tools/test_atlas_instruction_overlay_image.py
python Tools/test_atlas_instruction_linker.py
```

The independent 8-page test checks 1,990,788 RTL conditions including
high-address readback, every legal page count and all page boundaries. The actual synchronous
Hack CPU fixture checks 270,568 conditions, 105 retirements and a
precise IRQ entry/return in page 7; a five-clock stall does not commit
the page selector, and PC wraps at 0x7FFF without wrapping the bank.
Seven deliberately corrupted, successfully elaborated variants are
rejected: truncated page count, write/verify counter wrap, write/fetch
address alias, selector alias and early commit. The existing default
4-page CPU test still passes 762,205 checks, 143 retirements, 13 RAM
stores and two IRQ entries/returns; prior image and linker tests pass.

Yosys 0.52 generic memory inference reports a single 57344×16 or
90112×16 memory, each with a clocked read and clocked write port;
all listed port widths are independently checked. The extra 524288
bits are arithmetic capacity, not a Cyclone V M10K placement or timing
result. Quartus resource utilization/Fitter, wide loader binding,
manifest version, linker, HPS transport, whole-system integration
and physical M10 remain open. No SDK or FPGA programming file is changed.
