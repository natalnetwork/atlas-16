# ATO1: typed logical instruction overlay loader (M10-ROMBANK5)

This is the **system-clock-only, opt-in logical transport**, not a physical
HPS address, Avalon register allocation, CDC circuit, boot image or board
release. The original flat instruction ROM and existing physical profiles
stay unchanged. The typed controller is intentionally excluded from their
Quartus source inventory until its physical transport is separately reviewed.

## Trust boundary

The supervisor authenticates an immutable canonical ATLAS-IR1 image and
supplies a separately trusted SHA-256 pin before starting a load. An image's
own manifest is not a trusted pin. The controller hashes the **actual words
observed from instruction memory**, independently of the WRITE and CHECK
request data, and compares the result to that pin. The host also checks each
returned word and hashes the returned LE bytes. This establishes integrity
relative to the pin, not signatures, secure boot, or a malicious-host
security boundary. The guest has no access to the loader.

The typed controller is the exclusive driver of the overlay logical loader
while this profile is enabled. Its reset is the same system reset as the
store. An external trusted supervisor owns `lease_valid`, synchronous to
this clock. Loss of lease immediately holds the CPU, clears publication,
discards any pending response, revokes the candidate, resets compression and
advances the volatile epoch once. The eventual physical transport must
flush all queued traffic on board reset and create a fresh exclusive outer
lease; the **volatile** 32-bit epoch is not anti-replay across a cold reset.
No implicit hardware access or live MMIO driver is delivered here.

## Typed signal interface

`Hardware/atlas_overlay_transport.sv` has the following request and response
signals. All values are unsigned; digest is 256 bits, bytes in SHA-256 order.
The request and response handshakes use a single clock and one outstanding
transaction. The initiator holds the payload until VALID and READY are both
high on a rising edge. Response remains immutable until consumed. There is
no second acceptance while a response is pending.

| Field | Width | Description |
|---|---:|---|
| capability | 32 | constant 0x41544F31 ("ATO1"), protocol identity, **not an address** |
| current_epoch | 32 | current volatile loading session |
| next_sequence | 32 | next expected request in epoch |
| phase | 4 | state table below |
| verified_digest | 256 | all zero until successful pinned SHA; clears on revocation |
| req_valid / req_ready | 1 each | command handshake |
| req_opcode | 4 | typed operation |
| req_epoch / req_sequence | 32 each | exact identity and order |
| req_pages | 3 | BEGIN, legal 1–4 |
| req_address / req_word | 16 each | WRITE / CHECK, exact physical word index and LE value |
| req_digest | 256 | BEGIN only; independent pin |
| rsp_valid / rsp_ready | 1 each | immutable response handshake |
| rsp_epoch / rsp_sequence | 32 each | current epoch, request sequence |
| rsp_code | 4 | result code |
| rsp_word | 16 | actual CHECK readback on success, otherwise zero |

Store status/controls are directly wired, not translated into guest data
addresses: host_hold, load_cmd one-hot, load_pages, load_addr, load_data,
image_ready, cpu_blocked, load_active, verify_pending, loader_fault,
written_words, verified_words, **verified_read_data**, published_pages.
The newly captured readback latch updates only on a successful actual
store read/compare. It is not a mirror of the request. The transport
checks pending/ready/count progression before acknowledging and hashes
the observed readback word. `atlas16_top.OVERLAY_VERIFIED_DATA` exposes
this only in the optional profile; the default emits zero.

| Opcode | Request data | Legal phase | Successful transition |
|---:|---|---|---|
| 1 HALT | all zero | any, valid epoch/sequence and epoch not max | new epoch, seq=0, abort old store, EMPTY |
| 2 BEGIN | pages, digest; other data zero | EMPTY | WRITING, exact target count, reset SHA IV |
| 3 WRITE | address, word | WRITING | ordered write, VERIFYING at final word |
| 4 CHECK | address, word | VERIFYING | ordered actual echo, hash per block, HASHED only if final SHA matches |
| 5 COMMIT | all zero | HASHED | COMMITTED, published **but still held** |
| 6 RUN | all zero | COMMITTED | response first, RUNNING only after response consumed |
| 7 ABORT | all zero | a held phase | EMPTY, candidate revoked |

All unused request payload fields must be zero. Current valid requests
advance sequence exactly once, including rejected malformed operations,
except successful HALT creates the next epoch and resets sequence. An
exhausted sequence permits a new valid HALT if epoch has capacity; no
wrap. Epoch exhaustion requires a fresh externally supervised board
session. A stale/duplicate/wrong-epoch or wrong-sequence request returns
STALE, current epoch and the request sequence, without changing memory,
sequence or hold. Same-epoch invalid held operations revoke candidate and
enter FAILED; malformed operations while RUNNING return an error
without throwing away the running image. Only HALT with matching identity
or trusted lease/reset revokes a running image. ABORT after a fault clears
the candidate; no failed load can RUN without a new full verified image.

| Phase | Value | Meaning |
|---|---:|---|
| EMPTY | 0 | held, no published image |
| WRITING | 1 | held, exact ascending writes |
| VERIFYING | 2 | held, exact ascending readback and SHA |
| HASHED | 3 | held, full SHA matches trusted pin |
| COMMITTED | 4 | published, still held |
| RUNNING | 5 | RUN response consumed and store publication still valid |
| FAILED | 6 | held, unpublished; HALT starts fresh |

| Result | Value | Meaning |
|---|---:|---|
| OK | 0 | verified command/response |
| STALE | 1 | identity or sequence mismatch, no side effects |
| BAD_ARGUMENT | 2 | illegal fields/address/order or opcode |
| BAD_PHASE | 3 | operation invalid for current phase |
| STORE_ERROR | 4 | actual loader/echo/state mismatch |
| HASH_ERROR | 5 | full actual readback SHA mismatch |
| EXHAUSTED | 6 | epoch/sequence cannot safely advance |

