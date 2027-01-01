# Atlas16 Writer: proposed reserved DDR bank guard, v1 (experiment)

The successful partial rendering experiments use a **synthetic** reservation witness. Bank 222 (0xDE000–0xDEFFF inclusive, 4096 words, 8192 bytes) is still ordinary selectable external memory in the production profile. The guarded 128-MiB HPS DDR aperture is not equivalent to a reservation of this subrange against other FPGA requesters.

## Proposed hardware boundary

Five masters enter the common read-burst arbiter: CPU bank window (0), blitter (1), video prefetch (2), audio PCM (3), sprite fetch (4). A check on BANK_CTRL alone would therefore be insufficient. The protection must apply to the **captured request descriptor** at the common arbiter, before any backend request. Only an independently authenticated CPU-bank command of exactly one word, wholly within the range, is eligible. All other masters, attempts to cross the range in either direction, and a missing/unknown authorization are denied with one terminal local error. No additional serialized CHECK cycle is needed: the existing arbiter already registers owner/address/length and computes the last 27-bit word address before issuing SEND. The guard sees this existing last-address arithmetic; no new range-adder belongs in the round-robin grant-to-payload path. A scope bit, if eventually introduced, must be sampled on the same accepting grant edge, rather than evaluated after a pending request.

The stand-alone synthesizable `Hardware/atlas_writer_reserve_check.sv` only implements this range rule. `Tools/test_atlas_writer_reserve_arbiter.py` creates an isolated experimental copy of the actual arbiter and applies the rule in its original CHECK state. Existing production arbiter, top-level instantiation, board constraints and trust pins are unchanged. The test deliberately complements the live scope after the descriptor is accepted, probes both ends and the neighboring words, tests crossing read bursts and unauthorized writers from every master, and also reruns the original arbiter suite. An X scope is denied. Successful ordinary requests retain the same registered CHECK/SEND/STREAM sequence; denial is held under normal response backpressure. RTL simulation is not an FPGA Fitter/timing report.

## Outstanding source of true authorization

The captured scope cannot be a magic guest RAM marker, an unchecked application name, or a software-set raw MMIO switch. A real release requires a verified, pinned 8-page instruction image, trusted overlay/CPU lifetime, exact retired native memory-access sites, and a hardware-derived access policy binding those sites to protected owner/phase and read-vs-write direction. The native app VM, raw monitor/assembler, mode switching, reset/reconfiguration and interrupt paths must be audited for alternate entry and corruption. The first grant must be established after exclusive reservation and revoked/drained on reset, owner invalidation, loader replacement, raw-mode entry, unknown state and any uncertain transfer; no HPS user process may have a conflicting lease. The HPS reserved aperture and actual bridge/driver must enforce this as well. If the protected profile cannot establish such a boundary, disable retained-surface reuse and retain the full renderer. Do not assign bank222 in the production memory map solely from this isolated range-check result.

Forward steps: independently record exact current trusted PC sites and data spans; build an opt-in pinned hardware scope prototype, bind actual native capability instead of simulation-only witness, check noninterference with all DMA clients, reset/cancellation/inflight completion, ordinary arbiter latency and vendor Fitter/CDC. Only then consider a gated full physical test.

## Exact site filter experiment

The native trace of the pinned trial image
`e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d`
observes 110,044 reserved-bank accesses at 11 distinct sites over 26 keys,
three font choices (including the initial font) and 18 pixel-exact fast
frames. The checked trace validates the native phase markers and
front-dependent address range at each access; these are observations of
guest state only. It runs with the same synthetic reservation witness as
the retained-tail experiment. The trace is not proof of exhaustive
reachability or trusted lifetime.

| ROM page | PC (decimal) | Opcode | Access | Allowed bank-relative word range |
|---|---:|---|---|---|
| 2 | 30629 | FC10 | read | 0–7 |
| 2 | 30651 | FC10 | read | 32–87 |
| 2 | 30673 | FC10 | read | 8–15 |
| 2 | 30695 | FC10 | read | 88–143 |
| 2 | 31363 | F4D0 | read | 200–2202 |
| 4 | 28291 | E308 | write | current front header: A 0–7, B 8–15 |
| 4 | 28313 | E308 | write | current front text: A 32–87, B 88–143 |
| 4 | 28348 | F4D0 | read | current front header: A 0–7, B 8–15 |
| 4 | 28372 | F4D0 | read | current front text: A 32–87, B 88–143 |
| 4 | 28748 | E308 | write | 200–2202 |
| 4 | 28785 | F4D0 | read | 200–2202 |

The isolated `Hardware/atlas_writer_reserve_site_check.sv` checks the
above allowlist, pre gate/event 13/25, post 12/24, and external inputs for
trusted image, protected code, live independent owner, authorized phase,
acknowledged front, reset and IRQ exclusion. Unknown fields fail closed;
the test sweeps all 4096 words for both directions and both fronts at every
site, then tests incorrect and unknown context. This combinational filter
is **not** connected to the released hardware. Before integration,
independent hardware must establish each of those context inputs and bind
them to the exact accepted CPU request; an opcode, PC and guest phase alone
cannot grant access. No grant is produced, physical bank allocated or
vendor timing implied by the result.

Reproduce the observed-access audit with
`PYTHONPATH=Tools:Software/tools python Tools/audit_atlas_writer_reserved_access_sites.py`
using the same fonts/toolchain as the continuous Writer test. Run the
standalone four-state bench with
`iverilog -g2012 -s tb_atlas_writer_reserve_site_check -o site-sim Hardware/atlas_writer_reserve_site_check.sv Hardware/tb_atlas_writer_reserve_site_check.sv`
and `vvp site-sim`. The separate original arbiter regression remains
`python Tools/test_atlas_writer_reserve_arbiter.py`.
