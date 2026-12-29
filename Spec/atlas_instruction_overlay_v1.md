# M10-ROMBANK1 candidate: banked read-only instruction store

## Rationale and limits

SDK 0.11 has 32728 of the 32768 Hack instruction words in use. Data
banking does not enlarge the instruction address space: Hack has a
15-bit PC and A-literals, and its instruction bus is distinct from RAM.
Local code sharing still helps but cannot supply thousands of words
without removing features. Changing PC/A width or the ISA would break
the educational Classic contract. Executing arbitrary data RAM would
change the Harvard model and expand the executable attack surface.
This opt-in experiment retains all classic instructions and the
32K logical address space, adds a fixed common region and four
read-only upper pages. It is not a change to the shipped SDK0.11,
the canonical MMIO map, or the physical loader/board yet.

## Address mapping

| CPU instruction PC | physical word address |
|---|---|
| 0x0000–0x5FFF | PC (24576 fixed words) |
| 0x6000–0x7FFF, Classic or page 0 | PC |
| 0x6000–0x7FFF, Plus page 1 | PC + 8192 |
| 0x6000–0x7FFF, Plus page 2 | PC + 16384 |
| 0x6000–0x7FFF, Plus page 3 | PC + 24576 |

One common region + four pages = 57344 words = 114688 bytes,
49152 bytes above the original capacity. A 16-bit physical instruction
offset is internal to the store. A 15-bit CPU PC, register A and
data-bus addresses remain unchanged. The physical storage bit count
is 917504; extra 393216 bits are a theoretical bit cost, not a Cyclone V
fit or M10K allocation guarantee. The Classic bank0 image is byte-for-byte
the full 32768-word baseline including its upper window.

## Change/IRQ semantics

A relative selector interface (no assigned MMIO address in this milestone)
is a retirement-qualified 16-bit write from common code (PC below
0x6000), Plus only, not inside a precise IRQ context. Values 0..(published
page count - 1) are legal. An out-of-range value, upper-window write,
or IRQ-context write is ignored and sets a diagnostic fault; Classic
reads zero, ignores writes and always selects page 0. A reset of the CPU
or trusted host hold selects page 0 while preserving a previously
published image. Board reset revokes the image. No runtime rewriting
from the guest. The caller must route selections through common code;
switching from inside an overlay would change the next instruction
stream unexpectedly. A common trampoline owns future call/return ABI.

Actual synchronous Hack CPU has FETCH/EXECUTE. On a committed
selection the new page is available at the following FETCH edge.
The retire-qualified write cannot be repeated during a stall. IRQ
vectors are allowed only in common ROM when Plus is enabled; invalid
vectors are not forwarded and set a fault. A simultaneous bank write and
IRQ acceptance commits the new page and the normal post-retirement PC,
then runs fixed common ISR code. IRQ context cannot change the selector;
return thus restores A/D/PC with the same page. This preserves current
CPU IRQ semantics without a wider PC or modifying the CPU. ISR bank
switching / nested interrupts are intentionally excluded.

## Trusted offline loader interface (relative logical signals only)

Host hold is an external trusted gate; the module exports cpu_blocked,
which must hold CPU in reset while the host holds it or no verified image
has been published. No service is exposed to the guest. A transaction
starts under hold with 1..4 pages, invalidating the old image. Commands
are one-hot begin/write/check/commit/abort. Writes must occur in increasing
physical-address order beginning at zero; the exact length is
24576 + 8192 * page_count. Every written word must be read back and
compared in the same increasing order before commit. The synchronous
check command captures the read address and expected data; verification
is pending for one edge, during which no other command is legal. The
read port is multiplexed with CPU fetch while CPU is blocked; no extra
memory access port is required. Commit only after exact write and verify
counts, no pending check, and host hold. Abort, malformed command,
mismatching data, early commit or early release while active revokes the
whole candidate and blocks execution. A fresh begin may restart after
a failure. Commands outside host hold do not modify an already
published image or memory, set a loader diagnostic fault. Outside
hold there must never be host memory writes. No SHA/authentication
claim: the caller still needs to authenticate and pin the image; this
mechanism tests full readback integrity and publication ordering.

Scope: isolated RTL + production Hack CPU co-simulation and offline
image format/test. No board addresses, Qsys/PLL/loader changes, actual
DDR, HPS MMIO, timing fit, program linkage, or claim of more supported
guest code until integrated separately. Default legacy ROM unchanged.

## Offline linker and exact SDK0.11 partition proof (M10-ROMBANK2)

