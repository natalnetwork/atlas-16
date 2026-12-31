# DOS2k: linked native private write-call candidate

**Source-only alternate IR2 profile.** This is the first single, real
synchronous Hack CPU/8-bank instruction-store fixture that performs both
the existing native owner publication and the new typed-file call. The
initial completed app/metadata proof and trusted native/HPS association
are independently supplied by the fixture. The HPS peer runs the native
C regular-image store and durable journal. It does not establish a public
SYS entry, a deployable HPS driver, physical MMIO, CDC, current SDK or
board release. No actual removable media are touched.

## Link and foreground lifetime

The source builder `Tools/atlas_dos_native_check.py` accepts
`file_gate_candidate=True` only with the explicit eight-bank cold owner
profile (pinned SHA-256
`c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40`).
Other later desktop/CRC profiles are rejected because their phase-local
RAM ranges or ROM allocations may overlap. The original build is not
changed when the flag is absent; the existing shell has no call site for
the candidate. The fixed common entry is `DOS2K_CALL`, the fixed
continuation `DOS2K_DONE` (an intentional fixture stop). The real linked
far gate selects page 5; no caller-provided return address or bank.
Shared DOS gate words 3523..3526 must be idle and the BASIC phase word
9926 zero before any selector store. BUSY=6 and EVENT=12 own this
foreground operation alone. Preflight in page 5 checks native mount,
header/lease/count equality, active/high-water owner, native mode,
foreground state14, HAL idle, no outstanding file handle/ticket and
only disabled or known timer IRQ. An unqualified entry traps without
issuing file MMIO; BASIC exclusion is tested before changing the selector.

The caller supplies typed scalars and a fixed payload staging buffer.
These are **test-only phase addresses**, not an extension of the global
memory map, nor a new app-controlled pointer ABI. Descriptor words
3616..3639 overlap the BASIC line-index lifetime in the old ROM, hence
the exclusion. RAM4096..6143 is existing foreground staging; this
candidate leases only the spans below, after native owner publication
and with loader/HAL idle. Future full SDK integration must prove the
payload/staging lifetime for each live application and must not silently
reuse a buffer that an application still needs.

| RAM word(s) | Meaning |
|---|---|
| 3616 | typed call arm = 1 |
| 3617 | result, published after selector restored, gate withdrawn and staging wiped |
| 3618..3621 | 64-bit trusted boot echo input, low word first |
| 3622..3623 | 32-bit bound grant epoch echo input |
| 3624..3630 | op, flags, byte count, transaction low/high, offset low/high |
| 3631..3638 | packed 16-byte name (BEGIN only) |
| 3639 | private pending result (scrubbed before publication) |
| 4096..4377 | generated canonical AFW1 request, 282 words |
| 4380..4441 | checked AFR1 reply, 62 words; zero after failure |
| 4500..4519 | private loop/CRC/length scratch |
| 4736..4991 | typed packed payload, fixed bounded 256-word source |

Boot/epoch are echoes only, never host authorization. Owner is copied
from the actual native AUTH_OWNER. Independent boot + opaque 64-bit
lease + owner must still match the external trusted transport and C
BIND receipt. The fixture establishes that association separately;
a forged echo is refused by C. No guest-provided raw address or raw
564-byte AFW1 request is accepted.

## Serialization and result

The request builder accepts op 1..6. It checks type-specific flags,
transaction, byte count, 4 MiB extent and unsigned offset-plus-length
bounds. The name is passed to the C service for its independent
canonical filename validation. Every request starts with all zeros;
the native assembler emits magic/version and fields, copies only the
typed count, masks the unused high byte of an odd final word, and
calculates the complete reflected IEEE CRC32 over 560 bytes. No earlier
payload or reply can leak into an otherwise shorter transfer. Native
CRC uses the DOS2g bit order and polynomial; the emitted CRC is
compared independently to zlib for all actual captured requests.

The native transport uses the previous retired-only DOS2e aperture
(0x66c0..0x66c7, fixture, not assigned), with bounded waits, strict word
count, FETCH and consumed DATA. DOS2g receipt verification checks
exact magic, version/op, boot/grant/owner/tx echoes, ranges and CRC.
Before ACK, DOS2k additionally validates the response shape:

* empty state: no payload/receipt/diagnostic data, successful empty
  response only RELEASE; error reply is a verified error, not success;
* staging: code OK/outcome NONE, permitted BEGIN/CHUNK/STATUS,
  unsigned accepted <= expected <= 4 MiB, BEGIN exact name/length with
  zero accepted; CHUNK exact end offset including unsigned carry;
* terminal: STATUS/COMMIT/ABORT only, COMMITTED implies code OK,
  accepted=expected, bounded verified sector count and empty diagnostics.
  UNCHANGED/UNKNOWN imply nonzero code, no claimed new receipt, bounded
  LBA, 0..26 phase and 0..8 attempts. Recovery-only outcome values
  are not accepted as ordinary guest answers.

These checks do not prove host identity or the existence of the storage
receipt by themselves; the native C independently verifies persistence.
Subsequent transaction-scoped filenames and exact receipt identity must
also be retained by the eventual public native caller. Guest status
must not be conflated with durable success.

```mermaid
flowchart TD
 A["Common private entry: phase idle"] --> B["Bank 5: checked native owner"]
 B --> C["Typed scalars and bounded payload"]
 C --> D["Native AFW1, zero padding, CRC"]
 D --> E["Retired word transport"]
 E --> F["Native C service and journal"]
 F --> G["Native exact echoes, CRC, response semantics"]
 G -->|Valid| H["ACK and retained reply"]
 G -->|Invalid| I["CANCEL, fence, scrub reply"]
 H --> J["Scrub staging, restore selector"]
 I --> J
 J --> K["Status last at fixed continuation"]
```

