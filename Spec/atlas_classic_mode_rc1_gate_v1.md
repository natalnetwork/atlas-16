# Hack Classic/Legacy still a 1.0 release gate

Classic compatibility is not the same as compatibility of the
Hack CPU/ALU instruction set. Exact fitted R9 (45 MHz/720p, GP
diagnostic) has the original Hack CPU and dedicated 720p Classic
scanout logic. Its underlying CPU, screen, keyboard decoding and
mode switching remain testable independently. The user explicitly
asked about this on 2027-01-01.

## Actual R9 integration gap

The exact R8 kit, R9 GP binding and Seed5 Fit evidence are checked
by `Tools/review_atlas_r9_legacy_gate.py`. The fitted board top
sets INSTRUCTION_OVERLAY=1, NATIVE_720P=1, TYPED_HID=1. The
unchanged R8/R9 core disconnects the flat ROM write enable when
the overlay is selected. Its fail-closed overlay CPU gate
includes !hack_plus, and the CPU reset expression uses that
gate. The typed HID mux also includes ext_rst, which is asserted
in Classic. Therefore a Classic-selected R9 image does not
execute an original Hack program; the CPU remains reset. This
is an intentional constraint of the then-current protected
overlay development profile, not loss of Hack ISA compatibility.
Do not remove this guard without supplying a protected Classic
instruction-load and input path. The physical R9 GP test did not
run Classic or Hack+ software.

## Fresh regression evidence

Current independently executed classic reference 12 groups;
41,155 CPU vectors in both normal and stallable configurations
(82,259 held edges), 73,769 RAM/Screen/KBD/decoder/RMW checks,
864,581 classic synchronous RAM/frame checks, 677 and 1,726
ROM fetch/loader/reset/stall checks, three generic mode-isolation
configurations 285,718 / 285,714 / 285,718 checks, and real
native 720p Classic scanout fixture 3,712,503 checks / 524,288
image pixels: PASS. These are independent RTL/host tests, not
physical R9 Legacy operation. Exact fitted CPU and native Classic
scanout source bytes match the tested repository sources.

## Required release acceptance

Keep the R9 diagnostic/R10 HPS link work independently stable.
For final 1.0 restore the user's intended reset-latched SW0
selection in the protected board profile, not just an optional
emulator mode. A separate full Classic bitstream is a useful
rollback/development tool but does not satisfy the final
integrated mode requirement. Prefer evaluating reuse of the
validated instruction store as a flat 32K-word Classic ROM
(common area + fixed page zero) rather than immediately
allocating duplicate block RAM. Define a separate accepted
Classic image/loader contract; no native file-grant, overlay
selector, interrupt extensions or protected-device registers in
Classic. Keep protected loader trust/pin, reset and mode-change
semantics explicit, including failure on mismatched image.
Typed keyboard must deliver the original Hack KBD register
without enabling Hack+ input MMIO or services. Verify real
RTL program retirements, screen/DMA isolation, addresses
0x6001–0x7fff inert, all valid Hack instruction behavior,
negative/mode-switch/reload cases, 720p classic frame and
physical original Hack programs as independent release gates.
Run full Quartus Map/Fit/STA and preserve R9 fallback; no actual
hardware design or bitstream changed by this finding.

## Experimental shared ROM store correction

`atlas_instruction_overlay` has a new explicit, default-off
`ALLOW_CLASSIC_FLAT=1` profile. In Classic it accepts only a
single page plus the 24K common area, exactly 32,768 words.
No duplicate instruction RAM: the same physical memory and
synchronous readback port are used, page fixed at zero. Candidate
and published image are bound to the latched mode. Any unexpected
mode change while loading or after publication immediately blocks
execution and revokes the image; switching back cannot resurrect
it. No write on mismatched mode, no interrupt or bank-selector
activity in Classic. The existing default banked profile remains
unchanged. This opt-in has not been enabled in the fitted board.

New actual CPU/RTL fixture loads, verifies, and commits every one
of 32,768 Classic words under the trusted fixture hold. It runs
an original Hack program from the high ROM region, copies the
legacy KBD value to SCREEN, stores a RAM marker and wraps from
PC 32767 to zero. 98,356 checks and 13 actual retirements, with
no extension IRQ or selector. Six compiling mutants refuse
the expected unsafe alternative behaviors. The same opt-in
store in Hack+ mode replays all eight pages and IRQ: 270,568
checks, 105 actual retirements. Prior default four-bank 762,205
checks and eight-bank 1,990,788 checks / 270,568 actual CPU
checks pass unchanged. The complete earlier generic
`test_hack_rtl.py` regression finished exit 0 through blitter DMA.

Still separate: true Classic-specific protected host loader
and image identity, top-level mode/hold/keyboard routing,
provider resource requirements and full physical timing/IO.
The isolated trusted fixture does not authorize the real HPS
register or physical boot paths.

## Original .hack package, file-only

