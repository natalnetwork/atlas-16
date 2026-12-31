# DOS2e–g: retired native word transfer, owner witness and checked reply

**Status: isolated source-only test candidates.** This is not a public
AtlasDOS SYS call, a physical MMIO allocation, a linked system ROM or an
HPS driver. Nothing is enabled in the production top or memory map. The
existing verified sector service stays read-only for pinned generations.
All persistent tests use synthetic ordinary POSIX image files.

## Approach

A raw sector write would defeat the immutable read mount. A streaming
read with implicit side effects on the CPU's combinatorial M input could
also consume multiple words during holds, fetch or read-modify-write.
Therefore DOS2e retains the complete DOS2d word transfer and adds
explicit retired write-only command/put/fetch and retired pure DATA
read. The next physical design must qualify the separately supplied
authority, not grant it by interpreting guest RAM or the AFW1 frame.

The opt-in test aperture at **0x66c0..0x66c7** is deliberately absent
from the canonical memory map. Only the diagnostic fixture decodes it:

| Offset | Access | Meaning |
|---:|:---:|---|
| 0 | W | BEGIN=1, SUBMIT=2, ACK=3, CANCEL=4; clear reject=5 only in IDLE |
| 1 | R | bits 2:0 state, bit 3 armed, bit 4 DATA valid, bit 5 sticky reject, bit 6 fetch pending |
| 2 | W | sequential request word |
| 3 | W | zero = issue next response FETCH after consuming previous word |
| 4 | R | latched response word; pure retired read consumes validity |
| 5 | R | 9-bit word count in this phase |
| 6–7 | — | no operation |

Only a selected Hack+ service instruction, with current independently
trusted live boot/lease/owner, outside IRQ context, can expose registers
or offer side effects. RMW is rejected; no speculative/held read
consumes the latch. A second FETCH before DATA consumption is rejected.
ACK requires all 62 words transferred **and all consumed**. Before CLAIM
cancel discards staging; afterward loss/change of authority, cancel or
CPU-only reset fences the transport and suppresses host and CPU access.
Raw global reset still needs a durable external recovery/boot protocol.
Gating the CPU service during an IRQ does not pretend the owner left.
The transport's independent tags, count checks and one-shot fence remain
unchanged.

```mermaid
flowchart TD
 A["Trusted native owner + exact pinned mount"] --> B["Independent C BIND and recovered lease"]
 B --> C["Retired BEGIN and 282 PUT instructions"]
 C --> D["SUBMIT / HPS captures whole frame"]
 D --> E["Compiled C / persistent GenerationStore"]
 E --> F["62 response words staged by host"]
 F --> G["FETCH, valid latch, retired DATA"]
 G --> H["Native magic, echoes and CRC"]
 H --> I["ACK or CANCEL and fence"]
```

## Actual CPU and trusted owner tests

`Hardware/atlas_file_guest_mmio.sv` wraps the unchanged DOS2d endpoint.
`Tools/atlas_file_guest_probe.asm` is a 180-word **diagnostic** native
ROM with explicitly fixture-owned fixed RAM 4096..4377, 4380..4441 and
4500..4502. These addresses are not reserved in AtlasOS. The actual
synchronous `hack_cpu` receives the assembler output, performs each
request word store and exactly one FETCH/read per response word, with
bounded wait and scrub on failure. The driver preloads request data;
it does not write the transport registers in place of the CPU. The
returned transport flag is **not** a success code for the file operation.
C executes the whole immutable captured frames over the actual
GenerationStore callbacks. DOS2e data-plane test: 396 explicit outer
checks, 15 completely returned frames, 5,076 actual request stores,
930 native FETCH and DATA reads each, 53 commands, 121,714 guest
retirements, 249,757 total simulated clocks (including peer cycles).
Three actual backend saves. Wrong owner, classic/IRQ/private-entry,
nonretired and RMW, incomplete transfer, unread final ACK, actual
preclaim timeout and lost post-save response tested. Yosys generic
flattened shape: 4,512 RAM bits, one clocked read/write port each,
253 other register bits (19 extra versus DOS2d), 315 generic cells,
no latch/combination loop. No Cyclone V fit or timing estimate.

DOS2f uses the **exact previous DOS1f4b2c native grant object**. The
original candidate HTML and ROM hashes are unchanged; the actual
COUNTER.ATX shell mount/load/validation, protected metadata read and
owner publication run through the provided JS CPU functional witness.
A separate trusted, test-only host reference binds the exact opaque
owner receipt, independently observed POSIX current receipt and exact
mount identity (the native provider generation is explicitly separate
from the stored generation, including legitimate generation zero).
One-use recovery and owner objects, nonwrapping lease, C bind
confirmation and re-observed current receipt are required. Later
polls require the identical still-current owner/mount object; an old
pinned generation can observe its terminal result after a successful
commit without automatically remounting. Revocation is latched and
requires separate exact completion evidence; an equal copy or a
stale owner/recovery cannot reactivate it.

