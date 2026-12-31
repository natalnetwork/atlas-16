# DOS2cg3c2e2 — opt-in configuration lifetime within the AFSM document profile

The new AFSM v4 profile combines the one-shot configuration-lived
monitor with the same clock, native document service and typed AFSM
supervisor. It is a **separate source candidate**, not a change to the
existing v1, v2 or v3 board/host profile. It is not a fitted bitstream,
bootable image, or physically protected driver.

## Sequencing and independent observations

The actual ADW1 document Qsys evidence shows that admin and ADW reset
are outputs of one combined KEY/HPS reset controller. They are not two
independent reset observations. The new source shell instead observes
`atlas16_top`'s actual service `rst` and CPU `cpu_rst_combined` directly;
adds the actual admin/ADW exported reset to the host witness; and observes
raw KEY, DDR port reset, board readiness and overlay host protocol loss.
The actual admin conduit reset qualifies diagnostic availability. The
monitor has no service reset input and is never reset by AFSM or KEY.
The CPU reset includes the native loader hold, so the existing typed
loader bootstrap remains allowed before the first CPU release. Requiring
an armed guard before bootstrapping the ROM would deadlock.

Once both resets genuinely overlap and the native CPU is released by
the pinned ROM loader, a separate explicit arm request is needed. It
requires a fresh bus-idle observation, new write edge, exact full-word
magic, actual verified RUN, all drains, idle native owner, no manager or
owner request, and independent fresh document nonce/withdrawal evidence.
The guard admission is not a new HPS authorization or a durable reset
event. Existing native/owner/management gates remain in place. The
manager and owner requests are immediately inhibited by actual raw
reset/loss, and the sticky configuration loss fences the loader too.
That sticky-only loader gate avoids a combinational loop with CPU hold.
After loss, no service reset, repeated command, old write or restoration
of the underlying signal can reopen this FPGA configuration.

## Relative admin words (v4 only)

| Word | Meaning | Access |
|---:|---|---|
| 1 | AFSM version 4 | normal read |
| 20 | `CFG4`, 0x34474643 | diagnostic read |
| 21 | independent continuity status below | diagnostic read |
| 22 | exact full-word `ARM4`, 0x344d5241 | protected one-shot arm; reads zero |

Status word 21: bit 0 host reset seen; 1 CPU reset seen; 2 joint reset
seen; 3 qualified release seen; 4 guard arm input observed low;
5 guard armed; 6 sticky loss; 7 guard currently valid; 8 bus idle seen
after release; 9 arm admission predicates currently true; 10 raw reset
or loss active. Bits 11–31 are zero. Status derives from the actual guard,
not from a staged epoch or an HPS software bit. A held denied write
cannot arm when a later readiness condition changes.

Within this source candidate, when the actual admin bus itself is not
reset, diagnostic readback has no AFSM service-reset wait dependency.
After sticky loss, ordinary writes have no effect and normal reads
return zero except identity/version and LOST result. This explicitly
prevents old AFSM state from becoming authority after its reset.
The existing admin conduit itself still stalls while its own reset is
active, and the underlying bridge/clock/transaction completion may be
unknown. **No software can infer physical MMIO safety or bounded
completion from the no-wait RTL alone.** No new absolute physical base
or unqualified Qsys resource mapping is approved. The current protected
v3 kernel/host client intentionally rejects v4; its private arm protocol
must be integrated explicitly before any board release. Do not expose
word 22 through a generic user write API.

## Verification

- Four real MMIO/authority RTL runs (CPU, host, external short loss and
  pre-arm loss), 169 checked observations, six invalid-profile checks, eight executable defects
  rejected; source-only board shell structurally elaborated with
  synthetic Qsys and nine binding defects rejected.
- An exact existing generated v2 Qsys inventory can be rebound for a
  synthetic v4 source review because Qsys and custom IP inputs are
  byte-identical. 119 referenced files unchanged and three conflicting
  document-profile shell cases rejected. This is not a v4 board fit or
  actual v4 netlist generation. The original source evidence is unchanged.
- Generic Yosys 0.52 structural comparison: v1 373, v2 379, v3 384
  cells, exact old type histograms; v4 508 cells, three expected init-zero
  actual async-preset flip-flops, no latches or combinational SCCs.
  These are generic cell counts, not LUT/ALM or physical timing data.
- Actual full ROM loader and native core: exact 90,112-word pinned image
  written and read back, 180,228 typed operations, 5,322,466 checked
  observations, 129 native retirements. Manager denied before arm,
  admitted only after the actual native CPU reset release and drains;
  subsequent actual loader lease loss asserts CPU reset and permanently
  withdraws the manager, owner and loader. This is device-side RTL,
  not actual upstream Qsys, DDR, ARM kernel or board programming.
  A different but internally self-consistent full 90,112-word ROM was
  also written/read back (180,228 transactions, 5,322,447 checks),
  and correctly remained held with zero CPU retirements, no arming and
  no manager access. Both runs total 10,644,913 checked observations.
- Legacy v1/v2/v3 supervisor regressions: 260/106/117 checks;
  21/9/11 compiled guard/conduit mutations rejected. Existing v3
  protected transport 16,764 C checks and 22 compiled defects rejected.
  Existing Icarus constant-select/unique-case limitations remain; no
  simulator warning is treated as physical timing evidence.

Required next: kernel-private v4 identity/status arm handshake and
actual protected preloader, independent target clock/configuration and
all-master drain/watchdog, bound physical register access/readback,
Quartus STA/pulse-width mapping, real board test. No physical load or
storage modification is authorized by this source.
