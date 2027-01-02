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

## ADPC1 — native CPU capture and GUI parser (cold fixture)
The explicit experimental page5 receiver adds a single common gate to the
unchanged page0 GUI parser. ROM SHA-256
`887d70afbd652fa51c363da0d0e43f80e9388a3bd39dff85f89c8474347d1ffd`.
Common 24,562/24,576 words; page0 8,191/8,192; page5 6,330/8,192.
The original profile is unchanged; ADP1's existing C entry still checks
its original pin, with a separate named capture-fixture entry pinning ADPC1.

The fixture-only CPU word window uses 0x66e0..0x66e3 (not a canonical
allocation): STATUS bits 0 ready, 1 data ready, 2 joint capture complete,
3 sticky fault; INDEX, read-only DATA, ACK. The guest has no way to release
the page or assert verification. Exact retired instruction PCs are derived
from the linked image. For each index 0..103 the independent capture scope
observes a zero actual destination, stage request, exact data read, write
to 3616+index, actual local readback, then matching ACK. No altered
index, PC, owner/context, or untrusted code can mint a capture proof.
IRQ/context loss masks data immediately. A failed native capture halts
in a bounded fail-stop loop and may leave an inaccessible partial RAM
prefix; production recovery must scrub the owned prefix without returning
it to the app. No automatic rearm from the failed capture.

The native CPU executes a real common selector gate from page5 to page0
and runs the existing GUI parser until its DRAW entry. The independent
stage is released only by the test supervisor after verified native
capture and parser admission. This is not a complete modal admission
lifetime: production must independently bind the completed native page
to its intent and selected row until a decision, including trusted
retirement, page immutability, cleanup/scrub and cancellation. No normal
F6/F7 route to this receiver, verified live HPS notice/expected-metadata
transfer, physical MMIO allocation, full physical rendering, or file
dispatch has been added by ADPC1.

Evidence: direct native CPU/overlay/stage simulation nine cases,
246,285 checks (four good profiles/pages; five fail-stop cases).
Actual C producer through the asynchronous HPS register window,
CPU-clock stage, real loaded/read-back ROM, independent capture scope,
and native GUI parser: 13 cases at three clock ratios, 1,395,821 RTL
checks. Twelve independent scope scenarios including wrong PCs,
wrong addresses/data, loss/IRQ and post-capture modification: 618 checks.
Host and Cortex-A9 QEMU: identical 4,209 callback events each, same
108,303 RTL checks and actual GUI parser result. An accepted transport
ACK whose callback is lost gives identical 146 events each; no
publication, no native copy, 106,908 RTL checks each. Only the exact
fixture ROM was run, not a deployed or timing-qualified FPGA image.

## ADM1 — native modal provenance lifetime (source-only)
A once-verified page is no longer dependent on the transient stage's
published flag. A dedicated admission scope observes the exact retired GUI
entry and independently verified native capture. It allows a trusted
stage-release acceptance only in that state. Thereafter the exact bound
notice/context remains live until the independent retired choice witness
produces a matching proposal and the actual GUI code clears/read-verifies
all 115 consecutive words 3616..3730. A final trusted result ACK is gated
until both scrub and gate relinquishment complete; a denied parser may
scrub but cannot produce a proposal. Owner/context change, unexpected
write, premature release or ACK, IRQ and trap revoke; no physical grant.
The downstream witness's masked pending output is absent from the
combinational page_verified cone, preventing a feedback loop.

440 individual scope checks. Seven actual instruction-model renderer
traces from the previously verified OfficeDialog1 profile replayed with
both scopes jointly wired: 4,508 events, 3,498 checks. Three normal
selection/cancel proposals survive table scrub and exact ACK; owner loss
before/after choice and unowned entry fence; malformed page is refused
and cleaned. Coverage begins at the cold fixture's GUI entry; the
actual ADPC1 transport is proven separately through parser admission.

**Resolved test-harness defect:** the initial ADPC1 full-render regression
reported 90,077 differences. The test accidentally reassigned the pixel
oracle to the tuple of 90,112 prior ROM words in its new capture-profile
branch. A type/size assertion before opening the modal reproduced the
defect; the corrected test separates prior/candidate ROM words and the
409,920-byte initial framebuffer. Eight ADPC1 renderer cases now pass the
same exact pixel oracle, including normal OPEN, SAVE selection and cancel,
empty, malformed, owner drift before/after choice and unowned entry.
All 5,526 actual scope events replayed with 4,174 checks. No ROM, RTL,
or rendered output needed changing. Normal F6/F7 admission and production
integration remain open.
