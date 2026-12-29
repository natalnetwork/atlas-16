# M6n2d10c/d — bounded host frame service and explicit offline TX handoff

The portable frame service composes one serialized RX or TX frame across
one lane service and its single packet runner. It does not own real
network interfaces, sockets, TAP, memory maps or privilege. A trusted
external provider must establish an exclusive continuous ingress lease,
non-reused session/generation, and bounded bus callbacks. The current
code only permits explicit local frame gathering and a recorded outcome;
no external transmission is called from this service. A caller must not
interpret reading the handoff as permission to send.

## RX (host to guest)

- Queue one 60..1514-byte FCS-free frame by copying into a fixed private
  buffer. Allocate a nonzero monotonic RX sequence; no wrap/reuse. The
  original caller buffer can change without altering the transfer.
- Send exactly one BEGIN, ordered BYTE messages with LAST iff final,
  then one COMMIT (the actual guard holds the LAST byte until COMMIT).
- Distinguish a known descriptor rejection (no known RX result owner) from
  accepted descriptor followed by a true terminal. If a BYTE or COMMIT
  is definitively rejected, do not replay it; observe the exact RX
  terminal because an early hardware result may have occurred.
- Poll only passive view ACQUIRE on lane 2 using fresh tokens; the actual
  sequence, result code and transport reason must be legal. After exact
  released view, send RX ACK (lane0 actual op4) once, wait for its actual
  command result, then expose the terminal. PRX code7 without accepted
  COMMIT, or with a contradictory transport reason, is a fault rather
  than a fabricated success. No ACK of a different sequence.
- No implicit abort, recovery or retry on timeout, ambiguity, lost
  authority, stale/malformed data, or rejection of final actual ACK.
  Fault is sticky; the independently authorized supervisor must reconcile
  the underlying NIC and transport ownership.

## TX (guest to host)

- Discover a complete TX descriptor through passive lane3 view, requiring
  nonzero actual ticket and 60..1514-byte length. Known ACQUIRE refusal
  means no descriptor obtained, not definitive proof the NIC is idle.
- For each ordered index, issue one actual TX read command on lane1 then
  poll lane4 ACQUIRE until the matching ticket and index are available.
  Validate all three words before the consuming RELEASE. Capture the byte
  in the service's fixed private array only after the actual view release.
- After all bytes are consumed, issue actual TX snapshot release through
  lane1. No guest completion is performed by view release, snapshot
  release or snapshot copy. The guest may have rewritten its source RAM;
  gathered private bytes remain immutable.
- Enter TX_HANDOFF with local ticket, length and read-only frame copy for
  the same generation/session. Repeated copies are local observations,
  not multiple sends. The service has no callback to send to a sink.
  While waiting, `step` performs no bus I/O and consumes only its budget.
- A separate, trusted provider must independently fence any external
  effect, including potential guest STOP/cancellation races between
  snapshot release and actual wire submission. That provider does not
  exist yet; this API cannot guarantee liveness or exactly-once external
  delivery after a crash. It must track the exact ticket and never send
  twice after ambiguous external effects. For a known definitive local
  sink outcome, record SUCCESS or FAILURE exactly once with the matching
  ticket and current ownership. Wrong ticket rejects; changed authority
  faults. UNCERTAIN deliberately faults without an actual completion.
- Only then issue one actual TX COMPLETE message with the recorded result,
  and expose success/failure **of the local NIC completion** after actual
  command acceptance. If hardware has cancelled the ticket, reject/fault
  rather than repeating or synthesizing PTX/TXE. No wire delivery claim.

A frame service owns all five lane token ledgers over its lifetime; RX and
TX sequentially reuse them without reset. It does not yet support parallel
full-duplex frame work or scheduling fairness. Each step is bounded by the
shared packet runner's 22 bus transactions and the overall caller budget;
actual bus callbacks need their own real-world timeout. A per-byte word
protocol has high overhead; this correctness baseline is not a link-rate
qualification. A later reviewed burst/FIFO/buffer transport may be needed
for physical throughput. Fixed storage is one 1514-byte buffer; bytes are
zeroed on DONE/FAULT (not cryptographic erasure against compiler/hardware
forensics). The real HPS service, authorization provider, boot lifetime,
physical CDC timing, Ethernet frame backend and ETH0 remain open.

## Tests

- RX C exact scripted register fixture: 670,533 assertions, minimum, odd and
  maximum frame, mutation after private copy, exact LAST, sequence and
  lane token progression, known descriptor/byte/commit refusals, early
  real terminal, wrong sequence and impossible early PRX, ACK rejection, budget and
  changed ownership. No fabricated result.
- TX C exact register fixture: 1,100,211 assertions, minimum, odd and maximum
  immutable snapshot, repeated read-only copy and no bus I/O in handoff,
  exact ticket/index before consume, known descriptor refusal, release
  refusal, success/failure/uncertain decisions, duplicate record refusal,
  rejected completion, changed generation and reuse for RX. ASan/UBSan
  passes (leak detection disabled due execution sandbox, no allocations).
- Actual C/three-clock NIC RTL co-simulation uses real guest registers,
  remote DMA RX header/data/FCS, IRQ, source overwrite and actual PTX/TXE.
  Handoff decisions are explicitly offline test fixtures, not a wire sink.

Portable target evidence: GCC 14.2 cross-compiled all five production
modules to ARMv7/Cortex-A9 hard-float EABI objects and statically linked
all six register/packet/lane/RX/TX/loopback fixtures. QEMU user-mode
Cortex-A9 10.0.13 executed them with the same assertion counts as native
x86-64. This is target instruction-set / ABI emulation only, not a
physical DE10-Nano or HPS kernel/ETH0 test. GCC static analysis of all
five production C modules completed without diagnostics. Reproduce with
an installed ARM hard-float cross compiler and QEMU:

```sh
python3 Tools/test_atlas_ne2000_frame_services.py \
  --cc arm-linux-gnueabihf-gcc --qemu-arm qemu-arm
```

Final extended real logical three-clock NIC stress: 6,781,012 checks,
2,378,712 relative reads, 914,766 writes; max accepted and filtered
1514-byte RX, exact RX FCS, max 1514-byte TX private snapshot after
SRAM overwrite and explicit local offline loopback. 101,264 RX
steps/four frames, 81,620 TX steps/four definitive decisions.
No actual network interface or physical speed qualification.
