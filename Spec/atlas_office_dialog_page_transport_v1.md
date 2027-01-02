# ADP1 — protected dialog page transport (source-only)
This is a candidate delivery mechanism for OfficeDialogChoice1. It does not
allocate a physical address, change the deployed image, grant file access,
dispatch OPEN/SAVE, or demonstrate native CPU capture. The independent
authenticated dialog scope and trusted capture/release supervisor are inputs.

## Protocol
The ordered transaction is BEGIN, 104 WORD writes, 104 READBACK reads,
PUBLISH (210 exchanges). Each exchange binds the local independently
observed context: boot and generation (64 bits each), owner (16), profile
and mode (8 each), bank and SAVE (1 each), page serial and ticket (32 each),
first row (9), row count (3), key sequence (16). A new pair of serial and
ticket must be strictly greater than the last pair within the reset epoch.
Header and modulo-16-bit checksum are checked by the stage. The producer
also validates exact SHA-256, the canonical page structure and padding,
names and extension, and compares every actual readback word to its
immutable source copy before PUBLISH. The stage has one synchronous
104×16 RAM port; it does not write native RAM.

Relative HPS 32-bit word offsets, not physical MMIO addresses:
| Offset | Register | Contract |
|---|---|---|
| 0 | CAP | read 0x31504441 (ADP1) |
| 1 | STATUS | bits 0 ready, 1 busy, 2 valid, 3 OK, 4 fenced, 5 live, 6 armed |
| 2 | CMD | op [2:0], index [14:8], data [31:16], reserved zero |
| 3 | GO | nonzero strictly increasing nonce |
| 4 | ECHO | exact reply nonce |
| 5 | REPLY | op/index/data with reserved zeros |
| 6 | ACK | exact nonce consumes transport reply, not a native capture or grant |

Full-width exclusive reads/writes only. Distinct request/reply CDC mailboxes
carry individual words; no asynchronous combinational page buses. Context
loss masks reply data, prevents retries in an ambiguous transaction, and
scrubs staged contents. Release requires independent capture verification.
Native stream must read indices 0..103 in order, with separate scope live;
its output is masked on scope or bound-context loss. Scrub covers all 104
cells including reset and release. A fault is reset-only; ordinary release or
revocation does not permit stale ticket reuse.

The C producer pins the existing OfficeDialog1 ROM fingerprint and requires
independent current-context and published observations. A new ROM profile
must be requalified explicitly (not silently repinned).

## Evidence and limits
Icarus actual stage: 10,291 checks, 1,063 host transactions, 7,911 cycles.
CDC at half-period ratios 7:5, 3:11, 11:3: 25,014 checks / 2,529 HPS
transactions total. C + actual HPS register window + asynchronous CDC +
CPU-clock stage RAM: 59 checks, 13 fault classes, seven malformed bus sequences,
mutable-source defense and clean repeat. No Quartus RAM inference, placement,
TimeQuest, physical transport, native CPU page capture, real grant, or file
operation has been verified. Existing RC candidate remains unchanged.
