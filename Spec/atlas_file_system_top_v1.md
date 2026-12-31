# DOS2af: protected file transport in the logical system top

## Profile and boundary

The prior DOS2ad tests joined the real CPU, ROM overlay, file
transport, grant controller and C supervisor in an isolated harness.
DOS2ae extended the actual `atlas16_top` loader to the eight banks
required by that ROM. This source-only candidate connects the same
transport, independent retired-write witness and reflected CRC engine
to the actual system top's CPU bus and read mux.

Enable explicitly with `INSTRUCTION_OVERLAY=1`,
`OVERLAY_MAX_PAGES=8`, `OVERLAY_SELECTOR_FIXTURE=0x64A0`,
`FILE_SERVICE_CANDIDATE=1`. Every existing released/default
configuration leaves the file profile off. An incompatible opt-in
blocks the CPU and exposes no AFSB/AFGE registers. This is a fixed
research profile, not a change to the canonical physical address map.

| Relative CPU word addresses | Function |
|---|---|
| 0x66C0–0x66C7 | Retired AFSB file frontend |
| 0x66C8–0x66CF | Reflected CRC32, serial implementation |
| 0x66D0–0x66D7 | Read-only native grant echo |
| 0x64A0 | Earlier overlay selector, not part of the file device |

The old optional CRC experiment at 0x6600 is separate. Neither HPS
window is mapped into guest memory or the legacy HPS mailbox. AFSB has
eight relative address bits, AFGE five; both use 32-bit data, four
byte enables, read/write and waitrequest in the independent HPS clock.

## Admission

The trusted loader must independently authenticate the **exact**
DOS2aa ROM SHA-256
`9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`.
The top does not calculate this digest. A fresh CPU-clock-domain
`FILE_ROM_TRUSTED` rising edge is admitted only after complete
90,112-word stage/verify/commit, no loader/selector/IRQ fault, while
the CPU is held and no loader command is pending. A high level left
over at reset, during loading or from a preceding unqualified image
is not sufficient. Loader commands and qualification loss invalidate
the proof; reassertion while running cannot authorize the image.

The actual `hack_ram` CPU-local kernel RAM has no second write port.
The native witness compares actual retired CPU writes and precise
bank/PC/IRQ context using the pinned DOS2ad profile. Independently
trusted `FILE_OWNER_ENABLED/RECOVERED/BOOT/LEASE/ID` must be coherent
CPU-domain inputs; `FILE_H_ACCESS` belongs to the HPS clock. No guest
memory flag or raw legacy mailbox word supplies this authority.

The AFSB ARM and separately acknowledged AFGE grant remain distinct:
ARM alone does not open the guest frontend or CRC. Loss of owner, ROM
qualification, CPU hold/reset or HPS access withdraws the transport.
The previous bounded pending-wait RTL has NOT been wired here:
the original native polling path remains unchanged; a real
timer/IRQ-health qualifier will be a separate step.

## Acceptance

The actual top with actual synchronous CPU and separate HPS clock
executes a deliberately synthetic regression ROM. Its external trust
qualifier is TEST ONLY, not a claim that the fixture is the pinned
production ROM. The fixture writes the native owner words via CPU
retirements, not hierarchical injection. It reads through the actual
CPU mux, exchanges the complete 282-word request / 62-word reply
through AFSB, checks all packed HPS words and returned CPU words,
computes CRC32 of 280 known request words, then reads the actual
bank-7 grant echo. AFGE is installed by exact HPS register protocol.
Negative cases: disabled, untrusted, stale high, conflicting selector,
wrong owner, lost trust/owner/HPS access and CPU held reset; clock
ratios varied. Test matrix rejects compiled trust, grant, owner and
read-mux omissions. The existing pinned ROM and C service/native
cosimulation remain separate evidence. No physical Qsys mapping,
trusted hardware-loader/boot identity or mounted-media witness has
been supplied. No SD/USB/FAT32 operation or real board qualification.

See `Tools/test_atlas_file_top_candidate_matrix.py`,
`Hardware/tb_atlas_file_top_candidate.sv` and the machine-readable
scope profile. Re-run the exact ROM/profile test before changing
any pinned PC. The next steps are real boot/mount identity and
safe HPS/Linux service integration, then physical acceptance.

## Verified result

Verilator 5.032: eleven actual system-top cases, 2,713,161 checks
(including full image loading and verification), six compiled
negative mutations rejected. Three HPS/CPU half-clock ratios 3:10,
7:10 and 13:10. Complete payload round trip in each of six qualified
cases; the known CRC32 for words 1..280 is checked. Existing four-page
top (624,548), eight-page top (1,114,355), CRC collision matrix
(12 × 16) and pinned ROM scope (32 + 13 rejected mutants) passed.
The pre-existing arbiter UNOPTFLAT warning remains; no physical
timing, fitter or ARM/USB acceptance is claimed.