Local malformed input never issues BEGIN/PUT/CANCEL and yields result 2.
Valid transport and verified reply yield result 1, even when the file
operation itself returned an error. A transport/verification failure
yields result 3, with no usable reply and **no automatic write retry**.
A post-claim cancellation fences the transport. Independently re-observe
durable state before any new admission; do not infer from result3 that
the file was not saved. A valid UNKNOWN terminal result is still an
uncertain file operation and remains fenced by the trusted backend.
All input and generated request buffers are scrubbed; the successful
reply is retained only for the fixed continuation. A trap is fail-stop,
not permission to reset unknown busy state. A later host supervisor
must drain and reconcile any actual outstanding claim.

## Qualification method

```sh
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_dos_write_gate.py "$FONT" --iverilog-root "$IV" --report dos2k.json
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_dos_write_gate_mutations.py "$FONT" --iverilog-root "$IV"
```

The testbench uses the actual eight-bank instruction loader and checks
each retired instruction against the exact linked image. It executes
native owner publication (ordered protected reads and status-last
stores), then enters the common call on the same core. The C service
operates on newly created synthetic POSIX images; fresh records after a
commit are supplied by the test fixture, **not an implementation of
an AtlasOS remount**. An independently wired trusted ingress is only
armed after actual owner publication and C BIND. Every captured request
is byte-for-byte compared with an independent Python serializer/CRC.
The fixture checks every RAM write is inside the permitted private
spans, selector restored and status-last, complete staging zeroed and
canaries preserved. The real timer ISR enters/exits during request CRC,
with no file register or private scratch access. No public SDK ROM
changes, no physical board timing. Further tests and exact measured
costs are in the accompanying machine-readable ledger.

## Results and time budget

* 12 byte-exact native requests and 12 returned response frames (11 verified, one rejected);
  3,384 retired PUTs, 744 FETCH and 744 consumed DATA reads.
  3,989,055 total actual CPU retirements; 8,253,173 simulation clocks
  including instruction-store load and host/peer activity. The first
  actual owner publication consumed 14,418 retirements (one record).
* 17 typed malformed local calls denied before any MMIO write. One
  wrong grant epoch with independently correct external association
  returned STALE_GRANT. Byte-correct maximum 4 MiB length and an
  unsigned low-word carry across 0xffff were exercised. An actual
  timer IRQ entered and returned during the request check.
* Full 515-byte file (512+3), repeated COMMIT and RELEASE, plus an
  empty file committed before a CRC-valid false state/outcome response
  was rejected and fenced. Old image remained unchanged; independent
  durable recovery observed the proposed generation. Final generation
  2; no physical media.
* Seven compiling linked semantic mutants rejected with corresponding
  controls: BASIC phase guard, length bound, odd byte, CRC reflection,
  complete scrub, impossible committed state, result-last ordering.
* 50,647 existing initialized instruction words compared before/after;
  312 changed A-words are exact linker-generated far-gate address
  relocations (68 common, 1 page0, 1 page1, 3 page3, 239 page4).
  Zero other changes to the old code; ordinary profile is unchanged.
  Common ROM 24,412/24,576 words (+106 vs cold owner), bank5
  2,094/8,192 words; not a physical fit.
* Prior regression: 12 journal, 14 durable adapter, 12 store groups
  (108 independent-parser cases), 15 C RPC, 24 valid and 18 rejected
  diagnostic replies, all passed.

The fixed-frame software CRC dominates request construction. The
actual full 512-byte chunk requires 266,362 retired instructions up to
SUBMIT and 61,745 further instructions through verified return: 328,107
total. The three-byte chunk uses 315,527. The exact cycle ledger
separates all operations and simulation clocks. At the design assumption
of two CPU clocks per instruction and 50 MHz, the measured full chunk
count alone corresponds to 13.124 ms or about 39.0 kB/s (38.1 KiB/s);
8,192 identical-cost chunks would require about 107.5 seconds of CPU
time. This is illustrative CPU-only arithmetic, not measured physical
throughput, no bound on HPS/storage waits; the CRC is bit-dependent.

Next **time-versus-area** review: test a reflected 16-bit word-input
CRC engine for exactly 280-word request and 60-word reply modes, with
software fallback and exact paired native outputs. The existing
19-word non-reflected metadata accelerator is not a drop-in
replacement. FPGA hardware avoids repeated bit processing by the
16-bit CPU; the HPS C side already independently calculates CRC, and
offloading the guest's own integrity check there would erase its
independent verification. Prefer bounded modes, audited MMIO budget,
actual retire/wait/ALM evidence and rejected-corruption regression,
not an unconditional hardware speed claim. In parallel scope, native
caller's transaction-scoped identity, durable HPS supervisor,
trusted bridge, explicit actual remount and physical FAT32/USB follow.

Instrumenting the exact linked PC ranges in a repeat run (same ROM,
wire and final image hashes, total retirements and simulated clocks)
isolated 252,049 request CRC retirements and 54,436 reply CRC
retirements for the full chunk: 306,485/328,107 = 93.41%.
Remaining non-CRC work is 21,622 retires. Removing *all* CRC work at
zero cost would be a mathematical ceiling of 15.17×, not an actual
accelerator speedup; real transfer, setup, polling and wait costs must
be counted. This directly motivates the proposed next measured
FPGA/HPS/software partition review.
