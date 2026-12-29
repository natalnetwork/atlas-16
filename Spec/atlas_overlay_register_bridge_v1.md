# ATB1 — relative 32-bit instruction-loader register bridge (M10-ROMBANK6)

ATB1 adapts the already verified ATO1 typed same-clock loader to a narrow
32-bit register interface. It is an **offline logical candidate**. No absolute
HPS address, generated Qsys mapping, actual MMIO transport, device-file access,
clock crossing or board configuration is provided. Default flat board
profiles and the canonical guest memory map remain unchanged.

## Boundary and register map

`Hardware/atlas_overlay_register_bridge.sv` has a 6-bit relative word
address, read/write strobes, four byte-enables, 32-bit data and zero wait
request. The eventual physical bridge must separately qualify read latency,
ordering, CDC, reset, supervisor lease and exclusivity. The external
supervisor supplies the synchronous `lease_valid` to ATB1 and ATO1; it
cannot be granted by a guest or by these registers.

All accesses require full word byte enables (0xf). Invalid/partial
writes, simultaneous read and write, reserved writes and malformed
doorbells set a *local* sticky error but do not modify ATO1 or commit
staged fields. Partial/simultaneous/unsupported reads return zero. The
following indices/byte offsets are **relative only**, not assigned
physical addresses. Capacity is 64 words/256 bytes; reserved words are
not usable registers.

| Word | Relative byte | Access | Meaning |
|---:|---:|---|---|
| 0 | 0x00 | R | ATB1 capability 0x41544231 |
| 1 | 0x04 | R | live status bits below |
| 2 | 0x08 | R | ATO1 capability 0x41544F31 |
| 3 | 0x0C | R | current volatile epoch |
| 4 | 0x10 | R | next typed sequence |
| 5 | 0x14 | R | written words [15:0], verified words [31:16] |
| 6–13 | 0x18–0x34 | R | verified SHA-256, eight 32-bit words, digest MSW first |
| 14 | 0x38 | R | 12-bit staging completeness mask |
| 15 | 0x3C | — | reserved |
| 16 | 0x40 | W | request [3:0] opcode, [6:4] pages; reserved [31:7] zero |
| 17 | 0x44 | W | request epoch |
| 18 | 0x48 | W | request sequence |
| 19 | 0x4C | W | address [15:0], instruction word [31:16] |
| 20–27 | 0x50–0x6C | W | request digest, eight explicit 32-bit words, MSW first |
| 28 | 0x70 | W | submit magic 0x474F2121 (GO!!) |
| 29 | 0x74 | W | idle staging clear magic 0x434C5221 (CLR!) |
| 30 | 0x78 | R | pending response epoch |
| 31 | 0x7C | R | pending response sequence |
| 32 | 0x80 | R | pending response [3:0] code, [31:16] actual word, [15:4] zero |
| 33 | 0x84 | W | ACK epoch identity |
| 34 | 0x88 | W | ACK sequence identity |
| 35 | 0x8C | W | ACK magic 0x41434B21 (ACK!) |
| 36–63 | 0x90–0xFC | — | reserved |

Status (word 1):

| Bits | Meaning |
|---|---|
| 0 | external lease active |
| 1 | one command outstanding (through final ACK) |
| 2 | typed response visible |
| 3 | local sticky bus/staging error |
| 4 | host hold requested |
| 5 | CPU actually blocked |
| 6 | image published |
| 7 | overlay loading active |
| 8 | store synchronous verification pending |
| 12:9 | ATO1 phase |
| 15:13 | published pages |
| 16 | store loader fault |
| 17 | typed request valid pending acceptance |
| 31:18 | reserved zero |

## Ordered staging and atomic submit

Every request must supply **all twelve staging fields**: CTL, epoch,
sequence, address/word and all eight digest words, even when zero.
Each accepted field sets one completeness-mask bit. GO is allowed only
when the mask is 0xfff, no bus error or previous response/command exists
and the exact magic is used. It snapshots occupancy and drives exactly
one typed request; fields remain immutable through backpressure and
response acknowledgement. Incomplete/duplicate GO or writes during
outstanding request cannot change payload or create a second request.
Idle CLR clears only the local staged state/error, never the active
instruction image. A response remains visible through any number of
reads and through compression latency; no new request is accepted until
that response is acknowledged.

## Identity-checked acknowledgement and lease

Response data are read-only and zero without a visible response.
The host explicitly reads the response identity and value, stages ACK
epoch and sequence, then writes ACK magic. Both fields must have been
written and must match the pending response. A wrong or partial ACK
sets the local bus error and leaves the response visible. The host can
correct both identity fields and ACK; only a correct ACK consumes
the response. Successful ACK clears local staging/error. In particular
a RUN response read, timeout, malformed ACK or repeated GO cannot
release the CPU. The underlying ATO1 only releases upon the exact
response handshake.

Lease loss/reset clears all staged request and ACK fields, pending
request, outstanding transaction and local error. The combinational
request/ACK qualifiers also contain the lease and reset; a correct ACK
and lease loss on the same rising edge cannot start execution. ATO1
revokes the image and advances its volatile lease epoch. Cold reset
still requires the outer trusted transport to flush stale traffic.

## Logical host API and evidence

`Tools/atlas_overlay_register_client.py` implements the ATO1
`Transport` protocol atop a backend providing ordered `read_words`,
`write_words` and trusted `revoke`. There is no backend targeting
/dev/mem or an FPGA. It reads both capability IDs, brackets live
multiword state with status/epoch/sequence checks, rejects unstable
snapshots, supplies the complete staged payload, checks completeness,
submits once, polls a bounded response, and verifies response identity,
reserved bits and exact actual word **before** its explicit ACK
(especially RUN). The existing `load_pinned` authenticates canonical
bytes and independently validates SHA/readback; on error it revokes and
confirms the external lease and actual held/unpublished/drained state.

Verified by actual RTL register bridge with ATO1 and instruction store
(including full one-page image hash/readback, backpressure, stale and
malformed staging, wrong/missing ACK, lease loss and valid RUN);
and real Python pinned loader via test-only C++ relative-register
subprocess to the actual logical native Atlas16 top. The latter
completed 1330486 relative reads, 1572941 writes and 98308 exact ACKs,
with linked signatures 101/202/303 and a genuine native timer IRQ and
return. A deliberately corrupted response identity was detected before
writing ACK and the lease was revoked. Standalone Verilator lint clean.
No physical access. Default QSF excludes ATB1, ATO1 and SHA until an
independent physical HPS bridge candidate is reviewed.

Final direct regression: 4327928 checks, 131081 typed replies,
1312959 reads, 2097349 writes, 6820665 clocks over two complete
one-page images. A backpressured request is flushed on lease loss;
even a correctly staged RUN ACK on the same edge as lease loss
cannot release the CPU.

M10-ROMBANK7 adds an independent logical wrapper for this unchanged
relative slave, documented in [atlas_overlay_register_cdc_v1.md](atlas_overlay_register_cdc_v1.md).
The wrapper remains outside the default physical profiles.
