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

## M4a1 — proposed isolated-controller register / handshake contract

0x6470–0x647F is within currently reserved space (canonical map not
changed until MMIO integration). No existing symbol/address is reused.

| Word | Proposed register | Semantics |
|---|---|---|
| 6470 | IRQ_CTRL | RW global enable bit0, reset 0 |
| 6471 | IRQ_MASK | RW source enable bits7:0, reset 0 |
| 6472 | IRQ_PENDING | RO latched source events |
| 6473 | IRQ_ACK | WO write-1-clear pending, simultaneous new event wins |
| 6474 | IRQ_STATUS | RO bit0 in_service, bit1 irq_valid, source bits10:8 |
| 6475 | IRQ_RETURN | WO bit0 return request, only when in service |
| 6476–6477 | reserved | RO zero, writes ignored |
| 6478–647F | IRQ_VECTOR0–7 | RW 15-bit word-PC, high bit ignored, reset zero |

Fixed priority low bit first: 0 audio underrun, 1 audio refill, 2 timer,
3 VBlank, 4 blitter error, 5 blitter done, 6 UART, 7 input/mailbox.
These are synchronized source event inputs only; none is physically
wired by M4a1. Latched pending captures events regardless of masking;
software ACK is required (accept does not clear), and a same-cycle
event always wins over ACK. No nested interrupt. IRQ_VALID/vector/source
use registered pending/mask/enable; suppress acceptance on any
IRQ-control MMIO write, so disable/mask/ack/vector updates take effect
before a new interrupt. CPU may accept only on a precise retirement
boundary with no unresolved external transaction. IRQ_RETURN is a
request, not a context restore or state clear; CPU must later assert
return_commit precisely when context is restored. Context A/D/PC
and CPU gate implementation follow separately. Mode reset/Classic
clear/inhibit all controller state. No kernel ABI declared final.

## M4a2 — proposed precise CPU entry/return

Optional CPU parameter IRQ_EXT (default 0) and mode gate. A normal
retiring instruction always performs its normal M-write (old A
address, result). If irq_valid at that retirement, save **post-
retirement** A and D and normal next PC (taken branch uses old A,
increment wraps at 15 bits), then replace PC with vector. Handler
begins with these post-retirement A/D; one context only. No interrupt
entry on FETCH, hold, unresolved bank access or bank fault.
IRQ_RETURN is an ordinary Hack+ MMIO write: at that instruction's
retirement, restore saved A/D/PC instead of handler next-state;
the return-register MMIO store is still performed. Return has
priority over new entry; no nested entry while context held.
CPU/loader reset invalidates context and resets the connected
controller to avoid orphan in_service; board/mode reset also.
No new instruction encoding, no change to Classic assembler.
CPU still needs actual top/controller integration after independent
instruction traces. IRQ_CTRL/MASK/vector writes cannot trigger entry
on their own retirement because controller suppresses irq_valid.

## M4a3 — implemented logical MMIO / source wiring

Canonical map now actually reserves 0x6470–647F to IRQ MMIO, 14
registers/symbols (holes 6476/6477 read zero and ignore writes).
Controller reset follows CPU/loader reset so saved context and
in_service never orphan. Board/mode reset also clears source state.
Timer bit2 is the actual countdown-expiry event (not sticky OVERFLOW
level; repeat expiration still event). VBlank bit3 is pixel-coordinate
0,480 toggle, synchronized via two system-domain stages, one pulse
per raster frame; source reset is board/mode not CPU-only. Blitter
bit4 actual invalid start or error completion; bit5 actual successful
last-word completion, not sticky failed or busy level. Audio bits0/1
and UART/input/mailbox bits6/7 are held inactive until corresponding
device event contracts. Standard timer and blitter status retain
their existing independent semantics.

Actual HPS ROM-loaded ISR tests on both default-unavailable and
opt-in XSD-model Top: timer expiry and representative actual raster
VBlank boundary enter separate vectors and return exact A/D/nextPC;
blitter error vector in unavailable mode and successful blit vector
on XSD mode. ACK/W1C + source disable verified; no spuriously repeated
events, Classic inert, CPU reset clears context/controller. Physical
CDC placement, IRQ input/output timing, audio/I/O wiring and hardware
execution remain open.

## M4c1 — actual UART IRQ source6

The UART's one-byte RX mailbox is consumed only by retired MMIO data
reads; retired status reads clear sticky framing/overrun/TX dropped
flags; fresh errors win. Busy TX writes ignored with sticky TX drop;
TX_READY reflects actual idle. RX complete/error and TX complete/drop
are synchronous events into IRQ6; when concurrent they coalesce.
HPS-loaded real CPU program sets vector6/mask, reads UART data/status,
ACKs pending and returns, preserving interrupted A/D/PC. Classic
peripheral reset/gating unchanged. Actual UART physical GPIO not tested.
