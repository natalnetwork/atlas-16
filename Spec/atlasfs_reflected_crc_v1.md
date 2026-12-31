# DOS2l — optional native reflected file CRC acceleration

**Source-only alternate IR2 profile; not a physical address allocation,
released SDK, public SYS or FPGA/Quartus qualification.** DOS2k's actual
single synchronous Hack CPU/8-bank instruction-store fixture already
proved typed AFW1 and checked AFR1 with actual x86 native C persistence.
The fully instrumented 512-byte chunk used 328,107 retired instructions,
306,485 (93.41%) in the two software CRC computations. This is the
specific measured bottleneck, not an extrapolation from instruction-set
marketing or a reason to accelerate every routine in hardware.

## Three implementation domains

| Domain | Decision for this case |
|---|---|
| Hack+ software | Retain exact proven bitwise fallback, independently computed on the guest. |
| HPS | C still independently parses and verifies every request/response and persistent receipt. Offloading the guest's own check to HPS would remove independence. |
| FPGA | Optional bounded reflected word-input CRC engine in the same CPU clock domain. Compare serial and parallel versions, including poll/transfer overhead. |

The existing 19-word normal (MSB-first) metadata CRC capability 0xc319
has a different polynomial representation/output convention and is not
changed. The new candidate has distinct capability 0xc3f2, fixed modes
for request (280 little-endian words = 560 bytes) and reply (60 words =
120 bytes), reflected IEEE polynomial 0xedb88320, all ones initial
state and complement on output. Two bytes per word, low bit of each
word first. No DMA, pointer, unbounded size or memory access. The
serial implementation shifts one bit per clock (16 clocks per word);
parallel implementation applies the 16-bit recurrence on the push edge.

```mermaid
flowchart TD
 A["Selected native CRC phase"] --> B["Retired control: fixed mode"]
 B --> C["16-bit word from private native RAM"]
 C --> D["Reflected CRC32 recurrence"]
 D --> E["Count + ready/busy/done/fault"]
 E -->|more| C
 E -->|exact done| F["Read little-endian CRC"]
 F --> G["Abort and prove idle"]
 G --> H["Native caller"]
```

The prototype is `Hardware/experimental/atlas_reflected_file_crc.sv`.
The actual linked fixture separately qualifies:
external live owner/boot/lease, fixed common gate BUSY6/EVENT12,
correct bank5 private code, no IRQ context, CPU retired pure writes
only; pure reads have no advance/consumption and do not require a
retire edge for the combinatorial value. RMW or illegal selected
retired writes fault the session. A held/nonretired write, other phase
or IRQ cannot alter it. The independently supplied trusted lifetime
loss, reset, abort or invalid write scrubs CRC, count, mode and result.
A timer IRQ or temporary foreground gating does not abort a still
trusted calculation; it only blocks access. Active sessions are drained
before leaving the private gate. The fixture establishes the live owner
association independently; the module does not create physical
privilege/authentication from guest RAM.

## Isolated candidate register interface

Adjacent to the previous isolated file-transfer aperture 0x66c0..7,
the test fixture alone decodes 0x66c8..0x66cf. Neither aperture is
assigned by this change to a real device or the production top.

| Offset | Access | Meaning |
|---:|:---:|---|
| 0 | R | 0xc3f2 capability |
| 1 | W | 0 ABORT, 1 START request 280, 2 START reply 60; only idle starts |
| 2 | R | [15:7] accepted count, [6] reserved 0, [5:4] mode, [3] fault, [2] done, [1] busy, [0] ready |
| 3 | W | orderly next packed 16-bit word, only while READY |
| 4 | R | CRC low word, visible only exact DONE |
| 5 | R | CRC high word, visible only exact DONE |
| 6–7 | — | no operation; selected illegal write faults |

## Actual native driver

`Tools/atlas_dos_native_check.py` adds explicit
`file_crc_candidate=True` only with the pinned exact DOS2k
`file_gate_candidate=True` profile (SHA-256
`36085093ce8c2d82c814d37d6644e599ccfa1dd01d8787c1e789f3c92f1b0ccf`).
It leaves the software code in place and appends the shared native
CRC routine within the same private bank5. No return pointer or new
common ROM gate. Current private CRC scratch words 4500..4508 are
reused; the independently bounds-checked CHUNK end at 4514/15 is
preserved. The existing phase exit scrub covers all scratch.

