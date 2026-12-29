# M6n2d13d — optional local TX word extractor
A small synchronous single-word accumulator sits above the existing
actual guarded TX snapshot. It needs no duplicate packet RAM. A
consumer requests each contiguous word of the immutable actual
descriptor; the extractor issues up to four indexed byte requests to
the unchanged guard, observes the matching actual held byte and
packs little endian. Publish only a complete word with its exact
byte mask and index. No new request until the independent matching
word reader consumes the current word. The last partial word has
zero unused high bytes.

Capture authority (lifetime, lease, session) and actual ticket/length
from a live descriptor. Check full source and separate response
identities at each external handshake. A malformed actual byte or
descriptor is a local fault, not a completion. After all words have
been consumed, require explicit RELEASE then explicit COMPLETE
forwarded to the actual guard; completion acceptance is never
invented or retried. A fence/changed owner invalidates the private
word immediately, while actual old TX pending remains the guard's
responsibility and requires explicit authorized drain/cancel.
No NIC physical link, CDC or HPS address; optional interface only.

## Interface and ownership

`atlas_ne2000_bulk_duplex_word_frontend` binds the actual combined
RX uploader and TX packer, with original NIC guards and packet
memory unchanged. The optional extra local drain input is enabled
for this composition: `word_drained` is private state only;
actual RX, TX, RX upload and peer proof are still independently
necessary for real session reopening. The RX-only profile remains
default elsewhere. Ordinary byte TX does not share the word link.

The word protocol has op[1:0], index[8:0], ticket[63:0], ok, and
three full source identity tags. Independent reader tags qualify
descriptor (ticket and length), held word (ticket, index, 32-bit
data, byte mask, last), fault and release/completion status.
Request 0 must name the exact next word; request 1 has zero index
and ok=0, legal only after final word consumption; request 2 has
zero index and the caller's actual success/failure outcome, legal
only after accepted guard RELEASE. Wrong identity is denied;
wrong current ticket/op/index is rejected. No physical addresses.
A held word is not a guard or link terminal.

Local state READY → READ_REQUEST/REPLY for each actual byte →
WORD_HELD → READY, or after last word RELEASE_READY →
COMPLETE_READY → IDLE. Actual byte metadata independently checked
against bound session, ticket, index; incorrect bytes are not
consumed and leave real pending owner for trusted drain.
Current actual ticket/authority retained; changed owner, STOP or
revoke immediately masks private data, then clears it. RELEASE
requires all actual bytes and external words previously consumed;
COMPLETE requires actual accepted RELEASE. Real guard edge decides
and its accepted effect is recorded, never a local fake success.

Initial flattened synthesis revealed one SCC when the raw
snapshot-valid predicate affected actual offer cones: a normal
completion itself masks that snapshot. Instead the state reached
from a verified actual descriptor/byte and already-consumed word
is registered evidence to offer; actual guard rechecks its actual
ownership and exact ticket at the acceptance edge. Return data
visibility remains qualified separately. Reintroducing raw
snapshot dependency is a rejected structural mutant.

## Verified logical results

- Production optional composition: 109,060 checks, three full
  16 KiB guest SRAM comparisons; actual 60/61/63/1514-byte frames
  and all final masks, exact little-endian 486 returned words /
  1,938 delivered bytes; 1,946 actual byte requests (two canceled
  held four-byte words), eight actual RELEASE and COMPLETE each.
  Maximum request-to-held-word observation 12 local clocks.
- Exact high source/reader tags and ticket, no stale read/consume,
  next-word ordering and early release/complete reject, immutable
  snapshot despite guest SRAM rewrite, actual guest STOP, lease
  revoke with held word and separate actual admin cancel, fresh
  same/later session. Real RX writer stalled TX completion for
  327 clocks; actual PRX/PTX separate, caller failure causes TXE.
- Fault-injection composition corrupts only actual returned byte
  index binding; 49,453 checks and one full SRAM comparison,
  no malformed data consumption, no invented RELEASE/completion.
- 18 deliberate functional mutants, one combinational feedback
  mutant; all rejected. Standalone word block generic 313 FF bits
  and zero memories, flattened combined delta exactly 313 FF bits,
  identical previously verified underlying memory shapes and
  zero SCC/latch/undriven nets after correction. No vendor fit.
- Prior combined bulk RX/byte TX regression 287,203 checks,
  10 whole SRAM scans and 17 mutations including extra local drain;
  RX-only 177,376 checks/6 scans/16 mutations. External protected
  CDC, HPS address/privilege and physical ETH0 still open.
