# M6n2d13a — optional h_clk local RX block staging

Prior tagged per-byte frame service is safe but too slow. The first
bulk step is a pre-transaction local immutable frame staging buffer:
write little-endian 32-bit words, then seal only after exact length.
This module has **no NIC, socket or byte-stream effect**. It is not a
real RX descriptor, wire delivery, a physical MMIO map or authority
provider. A later exact leased scheduler must independently hand off
the sealed frame to the actual NIC and reconcile accepted ownership.

A coherent trusted managed source supplies nonzero lifetime, lease,
session and authorization/fence. The command carries all three tags;
the response reader carries independent full tags. One outstanding
relative operation; wrong identity is denied, held response cannot be
read or consumed by a stale owner. A fence/withdrawal or identity
change masks immediately and clears the local stage/reply on the next
h_clk. Old buffer bits are inaccessible until a completely new
frame overwrites the required words. Local loss is discard, not
retirement of an actual NIC transaction.

## Interface

The high-level synchronous request is op[2:0], frame_id[63:0],
frame_len[10:0], word_index[8:0], data[31:0], byte_enable[3:0].
All are bound to exact current identity. No physical register offsets.
All unused fields are zero except byte_enable=15 for non-PUT.

| Op | Request | Result |
|---|---|---|
| 0 BEGIN | empty, nonzero greater local frame_id, length 60..1514 | allocate local upload |
| 1 PUT | exact uploading owner/id, next contiguous word index, exact byte enable | store word, unused high bytes zeroed |
| 2 SEAL | exact upload id, all ceil(length/4) words present | publish immutable local snapshot |
| 3 READ | exact sealed id, index in range | synchronous 32-bit word |
| 4 DROP | exact uploading or sealed id | discard local slot |
| 5 STATUS | exact id or zero when empty | local state[1:0], length[12:2], loaded words[21:13] |
| 6–7 | any | error, no effect |

State 0 empty, 1 uploading, 2 sealed. All in-order PUT words
except the final partial word use byte-enable 1111; final remainder
1/2/3 uses 0001/0011/0111. A 1514-byte frame needs 379 words.
No early seal, holes, repeated word or read before seal. Local frame
identifier high-water persists in the same source lease even after
DROP/fence; no reusing old upload ID in that exact lease. A fresh
trusted lease can have a fresh local identifier ledger. Correct
source authority still needs physical assurance separately.

## Verification

- RED missing stage; GREEN 3,432 directed checks, 855 accepted
  operations, 854 consumed replies (one fenced). All four final word
  lane cases (60, 61, 63 and 1514 bytes), maximum 379-word snapshot,
  every returned word exact, zero unused bytes, early seal/hole/
  overwrite/out-of-range rejection, all wrong high request tags,
  wrong reader, same-grant frame-ID reuse and partial upload discard.
  Eleven deliberate mutations rejected.
- The initial datapath had an inferred asynchronous read due to
  response/reset mux. Independent enabled non-reset RAM read register
  now yields one generic 379x32 memory, one clocked read and one
  clocked write port; no SCC, latch or undriven nets (Yosys 0.52).
  This is generic memory inference, not Cyclone V fit.
- 379 source words can cover a 1514-byte frame; no measured improvement
  to NIC throughput yet because actual handoff is not implemented.
  Host/NIC scheduler, cross-clock and retained accepted-descriptor
  authority are still separate. No real network or physical access.