`Software/tools/atlas_classic_rom.py input.hack new-output-dir`
accepts 1–32768 original 16-bit ASCII A/C instructions (LF or
CRLF), rejects extension prefixes and malformed/oversize input,
and zero-pads to exactly 32768 little-endian words. Produces
`classic.bin` and `classic.json` with SHA-256, lengths, mode,
page count and explicit no-physical-access marker. Independent
verification checks the exact digest and all instruction prefixes.
The manifest is integrity metadata, not authorization or a
trusted boot pin. Never load it through the native OS file grant.

The golden original source is assembled by hackasm, packed by the
actual builder, checked against its digest, and used by the real
CPU RTL fixture (98,356 checks / 13 retirements). Hack+ and six
mutation fixtures also pass. Four builder test groups exhaust all
65,536 possible instruction prefixes, bounds, exact payload,
wrong digest and malformed input. This is an offline package;
protected host transport and board acceptance remain open.

## Isolated ATC1 transport candidate

`atlas_classic_transport` wraps the unchanged ATO2 engine and
uses its real SHA-256 readback. It has a distinct ATC1 capability,
a one-page-only contract, and a trusted Classic-only lease with
an independently supplied digest. The untrusted BEGIN digest must
match the bound digest; writes reject extension instruction
prefixes. No request is accepted on cold reset with a stale high
lease. A sampled low lease followed by a fresh assertion in
Classic is required; a mode or digest change immediately blocks
execution and cancels pending responses, and restoring the old
mode or digest cannot revive that lease. An independently
validated user-selected digest may be supplied by a future
trusted host supervisor; its provenance is not proven by this
fixture, and a candidate's JSON is never authority.

The exact assembled .hack payload is staged and checked through
the real ATC1, original SHA engine, shared 8-page instruction
store in Classic mode and actual synchronous CPU. 721,057
checks, 131,088 typed transactions, 13 actual retirements.
A legal-prefix but changed ROM word supplied identically on
write and check is rejected at the computed SHA, no publication.
Eight compiling mutations exercise cold lease, extent, digest,
encoding, pin/mode withdrawal, stale reactivation and zero
pin (two deliberately redundant guards). Existing ATO2 source
unchanged, no separate real hardware instantiation or resource
claims; the future integrated profile should avoid duplicate SHA
engines by sharing the logical transport with a mode selector.
No HPS mapping, native file grant or physical authorization.

## Full-core source candidate, separate mode conduits

`atlas16_top` now has `CLASSIC_OVERLAY_CANDIDATE=0` by
default. Only the explicit eight-page overlay + typed HID
profile can activate it. SW0 is still selected only after
board reset. In Classic the shared physical instruction store
is driven by the independent ATC1 command/hold/proof inputs;
the native ATO2/AFSM loader inputs and old raw mailbox
read/write and CPU HALT/RESET are not accepted. CPU release
also requires ATC1 proof; absence of proof holds store and
CPU. This is a trust-boundary port, not a physical host
authorization. The Classic keyboard has a separate trusted
valid/data input; invalid returns zero instead of native
fallback. Native mouse fields and all extension selects are zero
in Classic. Native mode selects only the original loader/HID,
ignores Classic abort/key signals. Board selection, separate
provider leases, common SHA-engine arbitration and physical
addresses remain to be integrated and qualified.

`Tools/test_atlas_classic_top.py`: original assembled .hack
digest 88ad1199b50929f4d58dd3af6c15f65d93d3fbf1d043c7fb5eff52ff77605d71,
actual ATC1 + real complete Atlas-16 core with document/sector/
native 720p/typed-HID parameters; 328,025 checks, 65,540
commands, 101 actual retirements. Independent Classic keyboard
into RAM and Screen; reads/writes at mouse and selector
addresses inert; audio, IRQ and native file authority inactive;
old raw mailbox HALT and native loader cannot enter Classic;
SW0 change without reset ignored, lease withdrawal revokes
image, reset selects Hack+, native eight-page begin/write/abort
works despite Classic transport abort. RED missing parameter,
separate RED raw legacy HALT accepted before gating, GREEN.
Native Hack+ real HID guest 40 checks with Classic opt-in and
hostile inactive Classic conduit; previous default test also
passed. Simulation-only Icarus compatibility alias for existing
CPU struct input, unchanged CPU HDL. Screen backing RAM checked;
independent 720p Classic scanout test remains the separate pixel
oracle. No claim of new FPGA fit or physical operation.

## Independent Classic typed host client

`atlas_atc1_loader.c` accepts only the 65,536-byte flat Classic
image with an independently authorized SHA-256 and nonzero
lease identity. It validates every instruction prefix and the
complete digest before any callback. The typed adapter has no
physical addresses: observe, submit, reread pending reply,
acknowledge, heartbeat, terminal revoke request. It checks
capability ATC1, Classic mode, bound lease/digest, exact phase,
counts, page count, host hold, actual CPU block and readback
digest on repeated coherent snapshots. The original ATC1 and
ATO2 RTL remain unchanged. A fresh held EMPTY/FAILED lease only;
HALT revokes any prior publication and advances the epoch, then
BEGIN(1) resets counters. Host reads and hashes all 32,768
observed words, COMMIT still held, optional explicit RUN releases
only after the exact checked reply is acknowledged. Failure after
a transport attempt requests terminal revoke once; no retries
or physical hold/drain claims. SHA-256 and every word are checked
independently even though the RTL also verifies its own digest.

