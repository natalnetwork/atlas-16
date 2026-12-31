# DOS2q — native render-boundary dispatch and precise idle candidate

## Scope and release boundary

This is an experimental, opt-in eight-bank ROM and linked RTL/C test
configuration. It is not a public application SYS, a generalized multitasking
scheduler, a deployed FPGA image, or proof of physical SD/USB durability.
The predecessor is the exact DOS2p protected pending ROM; default profiles,
normal CPU instruction set and production MMIO map are unchanged.

The actual AtlasOS KERNEL_START routine programs the existing timer and IRQ
controller. The real render-complete epilogue enters DOS1D_APP_BOUNDARY.
Owner publication marker 6 follows its existing route. Only an already granted
lease marker 1 and private ARM marker 1 can reach DOS2K_CALL; absent lease
or absent ARM returns to KEY_POLL, invalid ARM under a granted lease traps.
The existing protected request gate checks the complete owner/mode/phase,
selector, descriptors and lengths again. On completion the fixed DOS2K_DONE
returns to KEY_POLL. No test operation places the PC at the resume or done
continuation. The fixture still supplies the initial completed-render proof,
trusted typed request and host owner lease; there is no public source-level
call or app-produced descriptor yet.

## Hold and wake

`Hardware/atlas_file_wait_gate.sv` can assert the existing CPU hold input
only while the linked common pending PC is selected, the independent private
scope is valid, the owner transport is live, the timer configuration is known,
the CPU is outside IRQ context and the transport is queued, claimed or staged.
The synchronous CPU's instruction fetch/execute state remains intact. No
clock is gated and no PC or CPU interrupt is injected by this module.
A valid IRQ or ready/non-waiting transport, invalid scope, revoked owner,
bad timer configuration, or bounded hardware watchdog releases the hold.
The wake must be sticky until that exact PC is left; otherwise a short IRQ
or READY pulse can re-stall the two-phase CPU before retirement.
The pending A/jump pair actually retires into DOS2O_RESUME. The existing
precise IRQ controller and CPU IRQ context preserve original A, D and next PC.
All original native owner/marker/selector and reply/CRC/receipt guards remain.

The RTL integration fixture wires scope from the verified private RAM state and
live endpoint; this is **not** a production top-level implementation using an
unqualified RAM peek. Before deployment the trusted adapter must provide
equivalent state independently, audit hold/IRQ combinational dependencies,
and qualify exact linked PC, reset, owner, mode and IRQ signals in Quartus.
This candidate does not grant the common dispatcher access to the private
bank5 data port. Only the original qualified retired bank5 path accesses it.

## Independent liveness bounds

The existing 5,000-tick modular deadline and 32,767 positive-resume budget are
unchanged. Hold is capped at 65,536 model device clocks per pending visit. If
four consecutive resumes observe no tick progress and the response is still
pending, the native gate cancels and scrubs; the last coherent tick is retained
in existing phase-local scratch (4506 low, 4507 high, 4508 stale count) and
reset when progress occurs. A valid ready response can still be checked in the
same tick, even after three watchdog wakeups. The four hold periods represent
at most 262,144 model clock cycles plus bounded native wake/validation work,
not a new physical timing guarantee. At 50 MHz, one hold limit is 1.31072 ms.
The hardware watchdog does not decide the result, does not see or touch a
file, and cannot authorize a retransmission.

## Measurement

Final candidate ROM SHA-256:
`66f660dd28abd4c1b40023b9a4659b42305f9195796e1bf08be69118482f7864`.
Common 24,530 of 24,576 words; page5 2,851 of 8,192. No-arm with granted
lease: 20 versus 12 retirements at this cold render boundary, 8 extra;
ungranted render takes 16. The normal KEY_POLL path is not changed.
Full 512-byte block: 38,129 actual retirements including real timer IRQs
and render/return path, versus 38,034 DOS2p fixture and 38,190 DOS2o live
busy-poll candidate. These are similar instruction counts under different
testing contexts, not an actual disk speed claim. All six normal pairs
match the same preceding wire stream and image exactly.

In a single explicit 200,000-device-clock hold of the HPS response (4 ms at
50 MHz), real timer and IRQ logic executed four timer wakes across the
32-bit tick rollover. During that isolated interval the CPU hold was asserted
for 195,476 clocks (97.738%), and 2,262 instructions retired. The transfer
eventually returned successfully to the original application shell. This
is a **model** of idle/wake, not CPU energy or multitasking throughput.
No application event executes while the private file ticket is held.

A lost timer event after actual host COMMIT caused four watchdog wakes and
native failure; the independently verified generation 1 remained recoverable.
The same is true after genuine timer progress followed by lost events.
Three stale wakeups followed by READY were accepted once. Owner, selector,
marker and timer configuration failures are tested; the deadline is exercised
with explicitly accelerated source events (not 5 seconds of physical time).

Isolated gate: Icarus 38 direct checks; nine compiling omitted conditions
detected. Generic Yosys 0.52 synth/ABC LUT6 proxy: 30 LUT6 + 18 FF,
zero memory bits, check no problems and SCC zero. To reproduce:
`read_verilog -sv Hardware/atlas_file_wait_gate.sv; synth -top atlas_file_wait_gate -noabc; abc -lut 6; check; scc; stat`.
This is not a Cyclone V ALM count, target fit, Fmax or power measurement.

## Next acceptance

A real ATX3 app must create a bounded, typed request through the interpreter,
not directly write the native descriptor or supply host credentials. Staged
request must remain bound to the committed event, owner, generation, mode,
buffer and result lifetime. A failed/interrupted event cannot cause I/O.
No public service ID or language binding is allocated until those checks,
public receipt and trusted HPS mount/boot are validated. See the separate
[app envelope design draft](atlasfs_app_envelope_draft_v1.md).

The six compiling linked native omissions (render hook, lease gate,
autonomous resume, actual return, stalled-time bound and last-tick refresh)
were rejected by their passing-control CPU tests with specific behavioral
assertions. The stalled-bound omission caused six rather than four watchdog
wakes; the missing last-tick refresh failed the lost-event-after-progress
case. The earlier unmodified DOS2p candidate also failed the new actual
render-boundary submit test as expected, without sending a frame.
