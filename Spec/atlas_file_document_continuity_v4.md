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

## DOS2cg3c2e3a: kernel-private v4 arm policy

`Software/driver/atlas_hps_continuity_policy.c` adds an explicit private
kernel-side handshake, separate from the existing v3 user transport.
The caller must supply the already externally qualified, exact boot
anchor receipt and exclusive bounded backend; it cannot synthesize a
receipt from a register. The policy is zero-initialized once, then
binds only once on exact AFSM v4 identity and initial status, with
independent receipt/bridge/watchdog observations before and after each
sample. It admits only the six coherent unarmed status encodings:
`0x407`, `0x007`, `0x00F`, `0x01F`, `0x11F`, `0x31F` in monotonic
history order (readiness alone may fall before arm). The fresh-reset
flag must not disappear before arm or reappear after consumption.
Unknown/reserved status, identity changes, event change or regression
revoke once and permanently close the policy.

For authenticated `START_MANAGER` the policy first checks exact ready
status, valid opcode and nonzero canonical sequence, reads the actual
AFSM sequence and resamples, then issues **one** kernel-private word 22
write. It independently checks the exact armed state `0x1BF` and same
receipt; uncertainty or missing confirmation revokes without retry.
A later manager start on the same live event is allowed to reuse the
existing arm, but does not emit another write. The typed manager
command itself remains separately issued/verified by the caller. No
new UAPI, user write exception, physical device or provider is exposed.
The existing v3 transport still intentionally rejects v4; the next
step connects the private helper to a distinct protected registration
path and the v4 client, preserving all old user ABI semantics.

Verification: 6,243 compiled/UBSan C checks, including all 2,048
combinations of the 11-bit status field, undefined upper bits,
monotonicity, wrong identities, stale sequence, lost write/readback,
receipt change and blocked rebind; nine compiled mutants rejected.
Actual C library connected to the typed v4 RTL/real board authority
fixture passes normal manager start/stop/restart with one arm, actual
RTL arm write with deliberately lost reply and changed external receipt
prior to action. The boot receipt in this fixture is a test stimulus,
not physical verification. The actual prepared target Linux 5.15.1
ARM headers compiled the private policy object (ELF32 ARM EABI5;
SHA-256 `a1c4b141df36af04ec9a471048ab636c2bcaaf35691f4478fa533bd9d2aad2c1`)
with all three entry symbols. The next staged kernel build includes the
new object; the prior full linked kernel is unchanged. Existing v3
transport regression remains 16,764 C checks and 22 compiled defects.
No physical registration, arm or hardware access took place.

## Explicit protected registration (DOS2cg3c2e3b)

The source-only QMR2 descriptor has a distinct canonical header
(`QMR2 02 05 04 00`) and v4 inventory digest, but no new windows.
Both the portable validator and platform resource validator return
a profile only after pinned SHA-256, canonical descriptor and exact
resource equality. The old QMR1 entry point remains v3-only.
The private kernel anchor records the validated profile at its
successful claim, verifies the same profile at binding, and clears
it on retirement. The chrdev invokes the exact profile with one
zero-initialized policy owned by its event. Existing public ioctl
layout and access allowlist are unchanged; no raw user word 20–22
access even in v4. Typed manager start is intercepted only after
a verified command sequence; pre-arm file/owner access is denied.
The v4 client explicitly opens version 4, rejects v3 and cannot
issue legacy STOP_ALL. After manager/owner/native withdrawal and
all five drain proofs, it may request independent shutdown once;
the request alone is not physical-reset/drain confirmation.

Verification: 80 compiled C dispatch checks and five mutants; five
actual C anchor + protected C + separate real AFSM/ATB2 RTL cases,
including lost arm reply, reset loss and two profile mismatches.
QMR2 validation rejected 68 perturbations each in synthetic and
actual returned generation inventory. The generation-only map has
SHA-256 `9faa39f79222a4cad940538c0c1bc6926bd2f61b490a38ba8b6756ee0cd843ab`;
it is not proof of a fitted shell. Full linked target kernel built,
with v4 transport, arm policy, profile validator and bridge-readback
symbols (Spec/atlas_hps_protected_v4_target_build_v1.json). No real
provider, device registration, physical MMIO or firmware boot test.

Full native managed Writer SAVE also passes through the v4 protected
registration policy (actual CPU/three relative RTL ports, 1,980,405
clocks, 1,984 checks, nine queries). Durable image is synthetic Linux
storage, not a physical FAT32/USB device. Shutdown request follows the
real simulated owner withdrawal; no physical drain asserted.

## Actual Quartus R1 mapping defect and R2 correction

The R1 async-preset registers with initial 0 were not portable to
the actual Cyclone V Quartus Map mapping. Tool 18061 + 18010 ignored
three power-up levels and synthesis removed the CPU/loader. The
R2 configuration marker instead has async clear and initialization
both 0; only one such register remains. Release requires it to have
been set during earlier clean pre-release sampling. Any subsequent
raw invalid pulse clears it, sticky loss is release_seen AND NOT
marker, no new set after release. Host/CPU reset observations are
synchronous sticky witnesses with stable, actual joint assertion;
unobserved pre-release short pulses conservatively cannot count.
Post-release short pulses with stopped clock remain tested. R2 generic
synthesis and targeted RTL/C tests pass; actual new Quartus Map pending.