Native x86/UBSan and emulated Cortex-A9 OpenSSL fixtures produced
identical results on both synthetic legal words and the exact
original Hack assembly payload used by the real Classic RTL
fixture. 65,539 commands held or 65,540 commands with RUN,
524,314/524,322 coherent-observation callbacks. Seventeen fault
profiles rejected, including stale lease, malformed capability,
unstable snapshots/replies, lost submit/ACK/RUN, premature RUN,
wrong readback and digest; ten compiling weakened variants rejected.
Noncanonical encoding (even with matching digest) is rejected
before any callback. Old held counters reset by BEGIN; epoch
exhaustion and already running lease refused. No new HPS physical
map, supervisor authority or hardware integration claimed.

## Actual host/RTL co-simulation

`Tools/test_atlas_atc1_cosim.py` uses bounded POSIX pipes to connect
the actual C client to the actual Atlas ATC1 HDL, SHA engine,
shared synchronous ROM and original Hack CPU. The test harness
exposes typed snapshots, request/reply and explicit acknowledgement;
it has no device address/mapping. The same golden assembled
original .hack payload and independent pin as the earlier
Classic CPU fixture are used. No simulation backend reimplements
the transport state machine. The host successfully submits and
acknowledges 65,540 commands, observes 524,322 snapshots,
completes in 428,148 logical RTL clocks, and only then does the
original CPU execute 13 instructions to the expected RAM, screen,
keyboard and PC-wrap results. Simulated clock count does not include
physical HPS bus wait or host message overhead.

Three actual RTL fault cases: mode loss and trusted pin loss after
33 commands each; lease withdrawal after RUN response but before
ACK (65,540 submits / 65,539 ACKs). Each requests terminal revoke,
with zero CPU retirements, including the pending RUN case.
The harness verifies controlled revoke state; it cannot claim
physical hold/drain. No FPGA fit, physical provider or device
permission is established.

## Optional one-engine mode-bound board candidate

The existing fitted Native profile is unchanged. This independent
same-SYSTEM-clock candidate shares the original ATO2 transport,
SHA-256 block and instruction overlay between Native (eight banks,
90,112 words, fixed build pin) and Classic (one flat 32,768-word
original Hack image, independently supplied per-lease pin). It
does not instantiate a second hash engine. Native and Classic have
separate typed endpoints and fixed capability IDs, ATB2/ATO2 and
ATC1 respectively. Neither endpoint can observe or consume the
other endpoint's reply, counters of the logical transport or digest.
Only a fresh, exclusive trusted lease after both raw leases are low
may bind a mode. Mode, pin, board readiness or conflicting lease loss
revokes the session without reviving it upon restoration. Native
BEGIN requires exactly eight pages and its fixed digest; Classic
BEGIN requires one page and its independently bound digest, and
noncanonical Classic instruction prefixes are rejected.

`atlas_mode_bound_board_services.sv` connects the existing relative
ATB2 register bridge and native file authority to the shared engine.
Classic has an independent exact COMMIT-held witness and cannot
inherit the native runtime grant, management access, file owner,
document policy or owner identities. The native register aperture
reads zero and ignores writes in Classic. Board readiness loss
resets the lease binding; it must not manufacture a low-to-high
lease from a stale high supervisor signal. These same-clock ports
are not a physical Qsys mapping, CDC implementation, administrator
identity or a real HPS lease provider. The R8 fit and physical boot
profiles are untouched. Resource savings require actual synthesis
and fitting before any numerical ALM/M10K claim.

Direct typed fixture: 1,081,449 assertions, 180,240 commands,
all eight Native banks selected and read, seven compiling mutations
rejected. The actual Classic C-to-RTL co-simulation is repeated
against both the shared engine and the optional board composition:
65,540 requests and exact ACKs, 524,322 snapshots, 428,148 logical
RTL clocks, 13 original CPU retirements and four independent
revocation faults with zero retirements. The separate existing
Classic path remains a regression target.

Actual Native relative ATB2 board-path fixture (not a mock):
180,228 commands for full eight-page write/readback and commit/RUN,
720,986 assertions, real ROM instruction fetch, fresh native
manager/owner grants, immediate revocation and complete masking of
64 native register words on entering Classic. No physical operation
or replacement of the qualified hardware profile.

In addition, the Native status aperture is view-filtered even before
the previous shared-store counters have drained: without a current
Native session its counts, page publication, load and digest status
cannot expose Classic state. The static Native identity is available
only in Native mode. The board fixture rejects stale supervisor lease,
Native register exposure, and old owner identity exposure mutations.
