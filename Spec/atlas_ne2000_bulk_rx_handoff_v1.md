# M6n2d13b — sealed local RX handoff to actual guard
An optional RX-only synchronous composition (no TX, external MMIO,
CDC or ETH0). Preserve the stage and existing host RX guard unchanged.
A wrapper multiplexes the block-stage port between the tagged external
uploader and exclusive local scheduler. A separate exact-tag launch
captures frame ID and length; a real stage STATUS must first prove the
matching sealed length. No NIC BEGIN on incomplete/mismatched upload.
The scheduler then BEGINs exactly once, reads words, streams little
endian bytes with the exact last flag, COMMITs exactly once and exposes
only the actual guard's terminal to matching readers. ACK occurs only
on the exact reader's result handshake; local snapshot is dropped
after terminal ACK. Local validation errors are visibly distinct
from actual NIC terminal. No externally issued stage operations while
scheduler owns it. Authority loss masks the output and revokes actual
session immediately, independently of local stage discard. Accepted
NIC commit remains with its original writer until real drain. A fresh
session must pass the existing high-water and drain/peer checks.
A trusted coherent clock-domain authority source is a prerequisite.
The session ID, lifetime and lease are bound at successful open;
a changed identity cannot inherit the old session. No default
production deadline increase. Verify through real guest registers,
ring bytes/FCS/IRQ and guard with independently generated packets,
including revoked pre-/post-commit, stale readers and maximum frame.

## Interface and ownership

The wrapper uses the existing stage operations 0..5 with independent
full 64-bit lifetime/lease/session request and response identities.
Launch has its own ready/valid path (frame ID and length included).
A mismatched identity is denied; an outstanding stage response or a
simultaneously offered upload blocks launch. The exact terminal
reader has three independent tags; no wrong reader sees or retires
the result. No response data is exposed outside a valid terminal.
`terminal_local_error=1` denotes preflight or guard BEGIN rejection;
it has no actual NIC terminal code. The stage remains available
after a local error. Otherwise terminal_code and terminal_transport
are the original guard outputs, and ACK then DROP retires the stage.
All fields currently are local signals, not assigned physical addresses.

State sequence: IDLE → CHECK_SEND/WAIT → BEGIN_SEND →
READ_SEND/WAIT → BYTE_SEND (repeat per word) → COMMIT_SEND →
WAIT_RESULT → DROP_SEND/WAIT → IDLE. External upload cannot use
the stage while the scheduler owns it. A stopped/filter/busy/timeout
terminal can end the byte loop early; a pending private READ finishes
before ACK. A read fault after accepted BEGIN requests explicit abort.
Withdrawal/changed lease masks stage and terminal immediately and
quiesces the existing actual session; only its own guard can drain
an accepted NIC owner. This wrapper's private busy flag can clear
earlier than actual drained. Old session IDs remain non-reusable
even on a fresh lease. Session-opening proof remains external.

## Measured logical verification

- Actual unchanged RX guard, session, frame writer, guest registers and
  SRAM, default 4096-clock source/claim deadlines. 177,375 assertions,
  six complete 16 KiB guest SRAM scans, exact separate zlib FCS oracle
  for 60/61/63/1514-byte frames including ring wrap.
- 8 real BEGIN, 1,824 accepted guard bytes, 6 COMMIT, 6 ACK.
  Two invalid local preflights have zero actual BEGIN. Stopped real
  terminal, wrong high identity bits all tags, pending hidden reply,
  competing DROP, actual guest DMA claim timeout (no PRX, unchanged SRAM), replay, six-byte precommit revoke (no publication),
  postcommit revoke (actual writer/IRQ retained) tested.
- Maximum time between accepted source beats: 3 local clocks; maximum
  launch-return-to-terminal observation 9,877 clocks including actual
  maximum-frame writer. At a hypothetical 50 MHz that is 197.54 us
  plus upload and other latency, not a physical rate measurement.
  No external bus throughput or line-rate claim.
- 16 deliberate binding/control/data mutations rejected. Generic
  flattened Yosys check: one additional 379x32 synchronous word RAM,
  all actual RX guest/stage memories retained, no SCC/latch/undriven
  nets. Unchanged block and RX guard frontend regressions 3,432 and
  199,604 checks, 11/6 mutants. No Quartus fit.
