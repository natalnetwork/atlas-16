# DOS2ax: successful real Analysis & Synthesis, no hardware release

The owner's R2 analysis report returned exit 0 with 0 errors and 205
warnings. Both package manifests exactly match the delivered R2 source
and reviewed Qsys inputs. The report's estimated and actual-synthesis
columns are distinct:

| Observation | Value |
|---|---:|
| Estimated ALMs needed | 14,314 |
| Combinational ALUT usage | 20,386 |
| Total registers | 19,278 |
| Dedicated logic / I/O registers | 19,092 / 186 |
| Block memory bits | 1,924,128 |
| Instruction overlay memory bits (90,112 ×16) | 1,441,792 |
| DSP blocks | 2 |
| I/O pins | 172 |
| PLLs | 0 |

This is the actual Quartus 25.1 Standard Analysis & Synthesis report,
not a Fitter report and not actual timing or a programming release.
The target profile deliberately omits optional native 720p/audio PLLs.
ALM packing, memory block allocation and timing are still pending.

## Review and next tests

The hardware/software architecture's earlier tradeoffs now have a real
synthesis estimate. The instruction overlay alone consumes about 75%
of the allocated memory bits in this profile. Its inferred ROM is
actually an addressable writable instruction store; protecting publication
and reset is a separate logical protocol. None of the SHA stream experiment
was activated for this build; the existing pinned loader remains.

The warning categories require verification rather than blanket suppression:
- 35 ignored async_reg attributes: actual Quartus synchronizer recognition,
  constraints and CDC placement need review. The RTL still has explicit
  synchronizer stages; an ignored metadata hint is not timing evidence.
- 34 mixed-clock RAM warnings: 32 sprite-cache tile memories and two
  line slots. Read-during-write on such a physical RAM is unspecified.
  The ownership protocol intends exclusive read/write per bank or slot.
  Extra edge-level monitoring checked both domain ownership states, and
  both real RAM enables. Ten different clock-ratio runs achieved
  90,026 ownership checks, 19,650 functional checks and 687 overlapping
  accesses to *different* sprite banks; two compiled mutants deliberately
  violating ownership were rejected by the new monitors. This is a
  logical check, not physical metastability/placement/STA justification.
- Inactive XSD pins within the core, optional video/audio logic, unused
  vendor HPS outputs and generated truncation warnings must not be
  confused with verified external pin wiring. Actual Fitter pin/timing
  evidence and warning-specific review remain necessary.
- Two same-clock inferred file RAM warnings describe pass-through
  logic to emulate the specified read-during-write behavior. Existing
  guest file transport tests are still applicable, but vendor physical
  behavior and actual timing remain separate.

The new read-only evidence parser matches both manifests and checks
top/revision/family, status and tool exit against the final log; ten
malformed synthetic evidence sets are rejected. The separate Fitter
+ TimeQuest kit is generated only for a successful Map. It rechecks
local source/Qsys and report hashes, invokes Fitter and STA only (no
assembler/programmer), and preserves evidence on failure. Fake success,
Fitter failure, STA failure, changed-source and failed-Map gates tested.
Actual Fitter/TimeQuest report pending. No SOF, FPGA programming,
privileged ARM/MMIO, DDR access or USB operation is authorized by this
checkpoint.
