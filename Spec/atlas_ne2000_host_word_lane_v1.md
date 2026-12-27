# Atlas16 NE2000 bounded host word lane (M6n2d2a)

This is the synchronous, transport-neutral **command assembly**
layer, not an allocated HPS register address, CDC crossing, live
network service or guest NIC interface. The actual full NIC
session and its two message fences already exist. The lane
assembles one complete 32-bit-word envelope and offers it exactly
once to a local message fence. Separate RX and TX lane instances
will eventually permit independent traffic. The current milestone
implements and verifies the reusable lane against a controlled
peer and the real session guard; the two-lane/NIC composition
and host output readout are separate steps.

## Word format and identities

Session is supplied by the actual session supervisor, **not**
taken from a packet or from mutable staged words. Each local
word request carries exact 64-bit session and independent
64-bit nonzero command token (transport identity). Token
high-water advances when BEGIN accepts, regardless of later
cancel, reject or completion. A token never wraps or repeats
within this lane/session. This is separate from the actual
NIC's RX sequence and TX ticket. RX and TX tokens are distinct
namespaces. A fresh accepted administrative session resets
the token high-water. Across volatile resets the trusted
external supervisor must prevent session identity reuse or
prove complete external drain.

The parameter PAYLOAD_BITS defines a little-word-order vector:
word 0 contains bits 31:0, word 1 bits 63:32, etc. Final unused
bits must be zero; no silent truncation. Proposed local
envelope layouts (no MMIO address or bus encoding assigned):

| Direction | Bits | Field |
|---|---:|---|
| RX | 63:0 | actual sequence |
| RX | 79:64 | length |
| RX | 95:80 | index |
| RX | 103:96 | data |
| RX | 104 | LAST |
| RX | 107:105 | opcode |
| TX | 63:0 | actual ticket |
| TX | 79:64 | index |
| TX | 80 | definitive completion outcome |
| TX | 82:81 | opcode |

The actual guard interprets these values, including unused
fields and invalid operations. The transport lane never
interprets Ethernet bytes or directly touches guest registers.

## Ready/valid request and response

All signals in this milestone share one clock. Request holds
valid, session/token, opcode, 16-bit word index, and data stable
until accepted. Response is one registered slot, held until
rsp_ready, echoing the full session, token, opcode and accepted
flag. New operations cannot be accepted while a response is
pending (one total word request outstanding); no combinational
dependency on rsp_ready. The valid-ready edge consumes a bus
operation even when its verdict is reject. Distinguish this
transport response from the actual local message verdict.

| Opcode | Request | Acceptance |
|---:|---|---|
| 0 | BEGIN | idle, exact current session, token > high-water |
| 1 | WRITE | staged exact token, index < word count, word not previously written |
| 2 | SUBMIT | staged exact token, every word written, reserved final bits zero |
| 3 | ACK | exact token, actual message verdict held |
| 4 | CANCEL | exact token, staged before SUBMIT |
| 5–7 | reserved | reject |

Writes may arrive in any order and with arbitrary delays.
Duplicates, out-of-range high-index aliases and wrong keys
reject without changing the existing slot. CANCEL consumes the
token; a fresh BEGIN must use a higher one. SUBMIT freezes
the complete envelope in the same slot and enters OFFER.
The registered offer_valid/payload/session/token remain
stable independent of actual downstream ready until consumed
or session revoked. A SUBMIT response is only **local assembly
accepted**; it is not the local NIC fence's verdict.

On actual peer ready edge exactly one of accepted/rejected
must be true. Enter RESULT and retain code 1 (accepted) or 2
(rejected) with exact session/token until explicit matching
ACK. Both/neither verdict on ready is a trusted peer protocol
fault: hold code 3 and latch FAULT until revocation; no invented
acceptance, no ACK clears FAULT. A downstream local accepted
message does not by itself mean RX committed, TX externally
sent or any other guest-visible terminal. Those distinct events
still use existing fences' result/descriptor/byte ownership.

## Reset and revoke

The real session guard's accepted open edge is the only
epoch install. It supplies the proposed fresh ID; active
becomes true on the following edge. An unannounced active
session change cannot install an epoch. When inactive or
mismatched, all external request/response/offer/result outputs
are masked before the edge; state and old response are
discarded at the edge. There is no automatic command replay.
Already accepted peer effects are not undone, and loss of
an unobserved verdict is ambiguous. A real external transport
must not retry a possibly accepted terminal operation after
session loss. The supervisor must drain both actual NIC
directions in addition to the lanes' local drain. Lane drain
requires IDLE and no outstanding word response; it does not
prove external bridge or NIC ownership has retired. Only
coordinated reset can clear all participants. A finite stage
has no autonomous timeout in this local layer; the supervisor
may revoke a stalled transport, and the actual NIC retains
its independent source/claim deadlines.

For real HPS integration, do not synchronize each data bit
independently. Use a coherent bounded request/response CDC
mailbox with stable payloads or asynchronous FIFOs and explicit
reset/drain/ownership proof. Privileged open/quiesce/abort
must be separate from the ordinary data operations. HPS
register mapping, output snapshots and byte acknowledgements,
persistent session provisioning, actual timer budgets and
wire/sink completion remain open.

## M6n2d2b actual combined local frontend

[`atlas_ne2000_host_word_frontend.sv`](../Hardware/atlas_ne2000_host_word_frontend.sv)
instantiates two actual word lanes, RX index 0 and TX index 1,
and one actual `atlas_ne2000_host_full_frontend`. Flat host
port vectors are packed by lane: low 64-bit slice is RX,
high 64-bit slice TX; op, data, word index and verdict slices
use the respective field widths. Lane-specific request and
response channel timing is independent. Exact session and
payload fields feed the actual guard; its real ready, accepted
and rejected feed the word lane. The actual accepted opening
edge installs both epochs. The combined frontend's opt-in
`ENABLE_TRANSPORT_DRAIN=1` requires both lane drains in
addition to actual RX and TX drain before opening. Legacy
direct envelope mode leaves this optional requirement disabled.

Neither word command result nor its transport ACK consumes
an output event: RX result still requires a separately packed
RX ACK message with actual sequence; TX read still exposes a
keyed held byte on the local interface, consumed by byte_ready;
TX snapshot release and actual definitive completion are
separate actual messages. The next coherent output readback
step must avoid an unkeyed external byte_ready. Local typed
readout is not a physical host bus, and cannot be wired
unmodified across clock domains.

Acceptance: `python3 Tools/test_ne2000_host_word_frontend.py`
including optional `--mutations --yosys`. 143,759 checks,
11,700 word operations, 262 RX and 1,641 TX actual message
handshakes, three complete packet SRAM scans, twelve
deliberate wiring errors rejected. Generic flattened memory
shape unchanged: two 8192x8 and two 1514x8, no SCC/latches.
No host throughput guarantee; actual source and claim timing
must be considered when designing the later HPS transport.
