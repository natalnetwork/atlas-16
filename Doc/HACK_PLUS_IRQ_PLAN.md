# Atlas-16 Hack+ IRQ architecture — implementation scope

Approved as a Hack+ extension, to be implemented after the current color
graphics deadline work and before finalizing the native kernel ABI.
This records requirements, **not an implemented interrupt ABI**.

## Goals

- Maskable interrupt controller, latched pending sources, priority selection,
  vectoring and deliberate return-from-interrupt semantics.
- Initially non-nested handling: one precise saved context, no implicit
  re-entrant interrupt while the handler is active. Source priority and
  pending capture are independently tested.
- Graphics: VBlank/frame boundary, blitter completion (including explicit
  error distinction). Audio: PCM buffer refill/underrun (events must be
  defined by tested audio DMA), timer periodic event, and later I/O (UART,
  MIDI/input/mailbox as appropriate). Use held event/toggle or checked
  pending capture across clock boundaries; never unsynchronized narrow
  pulses.
- Return from handler restores interrupted A, D and the next PC, including
  a taken branch and simultaneous A/D/M destination on last retired
  instruction. Interrupt entry only at architectural instruction boundaries,
  never in FETCH-only or an unresolved bank transaction. CPU hold/fault,
  loader reset, shared reset and mode transitions must be explicit.
- Classic mode: IRQ registers inert, interrupt mechanism disabled, original
  ISA/ALU/ROM/SCREEN/KBD and exact architectural traces preserved.

## Decisions to make before implementation

1. Allocate noncolliding reserved MMIO region from Spec/memory_map.json for
   mask, pending/status, enable, vectors, source clear/ack and return
   control. Do not change existing symbols or addresses.
2. Choose precise entry/return convention. Preferred direction: dedicated
   interrupt context registers and a controlled return operation (either a
   documented Hack+-only MMIO command with retirement priority or a deliberately
   reserved instruction). Compare effects on compiler/assembler and Classic;
   do not silently reinterpret an existing legal Hack instruction.
3. Define whether pending is sticky until explicit acknowledge, source
   level-sensitive/reassert behavior, deterministic simultaneous-source
   priority, enable/reset values, vector width and initialization. Keep
   source-specific status separate from the pending mask.
4. Define privilege model only as needed by Atlas OS. No requirement for
   a general-purpose nested/preemptive CPU extension in first implementation.

## Ordered acceptance gates

- A standalone controller with deterministic pending/mask/priority/ack
  tests, source CDC contract, collision-free generated register map.
- Precise CPU entry and return in RTL with independent reference traces
  (A/D/M/jump, saved next PC, synchronous ROM fetch and hold). Pending event
  during external memory RMW/WAIT, error, reset, or another handler.
- Top wiring into actual timer and verified graphics events; audio/I/O only
  when those events are defined and tested. Check no lost/repeated
  completion, no invalid CDC, no periodic assertion in Classic.
- Classic full CPU/ROM/addressing/runtime/assembler regressions unchanged;
  separate Hack+ ISR program tests and eventual runtime/assembler extensions.
- FPGA synthesis/timing and actual hardware execution separate from logical
  gate. No interrupt-ready kernel ABI until precise CPU/controller semantics
  are verified.

## Roadmap ordering

The graphics burst/deadline work remains first, then IRQ controller and CPU
integration before the OS kernel. Audio and I/O sources can be connected as
their device contracts are validated. No current interrupt support is claimed.