The image builder accepts LE word files, explicitly zero-pads short
regions, records source, common, page and whole-image SHA256 values,
and independently reconstructs canonical bytes. The external expected
digest is mandatory for each source file in the CLI; the manifest is
not a signature. Output is a new regular offline directory. The
segmented assembler forbids implicit variables and unresolved or
cross-page *near* symbolic references. Each explicit far gate is
common code which selects and reads back the intended page before
jumping; a missing page goes to the common failure label. Numeric
or indirect jumps are trusted assembly, not validated arbitrary code.

The optional D-preserving gate reserves a private non-reentrant
scratch word, restores D, clears scratch, and overwrites A with the
actual target just like the original static branch. It cannot be
invoked by an ISR. Its actual CPU test covered a three-page path plus
a deliberately incomplete one-page image which failed before entering
the overlay. The optional selector fixture address 0x64A0 is not a
canonical guest ABI; it remains a relative isolated test convention.

The exact delivered SDK0.11 source reproduces all 32728 baseline
words. Partition boundaries are before SHELL_BASIC_USAGE and
SETUP_LOAD. Common retains 24009 original words; 23 gates and
two defensive terminal words bring it to 24379. Editor/seed/setup
services occupy page0 (4876 words); native BASIC and its verified
shell stream occupy page1 (3847 words). The 43 common-to-page and
cross-page direct branch references are rewritten. Other symbolic
addresses remain checked; fixed common addresses are unchanged.
There are 197 common words and 7661 words free across the two
currently used pages, plus two 8192-word pages available in the
four-page isolated design. RAM9998 is candidate foreground gate
scratch, checked for direct old source references and guarded by
the functional model against unexpected reads/writes. No allocation
is made in the canonical map; dynamic address safety still needs
full-image/top review. This banked image is a **separate opt-in**
candidate, not a byte-compatible Classic boot image; the original
flat ROM and actual delivered SDK0.11 remain unchanged.

On the exact linked functional guest the existing BASIC, ATX2/3,
editor, Writer, file copy and print workflows passed. Actual
synchronous Hack CPU + banked RTL ran 340 native BASIC fixtures
from the exact linked image with a test-only reset/return trampoline:
12729894 clocks, 6364947 retires, 1381219 guarded reads, 634609
writes, 7049 index words and 122880 verified loader checks. The
test-only model checks every gate scratch access and actual page
selection; it is not physical timing or complete CPU/top synthesis.
Generic Yosys memory inference retains one 57344×16 memory with one
clocked read and one clocked write port; no Quartus M10K fit claim.
Physical integration, richer BASIC features and the trusted HPS
loader bridge remain separate work.
The partition was also exercised through the actual Chromium
user interface (native typed BASIC, image copy/file chooser,
three crosscompiled apps, Writer downloads) with no HTTP or JS
errors. This confirms UI behavior of the functional model only.

The separate SDK0.12 functional preview extends this partition to
24495 common words (81 free), pages 5589 and 3847 words. 32 gates,
54 rewritten sites; 6948 free across two pages. It adds native shell
history, desktop launch and default readonly automount/font, along
with Writer font selection and glyph merging. Exact original flat
SDK0.11 reproduction remains a build precondition. Physical board
acceptance remains forbidden for this candidate; no physical loader
binding has changed. See atlas_sdk12_desktop_v1.md.

### Optional third instruction page: monitor
The post-SDK0.12 development candidate moves the complete contiguous
monitor implementation from MON_ASSEMBLE through the last symbol fixup
before SHELL_BEEP, preserving direct branches and all related callbacks
in one page. Every symbolic cross-page reference must be a direct branch; numeric
direct jumps are rejected by the source partitioner. Dynamic callbacks
remain a trusted-assembly responsibility and were exercised in RTL. The common shell remains stable while page
0 (editor), page 1 (BASIC), and page 2 (monitor) can be selected by
D-preserving gates. Common 21755/24576 words, 2821 free (previous 81);
page words 5589, 3847, 2886, free 12254 across the three pages;
41 gates and 65 redirected sites. The generic model now validates
one through four pages. SDK0.12 delivered remains unchanged.

Actual synchronous CPU+RTL with the held, write/readback/verify loader:
340 BASIC fixtures, 6364947 retirements and 147456 load checks;
monitor symbols 183 commands, 25778 comparisons, 435850 retires,
375 selector writes; hex import 140 commands, 23576 comparisons,
244828 retires, 409 selector writes; each monitor run 147456 staged
load checks. The functional guest preserved monitor/ATX3/editor/
BASIC/file/font/history/desktop behavior, actual 373 bank changes
in interleaved commands. Verilator 5.032 supports the unmodified
SystemVerilog CPU casts; Icarus 11 failed elaboration on those casts.
No production hardware address or physical top/fit claim.
