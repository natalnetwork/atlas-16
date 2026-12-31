# DOS2ae: eight-bank logical system-top instruction store

The private file-service ROM profile uses bank 5 for file transport and
bank 7 for grant echo. The actual system top previously exposed only the
four-bank loader interface even though the independently verified
instruction store supported eight banks. That would silently truncate
the full 176 KiB image and select the wrong page.

The opt-in `INSTRUCTION_OVERLAY=1, OVERLAY_MAX_PAGES=8` configuration
now passes the page capacity to the actual synchronous instruction
store and propagates the corresponding widths across the logical
system-top interface. Default `OVERLAY_MAX_PAGES=4` retains the exact
existing widths and behavior, including the default non-overlay build.

| Port group | Four pages | Eight pages |
|---|---:|---:|
| Physical loader address, written/verified word count | 16 | 17 |
| Load/published page count | 3 | 4 |
| Selected page | 2 | 3 |
| Data and verified readback | 16 | 16 |
| Common ROM words | 24576 | 24576 |
| Total stored words | 57344 | 90112 |

An invalid capacity is excluded from selector/loader admission.
Only a complete verified image may be published. CPU reset retains a
published image but returns to page zero; board reset invalidates it.
The existing common-vector IRQ and selector restrictions are retained.

## Evidence

Verilator 5.032, actual `Hardware/atlas16_top.sv` and synchronous CPU:
two full stage/readback runs in each configuration, first with a
deliberately wrong last expected word (rejected) and then correct.
Every retired instruction is compared to the exact physical fixture
word. The CPU visits every bank, observes each selector, receives a
real timer IRQ in the final bank and returns to it, retires the highest
physical word, then observes warm and board reset semantics.

Eight banks: 1,114,355 checks, 32,949 retires, 8 selector writes,
one IRQ entry/return. Four banks: 721,063 checks, 32,885 retires,
4 selector writes, one IRQ entry/return. The original four-page top
test passes 624,548 checks, including invalid high vectors, and invalid
selector fixture passes 45 checks. Isolated eight-page store:
1,990,788 checks, isolated CPU: 270,568 checks. Existing CRC selector
collision matrix: 12 cases, 16 checks each. Two compiling top-level
mutations were rejected: truncating the loader address failed at word
65,536, and instantiating the four-page store rejected the eight-page BEGIN.

This is not a board fit, physical loader/Qsys mapping, authenticated
ROM digest, native file-service routing, or SD/USB acceptance. The
existing physical four-bank/default profiles are unchanged. The next
step is the fixed-ROM candidate's protected file MMIO top-level routing,
then trusted HPS boot/lease/mount integration.