The accepted RUN response is not a cache of a future authorization:
the controller rechecks store publication when the response is consumed.
Lease loss takes precedence over that edge. Any additional external CPU
reset/hold (e.g. legacy HPS boot halt) still blocks retirement even when
the logical transport says RUNNING; the client requires actual
`cpu_blocked=false` before claiming the CPU is running. The integration
test releases legacy HPS boot halt while the typed store remains held,
then explicitly runs. This does not assign physical control registers.

## SHA-256 datapath and byte order

The compressor implements SHA-256 from [NIST FIPS 180-4, sections 5–6](https://csrc.nist.gov/files/pubs/fips/180-4/final/docs/fips180-4.pdf).
Each 512-bit block is 32 Atlas 16-bit words. Because ATLAS-IR1 is LE,
the word 0x1234 must enter the hash as bytes 0x34, 0x12. The block
compressor accepts the eight-word previous digest, one block, and start;
one 32-bit round per clock over 64 rounds, a rolling 16-word schedule,
one done pulse. The controller chains each block, adds the single
padding block (0x80, 55 zero bytes, 64-bit big-endian bit length), and
compares the computed digest. All supported extents have exact 64-byte
alignment, so there is no split final data block.

| Pages | 16-bit words | Bytes | Data blocks | Plus padding | SHA round edges |
|---:|---:|---:|---:|---:|---:|
| 1 | 32768 | 65536 | 1024 | 1 | 65600 |
| 2 | 40960 | 81920 | 1280 | 1 | 81984 |
| 3 | 49152 | 98304 | 1536 | 1 | 98368 |
| 4 | 57344 | 114688 | 1792 | 1 | 114752 |

At a hypothetical 50 MHz with zero stalls the three-page compression
rounds alone would take 1.96736 ms. That is not total loader time or a
timing-signoff claim: serial typed requests, readback latency, handshakes,
software transport and routing are extra. The SHA arithmetic needs real
Quartus placement and timing review before a hardware release.

## Host API

`Tools/atlas_overlay_host.py:load_pinned(transport,image,manifest,expected_sha256,run=False)`
accepts immutable bytes and mandatory externally supplied lowercase
SHA-256. It rejects a noncanonical manifest, mutable bytes and an invalid
pin before any command. The transport must implement atomic
`read_status()`, `exchange(Request)` and trusted `revoke()`; there is
no physical implementation. It validates capability, epoch, sequence,
write/read counts, actual echoed words, host digest, hardware digest,
phase and publication, including actual outer lease state, store active
and verify_pending. Default COMMIT stays held. Only explicit
`run=True` issues RUN. A response timeout or malformed acknowledgement
cannot be retried blindly, especially if RUN could have been consumed:
the client revokes the outer lease, checks actual inactive lease plus held/unpublished/drained state,
and returns an error. A disconnected lease cannot issue a new command. If revocation cannot be confirmed it reports that
uncertainty. A test-only subprocess adapter exercises actual RTL.

## Reproduction and scope of evidence

- `Tools/test_atlas_sha256_block.py --verilator PATH`: independent
  Python hashlib messages including padding boundary and multiple blocks.
- `Tools/test_atlas_overlay_transport.py --verilator PATH`: actual
  RTL store, all four sizes, independent image SHA; stale/duplicate,
  early release/commit, ordered write/check, bad echo, consistent
  corruption of both passes, stalled reply, lease loss and reset.
- `Tools/test_atlas_overlay_host.py --verilator PATH`: actual host
  client through a Verilated full logical top, linked three-page native
  program and real timer interrupt, forged/lost acknowledgement and
  checked lease revocation.
- `Tools/test_atlas_instruction_overlay_guest.py CANDIDATE --typed-loader
  --expected-sha256 PIN --verilator PATH`: actual exact SDK0.13 native
  TEXT guest, guarded synthetic DDR and read-only ordered sector mailbox.
  `--gui-audio --desktop-font PATH` is an additional separate test profile;
  the exact SDK0.13 desktop oracle requires FreeSans.ttf SHA-256
  0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb.

No absolute HPS address or CDC mapping is defined. The default generated
full/native/wide board projects deliberately omit the unbound SHA and
typed transport. Physical Quartus synthesis, route, timing, board
configuration, real SD/network, and external HDMI serializer
qualification remain separate.

Verified result: the SHA core passed 15 independently hashed messages
(108 blocks, 7145 checks); actual typed store passed 3342943 checks
and 557136 responses. Python host and actual logical top completed
344084 requests, three confirmed revocations plus one deliberately
unconfirmed adapter revocation detected as such. Exact SDK0.13 with
external pin 3c6d04f81ecdfd8c7c121d57e569f7ee8287bbb66791080f3d65e154234714a6
passed 30766862 TEXT/BASIC/monitor checks. Separate GUI/PSG run:
86457538 checks, 204960 exact 854x480 RGB332 framebuffer words,
921600 exact active 720p pixels, 128 cursor words, pointer close,
400 real timer-operated 1-kHz PSG transitions (digital PCM mix,
not physical HDMI I2S). See `TEST_REPORT.md` for the detailed
counts and remaining physical boundaries.

M10-ROMBANK6 adds [ATB1 relative 32-bit staging/ACK bridge](atlas_overlay_register_bridge_v1.md):
same-clock logical adapter and abstract host backend, not an allocated
physical HPS aperture. The trusted external lease and exact typed
response consumption remain mandatory.