At the two original CRC entries, the driver selects fixed request
or reply mode. Missing or different capability immediately takes
the unchanged bitwise algorithm without any hardware writes. For
recognized capability it aborts and proves idle and capability
before START. Expected packed status starts as mode and READY;
on each accepted word the count increases by 128 even when bit15 is
set. The status must exactly match READY/DONE or the expected count's
BUSY state; polling is bounded at 64 reads. No signed comparison of
the count field. Each word comes from a fixed native pointer, with
no caller-supplied address or transfer length. Result words are
read only after exactly 280/60 words and complete status; status
is rechecked, ABORT is issued and both idle and capability rechecked.

A bad count/status or bounded BUSY timeout causes ABORT and verified
idle, then exact software fallback without replaying a file request.
An accelerator reply CRC differing from the wire CRC is recomputed
independently in software; real wire corruption still cancels and
fences. A request result corruption (hardware fault injection) is
not hidden: C independently rejects BAD_FRAME and the native echo
check cancels rather than acknowledging the invalid reply. If idle
and capability cannot be verified after recognized hardware, the
driver fail-stops the native private gate, retaining the busy phase.
In a previously claimed reply path it first issues CANCEL to fence
the file endpoint. No success status or automatic retry; the external
trusted supervisor must drain and independently reconcile. The actual
file response semantic checks remain unchanged and take place even
if the accelerated CRC is correct. CRC integrity is not authorization
or proof of persistent success.

## Reproduction and boundaries

```sh
python Tools/test_atlas_reflected_file_crc.py --iverilog-root "$IV"
python Tools/test_atlas_reflected_file_crc_mutations.py --iverilog-root "$IV"
python Tools/map_atlas_reflected_file_crc.py --yosys "$YOSYS" --abc "$ABC"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_dos_reflected_crc.py "$FONT" --iverilog-root "$IV" --report dos2l-paired.json
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_dos_reflected_crc_faults.py "$FONT" --iverilog-root "$IV"
PYTHONPATH=Tools:Software/tools python Tools/test_atlas_dos_reflected_crc_mutations.py "$FONT" --iverilog-root "$IV"
```

The native paired test uses the real synchronous CPU, instruction
store and native protected owner publication, actual retired MMIO
and actual C regular-image persistence with durable journal. The 12
requests, independently captured bytes, returned responses and final
image are compared across original software, optional absent,
serial, parallel and fault/fallback profiles. Each retains the
previous 17 invalid typed calls, stale grant, timer interrupt, valid
error, repeated COMMIT, bad semantic committed result and explicit
external recovery. Initial completed app proof and C binding
remain fixture inputs, fresh records supplied by the test are not
actual AtlasOS remount. The existing software binary is unchanged
when optional driver disabled. Generic Yosys/ABC 6-input LUT mapping
is a topology and area proxy, not Cyclone V ALM usage or timing.
Physical HPS bridge/CDC, real app call site/transaction ownership,
actual on-target remount, SD/USB/FAT32 and Quartus remain open.

## Paired actual native measurements

Seven complete paired profiles each captured exactly the 12 canonical
native requests and corresponding real C replies (84 complete frames
across profiles). Wire hash and final image hash are identical in all
seven; same independent C durable receipt/recovery, owner publication,
17 local denials, stale epoch and one actual returned timer interrupt
per profile. The valid-CRC impossible COMMITTED state remains fenced
in every profile. No physical media touched.

| Profile | Full 512-byte chunk retirees | All CPU retirees | All simulation clocks |
|---|---:|---:|---:|
| Original software (DOS2k) | 328,107 | 3,989,055 | 8,253,173 |
| New profile, hardware absent | 328,179 | 3,989,919 | 8,254,901 |
| Serial reflected hardware | 37,470 | 572,419 | 1,419,901 |
| Parallel reflected hardware | 37,470 | 572,419 | 1,419,901 |
| Wrong capability (old 0xc319) | 328,179 | 3,989,919 | 8,254,901 |
| Bad echoed count | 328,355 | 3,992,031 | 8,259,030 |
| Bad hardware reply CRC | 91,905 | 1,221,273 | 2,717,514 |

