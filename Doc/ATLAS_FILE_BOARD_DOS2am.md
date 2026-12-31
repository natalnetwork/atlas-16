# DOS2am — independent ROM proof, drain witness and source-only board shell

## Scope and trust boundary

The relative HPS window candidate from DOS2al now has a composed source,
generated-inventory, metadata and top-HDL review. It checks canonical
source against an independent regenerated copy, the previous protected DDR
and ATB1 reviews, both new file windows, all named top bindings, exact
custom RTL bytes and their QIP roles, and the complete referenced file
inventory with hashes. It rejects escaping/aliased paths, symlinks,
duplicate references (except the established HPS pre-source HPS_ISW/MISC
pair), shadowed custom modules, nested QIP and unrecognized assignment/
Tcl syntax. This narrow parser never evaluates Tcl. A real Standard
generation with unfamiliar serialization is a blocker for review, not
permission to make the check permissive. SDC and vendor fabric semantics,
whole-project paths, actual timing and privilege/authority still require
separate review; no MMIO or FPGA programming is authorized by PASS.

The logical device-clock composition `atlas_file_board_services` uses the
actual ATB2 register bridge, actual eight-page ATO2 loader and existing
`atlas16_top` instruction store. ATO2 hashes the actual readback words,
not the incoming claimed data. A separately pinned immutable native
image SHA-256 is compiled into `atlas_file_board_authority`:

`9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`

A matching digest alone is insufficient. Exactly 90,112 written and
verified words, all eight published pages, no pending load/fault/trap,
valid lease, qualifying board state and actual COMMITTED/held/blocked
observation are mandatory. The independent proof rises while the CPU is
still held, then existing native top's ROM qualification latches it.
Only a subsequently ACKed RUNNING state with release of transport hold
can release the actual core. A separately self-consistent different
image is held even if the host requests RUN and its own expected digest
is correct for that other image. Any loader lease, readback eligibility
or ROM scope fault loss immediately holds and withdraws file authority.

Independent host management and recovered owner are distinct. The
management request must be fresh and both real STOP/drain witnesses
must hold on the acceptance edge. A fresh owner request is accepted
only in a verified running image, with actual both-port quiescence,
nonzero fields, independent recovered status and increasing boot/lease
identity. A denied held request cannot automatically become granted
when a later drain arrives. A field/recovery/manager loss immediately
withdraws the owner, while authorized management can still drain it.
The hardware boot/lease high-water mark is volatile and **not** the
persistent anti-replay authority. Existing journal recovery and exact
receipt admission remain mandatory. AFSB and AFGE now expose their
actual existing host-domain status-bit-6 STOP/drain witnesses through
the native top (default disabled = no implied drain). The new logic
does not add guest instructions to the original file path.

## Source-only shell

`Tools/prepare_file_board_shell.py <new-directory>` derives an isolated
candidate from the original full board wrapper, preserving all 99
old Qsys bindings and the exact physical FPGA/HPS port contract. It
adds distinct ATB2 and AFSB/AFGE conduits, same host/system clock, actual
mode-ready and DDR qualification, independent loader services and a
deliberately **undefined** internal module
`atlas_file_board_supervisor_provider`. No physical pin or raw MMIO
register acts as the trusted owner provider. No fake production provider,
QSF, QPF, generated Qsys or programming file is delivered. The old
legacy mailbox boot halt is not used as a release authority in the
candidate; DDR client hold still resets the core, then ATB2 held digest
qualification controls the CPU. Legacy mailbox halt/reset can still
stop it, and cannot bypass that hold or write the instruction overlay.

The trusted provider must ultimately come from independently authorized
board/HPS management with durable boot, lease, owner and recovery
evidence. The actual generated IP, provider implementation, board
reset/clock and CDC, physical HPS IRQ/MMIO access constraints, timing/fit
and user board test remain separate. The shell's intentional missing
provider prevents even source elaboration unless there is a separate
provider module; unit tests use an isolated declaration-only fixture
and must not ship it. The original full/wide/native QSF/SDC/QPF content
remains byte-identical; exclude all unimplemented atlas_file_ logical
source modules from their old generic source enumeration.

## Evidence/reproduction

```sh
python3 Tools/test_review_full_file_qsys.py
python3 Tools/test_atlas_file_board_authority.py --iverilog-root /path/to/iverilog/usr
python3 Tools/test_prepare_file_board_shell.py --iverilog-root /path/to/iverilog/usr
python3 Tools/test_atlas_file_board_services.py --verilator /path/to/verilator \
    --font /path/to/FreeSans.ttf
```

- Full synthetic QIP/source/DDR/ATB1/file review: 21 distinct rejected
  defects, including Tcl substitution, shadowed source and missing prior
  review. Prior 53 overlay and 15 file-window metadata/HDL defects pass.
- 42 authority checks; 12 compiling bad RTL variants rejected.
- The full actual native RTL system top (Verilator 5.032) loads and
  reads back the original pinned image and a deliberately different
  self-consistent image with a different correct digest supplied by the
  fixture, 180,228 actual typed ATB2 device-register transactions each.
  Only the pinned image releases the core and retires 102 instructions
  during the short observation; the other retires zero. The actual
  native top's fresh-held ROM qualification is asserted before release
  only for the pinned image. This is the actual full top in simulation,
  using the device-side conduit fixture, not generated Qsys or a physical
  HPS owner. Management/owner admission is tested, but not a new
  physical guest file transaction or boot-to-desktop release.
- Prior actual native top file routing check (271,798 checks) passes.
  Prior packed AFSB bytes match at three independent clock ratios; AFGE
  six ratios, 7,465 original checks, 9 compiling defects rejected.
  Added independent checks of exported status-bit-6 wires in the actual
  HPS register testbenches.
- Candidate shell preserves the old pins, refuses missing provider and
  elaborates with synthetic exact port declarations; no vendor hardware
  fit. Old full/wide/native project generators pass, byte-identical.

No actual HPS, FPGA, mounted USB/FAT32 volume, Quartus generated Qsys
or physical programming performed. Controlled external volume unmount
and a real privileged board provider are still open.
