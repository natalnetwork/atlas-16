# DOS2c — portable HPS file-write RPC candidate

A separate file service, not a sector WRITE opcode or a physical MMIO
allocation. DOS2b is the behavioral reference; DOS2a's verified immutable
GenerationStore is the persistence oracle. This candidate implements a
compiled C host lifecycle and canonical little-endian wire envelopes,
with a trusted backend/ingress adapter. Future integration must use real
native owner/lease proof, fresh boot epoch, protected mailbox capture and
an ARM-qualified backend. It must not grant authority based on a guest
packet, reuse the old raw sector write path, or alter a pinned read mount.

## Wire v1 (logical byte offsets, not addresses)

Requests exactly 564 bytes:

|Offset|Bytes|Meaning|
|---:|---:|---|
|0|4|ASCII AFW1|
|4|1|Version 1|
|5|1|1 BEGIN, 2 CHUNK, 3 STATUS, 4 COMMIT, 5 ABORT, 6 RELEASE|
|6|2|BEGIN replace bit 0, otherwise zero|
|8|8|Fresh trusted boot epoch echo|
|16|4|Bound grant epoch echo|
|20|2|Bound owner echo|
|22|2|Payload bytes|
|24|4|Transaction ID (BEGIN zero)|
|28|4|BEGIN expected byte length; CHUNK byte offset; otherwise zero|
|32|16|BEGIN canonical AtlasFS name, zero-padded if shorter; otherwise zero|
|48|512|BEGIN 32 SHA-256 digest bytes; CHUNK 1..512 bytes; otherwise zero|
|560|4|IEEE CRC32 of bytes 0..559|

Payload padding must be zero. Unknown version/op/flags, wrong extent,
bad CRC, noncanonical field combinations fail before invoking any
backend or changing transaction state. Frames must be privately
captured before dispatch by the future trusted transport; CRC is
corruption detection, **not authority**. Trusted physical ingress
supplies owner, boot epoch and opaque lease separately from the wire.
BIND is an authenticated host-only API, never a guest opcode; it verifies
the full receipt and canonical catalog via the trusted backend. The
private lease is not serialized on the guest channel. Boot epoch must
be freshly assigned by the trusted adapter after every restart; this
test module does not claim a durable epoch ledger. No live SD/USB access.

Responses exactly 124 bytes:

|Offset|Bytes|Meaning|
|---:|---:|---|
|0|4|ASCII AFR1|
|4|1|Version 1|
|5|1|Operation echo (0 malformed; 128 trusted reconcile only)|
|6|2|Stable enum atlas_fwr_code|
|8|8|Boot epoch echo|
|16|4|Grant epoch echo|
|20|2|Owner echo|
|22|1|Outcome (0 none, 1 committed, 2 unchanged, 3 unknown, 4 proposed visible, 5 prior visible, 6 other generation)|
|23|1|State (0 none, 1 staging, 2 terminal)|
|24|4|Transaction ID|
|28|4|Accepted bytes|
|32|4|Expected bytes|
|36|8|Generation, verified result only|
|44|4|Sectors, verified result only|
|48|32|SHA-256 of verified image, result only|
|80|4|Affected LBA, 0xffffffff when absent|
|84|1|Backend phase enum|
|85|1|Attempt count|
|86|2|Bounded OS errno|
|88|16|Requested filename|
|104|16|Affected filename|
|120|4|IEEE CRC32 of bytes 0..119|

Clearly rejected requests reveal no protected stage/result data, only
the supplied echo. Native struct layout is never sent over the wire.
The backend interface verifies exact prior and new receipt (generation,
full image name, sectors, digest); host image paths are never serialized.
Commit accepts only exact old receipt for no-op or a validated next
generation receipt. Invalid/unexpected completion is UNKNOWN. Verified
commit never implicitly remounts. The file remains capped at 4 MiB,
one outstanding staged file, exact last-chunk retransmit only. All
operations serialized; callbacks must not re-enter. Trusted clock is
monotonic milliseconds, not a field in the guest packet. No renewal from
duplicate chunk or STATUS. COMMIT latches UNKNOWN before invoking
backend, and duplicates return immutable terminal receipt. Unknown
fences admission/release; revoke does not erase the evidence. Trusted
read-only reconcile compares exact proposed/prior/other receipt;
the original UNKNOWN terminal stays UNKNOWN. No auto retry.

