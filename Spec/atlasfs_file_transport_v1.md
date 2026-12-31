# DOS2d candidate: file RPC captured-word transport

Separate one-clock candidate, not an address allocation, CDC/Quartus
fit, Hack+ guest assembly or permission to write real media. Bridges
the logical 564-byte AFW1 request and 124-byte AFR1 response to 16-bit
words, little-endian pairs. The RAM is never simultaneously owned by
guest and HPS. An external trusted native-owner admission gate must
supply independently authenticated boot, lease and owner, and an
explicit recovery proof. A number in the packet itself grants nothing.

1. Trusted ARM only while idle/unarmed or fenced, nonzero boot/lease/
   owner, fresh identity and explicit recovery proof. Nonwrapping
   transport request ID is allocated only at full SUBMIT; not reused
   by a subsequent request within the RTL reset lifetime.
2. Guest BEGIN then exactly 282 sequential word writes; partially
   filled SUBMIT rejected. Guest can't mutate after SUBMIT.
3. Host CLAIM must match immutable boot, lease and transport ID.
   Exactly 282 sequential protected reads, all captured before
   RESPONSE_BEGIN is legal. The independently bound host ingress
   metadata, not request payload, authenticates the C server.
4. Exactly 62 response words staged by matching host, then PUBLISH.
   Guest cannot read before completed publication. Exactly 62
   sequential guest reads before ACK releases slot. Counters/ownership
   reject extra/mixed/stale transfers. This layer checks full counts
   only; C wire decoder checks CRC, fields and integrity.
5. CANCEL/REVOKE wins over a simultaneous host claim, safe before
   claim (no backend has seen request). After claim, even when reply
   is being staged/published, cancel, revoke or host FAIL fences the
   channel; no stale response becomes readable, no automatic replay.
   A trusted external recovery proof and distinct new identity are
   required. The durable service receipt and verified boot epoch are
   necessary across resets; RTL reset alone does not establish a
   durable result. No ability to write raw sector or mount device.

Candidate direct-port simulation validates word-level framing and
authority transport into the compiled C file RPC using real
GenerationStore callbacks. Actual Hack+ retired strobes, HPS
Avalon/MMIO/CDC and physical board remain separate upcoming work.

## Implemented DOS2d results

`Hardware/atlas_file_transport.sv` has one muxed synchronous RAM,
282 words x 16 bits = 4,512 bits, reused for 62 response words only
after complete host capture. Generic synthesis Yosys 0.52: one
memory with one clocked read and one clocked write port, 234 other
register bits, 212 generic cells, no latch or combinational SCC,
check -assert passes. Not Quartus mapping/ALM/timing or actual CDC.

`Tools/test_atlas_file_transport.py` executes the real Icarus RTL
port strobes, captures every request word, sends the exact bytes
and independently captured ingress to the compiled C server,
and transfers every actual reply word back. Actual POSIX image
changes are performed via the trusted test callback, not raw
sector writes. Matching x86 and Cortex-A9 QEMU C servers produced
13,451 RTL strobes each, 16 complete guest-published responses,
18 host frames, one trusted read-only reconcile, identical wire and
final image hashes. A full valid write, duplicate chunk/commit,
actual post-publication UNKNOWN with no replay, explicit recovery,
lost COMMIT result after actual save (fence), revoked complete but
unpublished response, rejected partial/foreign/overrun/early ACK,
guest concurrent interference, and reset/recovery all exercised.
14 compiling RTL mutants rejected; last 0xffffffff ID accepted
once in a source-only counter edge fixture, exhaustion blocks
reuse. Existing sector service 7104 checks and actual old sector
co-sim 15325 checks retained, original MMIO unchanged.

Reproduce with:
```sh
python Tools/test_atlas_file_transport.py --iverilog /path/iverilog \
  --vvp /path/vvp --ivl /path/to/ivl
python Tools/test_atlas_file_transport_mutations.py --iverilog /path/iverilog \
  --vvp /path/vvp --ivl /path/to/ivl
python Tools/test_atlas_file_transport_synthesis.py --yosys /path/yosys
```
The `--cc`, `--qemu-arm`, `--sysroot` options select the ARM server.
No assigned MMIO or native Hack+ retired strobes yet, no physical
storage access. Next: native owner proof, a mapped guest SYS/file
API with real request/receipt transport, qualified ARM persistent
backend and explicit remount; directory operations and FAT32/USB
read/write/eject remain separate acceptance.
