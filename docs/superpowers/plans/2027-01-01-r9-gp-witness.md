# Atlas16 R9 GP Witness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Add an independent, bounded, observation-only challenge/status channel to the R8 design, qualify as a separate R9 candidate.

**Architecture:** hard FPGA-manager GPO/GPI, registered snapshot, two-stage single-bit request CDC, delayed ack. No change to native CPU or service authority.

**Tech Stack:** SystemVerilog, Quartus Lite 25.1, Platform Designer Qsys, Python, C/Linux kernel.

**Spec:** `docs/superpowers/specs/2027-01-01-r9-gp-witness-design.md`

## Global Constraints
- Source and evidence separate from frozen R8; 45MHz system, 74.242424MHz pixel; identical ROM / existing peripheral logic and board pins.
- No hardware or media operations without separate explicit approval; no bridge enabling or fabric MMIO in this diagnostic.

## Review Focus
- Stale initial GPO, held request, rapid or mid-settle toggles, corrupted response, absent/stopped clock; no implicit authority.
- Raw Qsys ports and hard CSR address provenance, exact source hashes, all four timing models, CDC precision, no blanket exceptions.

### Task 1: RTL status witness
- [x] Create test `Hardware/tb_atlas_gp_witness.sv`: invalid power-up; request 1 captures flags; ack only after data stable four clocks; flags moving do not change snapshot; request 0 captures new status; held request no new capture; stopped clock no response.
- [x] Run test before implementing; add `Hardware/atlas_gp_witness.sv` module `atlas_gp_witness(input logic clk, input logic [31:0] hps_gpo, input logic [22:0] status_flags, output logic [31:0] hps_gpi)` as specified. Prove simulated handshake and no combinational control effects, then run regression.

### Task 2: Separate R9 build inputs; test-first pin mapping
- [x] `Tools/prepare_atlas_r9_gp.py` verifies exact R8 zip inventory and modifies only GP_Enable, Qsys conduit, shell observer and QSF/CDC inventory. Use actual platform-generated ports, not invented names. Test exact status wiring and unaffected source SHA, reject mutated archive, repeated or unknown anchors.
- [ ] Generate Qsys on user PC in new directory and compare derived HPS QTS, exact interface and pin reports. Incremental Map first, Fit/TimeQuest only after generated interface and CDC precheck. Preserve original directory and files.

### Task 3: Bounded GP observer host policy
- [x] Portable host test: three alternating responses, invalid signature, stale ack, changes, timeout and lost manager USER mode. Implement read/write callbacks only for audited hard manager GPO/GPI inside owned built-in driver. No bridge or fabric MMIO; no authority bits returned.
- [ ] ARM source/compiled review and exact isolated diagnostic firmware pin only after positive R9 fit; separate user approval for actual configuration. Report independent observations and any gate still unresolved.

## Step evidence 2027-01-01
- RTL 43 checks; exact GP-only Qsys 304 unchanged connections and 109 of 118 generated leaves unchanged. Actual generated GP macro ports verified. R9 Map running.
- Portable C policy 61 checks, no authority; three separately compiled ARM objects using exact target Linux build flags. R9-only source companions stay in `Software/driver/experimental/` so old R8 staging remains reproducible; default caller disabled and no actual access. `Tools/patch_atlas_gp_target.py` pins exact target-manager source and three refusals. Integrate after R9 fit and exact image pin.