The full chunk has 290,637 fewer retirements (88.58%, 8.76× fewer
instructions; simulation clocks per chunk 656,563 → 75,289, 8.72×).
Optional absent overhead is just 72 retirements per 512-byte frame
(0.022%). Both hardware profiles have exactly 4,080 retired accelerator
word stores, 24 fixed sessions, 72 control stores, 8,256 status reads,
72 capability reads and 48 result reads; no software fallback in
either correct hardware profile. Serial runs for 65,280 busy clocks
across the whole scenario, parallel zero, but **the CPU and total
simulation clock counts are identical**. The serial engine has already
finished each word by the time the CPU next polls it; the test's actual
timer interrupt was accepted while the serial engine was busy.

Wrong capability has 24 software fallbacks without one hardware
store. Bad count has 24 safe fallbacks after a single word/session and
confirmed abort; bad reply result has12 software recomputations with
all exact responses unchanged. Additional actual C/CPU fault cases:
request CRC hardware bit flip rejected by C as BAD_FRAME, wire CRC
bit flip rejected after software check, unverified initial idle
fail-stop, persistently busy exact bounded fallback, trusted live
revoked mid-computation, unverified idle after real committed reply
cancel/fence and independently recover. Six compiling native driver
mutants rejected: initial idle, bounded polling, request endian, reply
CRC compare, idle after result, and revoke check. Previous seven
DOS2k linked mutants still rejected.

## Resources and decision

| Isolated engine and register adapter | Serial | Parallel |
|---|---:|---:|
| Independent reference vectors, each | 38 | 38 |
| Explicit verification checks | 7,157 | 7,152 |
| Generic technology-independent cells | 448 | 588 |
| ABC generic 6-LUT proxy | 113 | 133 |
| State flip-flops | 66 | 45 |
| Longest mapped combinational LUT chain | 4 | 4 |
| Summed fixture write/poll clocks, 6,460 words | 116,280 | 12,920 |

Seven compiling engine mutations rejected. Generic 6-LUT mapping
and pre-ABC netlist proven binary-state equivalent by
Yosys equiv_simple/equiv_induct: 93 serial and 72 parallel
obligations proven, zero unproven. Additionally six SAT proofs per
variant (both before/after ABC and three status/result offsets) prove
one reset edge clears status/result/engine state from arbitrary
defined binary initial values. An attempted raw four-state LUT
netlist simulation at power-on gave an unknown idle signal (truth-table
index X pessimism); this is not hidden or presented as a mapped
simulation pass. The independent source RTL tests and formal defined
binary reset and equivalence proofs are the evidence, not an
electrical FPGA reset test.

**Recommendation for the current polled CPU interface: serial.**
Both versions produce the identical actual CPU time; serial uses 20
fewer generic LUTs, while parallel uses 21 fewer flip-flops and has
a much higher standalone word rate. Future burst/DMA work could favor
parallel; the measured current CPU pace does not. This is a
provisional architecture recommendation, not physical Cyclone V fit.
The optional driver adds 241 initialized bank5 words (482 bytes);
common ROM unchanged at 24,412/24,576, bank5 2,335/8,192. All
81,920 words outside bank5 are byte-identical to DOS2k.

At the same theoretical 50 MHz, two clocks per retired instruction
model, the measured full-block CPU time becomes 1.4988 ms
versus 13.1243 ms, 341.6 kB/s versus 39.0 kB/s payload-only. 8,192
identical-cost full blocks would use about 12.28 seconds of CPU
time rather than 107.51 seconds; not a measured physical throughput
or bound, no HPS/storage latency included. Use actual measured
retire/wait/fit budgets when choosing future acceleration, not
estimated instruction speed alone.

See atlasfs_reflected_crc_tests_v1.json for the full paired, fault,
area, formal and per-routine ledger. Next filesystem work: real
native public caller with transaction/name/receipt identity and
safe app staging lifetime; independent HPS durable supervisor and
trusted bridge, explicit actual remount/CRUD, then FAT32/USB.
No further isolated optimization before the public storage path
without a justified measurable bottleneck.

Formal mapping and reset reproduction (binary state, not electrical):

```sh
python Tools/test_atlas_reflected_crc_mapped.py --yosys "$YOSYS" --abc "$ABC" --report mapped-proof.json
```