The integration fixture actually loads 84 directory records/1,344
protected words, 10,617,686 native functional retirements in the
original ROM. A separate diagnostic RTL CPU then uses the independently
bound ingress through the new word endpoint and the real compiled C
service on the **same byte-identical** source image. Four completed
frames, a fifth response deliberately withheld, 26,920 diagnostic
CPU retirements, 1,410 actual request stores, 248 DATA reads, one
durable save and retained old image. Runtime media retirement
withdraws the real native grant while the fifth response is ready;
C revocation and RTL fence suppress the result, native diagnostic
scrubs its buffer. The stale exact image receipt cannot bind even
with a fresh test-only ingress. Thirteen independent trusted-reference
unit groups exercise pending/race/clone/current/epoch/bounds/lifecycle
conditions.

**This is two simulation cores joined by a trusted test process, not
the same linked CPU/ROM or a hardware privilege proof.** The functional
host has an explicit test-only recovery/lease allocator and trusted
mount association; neither is durable or a physical boundary. C on
ARM was tested in DOS2c/d, but the new mixed fixture is x86 C/JS/RTL,
not deployed HPS software.

## Native receipt validation (DOS2g)

`Tools/atlas_file_guest_receipt.asm` inserts a 264-word fragment
before the diagnostic ACK (444 words total, additional scratch
4503..4512). It checks AFR1, version/op, boot/grant/owner echoes,
bounded status/state/outcome, transaction echo except allocated BEGIN
ID, and the complete 120-byte IEEE CRC32. For BEGIN with OK it
requires a nonzero allocated ID. Invalid CRC or echo cancels and
scrubs all 62 words. A valid error remains available to a caller;
neither the flag nor a CRC authenticates the host or implies a
committed save. The linked public SYS must still validate trusted
request construction, exact result semantics and native error messages.

The algorithm walks the 16 bits of each little-endian word from low
to high. It uses the two-word MSB-first left-shift polynomial
0x04c11db7, all-ones initial register, complement/bit-reversal at
comparison; XOR is synthesized from Hack OR/AND/NOT. The independent
oracle uses zlib and actual C responses. Forged echo with recomputed
CRC, code/state/outcome range and transaction mismatches, bad magic
and altered data/CRC bits in both directions are rejected. A corrupt
actual COMMITTED response is fenced and scrubbed even when the file
really was saved; recovery must observe the disk, never repeat a
COMMIT blindly.

This native software verifier is intentionally slow, and only the
paired actual diagnostic-CPU measurements are evidence. The existing
isolated CRC hardware candidate is an attractive future optimization;
do not assign its registers or claim an FPGA speed until the combined
CPU/owner transport profile is measured and physically fitted.

## Reproduction

```sh
PYTHONPATH=Software/tools python Tools/test_atlas_file_guest_mmio.py --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_file_guest_mutations.py --iverilog-root "$IV"
python Tools/test_atlas_file_guest_synthesis.py --yosys "$YOSYS"
node Software/simulator/test_atlas_write_admission.cjs
# Rebuild the exact pinned DOS1f4b2c candidate/vectors per its spec.
PYTHONPATH=Software/tools python Tools/test_atlas_file_owner_bridge.py "$D/file/candidate.html" "$D/vectors" --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_file_guest_receipt.py --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_file_guest_receipt_mutations.py --iverilog-root "$IV"
```

Next: integrate the existing exact owner proof and the native bounded
request/receipt routines into one actual banked AtlasOS ROM and qualify
an independently trusted native/HPS admission (with durable boot
epoch, journal and recovery), address decode and CDC. Port the POSIX
persistence backend to a deployable ARM path. Explicit fresh remount,
directory CRUD, real FAT32 safe synthetic exchange and USB/eject then
follow. No physical SD/USB modification during these tests.

Final receipt matrix: 24 complete valid replies (including a
BAD_NAME receipt), 18 corrupt/foreign replies rejected, two actual
saves including a lost/corrupt COMMITTED result, 11 assembled
semantic mutants rejected. Six paired complete raw/verified responses
and final image bytes identical. The raw diagnostic uses 5,656–5,658
retirements; verified variant uses 58,838–60,054, additional
53,180–54,396. This is native software cost, not physical throughput.
No new physical register allocation. DOS2e RTL mutants: 11;
DOS2f trusted reference mutants: 14. See the fixed
[verification ledger](atlasfs_file_guest_tests_v1.json).
