# AFSM — typed HPS-only file supervisor, source candidate

Goal: connect the loader lease, independent ROM guard and managed owner
proposal to one explicit HPS administration endpoint. It never grants
permission by writing a raw trusted output. The Hack+ CPU, userspace
applications and ordinary AFSB/AFGE clients must have no access to this
port. Trust boundary: the dedicated privileged host driver/daemon and
boot profile; not a malicious HPS root, which can reconfigure the FPGA.
The latter and cross-power-cycle replay resistance are not claimed.
No absolute physical map, generated vendor evidence, driver or hardware
access is provided by this specification.

The endpoint is synchronous to the board SYSTEM domain. A separate
source-only HPS LW Avalon connection is proposed at relative 0x40880
(128 bytes; not an absolute physical address) and will be reviewed against generated
clock, reset and exclusive fabric inventory. A full single 32-bit word
access is mandatory. Address numbers below are relative *word* indices.

| Index | Read | Write |
|---|---|---|
| 0 | 0x4d534641 (AFSM, little-endian) | forbidden |
| 1 | 1 | forbidden |
| 2 | independent status bits | forbidden |
| 3 | next command sequence (24 bits) | forbidden |
| 4–8 | zero | stage boot low/high, lease low/high, owner |
| 9 | zero | (sequence << 8) or opcode |
| 10 | last result (0 initial, 1 accepted, 2 denied, 3 malformed, 4 loss) | forbidden |
| 11 | last consumed sequence | forbidden |
| 12–16 | actual board authority boot low/high, lease low/high, owner | forbidden |
| 17 | actual loader phase | forbidden |

Status bits: 0 board ready, 1 overlay session ready, 2 actual loader
lease, 3 overlay device drained, 4 ROM trusted, 5 core held, 6 actual
management access, 7 actual owner enabled, 8/9 both distinct file port
drains, 10 native owner live, 11 grant active, 12 native armed, 13
sticky loss, 14 loader requested, 15 manager requested, 16 owner
requested, 17 bus armed, 18 pending authority observation. Unused bits
are zero. Actual authority fields may be stale while bit 7 is clear;
never use them as a grant without independent live checks.

Commands: 1 CLAIM_LOADER (held EMPTY phase, fresh overlay session and
device drain); 2 HEARTBEAT; 3 START_MANAGER (actual verified RUN, both
file ports drained); 4 START_OWNER (manager live, actual verified RUN,
both drains and no active/armed owner; all five staged fields required,
nonzero boot/lease/16-bit ID, strictly increasing boot/lease);
5 STOP_OWNER; 6 STOP_MANAGER; 7 STOP_ALL (sticky closure until reset).
No other commands. Owner fields are immutable while requested; staging
is allowed only under a live manager without a requested owner. Every
valid sequence is consumed, even when denied, and clears stage-valid
bits. A syntactically valid but inappropriate command is denied; malformed
bus accesses, unsupported commands, wrong sequence and exhaustion fence
all authority until coordinated reset. A held request after reset cannot
be processed until actual idle. Heartbeat exclusively refreshes the
loader timeout (default 250,000,000 SYSTEM clocks, 5 seconds at 50 MHz);
claim initializes it. Timeout and lost session/actual lease/verified run
dominate writes and revoke all authority. No automatic regrant.
Manager and owner commands have a two-clock observation window to give
the existing registered board guard time to accept the edge. Failure or
later loss drops the request; read-back is actual board authority, not
staged fields. A new owner number is consumed on a valid publication
attempt even when downstream acceptance fails. Recovery attestation is
the cooperating privileged command, never a proof of durable journal
recovery by itself. The host must publish only an actual managed C plan
and separately check the readback and native service before activation.

Implementation plan: write behavioral test with actual existing board
authority. Prove reset hold, exact verified RUN, both drains, partial
stage, monotonic identity, observed readback, timeout, malformed/replay,
immediate withdrawal. Then implement the separate module, test its
compiling mutations, add an opt-in source-only shell/Qsys path without
altering the previous profile; keep no-fit/no-MMIO restrictions. Later
implement real root-only driver and managed C client and perform vendor
generated review. Guest ROM and previous hardware profiles remain
unchanged throughout.