## Implementation and test plan

1. Python independent struct/CRC oracle and real GenerationStore callback
   tests first; demonstrate missing C module fails.
2. Implement C11 wire decoder/encoder, serialized admission, stage,
   SHA-256, commit/reconcile and bounded response. OpenSSL EVP is the
   host test digest dependency; target library and ARM toolchain must be
   qualified later. No file-path, device or MMIO access in this module.
3. Differential tests against DOS2b on real regular images; malformed/
   truncated/padded/CRC/foreign/replayed/expired requests, backend
   fault/uncertain/invalid receipts; duplicate commit at most one
   persistent call, pinned old image; full 4 MiB and concurrency,
   read-only recovery. Reject deliberate executable mutants.
4. Prior DOS2a/2b/read checks; document counts, add Systembook addendum.
   This is a compiled host RPC and real callback persistence test, not
   the final HPS daemon, guest SYS, FPGA MMIO, ARM or FAT32 acceptance.

## Implemented DOS2c results

`Software/tools/atlas_file_rpc.{h,c}` builds as C11 (pthread/EVP). The
trusted admission callback returns its independently observed full
receipt and bounded immutable catalog; the core compares identity.
After a purported successful save, a separate verified read-only
current observation must equal the exact returned receipt. A failure
or mismatch fences as UNKNOWN, even when the candidate receipt looks
plausible. No-op save with uncertain observation stays uncertain, not
an invented commit. The whole response excludes the host image
pathname, uses stable codes and bounded file/LBA/phase/attempt/errno
fields. Distinct WRITE_TIMEOUT/READ_TIMEOUT, I/O, blocked LBA and
firm readiness outcomes remain available to the guest's eventual error
messages; the user-facing UNKNOWN guidance must be "inspect, do not
retry". Host-side Git/code here does not grant physical access.

15 C/real GenerationStore groups include malformed canonical frames,
foreign independently supplied ingress, 1000 deterministic corrupt
frames, overflow/time boundary, exact last ACK, alias capture, 4 MiB
and concurrent duplicate commit, real blocked LBA/three write-timeout
retries, independent admission and completion mismatches, unchanged/
unknown/readonly reconcile and restart stale boot. 15 executable
compiling C mutants rejected. Existing DOS2a21/DOS2b16/codec10 passed.

`Tools/test_atlas_file_rpc_arm.py` cross-builds actual C11 executable
for ARMv7 Cortex-A9 hard-float with GCC14 and static libcrypto; QEMU
10.0.13 compares 8253 full logical wire responses against x86-64.
The fixture forwards typed test-only backend callbacks to the exact
POSIX GenerationStore on the host. A separately built actual native
read-only C disk provider on each architecture pins old media before
save and reads old/new/old bytes (4,198,912 total). 4,194,304 payload
bytes; exact reply stream and final image hashes on both architectures.
The final x86 run passed ASan/UBSan with leak detection disabled
(the sandbox prohibits LeakSanitizer's ptrace); no physical HPS
cycle, storage, target Linux compatibility or deployable daemon
claimed. The ARM build's static library DSO/name-resolution warnings
must not be treated as target qualification.

Commands:
```sh
python Tools/test_atlas_file_rpc.py
python Tools/test_atlas_file_rpc_mutations.py
python Tools/test_atlas_file_rpc_arm.py --cc /path/to/arm-gcc \
  --qemu-arm /path/to/qemu-arm --sysroot /path/to/arm-toolchain
```
See `atlasfs_file_rpc_transport_tests_v1.json` for hashes and counts.
